"""Geometric checks against exported triangles, independent of Blender."""
from collections import Counter
import numpy as np

from model import enu
from .audit import Faces
from . import mining_plan as p


def north_front(g,props,ids):
    """Guard against a correct floor plan on the wrong side of the street.

    These are independent ENU tests on the exported meshes. Applying the
    same local transform to the expected answer would hide a 180° error.
    """
    from frames import STREETS
    def by_flag(flag):
        i,=[i for i in ids if props[i].get(flag)]
        return i
    portico=g.bounds_enu(by_flag('mine_portico'))
    sculpture=by_flag('mine_sculpture')
    orb,=[part for part in g.parts(sculpture) if part.material=='spheremetal']
    pts=enu(g.world(sculpture,orb))
    ball=(pts.min(axis=0)+pts.max(axis=0))/2
    base=g.bounds_enu(sculpture)
    assert np.linalg.norm(base.mean(axis=0)[:2]-ball[:2])<.04
    title,eye,target,_=STREETS['MineFront']
    assert eye[1]>ball[1]>portico[1,1]>portico[0,1]>1415.,(eye,ball,portico)
    assert target[1]<ball[1] and 1426.<ball[1]<1429.
    assert abs(ball[0]+1089.8)<.5 and 1.95<np.ptp(pts[:,2])<2.12
    assert STREETS['MineEntry'][1][1]>STREETS['MineHall'][1][1]>STREETS['MineStair'][1][1]
    assert STREETS['MineLab'][1][0]<-1120.
    assert sum(part.material=='spheremetal' for i in ids for part in g.parts(i))==1
    return dict(entrance='north',sculpture_enu_m=ball.round(3).tolist(),
                portico_north_m=portico[:,1].round(3).tolist(),approach=title)


def treads():
    # The east stair has one extra half-flight to its low door. The
    # retained west stair instead reaches the teaching level.
    for j in range(12):
        yield p.at(-45.2,-4.2+(j+.5)*.26,p.SIDE_DOOR+(j+1)*.16)
    for n,z,t in zip((-1,1,2,3,4),(p.LAB,*p.LEVELS),p.LEVELS):
        count=10 if n==-1 else 12 if n==1 else 11
        rise=(t-z)/(count*2)
        mid=(z+t)/2
        if n>0:
            for j in range(count-1):
                d=4.495*(j+.5)/(count-1)
                yield p.at(0.,1.32+d,z+rise*(j+1))
                for x in (-3.362,3.362):
                    yield p.at(x,5.815-d,mid+rise*(j+1))
            for x in (-3.36,0.,3.36):
                yield p.at(x,6.569,mid)
        if n==4:
            continue
        for x,y,offset in [(44.6,-2.45,.8025),(-41.7725,-2.59,1.01625)]:
            if x<0 and n==-1:
                continue
            for j in range(count-1):
                d=(j+.5)*.26
                yield p.at(x+offset,y-d,z+rise*(j+1))
                yield p.at(x-offset,y-(count-1)*.26+d,mid+rise*(j+1))
            yield p.at(x,-6.025,mid)


