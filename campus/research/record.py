"""Condense image tests into traceable numbers without releasing source media."""
import argparse
import csv
import json
from pathlib import Path

from facades import MINING_WALLS,study

DATA=Path(__file__).resolve().parents[1]/'data'


def record(folder):
    ids={}
    for src in (DATA/'photos.csv',DATA.parents[1]/'xiaoxiang'/'data'/'references.csv'):
        with src.open(encoding='utf-8-sig',newline='') as f:
            for row in list(csv.reader(f))[1:]:
                ids[row[0].lower()]=row[-1]
    def keys(names):
        return [Path(p).stem.lower() for p in names]
    trials={}
    faces=study(folder/'depth1')
    faces.extend(study(folder/'depthMine',MINING_WALLS))
    for task in ('depth1','daStudy','depthMine'):
        batch=json.loads((folder/task/'summary.json').read_bytes())
        scenes=[]
        for entry in batch['scenes']:
            scenes.append(dict(group=entry['id'],inputs=keys(entry['images']),
                               shape=entry['size'],focal_ratio=entry['focal_ratios']))
        trials[task]=dict(model=batch['model'],weights=batch['weights'],gpu=batch['gpu'],
                          cuda=batch['cuda'],torch=batch['torch'],peak_mib=batch['peak_allocated_mib'],
                          reserved_mib=batch['peak_reserved_mib'],sets=scenes)
    keys_used=[i for batch in trials.values() for entry in batch['sets'] for i in entry['inputs']]
    digests={ids[i] for i in keys_used}
    runs={}
    for key in ('sfm1','sfm2','sfm3','sfm4','sfmMineFree','sfmMine'):
        report=json.loads((folder/key/'report.json').read_bytes())
        tests=[]
        for t in report['scenes']:
            result=dict(group=t['id'],images=len(t['photos']),models=[])
            for m in t['models']:
                fs=[v['f_ratio'] for v in m['views']]
                summary={k:v for k,v in m.items() if k!='views'}
                summary['focal_ratio_range']=[min(fs),max(fs)]
                result['models'].append(summary)
            tests.append(result)
        runs[key]=dict(pycolmap=report['version'],fixed=report.get('fixed_DA3',False),
                       loose=report['loose'],sets=tests)
    print(len(keys_used),'image inputs;',len(digests),'distinct hashes')
    return dict(image_uses=len(keys_used),unique_images=len(digests),relative_depth=trials,
                reconstructions=runs,face_checks=faces)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--out',type=Path,default=DATA/'ai_checks.json')
    args=p.parse_args()
    obj=record(args.folder)
    args.out.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
