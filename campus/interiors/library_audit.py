"""Test the transformed GLB, independently of the DWG reader."""
import hashlib
import json
from math import ceil
import numpy as np
import shapely as sh
from shapely.geometry import Point
from model import enu
from layout import DATA,GEOM
from . import library_plan as p


def steps():
    """Leading apron, both runs, landings, and all flights inside the building."""
    for i,(a,b,z,t,num) in enumerate(p.ENTRANCE):
        for u in (-8.63,-4.3,0,4.3,8.63):
            for j in range(num):
                yield u,a+(j+.5)*(b-a)/num,z+(t-z)*(j+1)/num
            if i+1<len(p.ENTRANCE):
                end=p.ENTRANCE[i+1][0]
                for v in np.linspace(b+.08,end-.08,7):yield u,v,t
    for stair in p.STAIRS:
        run=stair.d-1.57
        u=stair.w/4 if stair.swap else -stair.w/4
        for n,z in p.LEVELS.items():
            if not stair.low<=n<stair.high:continue
            pairs=2 if n in (-1,9) else 1
            rise=(p.TOP[n]-z)/pairs
            num=ceil(rise/.349)
            for j in range(pairs):
                h=z+rise*j
                for x in np.linspace(u,-u,6):yield stair.point(x,run+.776,h+rise/2)
                for i in range(num):
                    y=run*(i+.5)/num
                    a=rise*(i+1)/(num*2)
                    yield stair.point(u,y,h+a)
                    yield stair.point(-u,run-y,h+rise/2+a)
                yield stair.point(u,-.442,h)
                yield stair.point(-u,-.442,h+rise)


def public_route():
    # Enter between, not through, the mullions. East stair → third-floor
    # east walk → rear service landing. Probe both side corridors separately.
    for v in np.linspace(-26.89,-8.44,81):yield .21,v,4.5
    for x in np.linspace(.21,7.79,35):yield x,-11.12,4.5
    for u in (-.26,.08,.35):
        for v in np.linspace(16.35,44.42,117):yield u,v,4.50
    for n in range(2,7):
        z=p.LEVELS[n]
        for s in p.SIDES:
            for y in np.linspace(-10.01,11.24,55):yield s*29.08,y,z
        lane=3.434 if n==2 else 6.637
        for v in np.linspace(-7.536,12.51,63):yield lane,v,z
        for x in np.linspace(lane,0,27):yield x,12.51,z
        for v in np.linspace(12.51,16.413,21):yield 0,v,z
    for n,z in p.LEVELS.items():
        if n==10:continue
        for x in np.linspace(-9.2,9.2,59):yield x,-15.694,z


def local(points):
    dx,dy,z=(points-[*p.ORIGIN,p.BASE]).T
    return np.c_[dx*p.C+dy*p.S,-dx*p.S+dy*p.C,z]


def rows(g,props,ids):
    checks=json.loads((DATA/'library.json').read_bytes())['row_checks']
    counts={}
    spans={}
    for n in range(3,7):
        rows=[]
        for i in ids:
            if props[i].get('family')!='librow' or props[i].get('storey')!=n:continue
            key=g.mesh_ids[i]
            if key not in spans:
                a=np.concatenate([k.positions for k in g.parts(i) if k.material=='bookcase'])
                spans[key]=np.ptp(a,axis=0)[[0,2,1]]
            w,d,_=spans[key]
            x,y,z=local(enu(g.offset[[i]]))[0]
            assert abs(z-p.LEVELS[n])<.001 and abs(w-.60)<.001
            assert abs(g.linear[i][0,0]-p.C)<1.e-6 and abs(g.linear[i][2,0]+p.S)<1.e-6
            assert np.allclose(np.linalg.norm(g.linear[i],axis=0),1.)
            rows.append([round(1000*a) for a in (x,y-d/2,y+d/2)])
        digest=hashlib.sha256(json.dumps(sorted(rows),separators=(',',':')).encode()).hexdigest()
        assert [len(rows),digest]==checks[str(n)],(n,len(rows),digest)
        counts[str(n)]=len(rows)
    return counts


