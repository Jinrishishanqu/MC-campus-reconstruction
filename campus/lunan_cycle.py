"""Inside the western boundary, from the Lunan entrance road to Shenghua.
The photo fixes the surface sequence. Width, rail sections, tree spacing
and links at both ends remain fitted. Map and model use local ENU metres.
"""
from math import atan2,ceil,cos,hypot,pi,sin
import shapely as sh
import numpy as np
from shapely.geometry import LineString,Point
from shapely.ops import substring
from layout import BORDERS,NORTH_ROADS

SOURCE='HH5651-03 / QPLAZA / BT1453 / GATES / OSM'
NOTE='中段随围墙内侧地图小路，避开阳台后退。柏油、边道和绿带据后勤照片，宽度、停放区、围栏和两端接点拟合。'
TRACE=next(g for c,i,g,p in NORTH_ROADS if i==602551072)
# Leave the existing eastern fork in the pedestrian layer. Move the central
# section slightly towards the boundary to clear the projected balconies.
TURN=TRACE.project(Point(-663.8,459.4))
LANE=substring(TRACE,0,TURN).offset_curve(-1.56,quad_segs=2)
RIDE=LineString([(-779.3,753.8),(-777.38,741.34),(-773.61,719.1),(-768.85,693.7),
                 (-766.81,687.07),*LANE.coords,(-652.1,440.45),(-633.5,422.1),(-617.8,405.11)])
ASPHALT=RIDE.buffer(1.62,quad_segs=4)
EDGE=RIDE.buffer(1.55).difference(RIDE.buffer(1.48))
PAVING=RIDE.buffer(3.03,quad_segs=4).intersection(BORDERS['LN'].buffer(-.93))
BIKES=[(-689.33,477.66,.82),(-720,524,1.0),(-749,589,1.19),(-764.94,655.73,1.43)]
PARK=sh.union_all([LineString([(x+s*5.57*cos(a),y-s*5.57*sin(a)) for s in (-1,1)])
                   .buffer(1.73,cap_style=2) for x,y,a in BIKES])
FINE=PAVING.union(PARK).buffer(.28)
assert PARK.distance(RIDE)>3 and BORDERS['LN'].covers(PARK)


def boundary():
    wall=BORDERS['LN'].exterior
    ends=[wall.project(Point(x,y)) for x,y in [(-782.2,745.9),(-627.5,408.47)]]
    assert 350<ends[1]-ends[0]<415
    return substring(wall,*ends).simplify(.4).offset_curve(.49,quad_segs=3)


def draw(ground):
    from buildings import Local
    from fixtures import place
    from geometry import Mesh
    from trees import plant
    from craft import pipe
    group='13 | 北部路网与前坪'
    m=Mesh(group,'麓南 · 西围墙内骑行道与停放区',campus='LN',role='detail',
           refs=SOURCE,basis='校方照片、校门表和步行道位置',notes=NOTE,cycle=True)
    wall=boundary()
    assert BORDERS['LN'].covers(wall)
    # Set posts at ground level individually. Break the low wall and
    # pickets at the gate throats. Rail top follows the same stations.
    pts=sh.get_coordinates(sh.segmentize(wall,3.57))
    for i,(x,y) in enumerate(pts):
        a,b=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]
        z=ground(x,y)
        k=Local(m,x,y,atan2(b,a))
        k.block(0,0,.278,.306,z-.437,z+1.91,'brick')
        k.block(0,0,.331,.347,z+1.88,z+1.971,'coping')
        if i==0:continue
        u,v=pts[i-1]
        h=ground(u,v)
        d=hypot(x-u,y-v)
        if d<.027:continue
        m.beam((u,v,h-.029),(x,y,z-.029),.242,'brick',.874)
        m.beam((u,v,h+.411),(x,y,z+.411),.279,'coping',.081)
        for offset in (.56,1.698,1.78):
            m.beam((u,v,h+offset),(x,y,z+offset),.042,'graphite')
        n=ceil(d/.176)
        for j in range(1,n):
            f=j/n
            m.block(u+(x-u)*f,v+(y-v)*f,.023,.023,h+(z-h)*f+.438,h+(z-h)*f+1.827,'graphite')
    for slot,(x,y,a) in enumerate(BIKES):
        k=Local(m,x,y,pi-a)
        for j in range(-4,5):
            u,v,_=k.xyz(j,.14,0)
            z=ground(u,v)
            # Small end loops and a horizontal parking rail. No flat
            # concrete volume across the changing elevation of a whole bay.
            pipe(k,[(j,-.542,z-.136),(j,-.542,z+.655),(j,-.486,z+.742),
                    (j,.463,z+.742),(j,.52,z+.653),(j,.52,z-.14)],.028,'inox',8)
            for t in (-.542,.52):
                k.block(j,t,.144,.147,z-.122,z+.054,'pewter')
            if j==4 or (slot+j*3)%5==0:continue
            u,v,_=k.xyz(j+.43,.279+.16*cos(j),0)
            place('LN','bike',(u,v,ground(u,v)+.011),pi-a+pi/2+.078*sin(j),.99,(slot+j)%5,cycle=True)
    protected=PARK.buffer(2.8)
    for j,d in enumerate(np.arange(15,wall.length-3,8.28)):
        p=wall.interpolate(d)
        q=RIDE.interpolate(RIDE.project(p))
        if q.distance(p)<5.45:continue
        a=atan2(q.y-p.y,q.x-p.x)
        u,v=p.x+1.292*cos(a),p.y+1.292*sin(a)
        if protected.contains(Point(u,v)) or RIDE.distance(Point(u,v))<3.845:continue
        z=ground(u,v)
        plant('LN',u,v,z,2.78+.33*sin(j),'park')
        if j%4==0:
            x,y=u-sin(a)*1.47,v+cos(a)*1.47
            place('LN','light',(x,y,ground(x,y)),a,variant=1,cycle=True)
    m.finish()
