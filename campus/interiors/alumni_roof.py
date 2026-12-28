"""Sawtooth curtain line, sunken and raised diamond roof lights of Centre B."""
from math import cos,hypot,sin
import numpy as np
import shapely as sh
from shapely.geometry import LineString,Point,Polygon,box
from . import alumni_plan as p
from .core import panel,passage,room,solid
from .museum_levels import span

BASE=22.086
RIDGE=23.664
Z=p.FOURTH


def facets():
    yield list(p.OUTER.exterior.coords),list(p.windows())
    seen=set()
    # Roof to court junction. Deduplicate short runs shared by pocket terraces.
    inner=[]
    for g in [list(p.COURT.exterior.coords),*p.terraces()]:
        for a,b in zip(g,g[1:]):
            key=tuple(sorted([a,b]))
            if key in seen or hypot(a[0]-b[0],a[1]-b[1])<.27:continue
            seen.add(key)
            inner.append((a,b))
    # The 4F office panel at each side of the main stair is unglazed.
    for a,b in inner:
        windows=[(x,y,w) for x,y,w in p.inner_windows() if LineString([a,b]).distance(Point(x,y))<.056]
        yield [a,b],windows


def walls(l):
    count=0
    for k,(coords,windows) in enumerate(facets()):
        for a,b in zip(coords,coords[1:]):
            edge=LineString([a,b])
            u,w=span(l,a,b)
            holes=[]
            for x,y,width in windows:
                q=Point(x,y)
                if edge.distance(q)>.152:continue
                c=edge.project(q)
                if c-width/2<.032 or w-c-width/2<.032:continue
                holes.append((c,width,Z+.79,Z+2.50))
                count+=1
            # The opening below each roof truss is cut in the actual wall.
            doors=[]
            if k==0:
                for sx,sy in [(-8.1,22.45),(-8.1,-22.95),(10.30,20.89),(10.30,-20.89)]:
                    q=Point(sx,sy)
                    if edge.distance(q)<.2:
                        at=edge.project(q)
                        assert .81<at<w-.81
                        doors.append((at,1.578,Z-.152,Z+2.35))
            panel(u,-.028,w+.028,0,Z-.149,BASE-.018,'bceiling',holes+doors,.192)
            for pos,d,_,_ in doors:passage(u,pos,0,Z,d,2.35,.19,leaf=None)
            if not doors:u.block(w/2,0,w+.054,.21,Z-.067,Z+.098,'bmetal')
            for x0,d,z0,z1 in holes:
                u.block(x0,0,d,.052,z0,z1,'bglass')
                for s in (-1,1):
                    u.block(x0+s*(d/2-.031),0,.062,.212,z0,z1,'bslate')
                if d>1:u.block(x0,0,.059,.166,z0,z1,'bslate')
                u.block(x0,0,d+.035,.256,z0-.023,z0+.061,'bmetal')
                u.block(x0,0,d,.197,z1-.069,z1+.014,'bslate')
                u.block(x0,0,d,.153,z1-.453,z1-.416,'bmetal')
            if k==0 or k<=len(p.COURT.exterior.coords)-1:
                pts=breaks(a,b)
                for aa,bb in zip(pts,pts[1:]):
                    va,vb=height(*aa),height(*bb)
                    l.face([(*aa,BASE-.073),(*bb,BASE-.073),(*bb,vb),(*aa,va)],'bfold')
                    l.beam((*aa,va-.013),(*bb,vb-.013),.147,'bmetal',.177)
    assert count==sum(p.TOP['window_widths_mm'].values()),count
    l.m.props['casements']=count


def height(x,y):
    # Grid intersections alternate between paired ridges and drainage valleys.
    # Gutter lines are drawn around low nodes. Pitch is fitted to the photos.
    d=p.TOP['pitch']
    a,b=p.TOP['first']
    r=abs((x-a+d)%(2*d)-d)+abs((y-b+d)%(2*d)-d)
    r=min(r,2*d-r)
    q=p.TOP['diagonal']*.5
    return BASE+(RIDGE-BASE)*max(0,min(1,(r-q)/(d-2*q)))