def inspect(g,props):
    from .audit import Faces
    owners={'way/'+str(i) for i in (p.OWNER,*p.TOWERS)}
    ids=[i for i,e in enumerate(props) if e.get('osm') in owners or e.get('parent_osm') in owners]
    assert {props[i]['storey'] for i in ids if 'storey' in props[i]}==set(p.LEVELS)
    assert sum(props[i]['role']=='building' and props[i]['base_m']==p.BASE for i in ids)==3
    assert GEOM[p.OWNER].centroid.distance(Point(*p.ORIGIN))<.001
    checked=rows(g,props,ids)
    frames=[i for i in ids if not props[i].get('family')]
    query=Faces(g,frames)
    tests={}
    worst=0.
    for name,points,clearance in (
        ('flights',steps(),1.93),('passages',public_route(),1.93),
        ('atrium',[(x,y,4.50) for x in (-3.7,0.,3.7) for y in (-4.,0.,4.)],21.41),
        ('entrance',[(x,-19.742,4.5) for x in (-2.7,.71,2.983)],6.73),
        ('curved_lights',[(x,y,26.38) for x in np.linspace(-3.64,3.672,3)
                          for y in np.linspace(-4.2682,8.5382,5)],3.),
        ('head_house',[(x,y,40.80) for x in (-3.,0.,3.) for y in (-9.89,-12.2,-15.32,-20.25)],2.89),
        ('open_terraces',[(s*x,y,40.80) for s in p.SIDES for x in (6.9,8.7,10.5,12.3)
                          for y in (-18.33,-20.12,-21.93,-23.67,-24.60)],8.),
        ('high_roof',[(x,y,44.40) for x in (-3.,0.,3.) for y in (-9.89,-12.2,-15.32,-20.25)],6.),
        ('parapets',[(s*14.55,y,46.30) for s in p.SIDES for y in (-23.,-20.,-13.,-9.)],5.),
        ('gardens',[(s*u,.243,-.604) for u in range(12,27) for s in p.SIDES],29.)):
        samples=[p.enu(*v) for v in points]
        worst=max(worst,query.inspect(samples,clearance))
        tests[name]=len(samples)
    return dict(rows=checked,probes=tests,max_delta_m=round(worst,6))


def site(g,surface):
    """Ground over a garden, B1 cap or side-street slope is not visible
    on the isolated floor plans. Check the terrain and paving separately."""
    def at(samples):
        xy=np.asarray([p.enu(u,v,0)[:2] for u,v in samples])
        return surface.query(xy,['site'])-p.BASE
    garden=at([(s*u,v) for u in np.arange(11.1,27.5,1) for v in np.arange(-8.3,10.,.56) for s in p.SIDES])
    landing=at([(u,44.513) for u in np.arange(-6.5,6.7,.352)])
    assert np.max(abs(landing-4.50))<.035,landing
    approach=np.array([[u,v] for u in (-5.,.08,5.) for v in np.linspace(44.55,57.48,155)])
    up=at(approach).reshape(3,-1)
    assert np.all(np.isfinite(up)) and abs(np.diff(up)).max()<.03
    apron=at([(u,v) for u in (-33,-25,-5,0,5,25,33) for v in np.arange(-48,-45,.52)])
    assert np.isfinite(garden).all() and garden.max()<-.608,garden.max()
    assert np.all(abs(apron+.60)<.011),apron
    assert np.all(np.isneginf(at([(x,-12) for x in (-24.,-8.,0.,8.,24.)])))
    spread=[]
    for u,w in [(-48.45,2.47),(44.76,3.95)]:
        z=np.stack([at([(u+d,v) for v in np.arange(-41.,29.,.4)]) for d in (-w,0,w)])
        assert np.isfinite(z).all()
        spread.append(float(np.max(np.ptp(z,axis=0))))
    assert max(spread)<.135,spread
    tyres=[enu(g.linear[i]@np.array([x,.32-.321*np.cos(np.pi/14),-y])+g.offset[i])
           for i,node in enumerate(g.nodes) if node['extras'].get('library_apron')
           for x in (-.87,.87) for y in (-1.386,1.356)]
    assert len(tyres)==84
    pts=np.asarray(tyres)
    error=abs(pts[:,2]-surface.query(pts[:,:2],['site']))
    assert np.max(error)<.014,np.max(error)
    envelope=p.plan(3).buffer(-.05)
    trunks=0
    for i,node in enumerate(g.nodes):
        if node['extras']['role']!='trees':continue
        x,y,_=local(enu(g.offset[[i]]))[0]
        if abs(x)>48 or abs(y)>40:continue
        trunks+=1
        vertices=local(enu(np.vstack([g.world(i,t) for t in g.parts(i)])))
        assert not np.any(sh.contains_xy(envelope,*vertices[:,:2].T)),(i,x,y)
    assert trunks>=6
    return dict(nearby_trees=trunks,north_checks=up.size+len(landing),garden_checks=len(garden),wheels=len(tyres),max_wheel_m=round(float(error.max()),6),
                max_road_crossfall_m=round(max(spread),4))
