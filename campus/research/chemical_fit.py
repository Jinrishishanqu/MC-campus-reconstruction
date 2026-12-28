"""Extract only the three repair frames. Keep window gaps in masonry.
Reads local drawing caches. It never requests or downloads another file.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import LineString,box,mapping,shape
from shapely.ops import polygonize,unary_union
P=Path(__file__).resolve().parents[1]
RAW=P.parent/'local/tri/trade/ylChemPlan.json'
OUT=P/'data/chemical.json'
CENTRES=[(-821.953,1204.920),(-820.583,1114.163),(-819.211,1019.939)]


def extract(data,c):
    strokes=[]
    for e in data:
        if e.get('layer')!='WALL' or e['type']not in ('LINE','LWPOLYLINE'):continue
        a=e.get('vertices') or [e.get('startPoint'),e.get('endPoint')]
        if not all(a):continue
        q=np.array([[v['x']/1000-c[0],v['y']/1000-c[1]]for v in a])
        if len(q)<2 or (abs(q)>[37.70,12]).any():continue
        strokes.append(LineString(q))
    faces=list(polygonize(unary_union(strokes)))
    pairs=[f for f in faces if .006<f.area<7.5]
    lines=[(a,b) for ln in strokes for a,b in zip(ln.coords, list(ln.coords)[1:])]
    # Parallel opposed faces of masonry. Only thicknesses found in the
    # architectural frame, never a buffer of every drawn edge.
    for axis in (0,1):
        r=1-axis
        strips=[]
        for a,b in lines:
            if abs(a[r]-b[r])>.002 or abs(a[axis]-b[axis])<.08:continue
            strips.append((round((a[r]+b[r])/2,4),*sorted((a[axis],b[axis]))))
        for i,(v,a,b) in enumerate(strips):
            for w,c,d in strips[i+1:]:
                thick=abs(w-v)
                if min(abs(thick-k)for k in (.10,.12,.125,.18,.20,.235,.24,.25,.30,.36,.37,.48,.485))>.002:continue
                a0,b0=max(a,c),min(b,d)
                if b0-a0<.08:continue
                args=(a0,min(v,w),b0,max(v,w)) if axis==0 else (min(v,w),a0,max(v,w),b0)
                pairs.append(box(*args))
    walls=sh.make_valid(unary_union(pairs)).simplify(.0002,preserve_topology=True)
    assert 55<walls.area<240
    # The north stair projections are found in all three masonry frames.
    north=[f for f in sh.get_parts(walls) if f.bounds[3]>8]
    q=np.concatenate([sh.get_coordinates(f) for f in north])
    intervals=[]
    for lo,hi in ((-23,-12),(12,23)):
        xs=q[(q[:,0]>lo)&(q[:,0]<hi)&(q[:,1]>8.13),0]
        if len(xs):intervals.append([round(float(xs.min()),3),round(float(xs.max()),3)])
    outline=unary_union([box(-37.435,-8.065,37.435,8.065),box(-2.58,-9.77,2.58,-7.9),*[box(a,7.88,b,9.63)for a,b in intervals]])
    return dict(walls=mapping(walls),north=intervals,outline=mapping(outline))


def main():
    import hashlib,csv
    rows={r['key']:r for r in csv.DictReader((P/'research/drawings.csv').open(encoding='utf-8-sig'))}
    raw=json.loads(RAW.read_bytes())
    levels=[extract(raw,c) for c in CENTRES]
    result=dict(owner=382877671,origin=[-1209.17,1737.46],angle=6.99,base=24.20,
                sources=['CHEM25','CHCAD','PR1218-01','YL3-07'],
                heights=[0,4.25,8.5,12.75],ridge=13.68,
                frames=CENTRES,levels=levels,
                note='三层及4.25米层高取建筑说明。墙线仅取修缮图框。窗高、梁高、地坪绝对标高、室内家具和屋顶坡度拟合。',
                drawings={k:rows[k]['sha256'] for k in ('ylChemPlan','ylChemFinish','ylChemFrame')})
    text=json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n'
    check=argparse.ArgumentParser()
    check.add_argument('--check',action='store_true')
    args=check.parse_args()
    if args.check:assert OUT.read_text('utf8')==text
    else:OUT.write_text(text,'utf8')
    print('Three repair frames',[(round(shape(l['walls']).area,2),l['north'])for l in levels])

if __name__=='__main__':main()
