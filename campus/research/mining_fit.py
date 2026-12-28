"""Read metric controls from the local structural repair plan (ylMineFrame).

Only rounded sections, heights and grid dimensions are needed to build the
model. Ignore paper space, block previews, hatches, dimensions of details
and alternative copies of the lower floor. No DWG interpreter at build time.
"""
import argparse
import json
import re
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
SOURCE=HERE.parent/'local/tri/trade/ylMineFrame.json'
RESULT=HERE/'data/mining.json'
GRIDS=('C038 CED5 26715 2940C 18388 1F7BD 26EAA 2BEB0',
       'C02A CEC7 26707 293FE 1837A 1F7AF 26E9C 2BEA2')
STAIR='4F543 4F549 4F54F 4F555 4F55B 4F561 4F567 4F56D'


def intervals(span):
    merged=[]
    for start,end in sorted(span):
        if end-start<.001:
            continue
        if merged and start<=merged[-1][1]+.008:
            merged[-1][1]=max(merged[-1][1],end)
        else:
            merged.append([start,end])
    return merged


def cut(segments,columns,at,minimum,maximum,threshold=.8,vertical=False):
    """Read voids between wall and column faces. A 660 mm break in a
    wall can be an encased column instead of an opening. A column may
    also mask just one end of an apparent 1660 mm opening.
    """
    taken=[(minimum-1,minimum),(maximum,maximum+1)]
    for p,q in segments:
        a,b=(p[::-1],q[::-1]) if vertical else (p,q)
        if abs(a[1]-at)<.002 and abs(b[1]-at)<.002:
            taken.append(tuple(sorted((a[0],b[0]))))
    for p,q in columns:
        a,b=(p[::-1],q[::-1]) if vertical else (p,q)
        if a[1]-.001<=at<=b[1]+.001:
            taken.append((a[0],b[0]))
    face=intervals(taken)
    return [[round((b+a)/2,3),round(b-a,3)] for (_,a),(b,_) in zip(face,face[1:])
            if minimum<=a<b<=maximum and b-a>threshold]


def slab(lines,origin):
    walls,columns=[],[]
    x,y=origin
    for is_wall,points in lines:
        if abs(points[0][0]-x)>49 or abs(points[0][1]-y)>12:
            continue
        local=[(round(u-x,3),round(v-y,3)) for u,v in points]
        if is_wall:
            walls.extend(zip(local,local[1:]))
        else:
            columns.append((tuple(map(min,zip(*local))),tuple(map(max,zip(*local)))))
    return walls,columns


def extract(path):
    raw=json.loads(path.read_bytes())
    by_id={e['handle']:e for e in raw if e.get('ownerBlockRecordSoftId')=='19'}

    def dim(k):
        return round(by_id[k]['measurement']*.001,3)

    def coord(k,which,axis):
        return by_id[k]['subDefinitionPoint'+str(which)][axis]*.001

    def mid(k,axis):
        return (coord(k,1,axis)+coord(k,2,axis))/2

    def height(k):
        return float(by_id[k]['text'].strip('±'))

    def steps(k):
        e=by_id[k]
        dx,n,total=re.findall(r'[\d.]+',e['text'])
        assert abs(float(dx)*int(n)-float(total))<1 and float(total)==dim(k)*1000
        return int(n)

    lines=[]
    for e in by_id.values():
        if e.get('layer') not in ('结-墙-实线','结-柱-实线'):
            continue
        if e['type']=='LINE':
            points=[e['startPoint'],e['endPoint']]
        elif e['type']=='LWPOLYLINE':
            points=e['vertices']
        else:
            continue
        lines.append((e['layer']=='结-墙-实线',[(v['x']*.001,v['y']*.001) for v in points]))
    length,depth=dim('C038'),dim('C02A')
    assert (length,depth)==(92.8,16.8)
    origins=[]
    for a,b in zip(*(group.split() for group in GRIDS)):
        assert (dim(a),dim(b))==(length,depth)
        origins.append((mid(a,'x'),mid(b,'y')))
    low=coord('57C9',2,'x')-length/2,mid('5785','y')
    assert dim('57C9')==dim('57EB')==24 and dim('5785')==depth
    levels=list(map(height,STAIR.split()))
    risers=[steps(k) for k in '4F537 4F53D 4F53C 4F53B 4F53A 4F539 4F538'.split()]
    tread=[round(dim(k)/steps(k),3) for k in '4F58D 4F58F 4F592'.split()]
    assert tread==[.26]*3 and risers==[13,12,12,11,11,11,11]
    for a,b,k in zip(levels,levels[1:],'4F537 4F53D 4F53C 4F53B 4F53A 4F539 4F538'.split()):
        assert round(b-a,3)==dim(k)
    roof=[height(k) for k in '567F8 56BFA 567FF 580BA 58601 580C2'.split()]
    assert roof[::2][:2]+[roof[3],roof[5]]==[height(k) for k in '56B67 56B6E 5815D 58164'.split()]
    data=dict(source='MINCAD',long=length,centre=depth,wing=2*(dim('C063')+1.2),
              stairs=levels,risers=risers,tread=tread[0],attic=height('445B7'),roof=roof,
              lower_grid=dim('57C9'))
    for i,origin in enumerate([low,*origins[:4]]):
        w,c=slab(lines,origin)
        lo=29.2 if not i else -46.215
        hi=46.215
        if i:
            face=[cut(w,c,sign*7.385,a,b) for sign in (-1,1)
                  for a,b in ((-42.8,-8.785),(8.785,42.8))]
            assert all(len(bays)==10 for bays in face)
            assert all(abs(abs(x)-(10.5+round((abs(x)-10.5)/3.4)*3.4))<.004
                       for bays in face for x,_ in bays)
            widths={round(v,2) for bays in face for _,v in bays}
            assert len(widths)==1
            data[f'wing_{i}']=[abs(x) for x,_ in face[-1]]+[widths.pop()]
            for side,at in [('west',-46.585),('east',46.585)]:
                data[f'{side}_{i}']=cut(w,c,at,-7.015,7.015,vertical=True)
        else:
            data['lower_windows']=cut(w,c,7.385,lo,hi)
        for side,sign in [('south',-1),('north',1)]:
            data[f'{side}_{i}']=cut(w,c,1.08*sign,lo,hi)
            # Only the largest jacket of a pier shows on the finished corridor.
            data[f'{side}_columns_{i}']=sorted([round((a[0]+b[0])/2,3) for a,b in c
                if lo<a[0]<hi and abs((a[1]+b[1])/2-sign*1.265)<.003
                and abs(b[0]-a[0]-.66)<.003])
    return data


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--source',type=Path,default=SOURCE)
    args=ap.parse_args()
    model=extract(args.source)
    if args.check:
        assert json.loads(RESULT.read_bytes())==model
    else:
        entries=[f'  "{key}": '+json.dumps(value,ensure_ascii=False) for key,value in model.items()]
        RESULT.write_text('{\n'+',\n'.join(entries)+'\n}\n',encoding='utf-8')
    print('8 grid pairs, 4 wing floors, 1 partial level, 7 stair flights and 2 roof profiles')
