import random
from collections import defaultdict
from pathlib import Path
from .storage import read_json, write_json, digest, load_clip


FILES = ("meta.json", "frames.jsonl", "annotations.json")


def make_split(root, output, config, mode="auto", seed=42):
    if Path(output).exists():
        raise FileExistsError("Split already exists; use a new version filename")
    if mode not in ("auto", "participant", "session"):
        raise ValueError("Unknown split grouping mode")
    root = Path(root).resolve()
    clips = []
    for meta_path in sorted(root.glob("*/meta.json")):
        meta, frames, ann = load_clip(meta_path.parent, config)
        if not ann["segments"]:
            raise ValueError(f"Label this clip before splitting: {meta_path.parent}")
        clips.append({"path": meta_path.parent.relative_to(root).as_posix(),
                      "participant_id": meta["participant_id"], "session_id": meta["session_id"],
                      "original_clip_id": meta["original_clip_id"],
                      "synthetic": bool(meta.get("synthetic", False)), "source_sha256": meta.get("source_sha256"),
                      "sha256": {name: digest(meta_path.parent / name) for name in FILES}})
    subjects = {c["participant_id"] for c in clips}
    if mode == "auto":
        if len(subjects) >= 3:
            mode = "participant"
        elif len(subjects) == 1:
            mode = "session"
        else:
            raise ValueError("Need >=3 participants for three-way evaluation, or explicitly --mode session for preliminary evaluation")
    groups = defaultdict(list)
    origin_owner = {}
    source_owner = {}
    for c in clips:
        key = c["participant_id"] if mode == "participant" else c["participant_id"] + "/" + c["session_id"]
        source_hash = c.get("source_sha256")
        if source_hash:
            if source_hash in source_owner and source_owner[source_hash] != key:
                raise ValueError("Same source video has conflicting participant/session ownership")
            source_owner[source_hash] = key
        original = c["original_clip_id"]
        if original in origin_owner and origin_owner[original] != key:
            raise ValueError("One original_clip_id has conflicting participant/session ownership")
        origin_owner[original] = key
        c["group"] = key
        groups[key].append(c)
    keys = sorted(groups)
    if len(keys) < 3:
        raise ValueError(f"Need at least 3 independent {mode} groups; found {len(keys)}")
    random.Random(seed).shuffle(keys)
    n_test = max(1, round(len(keys) * 0.2))
    n_val = max(1, round(len(keys) * 0.2))
    assignments = {"test": keys[:n_test], "val": keys[n_test:n_test+n_val], "train": keys[n_test+n_val:]}
    result = {"schema_version": 1, "root": str(root), "mode": mode, "seed": seed,
              "exercise": config["exercise"], "labels": config["labels"],
              "claim": "new-user held-out evaluation" if mode == "participant" else "preliminary session-only evaluation; not evidence of new-user generalization",
              "splits": {name: [c for key in selected for c in groups[key]] for name, selected in assignments.items()}}
    write_json(output, result)
    return result


def verify_manifest(path, config):
    manifest = read_json(path)
    if manifest.get("schema_version") != 1 or manifest["exercise"] != config["exercise"] or manifest["labels"] != config["labels"]:
        raise ValueError("Split manifest schema/exercise/label mismatch")
    root = Path(manifest["root"]).resolve()
    if manifest["mode"] not in ("participant", "session"):
        raise ValueError("Unknown split grouping mode")
    owners = {"origin": {}, "group": {}, "path": {}, "frames": {}, "source": {}}
    for split_name in ("train", "val", "test"):
        if not manifest["splits"].get(split_name):
            raise ValueError(f"Empty split: {split_name}")
        for c in manifest["splits"][split_name]:
            clip = (root / c["path"]).resolve()
            if not clip.is_relative_to(root):
                raise ValueError("Clip path escapes dataset root")
            meta = read_json(clip / "meta.json")
            if bool(c.get("synthetic", False)) != bool(meta.get("synthetic", False)):
                raise ValueError("Synthetic-data flag mismatch")
            for key in ("participant_id", "session_id", "original_clip_id"):
                if c[key] != meta[key]:
                    raise ValueError("Manifest metadata mismatch")
            group = meta["participant_id"] if manifest["mode"] == "participant" else meta["participant_id"] + "/" + meta["session_id"]
            for field, value in (("origin", meta["original_clip_id"]), ("group", group), ("path", str(clip)), ("frames", digest(clip / "frames.jsonl"))):
                if value in owners[field] and owners[field][value] != split_name:
                    raise ValueError(f"Data leakage: {field} shared between splits")
                owners[field][value] = split_name
            source_hash = meta.get("source_sha256")
            if source_hash:
                if source_hash in owners["source"] and owners["source"][source_hash] != split_name:
                    raise ValueError("Data leakage: source video shared between splits")
                owners["source"][source_hash] = split_name
            for name in FILES:
                if digest(clip / name) != c["sha256"][name]:
                    raise ValueError(f"Data changed after split: {clip / name}. Create a new split and retrain.")
    return manifest
