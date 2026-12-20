"""Data readiness and a bounded, reproducible single-CNN experiment."""
import copy
import hashlib
import json
from pathlib import Path
from .collection import runtime_versions
from .review import inventory
from .storage import write_json, digest
from .split import verify_manifest, make_split
from .dataset import WindowDataset


def provenance(config):
    import torch
    return {'runtime':{**runtime_versions(),'torch':str(torch.__version__)},'device':'cpu',
            'seed':config['training']['seed'],'config_sha256':hashlib.sha256(json.dumps(config,sort_keys=True,allow_nan=False).encode()).hexdigest(),
            'source_sha256':{p.name:digest(p) for p in sorted(Path(__file__).parent.glob('*.py'))},
            'model_selection':'validation only; test never used for selection'}


def readiness(root, config, manifest_path=None):
    data=inventory(root,config)
    errors=[]; warnings=[]
    rows=data['clips']
    if not rows: errors.append('No clips: record or import and manually annotate a pilot first')
    if any(r['status']=='invalid' for r in rows): errors.append('Invalid/incomplete clips: see per-clip errors; preserve them outside the training root')
    synthetic=[bool(r.get('synthetic',False)) for r in rows]
    if synthetic and any(synthetic) and not all(synthetic): errors.append('Do not mix synthetic smoke fixtures and real data')
    if any(r.get('unreviewed_seconds',0)>0 for r in rows): warnings.append('Unreviewed intervals excluded from supervised windows')
    if data['participants']<3:
        if data['sessions']>=3: warnings.append('Session-only preliminary evaluation; not new-user generalization')
        else: errors.append('Need at least 3 independent groups for train/val/test; collect sessions or participants')
    balance={}
    for label in config['labels']:
        balance[label]={'annotated_seconds':sum(r.get('labels_seconds',{}).get(label,0) for r in rows),
                        'valid_observed_seconds':sum(r.get('valid_labels_seconds',{}).get(label,0) for r in rows)}
        if balance[label]['valid_observed_seconds']==0: errors.append('No valid reviewed observations for '+label)
    split_info=None
    if manifest_path:
        try:
            m=verify_manifest(manifest_path,config)
            if Path(m['root']).resolve()!=Path(root).resolve(): raise ValueError('Readiness root differs from split root')
            split_info={'mode':m['mode'],'claim':m['claim'],'sha256':digest(manifest_path),'subsets':{}}
            for name in ('train','val','test'):
                ds=WindowDataset(m,name,config)
                absent=[l for l in config['labels'] if not ds.counts[l]]
                split_info['subsets'][name]={'usable_windows':len(ds),'counts':dict(ds.counts),'skipped':dict(ds.skipped),'missing_classes':absent}
                if not len(ds): errors.append(f'{name}: no usable windows')
                if absent:
                    (errors if name=='train' else warnings).append(f'{name}: missing classes {absent}')
        except (ValueError,OSError,KeyError) as exc:
            errors.append(str(exc))
    return {**data,'class_balance':balance,'split':split_info,'synthetic_only':bool(synthetic) and all(synthetic),
            'errors':errors,'warnings':warnings,'ready_for_training':not errors,
            'scope':'Data readiness only. No recognition accuracy measured; split-specific readiness requires --split.'}


def run_experiment(config, root, output, *, mode='auto', allow_synthetic=False, evaluate_test=False):
    from .config import validate
    from .train import train
    from .evaluate import evaluate
    from .model import load_checkpoint
    config=validate(copy.deepcopy(config))
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    status={'state':'running','synthetic':False,'test_evaluation_requested':evaluate_test}
    try:
        report=readiness(root,config)
        write_json(output/'readiness_before_split.json',report)
        if report['errors']: raise ValueError('; '.join(report['errors']))
        status['synthetic']=report['synthetic_only']
        if status['synthetic'] and not allow_synthetic: raise ValueError('Synthetic data requires explicit --allow-synthetic')
        split_path=output/'split.json'
        make_split(root,split_path,config,mode,config['training']['seed'])
        report=readiness(root,config,split_path)
        write_json(output/'readiness.json',report)
        if report['errors']: raise ValueError('; '.join(report['errors']))
        checkpoint=train(config,split_path,output/'train',allow_synthetic)
        model,saved_config,metadata=load_checkpoint(checkpoint,allow_synthetic)
        if saved_config!=config: raise RuntimeError('Restored config mismatch')
        write_json(output/'restore_check.json',{'restored':True,'model_version':metadata['model_version'],
                   'parameters':sum(p.numel() for p in model.parameters()),'checkpoint_sha256':digest(checkpoint),
                   'scope':'inference restoration; optimizer resume is not implemented'})
        evaluate(checkpoint,split_path,output/'eval_val','val',allow_synthetic)
        if evaluate_test: evaluate(checkpoint,split_path,output/'eval_test','test',allow_synthetic)
        status.update(state='completed',checkpoint=str(checkpoint),claim=report['split']['claim'])
    except BaseException as exc:
        status.update(state='failed',error=type(exc).__name__+': '+str(exc))
        raise
    finally:
        write_json(output/'experiment_status.json',status)
    return status
