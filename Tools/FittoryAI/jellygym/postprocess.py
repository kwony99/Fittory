"""Temporal acceptance and cycle counting; never a replacement for classification."""


class CycleCounter:
    def __init__(self, config):
        self.cycle = config["counter"]["cycle"]
        self.hold_label = config["counter"]["hold_label"]
        self.optional = set(config["counter"].get("optional_phases", []))
        self.min_hold = config["inference"]["min_hold_seconds"]
        self.max_gap = config["preprocess"]["max_gap_seconds"]
        self.repetitions = 0
        self.position = None
        self.hold_seconds = 0.0
        self.previous = None
        self.previous_t = None

    def invalidate(self):
        self.position = None
        self.hold_seconds = 0.0
        self.previous = None
        self.previous_t = None

    def update(self, t, phase):
        if phase in ("unknown", "tracking_lost"):
            self.invalidate()
            return
        if self.previous_t is not None and (t <= self.previous_t or t - self.previous_t > self.max_gap):
            self.invalidate()
        dt = 0 if self.previous_t is None else t - self.previous_t
        old_hold = self.hold_seconds
        self.hold_seconds = old_hold + dt if phase == self.hold_label and self.previous == phase else 0.0
        if phase != self.previous:
            next_position = None
            if self.position is not None:
                k = self.position + 1
                while k < len(self.cycle):
                    if self.cycle[k] == phase:
                        next_position = k
                        break
                    if self.cycle[k] not in self.optional:
                        break
                    k += 1
            if next_position is not None:
                if self.cycle[self.position] == self.hold_label and old_hold < self.min_hold:
                    self.position = None
                else:
                    self.position = next_position
                    if self.position == len(self.cycle) - 1:
                        self.repetitions += 1
                        self.position = 0
            elif phase == self.cycle[0]:
                self.position = 0
            else:
                self.position = None
        self.previous, self.previous_t = phase, t


class DecisionFilter:
    def __init__(self, config):
        self.cfg = config["inference"]
        self.max_gap = config["preprocess"]["max_gap_seconds"]
        self.counter = CycleCounter(config)
        self.valid_since = None
        self.previous_t = None
        self.candidate = None
        self.candidate_since = None
        self.accepted = "unknown"

    def update(self, t, tracking_valid, window_ready, raw_phase):
        gap = self.previous_t is not None and t - self.previous_t > self.max_gap
        self.previous_t = t
        if not tracking_valid or gap:
            self.valid_since = None
            self.candidate = None
            self.accepted = "unknown"
            self.counter.invalidate()
        if not tracking_valid:
            phase, state = "tracking_lost", "lost"
        else:
            if self.valid_since is None:
                self.valid_since = t
            if t - self.valid_since < self.cfg["recovery_seconds"]:
                phase, state = "unknown", "recovering"
            elif not window_ready:
                phase, state = "unknown", "warming_up"
            elif raw_phase == "unknown":
                phase, state = "unknown", "valid"
            else:
                if raw_phase != self.candidate:
                    self.candidate, self.candidate_since = raw_phase, t
                if t - self.candidate_since + 1e-9 >= self.cfg["stable_seconds"]:
                    self.accepted = raw_phase
                phase = self.accepted
                state = "valid"
        if state != "valid" or raw_phase == "unknown":
            self.candidate = None
            self.accepted = "unknown"
        self.counter.update(t, phase)
        return phase, state
