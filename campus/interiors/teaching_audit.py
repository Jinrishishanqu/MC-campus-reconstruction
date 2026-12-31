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
    return dict(buildings=counts,bridge_samples=total,max_delta_m=round(worst,6))


if __name__=='__main__':
    import sys
    from model import Model
    print(verify(Model(sys.argv[1])))
