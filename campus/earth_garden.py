"""Perforated tree beds, low curbs, trunk stakes and courtyard seating."""
from math import cos,pi,sin
import numpy as np
import shapely as sh
from shapely.geometry import box

import earth_site as site
from trees import plant
from interiors import earth_plan as g
from interiors.core import solid
from fixtures import place
from geometry import ring


def relief(l,shape,b,t,finish,cap=None):
    # The footprint may run across the ramp between the two wings.
    # Work in absolute terrain height, then move the parent only once.
    start=len(l.m.v)
    solid(l,sh.segmentize(shape,.641),b,t,finish,cap)
    pts=np.array(l.m.v[start:],float)
    pts[:,2]+=site.proposed(*g.local(*pts[:,:2].T))-g.BASE
    l.m.v[start:]=pts.tolist()


def tree(l,u,v,r,stakes=True,soil=.156):
    x,y=g.point(u,v)[:2]
    b=site.proposed(u,v)-g.BASE+soil
    plant('XX',x,y,g.BASE+b-.046,r,'park')
    if stakes:
        for a in (0,pi*2/3,pi*4/3):
            l.beam((u+cos(a)*.95,v+sin(a)*.95,b-.062),
                   (u+cos(a)*.054,v+sin(a)*.054,b+1.42),.059,'wood')
            l.block(u+.042*cos(a),v+.042*sin(a),.177,.165,b+1.28,b+1.39,'lemon')


def court(l):
    # JJWP1107-01. A narrow transverse walk between each pair of beds.
    beds=[*g.SHRUBS]
    beds.extend(box(a,24.2,b,31.637) for a,b in ((50.81,63.57),(65.39,79.75)))
    beds.extend(box(a,40.983,b,43.022) for a,b in ((52.1,62.48),(64.64,80.42)))
    for slot in beds:
        relief(l,slot,-.137,.158,'earthshade','silt')
        relief(l,ring(slot,.194),-.024,.241,'granito')
    for j,x in enumerate((15.36,20.79,27.39,32.04,39.86,44.64,52.68,57.31,62.21,67.26,72.43,77.03)):
        tree(l,x,25.2 if x<34 else 30.24,2.34+.48*cos(j*2.4))
        y=49.682 if x<36 else 45.97 if x<51 else 42.038
        tree(l,x+.744,y,2.31+.516*sin(j*2.1))
    for x in (43.46,52.86,68.41):
        for v in [32.294,40.404]:
            if x<45 and v>36:continue
            z=site.proposed(x,v)
            place('XX','bench',(g.point(x,v)[0],g.point(x,v)[1],z),g.A+(pi if v<36 else 0),.893)
    # Inlaid borders along the axis leading to the one-storey hall.
    for y in (34.98,37.31,39.64):
        relief(l,box(36.36,y-.057,82.11,y+.057),-.024,.011,'framegrey')
    for x in np.arange(38.4,82.06,3.093):
        relief(l,box(x-.05,34.98,x+.05,39.64),-.017,.009,'limestonegrey')
    for x,y in [(3.7,72.7),(13.2,72.8),(18.9,72.9),(23.9,72.9),(26.3,77.65),
                (30.4,77.53),(35.8,87.9),(8.6,89.1),(15.2,89.4),(23.7,89.8),
                (46.1,86.6),(54.2,94.8),(68.7,92.4),(76.9,92.2),(85.8,92.6)]:
        tree(l,x,y,2.11+.53*cos(x),False,.024)
    for v in [18.12,31.74,40.64,54.7,68.67]:
        tree(l,-3.13,v,3.13+.52*sin(v),False,.021)
    for x in [4.42,29.87,36.68,55.83,62.48,73.67,80.82,88.91]:
        tree(l,x,-5.76,2.96+.61*sin(x),False,.083)
