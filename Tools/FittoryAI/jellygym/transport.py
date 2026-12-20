"""Local, bounded latest-state WebSocket output; recognition never waits for clients."""
import asyncio
import copy
import json
import math
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone


class StateChannel:
    def __init__(self, mode='live', stale_seconds=.5, event_capacity=64):
        if mode not in ('live','mock','replay') or not math.isfinite(stale_seconds) or stale_seconds <= 0 or event_capacity < 1:
            raise ValueError('Invalid channel configuration')
        self.mode, self.stale_seconds = mode, stale_seconds
        self.session_id=uuid.uuid4().hex
        self.lock=threading.Lock()
        self.latest=None; self.received=None; self.previous_t=None
        self.sequence=0; self.last_count=None
        self.events=deque(maxlen=event_capacity)

    def emit(self, result):
        result=copy.deepcopy(result)
        json.dumps(result, allow_nan=False)
        t=result['timestamp_s']; count=result['repetitions']
        latency=result.get('capture_to_result_ms',0.)
        if not isinstance(latency,(float,int)) or not math.isfinite(latency) or latency<0:
            raise ValueError('Invalid capture-to-result latency')
        if not isinstance(t,(float,int)) or not math.isfinite(t) or t<0 or type(count) is not int or count<0:
            raise ValueError('Invalid source timestamp/repetition count')
        with self.lock:
            if self.previous_t is not None and t<=self.previous_t:
                raise ValueError('Source timestamps must increase; new stream requires a new channel')
            if self.last_count is not None and count<self.last_count:
                raise ValueError('Repetition count decreased; new stream requires a new channel')
            if self.last_count is not None and count>self.last_count:
                if not result['tracking_valid'] or result['phase'] in ('unknown','tracking_lost'):
                    raise ValueError('Invalid tracking cannot complete repetitions')
                # Cumulative counts permit exact count recovery beyond bounded event history.
                for n in range(max(self.last_count+1,count-self.events.maxlen+1),count+1):
                    self.events.append({'type':'repetition_completed','event_id':f'{self.session_id}:{n}',
                                        'repetition_count':n,'timestamp_s':t})
            self.last_count=count; self.previous_t=t
            self.latest=result; self.received=time.monotonic()

    def snapshot(self):
        with self.lock:
            if self.latest is None:
                return None
            result=copy.deepcopy(self.latest)
            age=time.monotonic()-self.received+result.get('capture_to_result_ms',0.)/1000
            stale=age>self.stale_seconds
            if stale:
                result.update(tracking_valid=False,tracking_state='stale',phase='tracking_lost',
                              raw_phase='tracking_lost',model_score=None,class_scores=None,hold_seconds=0.)
                if 'motion' in result:
                    result['motion']={**result['motion'],'valid':False,'value':None}
            self.sequence+=1
            return {**result,'source_schema_version':result.get('schema_version',1),'schema_version':2,
                    'message_type':'snapshot','session_id':self.session_id,'sequence':self.sequence,
                    'source_mode':self.mode,'timestamp_basis':'seconds since source stream start',
                    'sent_at_utc':datetime.now(timezone.utc).isoformat(),
                    'source_age_ms':round(age*1000,3),'stale':stale,
                    'repetition_count':result['repetitions'],'events':list(self.events),
                    'event_history_capacity':self.events.maxlen}


class ResultConsumer:
    """Reference receiver: persistent instance across reconnects, first packet establishes baseline."""
    def __init__(self, timeout_seconds=1.):
        self.timeout_seconds=timeout_seconds
        self.session=None; self.sequence=-1; self.count=0; self.received=None; self.latest=None; self.expires=None

    def accept(self, packet):
        if packet['schema_version']!=2:
            raise ValueError('Unsupported transport schema')
        session,seq,count=packet['session_id'],packet['sequence'],packet['repetition_count']
        if type(seq) is not int or type(count) is not int or count<0:
            raise ValueError('Invalid counter')
        if session==self.session and seq<=self.sequence:
            return 0
        wire_age=max(0.,(datetime.now(timezone.utc)-datetime.fromisoformat(packet['sent_at_utc'])).total_seconds())
        remaining=self.timeout_seconds-packet['source_age_ms']/1000-wire_age
        fresh=remaining>0 and not packet['stale'] and packet['tracking_valid'] and packet['phase'] not in ('unknown','tracking_lost')
        if session!=self.session:
            delta=0  # first packet/new process never replays historical gameplay actions
        else:
            if count<self.count: raise ValueError('Counter decreased within session')
            delta=count-self.count if fresh else 0
        self.session=session; self.sequence=seq; self.count=count
        self.latest=packet;self.received=time.monotonic();self.expires=self.received+max(0.,remaining)
        return delta

    @property
    def valid(self):
        return bool(self.latest and self.received is not None and self.expires is not None and time.monotonic()<=self.expires
                    and self.latest['tracking_valid'] and not self.latest['stale']
                    and self.latest['phase'] not in ('unknown','tracking_lost'))


