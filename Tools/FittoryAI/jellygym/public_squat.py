"""Two-dataset squat research: UI-PRMD/EGCN + REHAB24 Camera17.

A shared 2D eight-joint representation avoids equating Kinect metric depth with
MediaPipe relative depth. It does NOT eliminate sensor or annotation domain shift.
All camera views/repetitions of a person remain in one split. No webcam claim.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import re
import zipfile

import numpy as np

from .storage import digest, write_json

FORMAT = 'public-squat-common2d-v1'
FRAMES = 48
MP_JOINTS = (11,12,23,24,25,26,27,28)
UI_JOINTS = (7,11,14,18,15,19,16,20)
ARCHIVE_SHA = 'c7ee4ff0b9b3b1c1c6e6f238c4a676c8564dbed72c124a3ae17de873d1de8e9f'
ARCHIVE_URL = 'https://drive.usercontent.google.com/download?id=1bGVFdyi-ZaTX9UGBV9EnuuBSS8i1iSqq&export=download&confirm=t'
SOURCE_COMMIT = '13e99a5ec9182ac9c12acf12f344a5416cf95c1f'
# Fixed before training, independent of outcomes. REHAB preserves v6 split.
SPLITS = {'rehab24': {'train':['1','2','5','6','8'], 'val':['4','7'], 'test':['3','9']},
          'ui_prmd': {'train':['01','02','03','04','05','06'], 'val':['07','08'], 'test':['09','10']}}


def download_ui(root):
    """Fetch public research redistribution; pin bytes, record original provenance."""
    import ssl
    import urllib.request
    import certifi
    root=Path(root);(root/'raw').mkdir(parents=True,exist_ok=True)
    archive=root/'raw/ui_prmd.zip'
    context=ssl.create_default_context(cafile=certifi.where())
    if not archive.exists():
        temp=archive.with_suffix('.part')
        try:
            with urllib.request.urlopen(ARCHIVE_URL,context=context,timeout=60) as src, temp.open('xb') as dst:
                total=0
                while block:=src.read(1024*1024):
                    total+=len(block)
                    if total>100_000_000: raise ValueError('Unexpected archive size')
                    dst.write(block)
            if digest(temp)!=ARCHIVE_SHA: raise ValueError('Archive hash changed; inspect source version')
            temp.rename(archive)
        finally:
            if temp.exists(): temp.unlink()
    if digest(archive)!=ARCHIVE_SHA: raise ValueError('Existing archive hash mismatch')
    sources=[]
    for name in ('README.md','LICENSE','tools/gen/ui_prmd_read.py','tools/gen/ui_prmd_gendata_cv_cs.py'):
        url=f'https://raw.githubusercontent.com/bruceyo/EGCN/{SOURCE_COMMIT}/{name}'
        path=root/'source'/name;path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists():
            with urllib.request.urlopen(url,context=context,timeout=30) as src:
                path.write_bytes(src.read(1_000_000))
        sources.append({'url':url,'path':str(path.relative_to(root)),'sha256':digest(path)})
    result={'original_dataset':'UI-PRMD','original_doi':'10.3390/data3010002',
            'original_license':'Open Data Commons Public Domain Dedication and License 1.0 (paper statement)',
            'original_host_status':'403 during this acquisition',
            'redistributor':'EGCN / Yu et al., IJCAI 2022','repository':'https://github.com/bruceyo/EGCN',
            'commit':SOURCE_COMMIT,'archive_url':ARCHIVE_URL,'archive_sha256':digest(archive),
            'bytes':archive.stat().st_size,'checksum_kind':'locally recorded SHA256; not an original-author signature',
            'selection':'A01 deep squat; C01 correct, C02 incorrect; 180 segmented repetitions, 10 subject IDs',
            'coordinate_contract':'22 joints; xyz are local offsets; ab_xyz in columns 6..8 are absolute positions',
            'source_documents':sources,'demographics_verified':False}
    write_json(root/'source_manifest.json',result)
    return result


def common_sequence(xy):
    """Input T x 8 x 2, y down, x aspect corrected; output 48 x 16.

    Center on pelvis and scale using projected torso length. Mirror the entire
    clip consistently so anatomical left is on the same side; never per-frame.
    No dataset/camera/subject identity or demographic features enter the model.
    """
    xy = np.asarray(xy, dtype=np.float32)
    if xy.ndim != 3 or xy.shape[1:] != (8,2) or len(xy)<8 or not np.isfinite(xy).all():
        raise ValueError('Expected finite T x 8 x 2 pose sequence with T >= 8')
    centered = xy-xy[:,2:4].mean(axis=1,keepdims=True)
    torso = np.linalg.norm(centered[:,:2]-centered[:,2:4],axis=2)
    scale = float(np.median(torso))
    if scale < 1e-6:
        raise ValueError('Degenerate torso scale')
    centered /= scale
    if np.median(centered[:,0,0]-centered[:,1,0]) > 0:
        centered[:,:,0] *= -1
    q = np.linspace(0,len(xy)-1,FRAMES)
    low = np.floor(q).astype(int); high = np.minimum(low+1,len(xy)-1)
    w = (q-low).astype(np.float32)[:,None,None]
    result = centered[low]*(1-w)+centered[high]*w
    if np.abs(result).max()>20:
        raise ValueError('Implausible normalized skeleton')
    return result.reshape(FRAMES,16).astype(np.float32)


def from_legacy_sequence(sequence):
    sequence = np.asarray(sequence,dtype=np.float32)
    if sequence.shape != (48,36):
        raise ValueError('Expected existing 48 x 36 webcam adapter sequence')
    return common_sequence(sequence.reshape(48,12,3)[:,:8,:2])


def read_ui_skeleton(data):
    """Strict text reader, not pickle. EGCN columns 6:9 are absolute positions.

    First 3 columns are parent-relative bone offsets and MUST NOT be used as
    camera-space points. Angles in columns 3:6 are likewise not coordinates.
    """
    lines = iter(data.decode('utf-8').splitlines())
    try:
        n = int(next(lines))
        if not 8 <= n <= 2000: raise ValueError('Unexpected UI frame count')
        frames=[]
        for _ in range(n):
            if int(next(lines)) != 1: raise ValueError('Expected one body')
            if len(next(lines).split()) != 10: raise ValueError('Invalid body header')
            if int(next(lines)) != 22: raise ValueError('Expected UI-PRMD 22 joints')
            joints=np.asarray([[float(x) for x in next(lines).split()] for _ in range(22)])
            if joints.shape != (22,9) or not np.isfinite(joints).all():
                raise ValueError('Invalid joint rows')
            frames.append(joints[:,6:9])
        if any(line.strip() for line in lines): raise ValueError('Trailing skeleton data')
    except StopIteration as exc:
        raise ValueError('Truncated skeleton') from exc
    xyz=np.stack(frames)[:,UI_JOINTS]
    # Supplied absolute points use upward Y and negative depth from the sensor.
    # Pinhole projection assumes equal focal lengths; uniform focal scale cancels.
    depth=-xyz[:,:,2]
    if (depth<=1).any(): raise ValueError('Unexpected UI camera depth convention')
    xy=xyz[:,:,:2]/depth[:,:,None]
    xy[:,:,1]*=-1
    return common_sequence(xy)


def prepare(ui_archive, rehab_npz, output):
    output=Path(output)
    if output.exists(): raise FileExistsError(output)
    if digest(ui_archive)!=ARCHIVE_SHA: raise ValueError('UI archive differs from pinned published copy')
    rows=[]; sequences=[]
    with zipfile.ZipFile(ui_archive) as z:
        for name in sorted(z.namelist()):
            m=re.fullmatch(r'skl_whole/A01S(\d{2})E(\d{2})C0([12])\.skeleton',name)
            if not m: continue
            raw=z.read(name)  # zip CRC checked by stdlib
            seq=read_ui_skeleton(raw)
            person,rep,code=m.groups()
            rows.append({'sample_id':Path(name).stem,'dataset':'ui_prmd','person_id':person,
                         'label':int(code=='1'),'source_member':name,
                         'sha256':hashlib.sha256(raw).hexdigest()})
            sequences.append(seq)
    if len(rows)!=180 or len({r['person_id'] for r in rows})!=10:
        raise ValueError('Unexpected UI deep-squat subset')
    with np.load(rehab_npz,allow_pickle=False) as data:
        for i in np.flatnonzero(data['cameras'].astype(str)=='17'):
            sequences.append(from_legacy_sequence(data['sequences'][i]))
            rows.append({'sample_id':str(data['sample_ids'][i]),'dataset':'rehab24',
                         'person_id':str(data['person_ids'][i]),'label':int(data['labels'][i])})
    for r in rows:
        r['split']=next(k for k,v in SPLITS[r['dataset']].items() if r['person_id'] in v)
    # Reject duplicate IDs or content across people/splits instead of silently leaking.
    seen={}
    for row,seq in zip(rows,sequences):
        h=hashlib.sha256(seq.tobytes()).hexdigest()
        if h in seen: raise ValueError(f'Duplicate common sequence: {row["sample_id"]}, {seen[h]}')
        seen[h]=row['sample_id']
    output.mkdir(parents=True)
    np.savez_compressed(output/'repetitions.npz', sequences=np.stack(sequences),
                        labels=np.asarray([r['label'] for r in rows],np.int64),
                        sample_ids=np.asarray([r['dataset']+':'+r['sample_id'] for r in rows]),
                        people=np.asarray([r['dataset']+':'+r['person_id'] for r in rows]),
                        datasets=np.asarray([r['dataset'] for r in rows]),
                        splits=np.asarray([r['split'] for r in rows]))
    report={'format':FORMAT,'splits':SPLITS,'samples':len(rows),
            'counts':dict(Counter(r['dataset']+':'+r['split']+':'+str(r['label']) for r in rows)),
            'sources':{'ui_archive_sha256':digest(ui_archive),'rehab_npz_sha256':digest(rehab_npz)},
            'ui_provenance':'UI-PRMD reduced subset redistributed in EGCN research format; not downloaded from original host',
            'ui_license':'Original UI-PRMD: ODC-PDDL 1.0 per DOI 10.3390/data3010002; cite original and EGCN',
            'rehab_license':'academic/non-profit non-commercial research only',
            'excluded':'REHAB Camera18 excluded: prior portrait rotation preprocessing needs independent correction',
            'demographics':'Not verified in supplied files; do not claim sex/body-shape balance',
            'rows':rows}
    write_json(output/'manifest.json',report)
    return {k:v for k,v in report.items() if k!='rows'}


def create_model():
    from torch import nn
    class TemporalNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.encoder=nn.Sequential(nn.Conv1d(16,32,5,padding=2),nn.GELU(),
                nn.Conv1d(32,32,3,padding=1),nn.GELU(),nn.Dropout(.15),
                nn.Conv1d(32,32,3,padding=1),nn.GELU())
            self.head=nn.Sequential(nn.Linear(96,32),nn.GELU(),nn.Dropout(.25),nn.Linear(32,1))
        def forward(self,x):
            import torch
            z=self.encoder(x)
            return self.head(torch.cat((z.mean(-1),z.amax(-1),z[:,:,-1]),dim=1)).squeeze(1)
    return TemporalNet()


def validate_data(data):
    n=len(data['labels'])
    if (data['sequences'].shape!=(n,48,16) or not np.isfinite(data['sequences']).all()
            or set(data['labels'])!={0,1}):
        raise ValueError('Invalid common-pose training data')
    if len(set(data['sample_ids']))!=n:raise ValueError('Duplicate sample IDs')
    for dataset,person,split in zip(data['datasets'],data['people'],data['splits']):
        if dataset not in SPLITS or split not in SPLITS[dataset]:raise ValueError('Unknown dataset/split')
        prefix=dataset+':'
        if not person.startswith(prefix) or person[len(prefix):] not in SPLITS[dataset][split]:
            raise ValueError('Person leakage or changed fixed split')
    for domain in SPLITS:
        for part in ('train','val','test'):
            mask=(data['datasets']==domain)&(data['splits']==part)
            if set(data['labels'][mask])!={0,1}:raise ValueError('Each domain/split needs both labels')


def train(data_root, output, variant='mixed', epochs=100, seed=42):
    """Validation-only selection; test is read for reporting after state freezes."""
    import random
    import torch
    from torch import nn
    from .rehab24_quality import evaluate_metrics
    if variant not in ('mixed','rehab_only'):raise ValueError(variant)
    if not 1 <= epochs <= 1000:raise ValueError('epochs must be 1..1000')
    out=Path(output)
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    data=np.load(Path(data_root)/'repetitions.npz',allow_pickle=False)
    validate_data(data)
    out.mkdir(parents=True,exist_ok=False)
    x=torch.tensor(data['sequences'].transpose(0,2,1).copy());y=torch.tensor(data['labels'],dtype=torch.float32)
    datasets,split,people=data['datasets'],data['splits'],data['people']
    train_ix=np.flatnonzero((split=='train') & ((datasets=='rehab24') | (variant=='mixed')))
    val_ix=np.flatnonzero((split=='val') & ((datasets=='rehab24') | (variant=='mixed')))
    # Each dataset/class/person group gets equal aggregate loss weight. No test fitting.
    groups=[f'{datasets[i]}:{people[i]}:{int(y[i])}' for i in train_ix]
    counts=Counter(groups)
    weights=torch.tensor([1/counts[g] for g in groups]);weights/=weights.mean()
    lookup=torch.zeros(len(y));lookup[train_ix]=weights
    model=create_model();opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.02)
    best=None;best_key=(-1.,-float('inf'));history=[];stale=0
    for epoch in range(1,epochs+1):
        model.train();order=np.random.permutation(train_ix)
        for begin in range(0,len(order),32):
            ix=order[begin:begin+32];batch=x[ix].clone()
            # Modest sensor noise + scale jitter only in TRAIN; no synthetic new people.
            batch+=torch.randn_like(batch)*.012
            batch*=torch.empty(len(ix),1,1).uniform_(.95,1.05)
            logits=model(batch)
            loss=(nn.functional.binary_cross_entropy_with_logits(logits,y[ix],reduction='none')*lookup[ix]).mean()
            opt.zero_grad();loss.backward();nn.utils.clip_grad_norm_(model.parameters(),2.);opt.step()
        model.eval()
        with torch.inference_mode():
            logits=model(x[val_ix]);prob=torch.sigmoid(logits).numpy()
            val_loss=float(nn.functional.binary_cross_entropy_with_logits(logits,y[val_ix]))
        per_domain={domain:evaluate_metrics(y[val_ix].numpy()[datasets[val_ix]==domain],prob[datasets[val_ix]==domain])
                    for domain in sorted(set(datasets[val_ix]))}
        bacc=float(np.mean([m['balanced_accuracy'] for m in per_domain.values()]))
        history.append({'epoch':epoch,'val_balanced_accuracy_domain_macro':bacc,'val_loss':val_loss,'val_by_dataset':per_domain})
        key=(bacc,-val_loss)
        if key>best_key:
            best_key=key;best=copy.deepcopy(model.state_dict());best_epoch=epoch;stale=0
        else:stale+=1
        if stale>=25:break
    model.load_state_dict(best);model.eval()
    torch.save({'format':FORMAT,'state_dict':best,'sequence_frames':FRAMES,'channels':16,
                'threshold':.5,'research_only':True,'variant':variant},out/'model.pt')
    report={'format':FORMAT,'variant':variant,'seed':seed,'epochs_completed':len(history),'selected_epoch':best_epoch,
            'selection':'validation-only domain-macro balanced accuracy, BCE tie-break; fixed threshold 0.5',
            'splits':SPLITS,'training_samples':len(train_ix),'training_people':len(set(people[train_ix])),
            'dataset_sha256':digest(Path(data_root)/'repetitions.npz'),
            'checkpoint_sha256':digest(out/'model.pt'),'threshold':.5,'webcam_accuracy_validated':False,
            'commercial_use_allowed':False,'test':{},'validation':{}}
    predictions=[]
    # Both domains reported, including zero-shot UI result for REHAB-only baseline.
    with torch.inference_mode():
        for part in ('val','test'):
            for domain in ('rehab24','ui_prmd'):
                ix=np.flatnonzero((split==part)&(datasets==domain))
                prob=torch.sigmoid(model(x[ix])).numpy()
                metrics=evaluate_metrics(y[ix].numpy(),prob)
                metrics['by_person']={person:evaluate_metrics(y[ix].numpy()[people[ix]==person],prob[people[ix]==person])
                                      for person in sorted(set(people[ix]))}
                report['validation' if part=='val' else 'test'][domain]=metrics
                for i,p in zip(ix,prob):predictions.append({'sample_id':str(data['sample_ids'][i]),'person_id':str(people[i]),
                    'dataset':domain,'split':part,'label':int(y[i]),'model_score_correct':float(p)})
    write_json(out/'quality_evaluation.json',report)
    write_json(out/'training_history.json',{'epochs':history})
    write_json(out/'predictions.json',predictions)
    return report


class PublicSquatPredictor:
    def __init__(self,checkpoint):
        import torch
        path=Path(checkpoint);report=json.loads(path.with_name('quality_evaluation.json').read_text())
        if digest(path)!=report['checkpoint_sha256']:raise ValueError('Checkpoint/report hash mismatch')
        saved=torch.load(path,map_location='cpu',weights_only=True)
        if saved.get('format')!=FORMAT or saved.get('channels')!=16 or saved.get('sequence_frames')!=48:
            raise ValueError('Unsupported public squat model')
        torch.set_num_threads(1);self.model=create_model();self.model.load_state_dict(saved['state_dict'],strict=True);self.model.eval()
        self.variant=saved['variant']

    def predict_sequence(self,sequence,orientation='front'):
        import torch
        if orientation not in ('front','half-profile'):raise ValueError('Use front or half-profile')
        x=from_legacy_sequence(sequence)
        with torch.inference_mode():
            score=float(torch.sigmoid(self.model(torch.from_numpy(x.T.copy()[None]))).item())
        if not np.isfinite(score):raise ValueError('Nonfinite model output')
        return {'status':'predicted','prediction':'correct' if score>=.5 else 'incorrect',
                'model_score_correct':score,'threshold':.5,'research_only':True,
                'webcam_accuracy_validated':False,'model_family':FORMAT,'variant':self.variant,
                'metadata_assumption':{'projection':'common normalized 2D','orientation':orientation}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('prepare');p.add_argument('--ui-archive',default='data_external/ui_prmd_egcn/raw/ui_prmd.zip')
    p.add_argument('--rehab-npz',default='data_external/rehab24_6/derived_v4/repetitions.npz')
    p.add_argument('--output',default='data_external/public_squat_v1')
    p=sub.add_parser('train');p.add_argument('--data',default='data_external/public_squat_v1');p.add_argument('--output',required=True)
    p.add_argument('--variant',choices=('mixed','rehab_only'),default='mixed');p.add_argument('--epochs',type=int,default=100)
    p=sub.add_parser('download-ui');p.add_argument('--root',default='data_external/ui_prmd_egcn')
    args=parser.parse_args()
    if args.command=='prepare':result=prepare(args.ui_archive,args.rehab_npz,args.output)
    elif args.command=='train':result=train(args.data,args.output,args.variant,args.epochs)
    else:result=download_ui(args.root)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