def breaks(a,b):
    """Split the eaves at structural grid lines and changes in the fall."""
    d=p.TOP['pitch']
    q=p.TOP['diagonal']/2
    u,v=p.TOP['first']
    tt={0.,1.}
    for x,y,o,j,m in [(a[0],b[0],u,0,0),(a[1],b[1],v,0,0),
            (sum(a),sum(b),u+v,-q,q),(a[0]-a[1],b[0]-b[1],u-v,-q,q)]:
        if abs(y-x)<1e-6:continue
        for k in range(-10,12):
            for c in (0,j,m):
                t=round((o+d*k+c-x)/(y-x),6)
                if .00001<t<.99999:tt.add(t)
    return [(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])) for t in sorted(tt)]


def folds(l):
    lights=[(i,j,x,y,p.light_hole(i,j)) for i,j,x,y in p.lights()]
    slab=p.OUTER.difference(p.COURT).difference(sh.union_all([g for *_,g in lights]))
    d=p.TOP['pitch']
    u,v=p.TOP['first']
    total=0
    for i in range(-2,8):
        for j in range(-2,6):
            x,y=u+i*d,v+j*d
            cell=slab.intersection(box(x,y,x+d,y+d))
            if cell.area<.0001:continue
            # Cut on the grid and the clipped diamonds before triangulation.
            # Avoid flat bridges between the alternating peaks and valleys.
            for tri in sh.get_parts(sh.constrained_delaunay_triangles(cell)):
                if tri.area<.000001:continue
                a=sh.orient_polygons(tri)
                points=[(x,y,height(x,y)) for x,y in list(a.exterior.coords)[:-1]]
                l.face(points,'bfold' if (i+j)%2 else 'bshade')
                l.face([(x,y,z-.159) for x,y,z in points[::-1]],'bceiling')
                total+=tri.area
            for m in range(1,8):
                # Vertical standing seams on the metal panels.
                u0=u+i*d+d*m/8
                cuts=cell.intersection(LineString([(u0,y),(u0,y+d)]))
                for line in sh.get_parts(cuts):
                    if line.length<.096:continue
                    a,b=line.coords[0],line.coords[-1]
                    l.beam((*a,height(*a)+.012),(*b,height(*b)+.012),.027,'bmetal',.034)
    assert abs(total-slab.area)<.02
    for i,j,x,y,g in lights:
        is_high=(i+j)%2
        h=RIDGE if is_high else BASE
        z=h+(.124 if is_high else .046)
        # Continuous raised curb, inset glazing, a flash and crossing mullions.
        solid(l,g.boundary.buffer(.061,join_style=2),h-.219,z+.034,'bmetal')
        solid(l,g,z-.049,z,'bglass' if is_high else 'bpane')
        for axis in (0,1):
            for offset in (-.962,0,.962):
                a=(x+offset,y-3) if axis==0 else (x-3,y+offset)
                b=(x+offset,y+3) if axis==0 else (x+3,y+offset)
                for cut in sh.get_parts(g.intersection(LineString([a,b]))):
                    if cut.length<.072:continue
                    l.beam((*cut.coords[0],z+.024),(*cut.coords[-1],z+.024),.046,'breveal',.077)
        if not is_high:
            gutter=g.buffer(.247,join_style=2).difference(g.buffer(.074,join_style=2))
            solid(l,gutter,h-.015,h+.067,'bslate')
    for shape in [p.OUTER,p.COURT]:
        pts=list(shape.exterior.coords)
        for a,b in zip(pts,pts[1:]):
            q=breaks(a,b)
            for t,r in zip(q,q[1:]):
                l.beam((*t,height(*t)+.034),(*r,height(*r)+.034),.16,'bshade',.081)
    l.m.props.update(roof_lights=len(lights),panel_area=round(total,2))


def draw(base):
    with room(base,4,'斜向外墙、庭院窗及露台',evidence=p.BASIS) as l:
        walls(l)
    with room(base,4,'折面钢屋盖与菱形天窗',evidence='屋面图与实景拟合',ceiling=True,
              notes='30 个天窗按图上网格裁切，依据排水沟和图例区分两类。具体坡度推定。') as l:
        folds(l)
