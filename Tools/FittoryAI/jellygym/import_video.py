"""Explicit local video import using decoded presentation timestamps (never average FPS)."""
import json
import math
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from .collection import CaptureQuality, runtime_versions
from .pose import PoseExtractor
from .preprocess import normalize_frame
from .storage import digest, read_json, safe_id, write_json


def decoded_frames(source, rotation):
    import av
    with av.open(str(source)) as container:
        if not container.streams.video:
            raise ValueError('No video stream')
        stream = container.streams.video[0]
        previous = None
        for index, frame in enumerate(container.decode(stream)):
            if frame.pts is None or frame.time_base is None:
                raise ValueError('Presentation timestamp missing; estimated FPS timestamps are not supported')
            timestamp = float(frame.pts * frame.time_base)
            if not math.isfinite(timestamp) or (previous is not None and timestamp <= previous):
                raise ValueError('Presentation timestamps must strictly increase')
            previous = timestamp
            bgr = frame.to_ndarray(format='bgr24')
            # Rotation is explicitly specified by caller, overriding display metadata.
            bgr = np.ascontiguousarray(np.rot90(bgr, -(rotation // 90)))
            duration = float(frame.duration * frame.time_base) if frame.duration else None
            yield index, timestamp, duration, bgr


def import_video(config, source, root, participant, session, original_id, pose_model,
                 *, clip_id=None, rotation=0, start=0., end=None, save_video=False,
                 synthetic=False, extractor_factory=None):
    import av
    import cv2
    source = Path(source).resolve()
    root = Path(root)
    for value in (participant, session, original_id):
        safe_id(value)
    if rotation not in (0, 90, 180, 270) or not math.isfinite(start) or start < 0 or (end is not None and (not math.isfinite(end) or end <= start)):
        raise ValueError('Invalid rotation/start/end')
    source_hash = digest(source)
    selection = {'start_s': start, 'end_s': end, 'rotation_clockwise': rotation}
    for p in root.glob('*/meta.json'):
        m = read_json(p)
        same_hash = m.get('source_sha256') == source_hash
        same_origin = m['original_clip_id'] == original_id
        if same_hash and not same_origin:
            raise ValueError('Same source must retain original_clip_id')
        if same_hash or same_origin:
            if m['participant_id'] != participant or m['session_id'] != session:
                raise ValueError('Source/original participant and session ownership conflict')
            if bool(m.get('synthetic', False)) != synthetic:
                raise ValueError('Source/original synthetic flag conflict')
        if same_hash and m.get('import_selection') == selection and m.get('completed'):
            raise ValueError('Duplicate completed import; reuse it or explicitly use a separate dataset root')
    clip_id = safe_id(clip_id or uuid.uuid4().hex)
    path = root / clip_id
    path.mkdir(parents=True, exist_ok=False)
    meta = {'schema_version': 1, 'capture_format_version': 2, 'clip_id': clip_id,
            'participant_id': participant, 'session_id': session, 'original_clip_id': original_id,
            'exercise': config['exercise'], 'synthetic': synthetic, 'completed': False,
            'duration_s': 0, 'frame_count': 0, 'video_file': 'video.avi' if save_video else None,
            'source_path': str(source), 'source_sha256': source_hash, 'import_selection': selection,
            'imported_at_utc': datetime.now(timezone.utc).isoformat(), 'config_snapshot': config,
            'runtime': {**runtime_versions(), 'av': av.__version__},
            'time_basis': 'decoded PTS seconds; timestamp_s relative to first selected frame',
            'rotation_policy': 'explicit clockwise rotation, display metadata not automatically applied',
            'coordinate_systems': {'landmarks': 'image normalized xyz', 'world_landmarks': 'estimated metres relative to hip midpoint, not global trajectory'}}
    write_json(path/'meta.json', meta)
    write_json(path/'annotations.json', {'schema_version': 1, 'segments': [], 'rep_ends': [], 'evaluation_ranges': []})
    pose = writer = None
    count, origin, source_origin, last, last_duration = 0, None, None, None, None
    quality = CaptureQuality()
    try:
        pose = (extractor_factory or PoseExtractor)(pose_model)
        meta['pose_extractor'] = pose.metadata
        if save_video:
            saved = 'source' + source.suffix.lower()
            shutil.copyfile(source, path/saved)
            meta['source_video_file'] = saved
        with (path/'frames.jsonl').open('x') as stream:
            for source_index, pts, duration, bgr in decoded_frames(source, rotation):
                if source_origin is None:
                    source_origin = pts
                if pts - source_origin < start:
                    continue
                if end is not None and pts - source_origin >= end:
                    break
                began = time.perf_counter()
                if origin is None:
                    origin = pts
                    meta.update(source_first_pts_s=source_origin, clip_first_pts_s=origin,
                                width=bgr.shape[1], height=bgr.shape[0])
                if bgr.shape[:2] != (meta['height'], meta['width']):
                    raise ValueError('Changing video dimensions unsupported; split at source boundary')
                t = pts-origin
                frame = pose.extract(bgr, t, count)
                frame.update(participant_id=participant, session_id=session, original_clip_id=original_id,
                             source_frame_index=source_index, source_pts_s=pts)
                _, mask = normalize_frame(frame, config['preprocess'])
                required = [config['preprocess']['joints'].index(j) for j in config['preprocess']['required_joints']]
                frame['tracking_valid'] = bool(mask[required].all())
                if save_video:
                    if writer is None:
                        writer = cv2.VideoWriter(str(path/'video.avi'), cv2.VideoWriter_fourcc(*'MJPG'), 30, (meta['width'],meta['height']))
                        if not writer.isOpened():
                            raise RuntimeError('Cannot write annotation proxy')
                    writer.write(bgr)
                    frame['video_frame_index'] = count
                frame['capture_processing_ms'] = (time.perf_counter()-began)*1000
                stream.write(json.dumps(frame, allow_nan=False)+'\n'); stream.flush()
                meta['last_frame_extent_estimated'] = not bool(duration and duration > 0)
                last_duration = duration if duration and duration > 0 else (t-last if last is not None else None)
                last = t; count += 1; quality.add(frame)
        if not count:
            raise ValueError('No frames in selected range')
        # Only annotation interval support, never timestamps of observations.
        meta['duration_s'] = last + (last_duration or .001)
        if end is not None:
            meta['duration_s'] = min(meta['duration_s'], source_origin + end - origin)
        meta['completed'] = True
    except BaseException as exc:
        meta['failure'] = type(exc).__name__ + ': ' + str(exc)
        raise
    finally:
        if writer is not None:
            writer.release()
        if pose is not None:
            pose.close()
        meta['frame_count'] = count
        if count and not meta['duration_s']:
            meta['duration_s'] = last + (last_duration or .001)
        meta['capture_quality'] = quality.report(config['preprocess']['max_gap_seconds'])
        write_json(path/'meta.json', meta)
    return path
