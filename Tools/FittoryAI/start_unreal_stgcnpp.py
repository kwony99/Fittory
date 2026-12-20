"""Unreal webcam integration with the externally pretrained ST-GCN++ candidate."""
from launchers.runtime import main

if __name__ == "__main__":
    raise SystemExit(main("jellygym.exercise_runtime",
                         ("--checkpoint", "runs/exercise_stgcnpp_v1/model.pt",
                          "--wait-scene", "--stream-preview", "--headless")))
