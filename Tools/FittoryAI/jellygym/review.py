"""Human review inventory; descriptive coverage is not action recognition accuracy."""
from collections import Counter
from pathlib import Path
from .preprocess import normalize_frame
from .storage import load_clip, read_json


def clip_summary(path, config):
    path = Path(path)
    meta = read_json(path/'meta.json')
    row = {k: meta.get(k) for k in ('clip_id','participant_id','session_id','original_clip_id','synthetic','completed')}
    try:
        meta, frames, ann = load_clip(path, config)
        counts, valid_seconds = Counter(), Counter()
        cursor, gaps = 0., []
        for seg in ann['segments']:
            if seg['start'] > cursor:
                gaps.append({'start':cursor,'end':seg['start']})
            counts[seg['label']] += seg['end']-seg['start']
            cursor = seg['end']
        if cursor < meta['duration_s']:
            gaps.append({'start':cursor,'end':meta['duration_s']})
        cfg=config['preprocess']; required=[cfg['joints'].index(j) for j in cfg['required_joints']]
        valid = []
        long_gaps=[]
        for i,f in enumerate(frames):
            _, mask=normalize_frame(f,cfg)
            good=bool(mask[required].all()); valid.append(good)
            end=frames[i+1]['timestamp_s'] if i+1<len(frames) else meta['duration_s']
            if end-f['timestamp_s'] > cfg['max_gap_seconds']:
                long_gaps.append({'start':f['timestamp_s'],'end':end})
            if good:
                end=min(end,f['timestamp_s']+cfg['max_fill_seconds'])
                for seg in ann['segments']:
                    if seg['label']!='exclude':
                        valid_seconds[seg['label']] += max(0.,min(end,seg['end'])-max(f['timestamp_s'],seg['start']))
        runs=[]; start=None
        for i,(f,good) in enumerate(zip(frames,valid)):
            if not good and start is None: start=f['timestamp_s']
            if good and start is not None:
                runs.append({'start':start,'end':f['timestamp_s']}); start=None
        if start is not None: runs.append({'start':start,'end':meta['duration_s']})
        reviewed_reps=sum(any(r['start']<=t<r['end'] for r in ann.get('evaluation_ranges',[])) for t in ann.get('rep_ends',[]))
        row.update(duration_s=meta['duration_s'],frames=len(frames),labels_seconds=dict(counts),
                   valid_labels_seconds=dict(valid_seconds),unreviewed_seconds=sum(g['end']-g['start'] for g in gaps),
                   exclude_seconds=counts['exclude'],unreviewed_ranges=gaps,tracking_lost_ranges=runs,
                   long_frame_gaps=long_gaps,tracking_invalid_fraction=1-sum(valid)/len(valid),
                   reviewed_repetition_annotations=reviewed_reps,evaluation_ranges=len(ann.get('evaluation_ranges',[])),
                   status='review_needed' if gaps or counts['exclude'] else 'annotated')
    except (ValueError,KeyError,OSError,TypeError) as e:
        row.update(status='invalid',error=str(e))
    return row


def inventory(root, config):
    rows=[clip_summary(p.parent,config) for p in sorted(Path(root).glob('*/meta.json'))]
    return {'clips':rows,'participants':len({r['participant_id'] for r in rows}),
            'sessions':len({(r['participant_id'],r['session_id']) for r in rows}),
            'interpretation':'Valid label seconds = observed, currently valid tracking intervals capped by max_fill_seconds; not accuracy or usable window count.'}
