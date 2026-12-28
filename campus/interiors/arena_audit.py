"""Observe the exported meshes. Keep measurements independent of object names."""
from collections import Counter
from math import ceil,cos,sin
import numpy as np
from model import enu
from . import arena_plan as ap
from .audit import Faces


def positions(g,i,key):
    return np.concatenate([enu(g.world(i,q)) for q in g.parts(i) if q.material==key])


def chair_support(g,props,ids):
    # Check every chair, including the two ends of each long row, against
    # the physical stepped platforms in the GLB. Ignore all chair meshes.
    parts=[i for i in ids if not props[i].get('family')]
    surface=Faces(g,parts)
    test=[]
    count=Counter()
    for i in ids:
        e=props[i]
        if e.get('family')!='tier':continue
        key=e['seat_type']
        n=e['positions']
        count[key]+=n
        # Each shared row uses one rectangular hanger per seat. Take the
        # centre of its contact face from the exported mesh, never infer pitch.
        pts=next(b.positions for b in g.parts(i) if b.material=='midnight')
        feet=pts[np.abs(pts[:,1])<.0001]
        feet=np.unique(feet.round(5),axis=0)
        assert len(feet)==4*n,(i,n,len(feet))
        mid=np.mean(feet[np.argsort(feet[:,0])].reshape(-1,4,3),axis=1)
        test.extend(enu(mid@g.linear[i].T+g.offset[i]))
    delta=surface.inspect(test,clearance=1.315)
    for key,n in count.items():assert n==ap.SEATS[key],(key,n)
    return dict(seats=dict(count),contacts=len(test),max_delta_m=round(delta,6))


def aquatics(g,props,ids):
    match=lambda name:[i for i in ids if props[i].get('family')==name]
    assert len(match('startblock'))==20
    assert len(match('shuttle'))==14
    pools=[i for i in ids if props[i].get('water_depth')]
    assert len(pools)==2
    dims=[]
    c,s=cos(ap.ANGLE),sin(ap.ANGLE)
    for i in sorted(pools,key=lambda j:-props[j]['pool_length']):
        top=positions(g,i,'poolwater')
        base=positions(g,i,'poolbottom')
        xy=(top[:,:2]-ap.POOL)@np.array([[c,-s],[s,c]])
        a,b=sorted(np.ptp(xy,axis=0))
        floor=base[:,2]
        h=top[0,2]-floor[floor>floor.min()+.01].min()
        got=[b,a,h]
        assert np.allclose(got,ap.SPEC['basins'][len(dims)],atol=.0002),got
        assert np.ptp(top[:,2])<.0001
        dims.append([round(float(x),4) for x in got])
    # A transparent surface can mask a misplaced ground plane. Intersect
    # the campus surface triangles with the horizontal projection of both pools.
    from shapely import polygons,intersects
    void=ap.excavation().buffer(-.422)
    for i,e in enumerate(props):
        if e['role'] not in ('land','ground') or e['campus']!='XX':continue
        (a,b,_),(c,d,_)=g.bounds_enu(i)
        x,y,u,v=void.bounds
        if a>u or b>v or c<x or d<y:continue
        for part in g.parts(i):
            f=enu(g.world(i,part))[part.indices][:,:,:2]
            good=((f[:,:,0].max(1)>x)&(f[:,:,0].min(1)<u)&(f[:,:,1].max(1)>y)&(f[:,:,1].min(1)<v))
            if good.any():
                assert not intersects(polygons(f[good]),void).any(),('ground through pool',i,part.material)
    fixed=[i for i in ids if not props[i].get('family')]
    stairs=[]
    for j in range(19):
        for side in (-1,1):
            u=20.5+side*1.05
            v=-19.2+(j+.5)*(7.8-1.57)/19
            z=ap.GROUND+(ap.TOP-ap.GROUND)*((j+1) if side<0 else (38-j))/38
            stairs.append(ap.world(u,v,z,True))
    faces=Faces(g,fixed)
    faces.inspect(stairs,clearance=1.94)
    for family in ('startblock','shuttle'):
        # The block's pivot is the leading lip over the water. Its front
        # and rear bearing areas are 0.34 m behind the lip.
        loc=[0.,0.,-.34] if family=='startblock' else [0.,-.018,0.]
        points=enu(np.stack([g.offset[i]+g.linear[i]@loc for i in match(family)]))
        faces.inspect(points,clearance=1.96)
    return dict(basins_m=dims,blocks=20,badminton=14,stair_checks=len(stairs))

def main_stairs(g,props,ids):
    def rises(z,h):
        n=ceil(h/.349)
        for sign in (-1,1):
            for u in (-37.35,37.35):
                for leg in (-1,1):
                    for j in range(n):
                        x=u+sign*leg*4.25/4
                        y=sign*(37.1+(7.83-1.57)*(j+.5)/n)
                        t=z+h*((j+1) if leg<0 else (2*n-j))/(2*n)
                        yield ap.world(x,y,t)
    points=[*rises(ap.GROUND,ap.TOP-ap.GROUND),*rises(ap.TOP,11.438-ap.TOP)]
    surfaces=Faces(g,[i for i in ids if not props[i].get('family')])
    surfaces.inspect(points,clearance=1.92)
    return len(points)


