"""South 8 and the Shenghua terraces, in local coordinates of lnPlace.

1C50 and 1EBE meet at u=55.58. Do not confuse the 2.34% eastbound road
with the shorter 2.8% parking aisle (5669) or their two 40.30 m marks.
"""
from math import atan2,cos,sin,pi
import numpy as np
import shapely as sh
from shapely.geometry import LineString,Polygon

X0,Y0=-306.88,498.01
ANGLE=atan2(8.66,96.33)
C,S=cos(ANGLE),sin(ANGLE)
BASE=3.93  # +0.22 m threshold = 39.15 m using the project's 35 m datum
PADS={382869894:BASE,1536430951:BASE,1536430952:BASE,1536430953:BASE}
LENGTH,AISLE=55.58,46.58
START=6.40
OFFSET=9.12
STALLS=[(x+.8*i,side) for x,n,side in
         ((9.59,6,-1),(18.79,12,-1),(32.79,12,-1),(26.13,24,1)) for i in range(n)]


def xy(u,v):
    return X0+C*u-S*v,Y0+S*u+C*v


def uv(x,y):
    return C*(x-X0)+S*(y-Y0),C*(y-Y0)-S*(x-X0)


def rect(u,v,r,s):
    return Polygon([xy(x,y) for x,y in ((u,v),(r,v),(r,s),(u,s))])


def strip(*points):
    return LineString([xy(*p) for p in points])


ROAD=strip((0,0),(LENGTH,0))
RACK=strip((START,OFFSET),(START+AISLE,OFFSET))
PAVING=sh.union_all([rect(START,OFFSET-3,START+AISLE,OFFSET+3),
                      strip((0,OFFSET),(LENGTH,OFFSET)).buffer(1.02),
                      rect(19.96,2,24.19,8.3),rect(34.8,2,38.41,8.3),
                      rect(6.77,-9.85,21.21,-1),rect(3.39,-16.22,6.86,-6.71),
                      rect(44.07,-9.39,48.76,-1)])
FINE=rect(-8,-19,102,83)
DETAIL=sh.union_all([rect(4,5,55,14),rect(3,-16,23,-7),rect(43,-12,50,-7),ROAD.buffer(3.4)])


def lane(i,g,p):
    pts=list(g.coords)
    if i==1183961763:
        # Connect the map endpoints, retaining the fork before the bend.
        pts=[pts[0],xy(0,0),xy(LENGTH,0),xy(89.74,0),xy(91.4,-.32),
             xy(92.13,-1.75),xy(91.9,-3.84),*pts[-5:]]
    elif i==1183961760:pts=[*pts[:-1],xy(LENGTH,61.1),xy(LENGTH,0)]
    elif i==153188828:pts=[*pts[:-1],xy(.06,39.7),xy(0,0)]
    else:return g,p
    return LineString(pts),dict(p,source='S58CAD / OSM')


def ease(s):
    t=np.clip(s,0,1)
    return t*t*(3-2*t)


