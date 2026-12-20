"""Research-only REHAB24-6 squat correctness prototype.

The source videos stay under data_external. Derived MediaPipe poses and one
sample per annotated repetition are stored in a separate derived directory.
This evaluates the dataset's binary physio labels; it does not create our own
game-specific technique labels or real-time feedback.
"""
import argparse
import csv
import hashlib
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from .pose import PoseExtractor
from .storage import write_json, digest

RECORD = "13305826"
CSV_MD5 = "90b8fbd7445dd050bf27b17126c78fbe"
EXERCISE_ID = "6"
FPS = 30
JOINTS = (11, 12, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32)
CORE_JOINTS = (23, 24, 25, 26, 27, 28)
SEQ_LEN = 48


def sha256(path):
    return digest(path)


def read_annotations(root):
    path = Path(root) / "Segmentation.csv"
    if not path.exists() or hashlib.md5(path.read_bytes()).hexdigest() != CSV_MD5:
        raise ValueError(f"Missing or changed pinned REHAB24-6 Segmentation.csv: {path}")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter=";"))
    rows = [r for r in rows if r.get("exercise_id") == EXERCISE_ID]
    if not rows:
        raise ValueError("No exercise_id=6 (squat) records found")
    return rows


def camera_files(root):
    """Map source recording and the two synchronized RGB viewpoints to files."""
    folder = Path(root) / "squat_videos"
    result = {}
    for path in sorted(folder.glob("*.mp4")):
        m = re.fullmatch(r"(PM_\d+)-Camera(17|18)-30fps(-transposed)?\.mp4", path.name)
        if not m:
            continue
        source, camera, _ = m.groups()
        result[(source, camera)] = path
    return result


