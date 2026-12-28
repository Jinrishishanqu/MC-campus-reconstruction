"""The southern wall defines +x. Two distinct zeroes are printed in XDCAD.

Shell dimensions come from the plan. Internal slabs, door widths, levels above
the entrances and the depth of the garage are hypotheses, in metres.
"""
import json
from math import atan, atan2, ceil, cos, hypot, pi, radians, sin
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import rotate,translate
from shapely.geometry import box,Polygon

P=json.loads((Path(__file__).parents[1]/'data'/'geoscience.json').read_bytes())
MAIN,MUSEUM,CENTRE=660915680,1029393708,1029393709
IDS=MAIN,MUSEUM,CENTRE
ORIGIN=P['placement']['origin']
ANGLE=P['placement']['degrees']
A=radians(ANGLE)
C,S=cos(A),sin(A)
BASE=P['placement']['base_m']
NORTH=round(P['floors'][1]['zero']-P['floors'][0]['zero'],3)
MID=NORTH*.5
GARAGE=-3.35
LEVELS=0.,4.15,7.88,11.61,15.34
GALLERY=NORTH,NORTH+4.38
STAIRS=((4.10,12.12),(83.38,12.12),(16.9,63.52),(64.5,63.52))
SW,SD=3.76,5.97
STEPS=29
ESCALIER=(75.67,57.20,2.67,8.78)
HALT=1.54
SOUTH,WING,WEST,CLUB=(box(*P[k]) for k in ('south','north','west','centre'))
FRONT=box(26.4,70.5,P['east_outer'][2][0],72.6)
LINKS=[box(P['bridges'][0],a,P['bridges'][1],b) for a,b in [(20.8,28.4),(46.2,53.4)]]
LOW=box(82.5,20.8,92.5,43.7)
TIP=box(88.7,0,92.5,20.8)
# The south and north faces of the entrance are recessed from the stone cladding.
EAST=Polygon([(52.8,53.4),*P['east_inner'][1:3],(92.5,43.7),(92.5,55.7),
              (90.32,55.7),(90.32,72.9),(92.5,72.9),*P['east_outer'][4:1:-1],
              (56.17,70.5),(72.2,70.5),(72.2,53.4)])
WELL=box(*P['lightwell'])
# A narrow rim on the west and a landing keep the upper gallery continuous.
VOID=box(74.2,54.3,82.8,69.6).difference(box(74.2,54.3,77.3,57.2))
CHEST=EAST.difference(VOID)
RUN=ESCALIER[3]/STEPS
UPPER_Y=ESCALIER[1]+22*RUN
LOWER_Y=UPPER_Y+HALT
BOTTOM=ESCALIER[1]+ESCALIER[3]+HALT
RISE=(GALLERY[1]-GALLERY[0])/STEPS
RAMP=box(*P['forecourt'])
SHRUBS=[Polygon(P[k]) for k in ('lower_terrace','upper_terrace')]


def point(x,y,z=0):
    return ORIGIN[0]+C*x-S*y,ORIGIN[1]+S*x+C*y,BASE+z


def local(x,y):
    u,v=x-ORIGIN[0],y-ORIGIN[1]
    return C*u+S*v,C*v-S*u


def world(shape):
    return translate(rotate(shape,ANGLE,origin=(0,0)),*ORIGIN)


def contour(vertices):
    """A signed bulge belongs to the segment STARTING at that vertex.
    The second turn here is the closing segment (negative, clockwise).
    """
    points=[]
    for v,w in zip(vertices,vertices[1:]+vertices[:1]):
        x,y=v[:2]
        points.append((x,y))
        if len(v)<3:continue
        turn=4*atan(v[2])
        u,t=w[0]-x,w[1]-y
        k=.25*(1/v[2]-v[2])
        cx,cy=x+u/2-k*t,y+t/2+k*u
        r=hypot(x-cx,y-cy)
        a=atan2(y-cy,x-cx)
        n=ceil(abs(turn)*r/.32)
        for j in range(1,n):
            b=a+turn*j/n
            points.append((cx+r*cos(b),cy+r*sin(b)))
    return Polygon(points)


CELLAR=contour(P['basement'])
BLOCK=sh.union_all([SOUTH,WING,WEST,CLUB,*LINKS,FRONT,EAST,TIP,LOW])
assert CELLAR.is_valid and EAST.is_valid and BLOCK.geom_type=='Polygon'
assert abs(BASE+35-P['floors'][0]['zero'])<.001


def stairhole(x,y):
    return box(x-SW/2,y,x+SW/2,y+SD)


def ramp_level(x):
    # Short changes of slope protect the two end transitions. The gradient
    # through the tunnel itself is unknown. The open mouth is at x=33.30.
    return np.interp(x,[9.66,11.42,31.48,33.3],[.127,-.031,GARAGE+.157,GARAGE])


def stairs(x,y,z,h):
    count=ceil(h/.349)
    for j in range(count):
        d=(SD-1.57)*(j+.5)/count
        yield point(x-SW/4,y+d,z+(j+1)*h/(count*2))
        yield point(x+SW/4,y+SD-1.57-d,z+h*.5+(j+1)*h/(count*2))
    yield point(x,y+SD-.85,z+h*.5)

def stair_run():
    x,_,w,_=ESCALIER
    for u in (x-w*.26,x,x+w*.26):
        for i in range(STEPS):
            y=BOTTOM-(i+.5)*RUN-(HALT if i>=7 else 0.)
            yield point(u,y,GALLERY[0]+(i+1)*RISE)
        yield point(u,(LOWER_Y+UPPER_Y)/2,GALLERY[0]+7*RISE)
