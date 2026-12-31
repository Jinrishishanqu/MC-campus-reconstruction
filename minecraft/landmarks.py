"""Sub-block details for the north forecourt, sampled from the source meshes."""
from math import ceil
from pathlib import Path

import numpy as np

from interiors import mining_plan as mine


def projections(triangles, xy):
    """Z intersections of each XY ray. Cull only projection-degenerate faces."""
    a, b, c = triangles.transpose(1, 0, 2)
    u, v = b-a, c-a
    denom = u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]
    usable = np.abs(denom)>1.e-10
    a,u,v,denom = (q[usable] for q in (a,u,v,denom))
    for start in range(0,len(xy),128):
        x,y = (xy[start:start+128,None,:]-a[:,:2]).transpose(2,0,1)
        r = (x*v[:,1]-y*v[:,0])/denom
        s = (y*u[:,0]-x*u[:,1])/denom
        keep = (r>=-1.e-7) & (s>=-1.e-7) & (r+s<=1.0000001)
        z = a[:,2]+r*u[:,2]+s*v[:,2]
        yield from (row[mask] for row,mask in zip(z,keep))


def orb(tri):
    """Keep the groove in the front and the back, including concave slices."""
    lo=tri.min(axis=(0,1))
    hi=tri.max(axis=(0,1))
    if not np.allclose(hi-lo,[4.1,4.11,3.91],atol=.12):
        raise ValueError("Recheck mining sculpture dimensions")
    yield 'core','gold_block',lo,hi
    n=13
    step=(hi-lo)/n
    xy=lo[:2]+(np.indices((n,n)).reshape(2,-1).T+.5)*step[:2]
    for p,depths in zip(xy,projections(tri,xy)):
        if not len(depths):continue
        depths=np.unique(depths.round(5))
        if len(depths)%2:
            raise ValueError('Open sculpture cross-section')
        for a,b in depths.reshape(-1,2):
            if b-a>.01:
                yield 'orb','gold_block',np.r_[p-step[:2]/2,a],np.r_[p+step[:2]/2,b]


def rectangles(mask):
    """Merge neighbouring pixels of the raised strokes, preserving the counters."""
    free=mask.copy()
    for y,x in zip(*np.nonzero(mask)):
        if not free[y,x]:continue
        last=x+1
        while last<free.shape[1] and free[y,last]:last+=1
        choices=[]
        for end in range(x+1,last+1):
            top=y+1
            while top<free.shape[0] and free[top,x:end].all():top+=1
            choices.append(((end-x)*(top-y),end,top))
        _,end,top=max(choices)
        free[y:top,x:end]=False
        yield x,y,end,top
    assert not free.any()


def inscription(tri):
    # Retain only the three full-height Chinese characters. The small
    # adjacent English and year engraving is below this sampling scale.
    u=((tri[:,:,0]*.5-mine.ORIGIN[0])*mine.C+
       (-tri[:,:,2]*.5-mine.ORIGIN[1])*mine.S)
    front=tri[(u< -7.61).all(axis=1)]
    lo,hi=front.min(axis=(0,1)),front.max(axis=(0,1))
    width,height=hi[:2]-lo[:2]
    if not (1.25<width<1.38 and 4.95<height<5.09):
        raise ValueError('Mining nameplate and principal axes disagree')
    pitch=.055
    nx,ny=ceil(width/pitch),ceil(height/pitch)
    pixel=np.array([width/nx,height/ny])
    k=4
    grid=np.indices((ny*k,nx*k))[::-1].reshape(2,-1).T
    xy=lo[:2]+(grid+.5)*pixel/k
    hit=np.fromiter((len(z)>0 for z in projections(front,xy)),bool,count=len(xy))
    coverage=hit.reshape(ny,k,nx,k).mean(axis=(1,3))
    mask=coverage>=.52
    yield 'backing','bricks',lo,hi
    for x,y,end,top in rectangles(mask):
        a=lo[:2]+pixel*[x,y]
        b=lo[:2]+pixel*[end,top]
        yield 'stroke','black_concrete',np.r_[a,lo[2]-.125],np.r_[b,lo[2]]