def grade(x,y,height):
    scalar=np.isscalar(height)
    if scalar and not (-328<x<-186 and 456<y<596):return height
    if not scalar:
        hit=(x>-328)&(x<-186)&(y>456)&(y<596)
        if not hit.any():return height
        x,y=[v[hit] for v in np.broadcast_arrays(x,y)]
        h=height[hit]
    else:h=height
    u,v=uv(x,y)
    # 6FD8/6FD6 and 701A/7007. To the east the written 2.65% and
    # the two spot levels disagree. Preserve the levels, not a new crest.
    road=np.interp(u,[0,LENGTH,92],[5.30,4.,3.50])
    bikes=np.interp(u,[START,START+AISLE],[5.30,4.])
    target=road+(bikes-road)*ease((v-2.66)/3.39)
    # Hold the existing entrances above the regraded road. Return the
    # crossfall gradually rather than burying a short flight in the slope.
    back=np.clip((-v-.95)/7.39,0,1)
    target+=(5.15-target)*back
    # Beyond the bike bays the grid is broken by a short retaining edge
    # (566B). West of it the lane alongside Canteen 7 remains higher.
    terrace=bikes+(BASE-bikes)*ease((u-2.87)/4.15)
    terrace+=((5.3+.05*ease(v/36))-terrace)*ease((3.2-u)/2.93)
    terrace+=(5.2-terrace)*ease((v-78.15)/15)
    target+=(terrace-target)*ease((v-12.12)/1.81)
    # The north-south lane is lower at its foot and rises near South 2.
    north=np.interp(v,[0,55.6,77,92.9],[4.,4.10,4.13,5.2])
    mix=ease((3.9-abs(u-LENGTH))/2.35)*ease(v/5.3)
    target+=(north-target)*mix
    # Fit the low southern bend to 6FE1 / 7050, but do not apply these
    # ramp elevations to the row of rooms on its west side.
    curve=np.interp(v,[-28,0],[2.05,3.5])
    target+=(curve-target)*ease((u-75)/10)*ease((2-v)/4.1)
    south=-23-16*ease((u-74)/9)
    mix=ease((u+13)/10)*ease((118-u)/12)*ease((v-south)/10)*ease((91-v)/10)
    mix*=1-ease((u-58)/8)*ease((v-50.8)/14.7)
    mix*=1-ease((u-70)/9)*ease((-v-8)/5)*(1-ease((u-79)/7))
    h=h+(target-h)*mix
    if scalar:return float(h)
    height[hit]=h
    return height


def draw(ground):
    from geometry import Mesh
    from buildings import Local
    from fixtures import place
    from trees import plant
    m=Mesh('13 | 北部路网与前坪','麓南 · 八舍北侧非机动车停车坪',campus='LN',
           role='detail',refs='S58CAD / HH2726 / HH2726-01',dorm_stalls=len(STALLS),
           basis='总图 5669、566B、576F、5770 及停车位图层',
           notes='按图示车位分组，保留过道和缺口。2009 年报道只作护栏与树荫参考。单车数、树位和挡墙高度推测。')
    k=Local(m,X0,Y0,ANGLE)
    # The grade of each rail and of every bicycle is sampled separately.
    for i,(u,side) in enumerate(STALLS):
        u+=START
        y=OFFSET+side*2
        for s in (-1,1):
            if s<0 and i not in (0,6,18,30):continue
            a=u+.4*s
            b=y+side*.18
            z=ground(*xy(a,b))
            for j in (-1,1):k.block(a,b+j*.529,.044,.045,z-.15,z+.73,'galv')
            k.block(a,b,.046,1.096,z+.694,z+.744,'inox')
            k.block(a,y,.052,1.963,z-.064,z+.018,'ivory')
        if i%5!=2:
            pos=xy(u,y+.05*sin(i))
            place('LN','bike',(*pos,ground(*pos)+.012),ANGLE+side*pi/2+.04*sin(i),
                  .973,i%5,dorm_bikes=True)
    for u in (10.2,14.74,22.54,36.13,51.54):
        pos=xy(u,4.51)
        plant('LN',*pos,ground(*pos),2.32+.16*cos(u),'street')
    for a,b in [((7.92,15.12),(7.92,12.12)),((7.92,12.12),(43.09,12.12))]:
        for p,q in zip(np.linspace(a,b,19),np.linspace(a,b,19)[1:]):
            z0,z1=[ground(*xy(*r))+.118 for r in (p,q)]
            k.beam((*p,z0-.748),(*q,z1-.748),.236,'base',1.433)
            k.beam((*p,z0),(*q,z1),.302,'stone',.097)
            if z1>4.67:
                k.beam((*p,z0),(*p,z0+.9),.048,'galv')
                k.beam((*p,z0+.9),(*q,z1+.9),.046,'galv')
    m.finish()
