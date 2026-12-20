"""Local scene commands and bounded snapshots, on a separate protocol/port."""
import asyncio
import copy
from collections import deque
from datetime import datetime, timezone
import json
import threading
import time
import uuid

from .transport import WebSocketSink

PROTOCOL = "fittory.squat.v1"


class FittoryChannel:
    def __init__(self, protocol=PROTOCOL):
        self.protocol = protocol
        self.session_id = uuid.uuid4().hex
        self.lock = threading.Lock()
        self.latest = None
        self.received = 0.
        self.sequence = 0

    def emit(self, state):
        json.dumps(state, allow_nan=False)
        with self.lock:
            if self.latest and state['timestamp_s'] <= self.latest['timestamp_s']:
                raise ValueError("Capture timestamps must increase")
            self.latest, self.received = copy.deepcopy(state), time.monotonic()

    def snapshot(self):
        with self.lock:
            if self.latest is None: return None
            state = copy.deepcopy(self.latest)
            age = time.monotonic()-self.received+state.get('capture_to_result_ms', 0)/1000
            stale = age > 1.5  # matches the Unreal receiver window; 0.5 s was too strict on a busy laptop
            if stale:
                state.update(tracking_valid=False, input_enabled=False, low_pose=False,
                             hold_seconds=0., crouch_amount=None, phase='tracking_lost', feedback='카메라 입력을 기다립니다.')
                state.pop('preview', None)
                if 'recognized_exercise' in state:
                    state['recognized_exercise'] = 'unknown'
                if 'depth_progress' in state:
                    state.update(depth_progress=None, depth_reached=False)
                if state.get('task_kind') == 'hold' and state.get('stage') in ('active','practice'):
                    state['progress'] = 0.
            self.sequence += 1
            return {**state, 'protocol': self.protocol, 'session_id': self.session_id,
                    'sequence': self.sequence, 'source_age_ms': age*1000, 'stale': stale,
                    'sent_at_utc': datetime.now(timezone.utc).isoformat()}


class FittoryServer(WebSocketSink):
    def __init__(self, port=8767, protocol=PROTOCOL):
        super().__init__(port)
        self.channel = FittoryChannel(protocol)
        self.command_lock = threading.Lock()
        self.pending = deque()

    async def _receive(self, connection):
        from websockets.exceptions import ConnectionClosed
        try:
            async for raw in connection:
                try:
                    command = json.loads(raw)
                    if not isinstance(command, dict): raise ValueError('Expected object')
                    if command.get('protocol') != self.channel.protocol: raise ValueError('Wrong protocol')
                    if command.get('session_id') != self.channel.session_id: raise ValueError('Wrong session')
                    request_id = command.get('request_id')
                    if not isinstance(request_id, str) or not 1 <= len(request_id) <= 128:
                        raise ValueError('Missing request_id')
                    with self.command_lock:
                        if len(self.pending) >= 32: raise ValueError('Command queue full')
                        self.pending.append((time.monotonic(), command))
                except (ValueError, TypeError):
                    await connection.close(code=1008, reason='Invalid/stale command or command queue full')
                    return
        except ConnectionClosed:
            pass

    async def _handler(self, connection):
        sender = asyncio.create_task(super()._handler(connection))
        receiver = asyncio.create_task(self._receive(connection))
        try:
            await asyncio.wait((sender, receiver), return_when=asyncio.FIRST_COMPLETED)
        finally:
            sender.cancel(); receiver.cancel()
            await asyncio.gather(sender, receiver, return_exceptions=True)

    def drain_commands(self, max_age=10.):
        with self.command_lock:
            commands = list(self.pending)
            self.pending.clear()
        # A busy laptop (Unreal rendering + pose inference) can stall one loop
        # iteration for over a second right when the player enters a zone. A
        # 1 s cutoff silently dropped set_scene there, so the mission never
        # started. Keep a generous bound and say so when something is dropped.
        now, fresh = time.monotonic(), []
        for received, command in commands:
            if now-received <= max_age:
                fresh.append(command)
            else:
                print(f"오래된 명령을 버렸습니다: {command.get('action')} ({now-received:.1f}초 지연)", flush=True)
        return fresh


class FittoryConsumer:
    """Python reference for UE: snapshots for UI, fresh events once for actions."""
    def __init__(self, protocol=PROTOCOL):
        self.protocol = protocol
        self.session = None
        self.sequence = -1
        self.event_sequence = 0
        self.expires = 0.
        self.latest = None

    def reconnect(self):
        self.session = None
        self.expires = 0.

    def accept(self, packet):
        if packet.get('protocol') != self.protocol: raise ValueError('Wrong protocol')
        if packet['session_id'] == self.session and packet['sequence'] <= self.sequence: return []
        wire_age = max(0., (datetime.now(timezone.utc)-datetime.fromisoformat(packet['sent_at_utc'])).total_seconds())
        remaining = .5-packet['source_age_ms']/1000-wire_age
        fresh = remaining > 0 and not packet['stale']
        first = self.session != packet['session_id'] or (self.latest is not None and time.monotonic() > self.expires)
        events = [] if first or not fresh else [e for e in packet['events']
                 if e['sequence'] > self.event_sequence and e['mission_id'] == packet['mission_id']]
        self.session, self.sequence = packet['session_id'], packet['sequence']
        self.event_sequence = packet['last_event_sequence']
        self.latest = packet
        self.expires = time.monotonic()+max(0., remaining)
        return events

    @property
    def valid(self):
        return bool(self.latest and time.monotonic() < self.expires and not self.latest['stale'])