def screen(model,i,room):
    """Sub-block slide strokes must not emit light through the wall."""
    parts={p.material:2*model.world(i,p)+[0.,16.,0.] for p in model.meshes[model.mesh_ids[i]]}
    face=parts['minescreen']
    yield 'screen'+room,'cyan_terracotta',face.min(0),face.max(0)
    for key,block in [('geogold','birch_planks'),('geolight','smooth_quartz'),
                      ('geoteal','prismarine'),('geosky','light_blue_concrete')]:
        # The wall poster reuses two of these pigments several metres away.
        strip=parts[key]
        strip=strip[abs(strip[:,0]-face[:,0].mean())<.8]
        for points in strip.reshape(-1,24,3):
            # Preserve the signed rise of the short beam across the slide.
            ends=points[points[:,2].argsort()].reshape(2,12,3).mean(axis=1)
            yield 'curve'+room,block,ends[0],ends[1]


def extract(model,indices):
    for i in indices:
        props=model.nodes[i]['extras']
        if (props.get('parent_osm')=='way/218454589' and props.get('storey')==5
                and '中央闷顶' in props.get('part','')):
            pane,=[p for p in model.meshes[model.mesh_ids[i]] if p.material=='earthpane']
            xyz=2*model.world(i,pane)+[0.,16.,0.]
            north=xyz[:,2]<xyz[:,2].mean()
            for side,points in (('north',xyz[north]),('south',xyz[~north])):
                pts=points[points[:,0].argsort()]
                for bay in np.split(pts,np.where(np.diff(pts[:,0])>1)[0]+1):
                    yield 'arch_'+side,'gray_stained_glass_pane',bay.min(0),bay.max(0)
            continue
        if props.get('parent_osm')=='way/218454589' and props.get('number') in ('218','223'):
            yield from screen(model,i,props['number'])
            continue
        if props.get('mine_sculpture'):
            tag='monument'
        elif props.get('mine_portico'):
            tag='portico'
        elif props.get('parent_osm')=='way/218454589' and '竖字与楼铭' in props.get('part',''):
            tag='nameplate'
        else:continue
        for p in model.meshes[model.mesh_ids[i]]:
            v=2*model.world(i,p)+[0.,16.,0.]
            if tag=='monument' and p.material=='spheremetal':
                yield from orb(v[p.indices])
            if tag=='monument' and p.material=='minegranite':
                for vertices in v.reshape(-1,24,3):
                    a,b=vertices.min(0),vertices.max(0)
                    if b[1]-a[1]>4 and b[2]<v[:,2].mean():
                        yield 'rib','smooth_quartz',a,b
            if tag=='nameplate' and p.material=='frameblack':
                yield from inscription(v[p.indices])
            if tag=='portico' and p.material=='granito':
                cap=v[v[:,1]>v[:,1].max()-.28]
                yield 'cap','deepslate_tile_slab',cap.min(0),cap.max(0)


def write(model,indices,out: Path):
    rows=list(extract(model,indices))
    counts={tag:sum(r[0]==tag for r in rows) for tag, *_ in rows}
    if any(counts.get(key)!=1 for key in ('core','backing','cap')) or counts.get('rib')!=3:
        raise ValueError(counts)
    if not 60<counts['orb']<200 or not 20<counts['stroke']<140:
        raise ValueError(counts)
    if any(counts.get('screen'+n)!=1 or counts.get('curve'+n)!=48 for n in ('218','223')):
        raise ValueError(counts)
    if counts.get('arch_north')!=3 or counts.get('arch_south')!=3:
        raise ValueError(counts)
    with (out/'landmarks.tsv').open('x',encoding='ascii') as f:
        print('detail','material','x0','y0','z0','x1','y1','z1',sep='\t',file=f)
        for tag,key,a,b in rows:
            print(tag,key,*(f'{x:.6f}' for x in (*a,*b)),sep='\t',file=f)
    print('Forecourt',counts,flush=True)
