"""Bounded video encoding; overload stops rather than losing video/pose alignment."""
from queue import Queue, Empty, Full
import threading


class AsyncVideoWriter:
    def __init__(self, path, fps, size, capacity=8):
        import cv2
        if capacity < 1: raise ValueError('Video queue capacity must be positive')
        self.writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'MJPG'), fps, size)
        if not self.writer.isOpened():
            self.writer.release()
            raise RuntimeError('Cannot open local video writer')
        self.queue = Queue(maxsize=capacity)
        self.stop = threading.Event()
        self.error = None
        self.written = 0
        self.thread = threading.Thread(target=self._run, name='jellygym-video', daemon=True)
        self.thread.start()

    def _run(self):
        try:
            while not self.stop.is_set() or not self.queue.empty():
                try: image = self.queue.get(timeout=.05)
                except Empty: continue
                self.writer.write(image)
                self.written += 1
        except BaseException as exc:
            self.error = exc
        finally:
            self.writer.release()

    def write(self, image):
        if self.error: raise RuntimeError(f'Video writer failed: {self.error}') from self.error
        if self.stop.is_set(): raise RuntimeError('Video writer is closed')
        try: self.queue.put_nowait(image.copy())
        except Full:
            raise RuntimeError('Video recording cannot keep up; partial clip retained. Try a lower resolution.') from None

    def close(self):
        self.stop.set()
        self.thread.join(timeout=5)
        if self.thread.is_alive(): raise RuntimeError('Video encoder shutdown timed out; clip is incomplete')
        if self.error: raise RuntimeError(f'Video writer failed: {self.error}') from self.error
