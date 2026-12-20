"""Bounded JPEG preview cache; original recordings remain untouched."""
from collections import OrderedDict


class VideoPreview:
    def __init__(self, max_bytes=24*1024*1024, max_readers=2):
        self.max_bytes, self.max_readers = max_bytes, max_readers
        self.cache, self.readers = OrderedDict(), OrderedDict()
        self.bytes = 0

    def frame(self, path, index):
        import cv2
        key = (str(path), index)
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        name = str(path)
        if name not in self.readers:
            while len(self.readers) >= self.max_readers:
                _, (old, _) = self.readers.popitem(last=False)
                old.release()
            cap = cv2.VideoCapture(name)
            if not cap.isOpened():
                cap.release()
                raise ValueError('Cannot open saved video')
            self.readers[name] = [cap, 0]
        self.readers.move_to_end(name)
        reader = self.readers[name]
        cap, next_index = reader
        if next_index != index:
            cap.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, image = cap.read()
        reader[1] = index+1 if ok else -1
        if not ok:
            raise ValueError('Video frame unavailable')
        if image.shape[1] > 640:
            image = cv2.resize(image, (640, round(image.shape[0]*640/image.shape[1])))
        ok, jpeg = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if not ok:
            raise ValueError('JPEG encoding failed')
        body = jpeg.tobytes()
        if len(body) <= self.max_bytes:
            while self.cache and self.bytes+len(body) > self.max_bytes:
                _, old = self.cache.popitem(last=False)
                self.bytes -= len(old)
            self.cache[key] = body
            self.bytes += len(body)
        return body

    def close(self):
        for cap, _ in self.readers.values():
            cap.release()
        self.readers.clear()
        self.cache.clear()
        self.bytes = 0
