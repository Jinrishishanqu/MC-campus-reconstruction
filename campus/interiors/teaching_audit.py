"""Walk the new teaching floors in the exported triangle mesh."""
from math import ceil

import numpy as np

from . import teaching_plan as p
from .audit import Faces


def stairs(kind,j):
    levels=p.FLOORS[kind]
    z=levels[j]
    if j+1==len(levels)-1:return
    h=levels[j+1]-z
    count=ceil(h/.349)
    for x,y in p.STAIRS[kind]:
        for sign in (1,-1):
            for i in range(count):
                d=p.RUN*(i+.5)/count
                rise=(i+1)*h/(count*2)
                yield x+sign*p.STAIR_W/4,y-d if sign==1 else y-p.RUN+d,z+rise+(0 if sign==1 else h/2)
        for dx in np.linspace(-p.STAIR_W/4,p.STAIR_W/4,11):
            yield x+dx,y-p.RUN-.73,z+h/2


def aisles(kind,j):
    """Teaching wall, rear door and two routes along the teaching buildings."""
    z=p.FLOORS[kind][j]
    for bay in p.bays(kind):
        for u in bay.doors:
            for v in np.linspace(-.81,1.22,11):
                yield bay.x+bay.face*u,bay.edge+bay.face*v,z
        middle=.67 if len(bay.desk_axes())==3 else 0.
        for x in np.arange(bay.left+2.24,bay.right-2.22,.35):
            yield x,bay.edge+bay.face*(bay.depth/2+middle),z
    for x,y in p.STAIRS[kind]:
        for dx in (-1.3,1.3):yield x+dx,y+.49,z
    def along(*points):
        return p.route([(x,y,z) for x,y in points])
    if kind=='A':
        yield from along((-2.4,-403.52),(133.4,-403.52))
        yield from along((133.4,-403.52),(133.4,-417.88),(99.64,-417.88))
        for y in (-417.04,-418.72):
            yield from along((99.64,y),(152.9,y))
        if j==3:
            yield from along((60.,-403.52),(60.,-391.33))
            yield from along((37.92,-391.33),(82.51,-391.33))
        if not j:
            yield from along((58.25,-388.56),(58.25,-403.52),(61.25,-403.52),(61.25,-406.73))
        if j==2:
            yield from along((-2.4,-403.52),(-2.4,-428.3),(4.5,-428.3),(4.5,-434.87))
            yield from along((133.4,-403.52),(133.4,-431.62))
    if kind=='B':
        for x,_,y in p.AB:
            yield from along((x,y-(.32 if j==2 else 1.37)),(x,-462.06))
        yield from along((-11.,-462.06),(43.2,-462.06),(43.2,-483.11))
        yield from along((158.,-462.06),(80.,-462.06),(80.,-483.11))
        yield from along((-11.,-481.78),(158.,-481.78))
        if not j:
            yield from along((61.,-460.61),(61.,-488.55))
        if j==2:
            for x,y,_ in p.BC:yield from along((x,-481.78),(x,y+.14))
        if j+1 in p.COURT_LEVELS:
            # Interior landing checks are separate from the crossing itself.
            for a,b in p.COURTS:
                for x in (a+1.67,b-1.91):
                    yield from along((x,-462.8),(x,-481.14))
    if kind=='C':
        yield from along((-24.5,-545.06),(154.,-545.06))
        if not j:yield from along((62.,-540.26),(62.,-558.27))
        if j==2:
            for x,_,y in p.BC:yield from along((x,y-.26),(x,-545.06))
        if j==1:
            for x,y,_ in p.CD:yield from along((x,-545.06),(x,y+.36))


def stepped(hall):
    from . import fan_plan as f
    for x,y,a in hall.doors():
        for d in np.linspace(-1.28,1.87,19):
            yield x+np.sin(a)*d,y-np.cos(a)*d,f.Z
    for u in np.arange(-hall.width/2+1.37,hall.width/2-1.24,.22):
        yield hall.xyz(u,2.982,f.Z)
    for u in (-.41,0.,.41):
        for i in range(hall.count):
            d,z=hall.row(i)
            for offset in (-.412,0.,.412):yield hall.xyz(u,d+offset,z)


def south_paths():
    from . import fan_plan as f
    z=f.Z
    for x in f.LANES:
        yield from p.route([(x,-580.,z),(x,-659.66,z),(f.AXIS,-659.66,z)])
        yield from p.route([(x,-580.,f.UP),(x,-645.79,f.UP)])
    for y in f.CROSSINGS:
        for h in (z,f.UP):
            yield from p.route([(x,y,h) for x in f.LANES])
    for x,y,h in f.south_doors():
        yield from p.route([(x,-659.66,z),(x,f.RAMP_START,z),(x,f.RAMP_END,h),(x,y-.246,h)])
    yield from stairs('D',0)
    for (x,y,_),(u,v) in zip(p.CD,p.STAIRS['D']):
        yield from p.route([(x,y+.22,f.UP),(x,-580.12,f.UP),(u-1.3,-580.12,f.UP),(u-1.3,v,f.UP)],.12)
        yield from p.route([(u+1.3,v+.12,z),(u+1.3,-580.08,z),(x,-580.08,z)])
    for w in f.WINGS:
        for upper,h in enumerate((z,f.UP)):
            for outer in (False,True):
                t=f.opening(w,outer,upper)
                yield from p.route([(f.reach(w),t,h),(w.x,t,h)])
                r=f.lane(w,outer,upper)
                end=72.76 if upper and not outer and w.sign>0 else 90.-np.degrees(1.24/r)
                for theta in np.linspace(.05,end,377):yield *w.xy(theta,r),h
        for theta in w.crossovers():
            for r in np.arange(w.middle-2.6,w.outer+2.71,.096):
                yield *w.xy(theta,r),f.UP
        theta=sum(w.entrance)/2
        for d in np.arange(-.34,1.18,.11):
            yield *w.xy(theta,w.r-f.RECESS-d),f.THRESHOLD
        for i in range(f.GATE_STEPS):
            d=1.256+f.GATE_RUN*(1-(i+.5)/f.GATE_STEPS)
            h=z+(f.THRESHOLD-z)*(i+1)/f.GATE_STEPS
            yield *w.xy(theta,w.r-f.RECESS-d),h


