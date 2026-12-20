"""Manual debugging entry: hidden camera, state-only transport, await a mission."""
from launchers.runtime import main

if __name__ == "__main__":
    raise SystemExit(main("jellygym.exercise_runtime",
                         ("--wait-scene", "--headless")))
