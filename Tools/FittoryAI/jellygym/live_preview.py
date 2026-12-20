"""Bounded, opt-in in-memory webcam preview for the Unreal receiver."""
import base64
import math


class LivePreview:
    def __init__(self, fps=10., mirror=True, skeleton=False, aspect=0.):
        if not math.isfinite(fps) or not 1 <= fps <= 15:
            raise ValueError("Preview FPS must be between 1 and 15")
        if not math.isfinite(aspect) or not 0 <= aspect <= 10:
            raise ValueError("Preview aspect must be width/height between 0 and 10")
        self.interval, self.mirror, self.skeleton = 1/fps, mirror, skeleton
        # Display-only centre crop (width/height). The model still sees the full
        # frame; this only changes what the HUD shows.
        self.aspect = aspect
        self.last_time = -float("inf")
        self.latest = None

    def _crop(self, pixels):
        height, width = pixels.shape[:2]
        wanted = int(round(height*self.aspect))
        if wanted < width:
            left = (width-wanted)//2
            return pixels[:, left:left+wanted]
        wanted = int(round(width/self.aspect))
        if wanted < height:
            top = (height-wanted)//2
            return pixels[top:top+wanted, :]
        return pixels

    def update(self, image, frame, frame_id):
        import cv2
        from .pose import draw_pose
        now = frame["timestamp_s"]
        if now-self.last_time >= self.interval:
            self.last_time = now
            pixels = image.copy()
            if self.skeleton:
                draw_pose(pixels, frame)
            if self.mirror:
                pixels = cv2.flip(pixels, 1)
            if self.aspect:
                pixels = self._crop(pixels)
            scale = min(480/pixels.shape[1], 480/pixels.shape[0], 1.)
            pixels = cv2.resize(pixels, (max(1, round(pixels.shape[1]*scale)),
                                         max(1, round(pixels.shape[0]*scale))))
            ok, encoded = cv2.imencode(".jpg", pixels, [cv2.IMWRITE_JPEG_QUALITY, 65])
            self.latest = None
            if ok and encoded.nbytes <= 150000:
                self.latest = dict(frame_id=frame_id, timestamp_s=now,
                                   width=pixels.shape[1], height=pixels.shape[0],
                                   jpeg_base64=base64.b64encode(encoded).decode("ascii"))
        return self.latest if self.latest and now-self.latest["timestamp_s"] <= .5 else None
