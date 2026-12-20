"""Replace this sink with a future game transport without changing recognition."""
import json


class JsonlSink:
    def __init__(self, stream):
        self.stream = stream

    def emit(self, result):
        self.stream.write(json.dumps(result, ensure_ascii=False, allow_nan=False) + "\n")
        self.stream.flush()