def inspect(g,props):
    key='way/'+str(p.OWNER)
    rows=[i for i,e in enumerate(props) if e.get('parent_osm')==key]
    ids=[i for i in rows if not props[i].get('study')]
    shell=[i for i,e in enumerate(props) if e.get('osm')==key]
    assert len(shell)==1 and abs(props[shell[0]]['base_m']-p.BASE)<.001
    assert {props[i]['storey'] for i in ids if 'storey' in props[i]}=={-1,1,2,3,4,5}
    frames=[i for i in ids if props[i].get('family')=='mineframe']
    assert Counter(props[i]['storey'] for i in frames)=={-1:9,1:54,2:55,3:56,4:56,5:8}
    count=0
    for n,z in enumerate((0,3.9,7.5,11.1),1):
        where=[i for i in frames if props[i]['storey']==n]
        x,y,h=enu(g.offset[where]).T
        u,v=p.local(x,y)
        for side in (-1,1):
            bays=np.where(abs(v-side*7.229)<.002)[0]
            xs=np.sort(u[bays])
            assert len(xs)==20
            assert np.allclose(xs[10:],np.arange(10.5,42,3.4),atol=.003)
            assert np.max(abs(xs+xs[::-1]))<.003
            assert np.max(abs(h[bays]-p.BASE-z-.818))<.002
            count+=len(bays)
    scene=Faces(g,ids+shell)
    points=list(treads())
    worst=scene.inspect(points,1.94)
    lanes=[]
    for n,z in [(-1,p.LAB),(1,0.),(2,3.9),(3,7.5),(4,11.1),(5,14.7)]:
        a,b=(29.51,46.139) if n<0 else (-8.1,8.1) if n==5 else (-46.,46.)
        for y in (-.653,.017,.653):
            lanes.extend(p.at(x,y,z) for x in np.arange(a,b,.227))
    worst=max(worst,scene.inspect(lanes,2.016))
    doors=[p.at(x,side*1.2,z) for n,z in [(-1,p.LAB),(1,0),(2,3.9),(3,7.5),(4,11.1)]
           for side in (-1,1) for x,w in p.passage(n,side)[0] if .893<=w<1.51]
    worst=max(worst,scene.inspect(doors,1.928))
    entry=[p.at(x,y,0) for x in (-.386,.382) for y in np.arange(-12.648,-3.43,.097)]
    worst=max(worst,scene.inspect(entry,2.046))
    assert abs(max(g.bounds[i,1,1] for i in ids)-p.BASE-p.TOP-.17)<.07
    for name in ('217','218','222','223','224','227'):
        assert sum(props[i].get('number')==name for i in ids)==1
    models={}
    for name,cap in [('T301',140),('T302',154)]:
        group=[i for i in rows if props[i].get('study')==name]
        seats=[i for i in group if props[i].get('family')=='minearm']
        assert len(seats)==cap
        a=enu(g.offset[seats])
        aisles=sorted(set(a[:,1].round(3)))
        assert len(aisles)==cap//14 and min(abs(a[:,0]))>.86
        assert np.ptp(a[:,2])>1.53
        parts=Faces(g,[i for i in group if not props[i].get('family')])
        worst=max(worst,parts.inspect(a))
        mid=[[0,y,(len(aisles)-1-j)*.175] for j,y in enumerate(aisles)]
        worst=max(worst,parts.inspect(mid,2.014))
        models[name]=dict(rows=len(aisles),audience=cap,stage=5)
    return dict(front=north_front(g,props,ids),
                wing_windows=count,frames=len(frames),low_floors=[p.SIDE_DOOR,p.LAB],tread_checks=len(points),
                corridor_samples=len(lanes),doors=len(doors),entry_samples=len(entry),
                max_support_delta_m=round(worst,6),independent_rooms=models)


def site(surface):
    from layout import GEOM
    # Keep new paving away from the three adjacent mapped buildings.
    for owner in (278009935,1024893168,1023783422):
        assert p.PATHS.union(p.PAVING).intersection(GEOM[owner]).area<.01,owner
    centre=p.at(*p.MONUMENT)
    xy=np.asarray([[centre[0],centre[1]]])
    assert np.isfinite(surface.query(xy,['site'],paved=True)).all()
    foot=[p.at(x,-14.237,p.GROUND) for x in np.linspace(-6.127,6.127,32)]
    foot.extend(p.at(x,y,p.LOW) for x,y in [(49.47,0.),(47.3,-5.815),(41.49,-12.165)])
    v=np.array(foot)
    z=surface.query(v[:,:2],['site'],paved=True)
    assert np.max(abs(z-v[:,2]))<.029,(z,v[:,2])
    yard=[p.at(x+.131,y,t) for j in range(p.STEP_N) for x,t in [p.stair_step(j)]
          for y in (-14.108,-12.73,-11.163)]
    pts=np.array(yard)
    steps=surface.query(pts[:,:2],['mine'])
    assert np.max(abs(steps-pts[:,2]))<.015,(steps,pts[:,2])
    ground=surface.query(pts[:,:2],['site'])
    assert np.max(ground-steps)<.012,(ground-steps).max()
    cellar=np.array([p.at(x,y)[:2] for y in (-5.378,.04,3.012) for x in np.arange(29.47,46.,.427)])
    assert not np.isfinite(surface.query(cellar,['site'])).any()
    return dict(steps=len(yard),opening=len(cellar),feet=len(foot),
                max_delta_m=round(float(max(abs(z-v[:,2]))),6))