def check_south(g,props):
    from . import fan_plan as f
    owner='way/'+str(p.OWNER['D'])
    nodes=[i for i,e in enumerate(props) if (e.get('parent_osm') or e.get('osm'))==owner]
    desks=[i for i in nodes if props[i].get('family')=='tierpair']
    assert len(desks)==sum(1 for h in f.HALLS for j in range(h.count) for _ in h.pairs(j))
    source=np.asarray([pt[:3] for h in f.HALLS for j in range(h.count) for pt in h.pairs(j)])
    from model import enu
    import shapely as sh
    actual=enu(g.offset[desks])
    nearest=sh.STRtree(sh.points(actual[:,:2])).nearest(sh.points(source[:,:2]))
    assert len(set(nearest))==len(desks)
    assert abs(actual[nearest]-source-(0,0,p.BASE)).max()<.0002
    nodes.extend(i for i,e in enumerate(props) if (e.get('parent_osm') or e.get('osm'))==
                 'way/'+str(p.OWNER['C']) and not e.get('family') and e.get('storey') in (None,2))
    # Include outside meshes in this area. An indoor floor can be
    # geometrically correct underneath a misplaced planter.
    for i,e in enumerate(props):
        if e.get('role') not in ('land','ground','trees','planting'):continue
        lo,hi=g.bounds[i]
        if lo[0]<194 and hi[0]>-47 and lo[2]<674 and hi[2]>574 and hi[1]>p.BASE+f.Z:
            nodes.append(i)
    faces=Faces(g,nodes)
    samples=0
    error=0.
    for name,points in [('廊桥',south_paths()),*((h.name,stepped(h)) for h in f.HALLS)]:
        coords=np.array(list(points))+(0,0,p.BASE)
        try:error=max(error,faces.inspect(coords,clearance=1.93))
        except AssertionError as e:raise AssertionError((name,e)) from e
        samples+=len(coords)
    return dict(floors=2,classrooms=len(f.HALLS),seats=len(desks)*2,locations=samples,
                tier_rows=sum(r.count for r in f.HALLS),radial_bridges=sum(len(w.crossovers()) for w in f.WINGS),
                max_delta_m=round(error,6))


def verify(g):
    props=[n['extras'] for n in g.nodes]
    def owner(e):return e.get('parent_osm') or e.get('osm')
    counts={}
    worst=0.
    bridges=[]
    for kind in 'ABC':
        identifier='way/'+str(p.OWNER[kind])
        items=[i for i,e in enumerate(props) if owner(e)==identifier]
        shell=[i for i in items if props[i]['role'] in ('building','fitting')]
        levels=p.FLOORS[kind]
        rooms=seats=probes=0
        for j,z in enumerate(levels[:-1]):
            floor=[i for i in items if props[i].get('storey')==j+1]
            above=[i for i in items if props[i].get('storey')==j+2 and not props[i].get('family')]
            banks=[i for i in floor if props[i].get('family')=='deskbank']
            boards=[i for i in floor if props[i].get('family')=='teachdais']
            assert len(boards)==len(p.bays(kind))
            assert len(banks)==sum(len(b.desk_rows())*len(b.desk_axes()) for b in p.bays(kind))
            rooms+=len(boards)
            seats+=2*len(banks)
            assert np.max(abs(g.offset[banks+boards,1]-p.BASE-z))<.0002
            points=[*aisles(kind,j),*stairs(kind,j)]
            world=np.asarray(points)+(0,0,p.BASE)
            probes+=len(points)
            geometry=Faces(g,shell+floor+above)
            try:
                worst=max(worst,geometry.inspect(world,clearance=1.93))
            except AssertionError as e:
                raise AssertionError((kind,j+1,e)) from e
            if j==2:bridges.extend(floor+shell)
        counts[kind]=dict(floors=len(levels)-1,classrooms=rooms,seats=seats,locations=probes)
    del geometry
    links=[i for i,e in enumerate(props) if owner(e) in ('way/1253896187','way/1253896188')
           or g.nodes[i]['name'].startswith('A–B |')]
    assert len(links)==3
    surface=Faces(g,links+[i for i in bridges if not props[i].get('family')])
    total=0
    for x,north,south in (*p.AB,*p.BC):
        z=p.BASE+p.BRIDGE
        for dx in (-.53,0,.53):
            sample=list(p.route([(x+dx,north+.86,z),(x+dx,south-.86,z)],.105))
            worst=max(worst,surface.inspect(sample,clearance=1.93))
            total+=len(sample)
    del surface
    counts['D']=check_south(g,props)
    return dict(buildings=counts,bridge_samples=total,max_delta_m=max(round(worst,6),counts['D']['max_delta_m']))


if __name__=='__main__':
    import sys
    from model import Model
    print(verify(Model(sys.argv[1])))
