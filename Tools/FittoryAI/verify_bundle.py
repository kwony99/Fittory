"""Verify the shipped runtime and model files without opening the webcam."""
import hashlib
import json
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent
    manifest = json.loads((root / "bundle_manifest.json").read_text(encoding="utf-8"))
    failed = []
    for name, expected in manifest["files"].items():
        path = root / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            failed.append(name)
    if failed:
        raise SystemExit("Missing/changed bundle files:\n" + "\n".join(failed))
    print(f"Verified {len(manifest['files'])} runtime/model files. Unreal build is a separate check.")


if __name__ == "__main__":
    main()