class WebSocketSink:
    def __init__(self, port=8766, *, mode='live', stale_seconds=.5, interval=.05):
        if not math.isfinite(interval) or interval<=0:
            raise ValueError('Invalid publish interval')
        self.port=port;self.channel=StateChannel(mode,stale_seconds)
        self.interval=interval;self.stop=threading.Event();self.ready=threading.Event();self.error=None
        self.thread=None

    def emit(self,result):
        self.channel.emit(result)

    async def _handler(self,connection):
        from websockets.exceptions import ConnectionClosed
        try:
            while not self.stop.is_set():
                packet=self.channel.snapshot()
                if packet is not None:
                    try:
                        await asyncio.wait_for(connection.send(json.dumps(packet,allow_nan=False)), timeout=.5)
                    except asyncio.TimeoutError:
                        await connection.close(code=1013,reason='Slow receiver; reconnect for latest count')
                        break
                await asyncio.sleep(self.interval)
        except ConnectionClosed:
            pass

    async def _serve(self):
        from websockets.asyncio.server import serve
        async with serve(self._handler,'127.0.0.1',self.port,max_size=4096,max_queue=1,
                         write_limit=8192,ping_interval=10,ping_timeout=10,close_timeout=.5,
                         origins=[None,'http://127.0.0.1','http://localhost']) as server:
            self.port=server.sockets[0].getsockname()[1]
            self.ready.set()
            while not self.stop.is_set(): await asyncio.sleep(.02)

    def _run(self):
        try: asyncio.run(self._serve())
        except BaseException as exc: self.error=exc;self.ready.set()

    def __enter__(self):
        self.thread=threading.Thread(target=self._run,daemon=True);self.thread.start()
        if not self.ready.wait(5):
            self.stop.set();raise RuntimeError('WebSocket startup timed out')
        if self.error: raise RuntimeError(f'WebSocket startup failed: {self.error}')
        return self

    def __exit__(self,*args):
        self.stop.set()
        if self.thread: self.thread.join(timeout=3)


def demo_result(t, count):
    return {'schema_version':1,'timestamp_s':t,'tracking_valid':True,'tracking_state':'valid',
            'exercise':'bilateral_arm_raise','phase':'ready','raw_phase':'ready',
            'model_score':None,'class_scores':None,'hold_seconds':0.,'repetitions':count,
            'model_version':'MOCK-NO-MODEL','synthetic_model':True,
            'motion':{'kind':'demo_wave','valid':True,'value':(1-math.cos(t*math.pi))/2,'is_quality_score':False},
            'source_frame_id':round(t*1000),'recognition_mode':'mock','quality_assessed':False}


def serve_results(port=8766, seconds=30., replay=None):
    if not math.isfinite(seconds) or seconds<=0: raise ValueError('seconds must be positive')
    with WebSocketSink(port,mode='replay' if replay else 'mock') as sink:
        print(f"{'REPLAY' if replay else 'MOCK-NO-MODEL'} ws://127.0.0.1:{sink.port}",flush=True)
        if replay:
            with open(replay) as f:
                start=time.monotonic(); first=None
                for line in f:
                    r=json.loads(line)
                    if first is None: first=r['timestamp_s']
                    due=r['timestamp_s']-first
                    if due>=seconds: break
                    delay=due-(time.monotonic()-start)
                    if delay>0: time.sleep(delay)
                    sink.emit(r)
            time.sleep(min(1.,seconds))  # exposes stale state after replay ends
        else:
            start=time.monotonic()
            while (t:=time.monotonic()-start)<seconds:
                sink.emit(demo_result(t,int(t//2)))
                time.sleep(.05)
