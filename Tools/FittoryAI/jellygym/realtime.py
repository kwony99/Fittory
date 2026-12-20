import sys
import time
from contextlib import nullcontext
from collections import deque
from .inference import Recognizer
from .pose import PoseExtractor, draw_pose
from .outputs import JsonlSink
from .metrics import timing_summary
from .storage import write_json
from .camera import LatestFrameCamera, CameraOptions
from .framing import motion_signal, framing_status


def run(checkpoint, pose_model, camera=0, output=None, timing_output='realtime_timing.json',
        max_seconds=None, ws_port=None, *, baseline_config=None, camera_options=None, headless=False):
    import cv2
    recognizer = Recognizer(checkpoint, baseline_config=baseline_config)
    origin = time.perf_counter()
    cap = LatestFrameCamera(camera, camera_options or CameraOptions())
    pose = None
    measurements = {k:deque(maxlen=6000) for k in ('model_inference_ms','pose_inference_ms','recognizer_ms','pipeline_ms','frame_loop_ms','capture_to_result_ms')}
    count, sequence, skipped = 0, 0, 0
    try:
        pose = PoseExtractor(pose_model)
        context = open(output,'x',encoding='utf-8') if output else nullcontext(sys.stdout)
        from .transport import WebSocketSink
        ws_context = WebSocketSink(ws_port) if ws_port is not None else nullcontext(None)
        with context as stream, ws_context as ws:
            sink = JsonlSink(stream)
            if baseline_config is not None:
                print('RULE BASELINE DEMO: untrained; no posture correctness assessment.',file=sys.stderr,flush=True)
            while True:
                begin = time.perf_counter()
                if max_seconds is not None and begin-origin >= max_seconds: break
                packet = cap.read(sequence)
                skipped += max(0,packet.sequence-sequence-1) if count else 0
                sequence = packet.sequence
                t = packet.received_at-origin
                image = packet.image
                frame = pose.extract(image,t,count)
                result = recognizer.push(frame)
                result.update(source_frame_id=sequence, motion=motion_signal(frame,recognizer.config['exercise']),
                              framing=framing_status(frame,recognizer.config['exercise']),
                              recognition_mode='rule_baseline' if baseline_config is not None else 'learned',
                              quality_assessed=False, pose_inference_ms=frame['pose_inference_ms'],
                              camera_read_ms=packet.read_ms, camera_observed_fps=cap.stats()['observed_fps'],
                              skipped_source_frames=skipped)
                result['pipeline_ms'] = (time.perf_counter()-begin)*1000
                result['capture_to_result_ms'] = (time.perf_counter()-packet.received_at)*1000
                # Publish before drawing, display wait and JSON output.
                if ws is not None: ws.emit(result)
                key = -1
                if not headless:
                    draw_pose(image,frame)
                    lines = [f"Phase: {result['phase']} | reps: {result['repetitions']} | tracking: {result['tracking_state']}",
                             f"Receive to result {result['capture_to_result_ms']:.1f}ms | Q exit",
                             'RULE DEMO - NOT FORM QUALITY' if baseline_config is not None else 'Phase model - NOT FORM QUALITY']
                    for i,line in enumerate(lines):
                        cv2.putText(image,line,(15,30+30*i),cv2.FONT_HERSHEY_SIMPLEX,.6,(255,255,255),2)
                    cv2.imshow('Jellygym AI',image)
                    key=cv2.waitKey(1)&0xFF
                result['frame_loop_ms']=(time.perf_counter()-begin)*1000
                sink.emit(result)
                for k in measurements:
                    if result[k] is not None: measurements[k].append(result[k])
                count+=1
                if key in (ord('q'),27): break
    finally:
        try: cap.close()
        finally:
            if pose: pose.close()
            if not headless: cv2.destroyAllWindows()
            write_json(timing_output,{'scope':'Host webcam receive to result, not sensor-to-display latency. Each metric keeps last 6000 samples; warmup included if present. Pipeline includes waiting for next camera frame. Publish excludes display and JSON; WebSocket adds its own send interval.',
                                      'model_version':recognizer.metadata['model_version'], 'camera':cap.stats(),
                                      'processed_frames':count, 'skipped_source_frames':skipped,
                                      'timing':{k:timing_summary(list(v)) for k,v in measurements.items()}})
