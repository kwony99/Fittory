import json
import math
import time
import uuid
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from .pose import PoseExtractor, draw_pose
from .preprocess import normalize_frame
from .storage import safe_id, write_json
from .collection import CaptureQuality, runtime_versions, validate_context
from .camera import LatestFrameCamera, CameraOptions
from .framing import framing_status
from .video_writer import AsyncVideoWriter


def collect(config, root, participant, session, pose_model, camera=0, seconds=60,
            save_video=False, clip_id=None, preview=False, context=None, control=None,
            camera_options=None):
    """Preview landmarks remain in memory and are never saved or auto-labelled.

    Saved video and JSON contain the same selected source frames. Acquisition may
    skip intermediate frames for freshness; that count is explicit. This is not
    a full-rate independent raw camera recorder.
    """
    import cv2
    def present(image, stage, elapsed=0):
        if control is not None:
            return control.present(image, stage, elapsed)
        cv2.imshow('Fittory capture - label AFTER reviewing', image)
        key = cv2.waitKey(1) & 0xFF
        if key in (ord('q'),27): return 'stop'
        if key == ord(' '): return 'start'

    def diagnostics(frame, packet, selected_fps, skipped):
        info = {'camera': cap.stats(), 'framing': framing_status(frame, config['exercise']),
                'pose_inference_ms': frame.get('pose_inference_ms'),
                'capture_to_result_ms': (time.perf_counter()-packet.received_at)*1000,
                'processed_fps': selected_fps, 'skipped_source_frames': skipped}
        if control is not None and hasattr(control, 'update_diagnostics'):
            control.update_diagnostics(info)
        return info

    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError('seconds must be positive')
    context = validate_context(context if context is not None else {})
    safe_id(participant); safe_id(session)
    clip_id = safe_id(clip_id or uuid.uuid4().hex)
    path = Path(root)/clip_id
    if path.exists(): raise FileExistsError(f'Clip already exists: {path}')
    quality = CaptureQuality()
    pose, writer = None, None
    clock_origin = time.perf_counter()
    cap = LatestFrameCamera(camera, camera_options or CameraOptions())
    sequence, skipped, count, timestamps = 0, 0, 0, []
    try:
        pose = PoseExtractor(pose_model)
        if preview:
            print('PREVIEW: not recording. SPACE starts; Q/Esc cancels.', flush=True)
            preview_times = deque(maxlen=120)
            preview_skipped = 0
            while True:
                packet = cap.read(sequence)
                if preview_times:
                    preview_skipped += max(0, packet.sequence-sequence-1)
                sequence = packet.sequence
                preview_times.append(packet.received_at)
                preview_fps = (len(preview_times)-1)/(preview_times[-1]-preview_times[0]) if len(preview_times)>1 else None
                bgr = packet.image
                frame = pose.extract(bgr, packet.received_at-clock_origin, sequence)
                info = diagnostics(frame, packet, preview_fps, preview_skipped)
                draw_pose(bgr, frame)
                h,w = bgr.shape[:2]
                cv2.rectangle(bgr, (int(w*.04),int(h*.04)), (int(w*.96),int(h*.96)), (100,210,210), 2)
                cv2.putText(bgr, 'PREVIEW - NOT RECORDING | '+info['framing']['state'], (15,30), cv2.FONT_HERSHEY_SIMPLEX,.7,(0,230,255),2)
                action = present(bgr, 'preview')
                if action == 'stop': return None
                if action == 'start': break
        path.mkdir(parents=True, exist_ok=False)
        nominal_fps = cap.metadata['reported_fps']
        if nominal_fps is None or not 1 <= nominal_fps <= 240: nominal_fps = 30
        meta = {'schema_version':1, 'clip_id':clip_id, 'original_clip_id':clip_id,
                'participant_id':participant, 'session_id':session, 'exercise':config['exercise'],
                'recorded_at_utc':datetime.now(timezone.utc).isoformat(), 'synthetic':False,
                'video_file':'video.avi' if save_video else None, 'video_nominal_fps':nominal_fps,
                'pose_extractor':pose.metadata, 'capture_format_version':3,
                'collection_context':context, 'config_snapshot':config, 'runtime':runtime_versions(),
                'camera_index':camera, 'camera':cap.stats(), 'requested_seconds':seconds,
                'exercise_assignment':'capture_intent_not_verified',
                'video_frame_policy':'same selected frames as JSON; camera frames may be skipped; use JSON timestamps for playback',
                'coordinate_systems':{'landmarks':'MediaPipe image-normalized xyz; z is not metres',
                                      'world_landmarks':'MediaPipe estimated metres, origin at hip midpoint; not global motion capture'},
                'completed':False, 'duration_s':0, 'frame_count':0}
        write_json(path/'meta.json', meta)
        write_json(path/'annotations.json', {'schema_version':1,'segments':[],'rep_ends':[],
                                             'evaluation_ranges':[],'repetitions':[]})
        origin = time.perf_counter()
        try:
            with (path/'frames.jsonl').open('x') as f:
                while True:
                    if control is not None and control.should_stop():
                        meta.update(completed=count>0, stop_reason=control.stop_reason); break
                    begin = time.perf_counter()
                    packet = cap.read(sequence)
                    previous_sequence, sequence = sequence, packet.sequence
                    t = packet.received_at-origin
                    if t <= 0: continue
                    if t > seconds:
                        meta.update(completed=count>0, stop_reason='duration_limit'); break
                    # Preview and recording use one monotonically increasing pose clock.
                    bgr = packet.image
                    frame = pose.extract(bgr, packet.received_at-clock_origin, count)
                    skipped += max(0,sequence-previous_sequence-1) if count else 0
                    frame.update(timestamp_s=t, frame_index=count, camera_sequence=sequence,
                                 camera_read_ms=packet.read_ms, participant_id=participant,
                                 session_id=session, original_clip_id=clip_id)
                    _,mask = normalize_frame(frame, config['preprocess'])
                    required = [config['preprocess']['joints'].index(j) for j in config['preprocess']['required_joints']]
                    frame['tracking_valid'] = bool(mask[required].all())
                    if save_video:
                        if writer is None:
                            writer = AsyncVideoWriter(path/'video.avi', nominal_fps, (bgr.shape[1],bgr.shape[0]))
                        writer.write(bgr)
                        frame['video_frame_index'] = count
                    frame['capture_processing_ms'] = (time.perf_counter()-begin)*1000
                    frame['capture_to_result_ms'] = (time.perf_counter()-packet.received_at)*1000
                    f.write(json.dumps(frame,allow_nan=False)+'\n'); f.flush()
                    count += 1; timestamps.append(t); quality.add(frame)
                    rate = (count-1)/(timestamps[-1]-timestamps[0]) if count>1 else None
                    diagnostics(frame,packet,rate,skipped)
                    draw_pose(bgr,frame)
                    cv2.putText(bgr,f'REC {t:.1f}s | tracking={frame["tracking_valid"]} | STOP / Q', (15,30),cv2.FONT_HERSHEY_SIMPLEX,.65,(255,255,255),2)
                    if present(bgr,'recording',t) == 'stop':
                        meta.update(completed=True, stop_reason=control.stop_reason if control else 'user_stop'); break
        except BaseException as exc:
            meta.update(completed=False, error=str(exc))
            raise
        finally:
            try:
                if writer:
                    writer.close()
                    meta['video_written_frames'] = writer.written
                    if writer.written != count:
                        meta['completed'] = False
                        meta['error'] = 'Video/landmark count mismatch; clip requires inspection'
            except BaseException as exc:
                meta.update(completed=False,error=str(exc))
                raise
            finally:
                dt = (timestamps[-1]-timestamps[0])/(count-1) if count>1 else 1/nominal_fps
                meta.update(duration_s=timestamps[-1]+dt if count else 0, frame_count=count,
                            measured_fps=1/dt if count>1 else None, camera=cap.stats(), skipped_source_frames=skipped)
                meta['capture_quality'] = quality.report(config['preprocess']['max_gap_seconds'])
                write_json(path/'meta.json',meta)
    finally:
        try: cap.close()
        finally:
            if pose: pose.close()
            if control is None: cv2.destroyAllWindows()
    print(f'Saved {count} frames: {path}. No labels assigned automatically.',flush=True)
    return path