def games(g,props,ids):
    # Test the landing transform and the quantity of active equipment.
    from .cameras import SPORT_LAYOUTS
    assert set(SPORT_LAYOUTS.values())=={'basket','volley'}
    assert sum(props[i].get('family')=='shuttle' for i in ids)==8
    assert sum(props[i].get('family')=='shotclock' and bool(props[i].get('folds')) for i in ids)==2
    deploy=[i for i in ids if props[i].get('deploy')]
    assert Counter(props[i]['deploy'] for i in deploy)==dict(basket=4,volley=4,practice=8)
    fixed=Faces(g,[i for i in ids if not props[i].get('family') and not props[i].get('folds')])
    moves=[]
    for i in deploy:
        e=props[i]
        pos=enu(g.offset[i])
        dest=pos+np.array([e['practice_dx'],e['practice_dy'],0.])
        x,y,_=dest-np.r_[ap.CENTRE,0.]
        if e['deploy']=='basket':
            assert abs(x)<.001 and min(abs(abs(y)-z) for z in (3.65,31.65))<.001
        elif e['deploy']=='volley':
            assert np.allclose(np.abs([x,y]),[10.131,12.63],atol=.0001)
        else:
            assert abs(abs(x)-39.024)<.001
            dest=dest-[0,0,.018]
            pos=pos-[0,0,.018]
        moves.extend([pos,dest])
    fixed.inspect(moves,clearance=1.96)
    return len(deploy)


def covers(g,props,ids,is_pool):
    """Project the folded upper panels only. A deck cannot hide a roof gap."""
    import shapely as sh
    z=20.64 if is_pool else 26.402
    polygons=[]
    for i in ids:
        if props[i]['role']!='fitting':continue
        for part in g.parts(i):
            if part.material not in ('toplight','sidemesh','arenafoil','arenaedge','zinc','ribs'):continue
            t=enu(g.world(i,part))[part.indices]
            t=t[t[:,:,2].min(1)>z]
            if len(t):
                q=sh.polygons(t[:,:,:2])
                polygons.extend(q[sh.area(q)>.00004])
    if is_pool:
        v=ap.SPEC['annex_folds'][0]-ap.V
        outline=ap.plan(sh.box(-21.4,v,17.4,ap.DEPTH),True)
    else:outline=ap.podium()
    remaining=outline.buffer(-.025).difference(sh.union_all(polygons,grid_size=.0003))
    assert remaining.area<.1,('uncovered roof area',remaining.area,remaining.bounds)
    return round(outline.area,2)


def outdoor_paths():
    """Sample both public approaches, including the inside edge of the arc."""
    def run(a,b,z,annex=False):
        n=int(np.ceil(np.linalg.norm(np.subtract(a,b))/.135))+1
        for x,y in np.linspace(a,b,n):yield ap.world(x,y,z,annex)
    for x in (-39.4,32.8):
        yield from run((x,-60.34),(x,-53.24),ap.TOP)
    yield from run((-51.9,-47.65),(-51.9,-58.64),ap.LANDING)
    yield from run((-51.9,-58.64),(-46.53,-58.64),ap.LANDING)
    yield from run((-43.41,-58.64),(-39.4,-58.64),ap.TOP)
    yield from run((-51.93,-8.962),(-51.93,.64),ap.TOP)
    x,y,r,theta=ap.SPEC['link_arc']
    R=r+2.018
    yield from run((-51.93,.64),(x+R,y),ap.TOP)
    for t in np.linspace(0,np.radians(theta),121):
        yield ap.world(x+R*cos(t),y+R*sin(t),ap.TOP)
    a,b=x+R*cos(t),y+R*sin(t)
    yield from run((a,b),ap.swing(-69.52,32.8),ap.TOP)
    yield from run(ap.swing(-69.52,32.8),ap.swing(ap.U+4.07,32.8),ap.TOP)
    yield from run((4.07,-ap.DEPTH-7.21),(4.07,-32.7),ap.TOP,True)
    yield from run((4.07,-32.7),(-2.91,-32.7),ap.TOP,True)
    yield from run((-2.91,-32.7),(-2.91,-27.27),ap.TOP,True)
    yield from run((-2.91,-27.086),(-2.91,-25.78),ap.TOP+.09,True)


def inspect(g,props):
    def owned(key):
        return [i for i,e in enumerate(props) if e.get('parent_osm',e.get('osm'))=='way/'+str(key)]
    main=owned(ap.MAIN)
    pool=owned(ap.ANNEX)
    deck=owned(ap.LINK)
    result=chair_support(g,props,main+pool)
    assert result['seats']==ap.SEATS
    result.update(aquatics(g,props,pool))
    result['main_treads']=main_stairs(g,props,main)
    result['moving_kits']=games(g,props,main)
    result['roof_m2']=[covers(g,props,main,False),covers(g,props,pool,True)]
    stairs=list(ap.stair_samples())
    combined=[i for i in [*deck,*pool,*main] if not props[i].get('family')]
    faces=Faces(g,combined)
    faces.inspect(stairs,clearance=1.92)
    result['outside_treads']=len(stairs)
    route=list(outdoor_paths())
    faces.inspect(route,clearance=1.92)
    result['gallery_probes']=len(route)
    return result
