"""Thin members of the teaching facades and the D lecture walls."""
from collections import Counter

import numpy as np
from teaching import fan,level

FACES={
    'A 座 · 菱形遮阳屏、入口与门厅外框':'A',
    'B 座 · 露天庭院与二层连桥':'court',
    'B 座 · 南廊与楼梯塔':'B',
    'C 座 · 北侧廊道、中央楼梯与双塔':'C',
}


def components(model,i,part):
    # Each Local.block and Local.beam has its own vertex set, exported as
    # consecutive triangles, including separate face normals at sharp edges.
    index=part.indices
    start=np.minimum.accumulate(index.min(axis=1)[::-1])[::-1]
    end=np.maximum.accumulate(index.max(axis=1))
    cuts=np.r_[0,np.flatnonzero(end[:-1]<start[1:])+1,len(index)]
    points=model.world(i,part)*2+[0,16,0]
    for a,b in zip(cuts,cuts[1:]):
        if b-a!=12:continue
        ids=np.unique(index[a:b])
        if len(ids)==24:yield slice(int(a),int(b)),points[ids]


def diagonal(v):
    # Take the distance between the centres of the end caps. The extent of
    # a diagonal includes its section thickness and would overrun each joint.
    side=v-v.mean(axis=0)
    _,axes=np.linalg.eigh(side.T@side)
    u=axes[:,-1]
    along=u*np.ptp(side@u)
    along[np.abs(along)<.0002]=0.
    return along


def record(f,*fields):
    print(*(f'{value:.6f}' if isinstance(value,(float,np.floating)) else value for value in fields),
          file=f,sep='\t')


def trim(model,i,wing,omitted,members,guards,counts):
    for j,part in enumerate(model.parts(i)):
        key=part.material
        if key not in ('pewter','iron','galv','sheetglass') and not (
            wing=='A' and key in ('windowbar','sash','tile','light')):continue
        mask=omitted.setdefault((model.mesh_ids[i],j),np.zeros(len(part.indices),dtype=bool))
        for idx,v in components(model,i,part):
            x,y,z=v.mean(axis=0)
            w,h,d=np.ptp(v,axis=0)
            # Replace an entire run of glass and posts from the cap beam.
            if key=='sheetglass' and abs(h-1.77)<.002 and min(w,d)<.056:
                mask[idx]=True
            elif key=='iron' and abs(h-2.408)<.002 and max(w,d)<.18:
                mask[idx]=True
            elif key=='iron' and abs(min(w,d)-.196)<.002 and max(w,d)>6 and h<.2:
                if abs(h-.18)<.001:
                    a,b=(w*.5,0) if w>d else (0,d*.5)
                    record(guards,'balcony',x-a,z-b,x+a,z+b,y-2.13,2.22,2.70)
                    counts['balcony']+=1
                mask[idx]=True
            elif key=='pewter' and w>.7 and h>.7 and d<.12:
                record(members,'diamond','polished_andesite',x,y,z,*diagonal(v),.105)
                mask[idx]=True
                counts['diamond']+=1
            elif key=='galv' and wing=='A' and h>2.9 and d>4.:
                record(members,'stay','polished_andesite',x,y,z,*diagonal(v),.08)
                mask[idx]=True
                counts['stay']+=1
            else:
                if key=='pewter' and (wing=='A' or wing in ('B','C') and d<.126):
                    # For the long side galleries leave the diamonds, uprights
                    # and major horizontal members. Omit the narrow inner comb.
                    if wing!='A' and h<.53 and w<1.8:
                        mask[idx]=True
                        continue
                    finish='polished_andesite'
                elif key=='iron' and (abs(h-6.08)<.01 or abs(h-6.42)<.01
                        or d<.243 and h<.18 and w>7.4 or wing=='A' and d>10.):
                    finish='gray_concrete'
                elif key=='galv' and w>2 and h<.13 and d<.15:
                    finish='iron_block'
                elif wing=='A' and key in ('windowbar','sash','light') and min(w,h,d)<.4:
                    finish='iron_block' if key=='windowbar' else 'smooth_quartz'
                elif wing=='A' and key=='tile' and w>7.9 and h<1.05 and y>level(16.3):
                    finish='smooth_quartz'
                else:continue
                record(members,'frame',finish,x,y,z,w,h,d)
                counts['frame']+=1
                mask[idx]=True


def write(model,ids,omitted,out):
    counts=Counter()
    halls={h.name:h for h in fan.HALLS}
    with (out/'members.tsv').open('w',encoding='utf8') as members, \
         (out/'railings.tsv').open('a',encoding='utf8') as guards, \
         (out/'lecture-walls.tsv').open('w',encoding='utf8') as walls:
        for i in ids:
            props=model.nodes[i]['extras']
            wing=FACES.get(props.get('part'))
            if wing:
                trim(model,i,wing,omitted,members,guards,counts)
            name=props.get('theatre')
            if name in halls and props.get('tier_rows'):
                hall=halls[name]
                # This is the sign plane used by fan_rooms.teaching_end.
                x,y,a=hall.pose(0,.192+.554)
                w=min(5.62,hall.width-4.99)
                record(walls,i,x*2,-y*2,a,level(3.616),2*w)
                counts['lecture_walls']+=1
    print('Facade members',dict(counts),flush=True)
