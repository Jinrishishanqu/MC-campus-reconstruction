"""Convert the main scene to a compact instance stream."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'campus'))
from model import Model
from palette import assign
from interiors import mining_plan as mine
from interiors import taohua_plan as peach


def write_scene(src, out, views, instance):
    model = Model(src)
    doc = model.doc
    ids = doc['scenes'][doc.get('scene', 0)]['nodes']
    nodes = [model.nodes[i] for i in ids]
    assert not any(n['extras'].get('study') for n in nodes)
    data = json.loads(views.read_bytes())
    assert data['sha256'] == model.digest
    materials = assign(model,instance/(instance.name+'.jar'),out)
    from fittings import write_blueprints
    import teaching
    teaching.structures(model,ids,out)
    teaching_ids={f'way/{v}' for v in teaching.plan.OWNER.values()}
    classrooms={n['mesh'] for n in nodes if n['extras'].get('role')=='inside' and
                n['extras'].get('parent_osm') in teaching_ids}
    replaced = write_blueprints(model, ids, materials, out)
    from access import waypoints
    waypoints(data,out,model)
    from landmarks import write as write_landmarks
    write_landmarks(model,ids,out)
    from signboards import write as write_signs
    omitted=write_signs(model,ids,out)
    import teaching_fronts
    teaching_fronts.write(model,ids,omitted,out)
    roles = Counter(n['extras']['role'] for n in nodes)
    units = {(n['extras']['parent_osm'], n['extras']['storey']) for n in nodes
             if n['extras']['role']=='inside'}
    assert len(units) == len([u for u in data['levels'] if isinstance(u['storey'], int)])
    manifest = dict(source=model.digest, roles=roles, nodes=len(ids), floors=len(units),
                    triangles=int(model.triangles[model.mesh_ids[ids]].sum()), materials=materials,
                    teaching_finishes=teaching.FINISH)
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf8')
    print({k:v for k,v in manifest.items() if k != 'materials'}, flush=True)
    # Only the instance transforms repeat. Vertex and index buffers are unique.
    with (out/'scene.bin').open('wb') as f:
        def number(n):
            f.write(struct.pack('>i', n))
        def label(s):
            b = s.encode('ascii')
            f.write(struct.pack('>H', len(b)) + b)
        number(len(model.meshes))
        for mesh_id,mesh in enumerate(model.meshes):
            number(len(mesh))
            for j,part in enumerate(mesh):
                label(part.material)
                block=materials[part.material]
                label(teaching.FINISH.get(part.material,block) if mesh_id in classrooms else block)
                number(len(part.positions))
                f.write(part.positions.astype('>f4').tobytes())
                # Only the actual glyph faces move into the display pass.
                # Leave the backing, adjacent lamps and trim in the shell.
                mask=omitted.get((mesh_id,j))
                indices=part.indices if mask is None else part.indices[~mask]
                number(len(indices))
                f.write(indices.astype('>i4').tobytes())
        number(len(ids))
        for i,n in zip(ids,nodes):
            e = n['extras']
            number(n['mesh'])
            role = e['role']
            if role=='ridge' and '林冠' in n['name']:
                role='canopy'
            label(role)
            family=e.get('family','')
            if i in replaced:
                family = 'gdpc_'+family
            elif e.get('parent_osm')=='way/218454589' and '竖字与楼铭' in e.get('part',''):
                family='mineletters'
            elif e.get('west_road') and not family:
                family='crosswalk'
            elif e.get('bridge_key'):
                family='deck'
            elif role=='building' and e.get('style')=='canteen':
                family='scissor'
            elif any(e.get(key) for key in ('museum_entry','peach_entry','field_steps','library_entry')):
                family='entry'
            elif not family and '登山口与青石步道' in n['name']:
                family='outdoorsteps'
            elif not family and role=='inside':
                part=e.get('part','')
                if e.get('gallery_rails') or (part=='折返梯与半层平台' and e['parent_osm'] in teaching_ids):
                    family='gdpc_balustrade' if e.get('gallery_rails') else 'gdpc_return_stair'
                elif part=='通高厅柱与玻璃幕墙':
                    family='teachhall'
                elif e['parent_osm'] in teaching_ids and e.get('ceiling'):
                    family='classcap_'+str(teaching.ceiling(model,i,e))
                elif e['parent_osm']=='way/218454589' and e.get('ceiling') and e['storey']<=4:
                    # Bound the lamp layer below the slab of the next floor.
                    ceiling=mine.LEVELS[max(0,e['storey'])]
                    limit=round(16+2*(mine.BASE+ceiling))-2
                    family=('cove' if part.startswith(('218 ·','223 ·')) else 'litcap_')+str(limit)
                elif e['parent_osm']==f'way/{peach.OWNER}' and e.get('ceiling') and e['storey']<len(peach.FLOOR):
                    family='litcap_'+str(round(16+2*(peach.BASE+peach.FLOOR[e['storey']]))-2)
                elif e['parent_osm']=='way/218454589' and e.get('number') in ('218','223'):
                    family='minereport'
                elif e['parent_osm']=='way/218454589' and e.get('number')=='224':
                    family='minelecture'
                elif e['parent_osm']=='way/218454589' and e.get('number') in ('217','222','接待室'):
                    family='meeting'
                elif '地下车库 · 前场直坡' in part:
                    family='garage'
                elif e['parent_osm']=='way/983556518' and '看台' in part:
                    family='tribune'
                elif e['parent_osm']=='way/272333087' or '127 报告厅 · 两列' in part:
                    family='auditorium'
                elif '露天阅读花园' in part:
                    family='entry'
                elif ('梯' in part and '电梯' not in part) or '门厅、值班室与配电间' in part or (
                        e['parent_osm']=='way/983566665' and part.startswith(('首层门厅','陈列厅、研究室','报告厅、低门厅'))) or (
                        e['parent_osm']=='way/983556518' and ('室外平台入口' in part or '首层环廊' in part)):
                    family='flight'
            elif not family and role in ('fitting','detail','building') and (
                    e.get('mine_steps') or any(k in n['name'] for k in ('阶梯','台阶','梯道','踏步','石阶'))):
                family='outdoorsteps'
            if role=='inside' and e.get('part','').startswith('活动室 · ') and e.get('seat_count') in (8,16):
                family='clubtable'
            label(family)
            f.write(np.column_stack((model.linear[i], model.offset[i])).astype('>f8').tobytes())
    with (out/'views.tsv').open('w', encoding='ascii') as f:
        for key, (_,eye,target,lens) in data['street'].items():
            if not key.startswith(('MineT30','Sample')):
                print(key,*eye,*target,lens,sep='\t',file=f)
    with (out/'routes.tsv').open('w', encoding='ascii') as f:
        for route in data['routes']:
            for _,x,y,z in route['points']:
                print(route['key'],x,y,z,sep='\t',file=f)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('--instance',type=Path,required=True)
    parser.add_argument('--glb',type=Path,default=ROOT/'output/campus/CSU.glb')
    parser.add_argument('--views',type=Path,default=ROOT/'docs/assets/views.json')
    args=parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    write_scene(args.glb, args.out, args.views, args.instance)
