"""Teammate runner_pose.py jump/duck rules, using the shared pose stream.

No squat OSC is emitted: exercise rewards have a single WebSocket owner.
Calibration repeats on mode changes/loss. This is a game control heuristic.
"""
import math
import socket
import struct

KEYS = (0, 11, 12, 23, 24, 25, 26, 27, 28)


def osc_int(address, value):
    def string(s):
        raw = s.encode("ascii") + b"\0"
        return raw + b"\0" * (-len(raw) % 4)
    return string(address) + string(",i") + struct.pack(">i", value)


class RunnerDetector:
    def __init__(self):
        self.enabled = None
        self.reset()

    def reset(self):
        self.samples = []
        self.ready = False
        self.pose = "neutral"
        self.last_good = None
        self.started = None
        self.base = self.body = 0.

    def update(self, frame, enabled):
        messages = []
        if enabled != self.enabled:
            self.enabled = enabled
            self.reset()
            messages.append(("/jelly/tracklost", 1))
        if not enabled:
            return messages
        now = frame["timestamp_s"]
        lms = frame.get("landmarks", [])
        good = len(lms) >= 29 and all(
            lms[i] and all(math.isfinite(lms[i].get(k, float("nan"))) for k in ("x", "y", "visibility", "presence"))
            and min(lms[i]["visibility"], lms[i]["presence"]) > .5
            and 0 <= lms[i]["x"] <= 1 and 0 <= lms[i]["y"] <= 1 for i in KEYS)
        if not good:
            if self.ready and self.last_good is not None and now-self.last_good >= 8/30:
                self.reset()
                messages.append(("/jelly/tracklost", 1))
            elif not self.ready:
                self.samples.clear()
                self.started = None
            return messages
        self.last_good = now
        nose = lms[0]["y"]
        torso = abs((lms[23]["y"]+lms[24]["y"])/2-nose)
        if not self.ready:
            if torso <= .05:
                self.samples.clear()
                self.started = None
                return messages
            if self.started is None:
                self.started = now
            self.samples.append((nose, torso))
            self.samples = self.samples[-180:]
            if now-self.started >= 3 and len(self.samples) > 15:
                self.base = sum(x[0] for x in self.samples)/len(self.samples)
                self.body = sum(x[1] for x in self.samples)/len(self.samples)
                self.ready = True
                self.samples.clear()
                messages.append(("/jelly/trackok", 1))
            return messages
        dy = (nose-self.base)/self.body
        if self.pose == "neutral":
            if dy < -.12:
                self.pose = "jump"
                messages.append(("/jelly/jump", 1))
            elif dy > .30:
                self.pose = "duck"
                messages.append(("/jelly/duck", 1))
        elif (self.pose == "jump" and dy > -.06) or (self.pose == "duck" and dy < .15):
            self.pose = "neutral"
        return messages


class RunnerOSC:
    def __init__(self, port=7000):
        if not 1 <= port <= 65535:
            raise ValueError("Invalid OSC port")
        self.destination = ("127.0.0.1", port)
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.detector = RunnerDetector()

    def update(self, frame, enabled):
        for address, value in self.detector.update(frame, enabled):
            self.socket.sendto(osc_int(address, value), self.destination)

    def close(self):
        try:
            self.socket.sendto(osc_int("/jelly/tracklost", 1), self.destination)
        except OSError:
            pass
        finally:
            self.socket.close()