def extract_poses(video, pose_model, output):
    """Run the project's MediaPipe extractor and cache all frames for a video."""
    import av
    output = Path(output)
    source_hash = sha256(video)
    model_hash = sha256(pose_model)
    if output.exists():
        cached = np.load(output, allow_pickle=False)
        if str(cached["source_sha256"].item()) == source_hash and str(cached["pose_model_sha256"].item()) == model_hash:
            return cached
        cached.close()
        raise ValueError(f"Existing pose cache provenance mismatch: {output}; preserve it and use a new derived directory")

    samples = []
    pose = PoseExtractor(pose_model)
    try:
        with av.open(str(video)) as container:
            if not container.streams.video:
                raise ValueError(f"No video stream: {video}")
            stream = container.streams.video[0]
            rate = float(stream.average_rate or 0)
            if not math.isclose(rate, FPS, rel_tol=0, abs_tol=.02):
                raise ValueError(f"Expected 30 FPS annotations; got {rate:g}: {video.name}")
            previous = None
            for index, image in enumerate(container.decode(stream)):
                if image.pts is not None and image.time_base is not None:
                    pts = float(image.pts * image.time_base)
                    if previous is not None and pts <= previous:
                        raise ValueError(f"Non-increasing source PTS: {video.name}")
                    previous = pts
                pixels=image.to_ndarray(format="bgr24")
                if "-transposed.mp4" in Path(video).name:
                    pixels=np.ascontiguousarray(np.rot90(pixels,1))
                frame = pose.extract(pixels, index/FPS, index)
                row = []
                landmarks = frame["landmarks"]
                for joint in JOINTS:
                    lm = landmarks[joint] if len(landmarks) > joint else None
                    if lm is None:
                        row.append((0., 0., 0., 0.))
                    else:
                        row.append((lm["x"], lm["y"], lm["z"], min(lm["visibility"], lm["presence"])))
                samples.append(row)
    finally:
        pose.close()
    if not samples:
        raise ValueError(f"No decoded frames: {video}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(".partial.npz")
    with temp.open("wb") as stream:
        np.savez_compressed(stream, landmarks=np.asarray(samples, dtype=np.float32),
                            source_sha256=np.array(source_hash), pose_model_sha256=np.array(model_hash),
                            fps=np.array(FPS), source_name=np.array(video.name))
    temp.replace(output)
    return np.load(output, allow_pickle=False)


def _frame_xyz(raw, width, height):
    """Aspect-correct image coordinates plus MediaPipe's relative depth."""
    xyz = raw[:, :3].astype(np.float32, copy=True)
    aspect = width / height
    xyz[:, 0] *= aspect
    xyz[:, 2] *= aspect
    xyz -= xyz[JOINTS.index(23):JOINTS.index(24)+1].mean(axis=0, keepdims=True)
    return xyz


def repetition_sequence(raw, first, last, width, height):
    """Convert an inclusive source-frame interval into a fixed-size pose series.

    Visibility failures make the repetition unassessable; they are never trained
    as incorrect form. The CSV documents first/last frame but not endpoint
    inclusivity explicitly, so this version preserves the inclusive convention.
    """
    start, stop = int(first), int(last)+1
    if start < 0 or stop <= start or stop > len(raw):
        return None, "frame_interval_out_of_range"
    clip = raw[start:stop]
    vis = clip[:, :, 3]
    # The dataset's Camera18 videos show the subject in a sagittal profile;
    # far-side knee/ankle landmarks can be correctly occluded. Require both
    # hips, at least one knee, and at least one ankle rather than rejecting a
    # whole repetition whenever either side is hidden.
    hip_ids=[JOINTS.index(j) for j in (23,24)]
    knee_ids=[JOINTS.index(j) for j in (25,26)]
    ankle_ids=[JOINTS.index(j) for j in (27,28)]
    for joint in (23,24):
        if float((vis[:, JOINTS.index(joint)] >= .5).mean()) < .60:
            return None, f"insufficient_visibility_joint_{joint}"
    if float((vis[:,knee_ids]>=.5).any(axis=1).mean()) < .60:
        return None, "insufficient_knee_visibility"
    if float((vis[:,ankle_ids]>=.5).any(axis=1).mean()) < .60:
        return None, "insufficient_ankle_visibility"

    positions = np.stack([_frame_xyz(f, width, height) for f in clip])
    confidence = vis >= .5
    # Fold the visible side into the corresponding anatomical channel when
    # the far side is persistently occluded, so profile samples remain usable.
    for left,right in ((25,26),(27,28)):
        li,ri=JOINTS.index(left),JOINTS.index(right)
        lratio=float(confidence[:,li].mean());rratio=float(confidence[:,ri].mean())
        if lratio<.60 and rratio>=.60:
            positions[:,li]=positions[:,ri];confidence[:,li]=confidence[:,ri]
        elif rratio<.60 and lratio>=.60:
            positions[:,ri]=positions[:,li];confidence[:,ri]=confidence[:,li]
    positions[~confidence] = np.nan
    # Fill short gaps by nearest linear interpolation per coordinate. The
    # coverage floor above prevents interpolation from inventing an unobserved rep.
    x = np.arange(len(positions))
    for joint in range(len(JOINTS)):
        for axis in range(3):
            values = positions[:, joint, axis]
            good = np.isfinite(values)
            if not good.any():
                return None, "pose_joint_missing"
            positions[:, joint, axis] = np.interp(x, x[good], values[good])
    torso = np.linalg.norm(positions[:, JOINTS.index(11)]-positions[:, JOINTS.index(23)], axis=1)
    torso = np.r_[torso, np.linalg.norm(positions[:, JOINTS.index(12)]-positions[:, JOINTS.index(24)], axis=1)]
    scale = float(np.median(torso[np.isfinite(torso) & (torso > .02)])) if np.any(torso > .02) else 0.
    if not math.isfinite(scale) or scale <= .02:
        return None, "invalid_body_scale"
    positions /= scale

    query = np.linspace(0, len(positions)-1, SEQ_LEN)
    low = np.floor(query).astype(int); high = np.minimum(low+1, len(positions)-1)
    weight = (query-low).astype(np.float32)[:, None, None]
    resized = positions[low]*(1-weight)+positions[high]*weight
    return resized.reshape(SEQ_LEN, -1).astype(np.float32), None


def prepare(root, pose_model, derived, *, force_new=False):
    root, derived, pose_model = Path(root), Path(derived), Path(pose_model)
    if not pose_model.is_file():
        raise FileNotFoundError(f"MediaPipe pose model missing: {pose_model}")
    output = derived/"repetitions.npz"
    if output.exists():
        raise FileExistsError(f"Derived dataset already exists; choose a new directory: {output}")
    videos = camera_files(root)
    rows = read_annotations(root)
    required = sorted({(r["video_id"], c) for r in rows for c in ("17", "18")})
    absent = [k for k in required if k not in videos]
    if absent:
        raise FileNotFoundError(f"Missing selected squat videos: {absent}. Run jellygym.rehab24_data first.")
    derived.mkdir(parents=True, exist_ok=True)
    cache_root = derived/"pose_cache"
    cache_root.mkdir(exist_ok=True)
    by_video = defaultdict(list)
    for row in rows:
        by_video[row["video_id"]].append(row)

    records, dropped = [], Counter()
    sequence_manifests = []
    for source_id, camera in required:
        video = videos[(source_id, camera)]
        cache_path = cache_root/f"{source_id}-Camera{camera}.npz"
        if force_new and cache_path.exists():
            raise ValueError("Use a new derived directory to force re-extraction; do not overwrite derived evidence")
        poses = extract_poses(video, pose_model, cache_path)
        raw = poses["landmarks"]
        sequence_manifests.append({"video": video.name, "source_sha256": str(poses["source_sha256"].item()),
                                   "pose_cache": str(cache_path.relative_to(derived)), "frames": len(raw),
                                   "pose_model_sha256": str(poses["pose_model_sha256"].item())})
        # Camera18 RGB files are portrait/transposed in storage; rotate the
        # decoded frames for MediaPipe but keep their original image aspect here.
        import av
        with av.open(str(video)) as container:
            stream = container.streams.video[0]
            width, height = stream.codec_context.width, stream.codec_context.height
            if "-transposed.mp4" in video.name:
                width,height=height,width
        for row in by_video[source_id]:
            if row["mocap_erroneous"] == "1":
                dropped["mocap_erroneous"] += 1
                continue
            seq, reason = repetition_sequence(raw, row["first_frame"], row["last_frame"], width, height)
            if reason:
                dropped[reason] += 1
                continue
            orientation = row["cam17_orientation"]
            if camera == "18":
                orientation = {"front":"side", "side":"front", "half-profile":"half-profile"}[orientation]
            records.append({"sample_id":f"{source_id}-Camera{camera}-Rep{int(row['repetition_number']):02d}",
                            "video_id":source_id, "person_id":str(row["person_id"]),
                            "camera":camera, "orientation":orientation,
                            "repetition_number":int(row["repetition_number"]),
                            "first_frame":int(row["first_frame"]), "last_frame":int(row["last_frame"]),
                            "correct":int(row["correctness"]), "mocap_erroneous":int(row["mocap_erroneous"]),
                            "extra_person":int(row[f"extra_person_in_cam{camera}"]), "sequence":seq})
        poses.close()

    if len(records) < 40 or len({r["person_id"] for r in records}) < 3:
        raise ValueError(f"Too few assessable repetitions for person-held-out research: {len(records)}")
    sequences = np.stack([r.pop("sequence") for r in records])
    with output.open("wb") as stream:
        np.savez_compressed(stream, sequences=sequences,
                            sample_ids=np.asarray([r["sample_id"] for r in records]),
                            person_ids=np.asarray([r["person_id"] for r in records]),
                            video_ids=np.asarray([r["video_id"] for r in records]),
                            cameras=np.asarray([r["camera"] for r in records]),
                            orientations=np.asarray([r["orientation"] for r in records]),
                            repetitions=np.asarray([r["repetition_number"] for r in records]),
                            first_frames=np.asarray([r["first_frame"] for r in records]),
                            last_frames=np.asarray([r["last_frame"] for r in records]),
                            labels=np.asarray([r["correct"] for r in records], dtype=np.int64),
                            extra_person=np.asarray([r["extra_person"] for r in records]))
    label_counts = Counter(int(r["correct"]) for r in records)
    people_counts = defaultdict(Counter)
    for r in records:
        people_counts[r["person_id"]]["correct" if r["correct"] else "incorrect"] += 1
    camera_counts=defaultdict(Counter)
    for r in records:
        camera_counts[r["camera"]]["correct" if r["correct"] else "incorrect"] += 1
    manifest = {"schema_version":1, "dataset":"REHAB24-6", "record":RECORD,
                "source_csv_md5":CSV_MD5, "source_videos":sequence_manifests,
                "pose_asset_sha256":sha256(pose_model), "labels":{"0":"incorrect","1":"correct"},
                "frame_interval":"first_frame through last_frame inclusive (explicit local assumption; see record docs)",
                "features":{"source":"MediaPipe Pose Landmarker Lite image landmarks",
                            "joints":list(JOINTS), "per_joint":"aspect-corrected, hip-centered x/y/z scaled by median shoulder-to-hip distance; visible-side knee/ankle copied to far-side channel only when the other side is persistently occluded",
                            "sequence_frames":SEQ_LEN, "features_per_frame":len(JOINTS)*3},
                "samples":len(records), "people":sorted(people_counts), "label_counts":dict(label_counts),
                "per_person":{p:dict(c) for p,c in sorted(people_counts.items())},
                "per_camera":{c:dict(counts) for c,counts in sorted(camera_counts.items())},
                "dropped":dict(dropped), "commercial_use_allowed":False,
                "research_limit":"Academic/non-profit non-commercial research only; ask dataset authors before other use.",
                "limitations":["9 recorded participants; small pilot, not broad generalization",
                                "labels are physiotherapist binary correctness, not JellyGym-specific technique criteria",
                                "camera setup differs from laptop webcam/Continuity Camera/depth sensor",
                                "profile occlusion uses visible-side joint duplication; left/right-specific form errors cannot be learned from those samples",
                                "REHAB frame interval inclusive-end convention is assumed and should be checked visually",
                                "quality is predicted after the full annotated repetition; this is not frame-by-frame realtime feedback"],
                "sample_matrix_sha256":sha256(output),
                "output_sha256":sha256(output), "pose_sequences":sequence_manifests}
    write_json(derived/"manifest.json", manifest)
    return manifest


def make_person_split(person_ids, labels, seed=42):
    """Deterministic 5/2/2 person split selected by label balance only."""
    people = sorted(set(map(str, person_ids)))
    if len(people) < 6:
        raise ValueError(f"Need >=6 independent people for train/val/test; found {len(people)}")
    person_ids=np.asarray(person_ids).astype(str)
    labels=np.asarray(labels,dtype=int)
    counts = {p:Counter(int(y) for y,owner in zip(labels,person_ids) if owner==p) for p in people}
    rng = random.Random(seed)
    candidates = people[:]
    rng.shuffle(candidates)
    if len(people) == 9:
        train_n, val_n, test_n = 5, 2, 2
    else:
        test_n=max(1,round(len(people)*.2)); val_n=max(1,round(len(people)*.2)); train_n=len(people)-test_n-val_n
    total=Counter(map(int,labels))
    best=None
    from itertools import combinations
    for test in combinations(people,test_n):
        rem=[p for p in people if p not in test]
        for val in combinations(rem,val_n):
            train=tuple(p for p in rem if p not in val)
            if len(train)!=train_n: continue
            sets={"train":train,"val":val,"test":test}
            if any(not counts[p][0] or not counts[p][1] for group in sets.values() for p in group):
                continue
            score=0.
            for group in sets.values():
                observed=Counter()
                for p in group: observed.update(counts[p])
                target_fraction=len(group)/len(people)
                for label in (0,1):
                    expected=total[label]*target_fraction
                    score += ((observed[label]-expected)/max(1,expected))**2
            # seeded tie-breaking, still deterministic
            tie=tuple(candidates.index(p) for group in sets.values() for p in group)
            key=(score,tie)
            if best is None or key<best[0]: best=(key,sets)
    if best is None:
        raise ValueError("Could not make a label-balanced person split with both classes in every subset")
    return {k:sorted(v) for k,v in best[1].items()}


def evaluate_metrics(y, prob, threshold=.5):
    y=np.asarray(y,dtype=int); p=(np.asarray(prob)>=threshold).astype(int)
    tp=int(((y==1)&(p==1)).sum()); tn=int(((y==0)&(p==0)).sum())
    fp=int(((y==0)&(p==1)).sum()); fn=int(((y==1)&(p==0)).sum())
    precision=tp/(tp+fp) if tp+fp else 0.
    recall=tp/(tp+fn) if tp+fn else 0.
    f1=2*precision*recall/(precision+recall) if precision+recall else 0.
    specificity=tn/(tn+fp) if tn+fp else 0.
    return {"n":len(y),"threshold":float(threshold),"accuracy":float((p==y).mean()),
            "precision_correct":precision,"recall_correct":recall,"f1_correct":f1,
            "specificity_incorrect":specificity,"balanced_accuracy":(recall+specificity)/2,
            "confusion":{"tn_incorrect":tn,"fp_incorrect_predicted_correct":fp,
                         "fn_correct_predicted_incorrect":fn,"tp_correct":tp}}


def nearest_neighbor_baseline(sequences, labels, people, indices):
    """Exploratory fixed 1-NN reference; normalization uses train people only."""
    x=np.asarray(sequences,dtype=np.float64).reshape(len(labels),-1)
    train=indices["train"]
    mean=x[train].mean(axis=0);std=x[train].std(axis=0)
    std[std<1e-6]=1.
    z=np.clip((x-mean)/std,-5,5)
    distances=np.linalg.norm(z[indices["test"]][:,None,:]-z[train][None,:,:],axis=2)
    nearest=np.argmin(distances,axis=1)
    prob=np.asarray(labels,dtype=int)[train][nearest].astype(float)
    return {"method":"1-NN, flattened normalized pose sequence; train-only standardization; no tuning",
            "test":evaluate_metrics(np.asarray(labels)[indices["test"]],prob)}


class RepQualityNet:
    """Small CPU temporal CNN implementation; see train_quality for its wrapper."""
    @staticmethod
    def create():
        import torch
        from torch import nn
        class Net(nn.Module):
            def __init__(self):
                super().__init__()
                self.encoder=nn.Sequential(nn.Conv1d(len(JOINTS)*3,24,5,padding=2),nn.GELU(),
                    nn.Conv1d(24,24,3,padding=1),nn.GELU(),nn.Conv1d(24,32,3,padding=1),nn.GELU())
                self.head=nn.Sequential(nn.Linear(64+5,24),nn.GELU(),nn.Dropout(.25),nn.Linear(24,1))
            def forward(self,x,metadata):
                z=self.encoder(x)
                pooled=torch.cat((z.mean(-1),z[:,:,-1],metadata),dim=1)
                return self.head(pooled).squeeze(1)
        return Net()


def train_quality(root, output, *, epochs=80, seed=42):
    import torch
    from torch import nn
    data=np.load(Path(root)/"repetitions.npz",allow_pickle=False)
    sequences=data["sequences"].astype(np.float32)
    labels=data["labels"].astype(np.int64)
    people=data["person_ids"].astype(str)
    cameras=data["cameras"].astype(str)
    orientations=data["orientations"].astype(str)
    metadata=np.zeros((len(labels),5),np.float32)
    for i,(camera,orientation) in enumerate(zip(cameras,orientations)):
        metadata[i, {"front":0,"half-profile":1,"side":2}[orientation]]=1
        metadata[i,3+(camera=="18")]=1
    split=make_person_split(people,labels,seed)
    indices={name:np.asarray([i for i,p in enumerate(people) if p in members]) for name,members in split.items()}
    if any(set(labels[ix])!={0,1} for ix in indices.values()):
        raise ValueError("Every person split must contain correct and incorrect repetitions")
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    model=RepQualityNet.create()
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    counts=np.bincount(labels[indices["train"]],minlength=2)
    weights=torch.tensor([len(indices['train'])/(2*max(1,c)) for c in counts],dtype=torch.float32)
    criterion=nn.BCEWithLogitsLoss(reduction="none")
    optimizer=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.01)
    best=-1.;stale=0;best_state=None
    x=torch.from_numpy(sequences.transpose(0,2,1));m=torch.from_numpy(metadata)
    y=torch.from_numpy(labels.astype(np.float32))
    history=[]
    for epoch in range(1,epochs+1):
        model.train();order=indices["train"].copy();np.random.shuffle(order)
        for begin in range(0,len(order),32):
            ix=order[begin:begin+32]
            batch=x[ix]
            # Low-amplitude landmark jitter regularizes pose-estimation noise.
            batch=batch+torch.randn_like(batch)*.008
            logits=model(batch,m[ix]); loss=(criterion(logits,y[ix])*weights[y[ix].long()]).mean()
            optimizer.zero_grad();loss.backward();nn.utils.clip_grad_norm_(model.parameters(),2.);optimizer.step()
        model.eval()
        with torch.no_grad():
            val_logits=model(x[indices['val']],m[indices['val']])
            val_prob=torch.sigmoid(val_logits).cpu().numpy()
        val=evaluate_metrics(labels[indices['val']],val_prob)
        history.append({"epoch":epoch,"val":val})
        score=val["f1_correct"]
        if score>best+1e-8:
            best,stale=score,0
            best_state={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
        else:
            stale+=1
        if stale>=12:break
    model.load_state_dict(best_state);model.eval()
    with torch.no_grad():
        probs={name:torch.sigmoid(model(x[ix],m[ix])).numpy() for name,ix in indices.items()}
    # Test is scored once after validation-only model selection.
    test=evaluate_metrics(labels[indices['test']],probs['test'])
    per_person={}
    for person in split['test']:
        ix=indices['test'][people[indices['test']]==person]
        per_person[person]=evaluate_metrics(labels[ix],probs['test'][people[indices['test']]==person])
    per_view={}
    for view in sorted(set(orientations[indices['test']])):
        mask=orientations[indices['test']]==view
        per_view[view]=evaluate_metrics(labels[indices['test']][mask],probs['test'][mask])
    per_camera={}
    for camera in sorted(set(cameras[indices['test']])):
        mask=cameras[indices['test']]==camera
        per_camera[camera]=evaluate_metrics(labels[indices['test']][mask],probs['test'][mask])
    from .model import save_checkpoint
    from .storage import write_json
    # Keep the research checkpoint separate from phase model checkpoints; its
    # format is intentionally not accepted by jellygym realtime.
    torch.save({"format":"rehab24-repetition-quality-v1","state_dict":best_state,
                "sequence_frames":SEQ_LEN,"joints":list(JOINTS),"label_map":{"0":"incorrect","1":"correct"},
                "research_only":True,"commercial_use_allowed":False},output/"rehab24_quality.pt")
    report={"dataset":"REHAB24-6","source_record":RECORD,"task":"binary per-repetition correctness",
            "participants":{k:split[k] for k in split},"sample_counts":{k:int(len(ix)) for k,ix in indices.items()},
            "label_counts":{k:dict(Counter(map(int,labels[ix]))) for k,ix in indices.items()},
            "validation_model_selection":"best validation F1 for the correct class; fixed threshold 0.5",
            "epochs_completed":len(history),"best_validation_f1_correct":best,
            "test":test,"test_by_person":per_person,"test_by_view":per_view,"test_by_camera":per_camera,
            "baseline":nearest_neighbor_baseline(sequences,labels,people,indices),
            "claim":"Small person-held-out research pilot on one dataset. Not proof of webcam/depth transfer or JellyGym-specific correctness.",
            "commercial_use_allowed":False,"license":"academic/non-profit non-commercial research only",
            "checkpoint_sha256":digest(output/"rehab24_quality.pt")}
    write_json(output/"quality_evaluation.json",report)
    write_json(output/"training_history.json",{"epochs":history})
    return report


def predict_saved(data_root, checkpoint, *, sample_id=None, limit=10):
    """Reload learned weights and score saved repetitions, without retraining."""
    import torch
    checkpoint = Path(checkpoint)
    report = json.loads(checkpoint.with_name("quality_evaluation.json").read_text())
    if digest(checkpoint) != report["checkpoint_sha256"]:
        raise ValueError("Checkpoint does not match its evaluation report")
    saved = torch.load(checkpoint, map_location="cpu", weights_only=True)
    if (saved.get("format") != "rehab24-repetition-quality-v1"
            or saved.get("sequence_frames") != SEQ_LEN or saved.get("joints") != list(JOINTS)):
        raise ValueError("Unsupported repetition-quality checkpoint")
    if limit < 1:
        raise ValueError("--limit must be at least 1")
    with np.load(Path(data_root)/"repetitions.npz", allow_pickle=False) as data:
        ids = data["sample_ids"].astype(str)
        people = data["person_ids"].astype(str)
        if sample_id is not None:
            selected = np.flatnonzero(ids == sample_id)
            if len(selected) != 1:
                raise ValueError(f"Expected one saved sample with ID {sample_id!r}; found {len(selected)}")
        else:
            selected = np.flatnonzero(np.isin(people, report["participants"]["test"]))[:limit]
        if not len(selected):
            raise ValueError("No matching saved repetitions")
        sequences = data["sequences"][selected].astype(np.float32)
        if sequences.shape[1:] != (SEQ_LEN, len(JOINTS)*3) or not np.isfinite(sequences).all():
            raise ValueError("Invalid saved pose sequence")
        metadata = np.zeros((len(selected), 5), dtype=np.float32)
        for i, index in enumerate(selected):
            camera = str(data["cameras"][index])
            if camera not in ("17", "18"):
                raise ValueError("This checkpoint requires REHAB camera metadata")
            metadata[i, {"front":0, "half-profile":1, "side":2}[str(data["orientations"][index])]] = 1
            metadata[i, 3+(camera == "18")] = 1
        torch.set_num_threads(1)
        model = RepQualityNet.create()
        model.load_state_dict(saved["state_dict"], strict=True)
        model.eval()
        with torch.inference_mode():
            scores = torch.sigmoid(model(torch.from_numpy(sequences.transpose(0,2,1)),
                                         torch.from_numpy(metadata))).numpy()
        rows = []
        for index, score in zip(selected, scores):
            rows.append({"sample_id":str(ids[index]), "person_id":str(people[index]),
                         "camera":str(data["cameras"][index]),
                         "prediction":"correct" if score >= .5 else "incorrect",
                         "reference":"correct" if int(data["labels"][index]) else "incorrect",
                         "model_score_correct":float(score)})
    return rows


def main():
    p=argparse.ArgumentParser(description="REHAB24-6 squat quality research prototype")
    sub=p.add_subparsers(dest="action",required=True)
    prep=sub.add_parser("prepare")
    prep.add_argument("--raw",default="data_external/rehab24_6/raw")
    prep.add_argument("--pose-model",default="models/pose_landmarker_lite.task")
    prep.add_argument("--derived",default="data_external/rehab24_6/derived_v4")
    train=sub.add_parser("train")
    train.add_argument("--data",default="data_external/rehab24_6/derived_v4")
    train.add_argument("--output",default="runs/rehab24_squat_v6")
    train.add_argument("--epochs",type=int,default=80)
    train.add_argument("--seed",type=int,default=42)
    predict=sub.add_parser("predict", help="저장된 학습 가중치로 반복 샘플 예측 (재학습 없음)")
    predict.add_argument("--data",default="data_external/rehab24_6/derived_v4")
    predict.add_argument("--checkpoint",default="runs/rehab24_squat_v6/rehab24_quality.pt")
    predict.add_argument("--sample-id", help="특정 반복 ID; 생략하면 보고서의 test 참가자 샘플")
    predict.add_argument("--limit",type=int,default=10)
    args=p.parse_args()
    if args.action=="prepare":
        print(json.dumps(prepare(args.raw,args.pose_model,args.derived),ensure_ascii=False,indent=2))
    elif args.action=="train":
        print(json.dumps(train_quality(args.data,args.output,epochs=args.epochs,seed=args.seed),ensure_ascii=False,indent=2))
    else:
        rows=predict_saved(args.data,args.checkpoint,sample_id=args.sample_id,limit=args.limit)
        print("저장된 CNN 가중치를 불러와 예측했습니다. 재학습·카메라 실행 없음.")
        print("연구용 모델: score는 자세 점수나 검증된 확률이 아닙니다. 기준값 0.5.")
        print("샘플 ID | 예측 | 데이터 정답 | 올바름 model score")
        names={"correct":"올바름", "incorrect":"틀림"}
        for row in rows:
            print(f"{row['sample_id']} | {names[row['prediction']]} | {names[row['reference']]} | {row['model_score_correct']:.4f}")


if __name__=="__main__":
    main()
