"""TCCAD architectural underlay. Metres east/north of the C-axis rectangle."""
from dataclasses import dataclass
import json
from math import cos,sin,radians,pi,acos
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import rotate,translate
from shapely.geometry import LineString,box,Polygon

P=json.loads((Path(__file__).parents[1]/'data'/'taohua.json').read_bytes())
OWNER=P['building']
ORIGIN=(-1441.443,2346.104)
ANGLE=7.73
A=radians(ANGLE)
C,S=cos(A),sin(A)
# Preserve the local DEM terrace datum. The architectural form gives 63.50
# without a named reference frame. Applying it directly would cut a 13 m pit.
BASE=41.90
FLOOR=[z-P['outside_z'] for z in P['floor_z']]
ROOF=P['roof_z']-P['outside_z']
TOP=round(P['parapet_z']-P['outside_z'],2)
LANDING=P['platform_z']-P['outside_z']
STAIRS=(-27.,-1.8,27.)
LOUNGE_DOORS=(-2.864,2.864)
LOUNGE_WALL=-1.95
WELL=(3.32,4.72)
START=4.59
FACES=[(0.,-8.991,2.559,-9.45),(-26.10,-3.965,2.786,-4.65),(26.10,-3.965,2.786,-4.65)]
REFS=' / '.join(P['sources'])
BASIS='2025 修缮图、建筑底图和中标家具规格'
NOTE='按图布置 130 间宿舍、616 个学生床位，另有值班室。采购为 604 人位，未核实竣工变更。绝对高程及立面分色待核。'


def at(x,y,z=0):
    return (ORIGIN[0]+C*x-S*y,ORIGIN[1]+S*x+C*y,BASE+z)


def geo(shape):
    return translate(rotate(shape,ANGLE,origin=(0,0)),*ORIGIN)


def local(x,y):
    a,b=x-ORIGIN[0],y-ORIGIN[1]
    return C*a+S*b,-S*a+C*b


def road(c,i,g,p):
    """Keep both ends fixed. Ease the mapped line away from the entrance."""
    if i==1024565705 and min(local(*pt)[0] for pt in g.coords)<0:
        line=sh.segmentize(g,1.75)
        def point(x,y):
            u,v=local(x,y)
            t=min(1,max(0,(abs(u)-6)/18))
            shift=2.18*(1-t*t*(3-2*t))
            return x+S*shift,y-C*shift
        g=LineString([point(*pt) for pt in line.coords])
    return c,i,g,p


def apron():
    return geo(sh.union_all([box(-5.44,-16.60,5.44,-10.98),
        box(-29.4,-13.55,-21.5,-4.6),box(21.5,-13.55,29.4,-4.6),
        box(-29.4,-14.6,29.4,-11.41),box(-32.7,-11.64,-28.84,4.12),
        box(28.84,-11.64,32.7,4.12)]))


def terrace(z,X,Y):
    """Flatten the five stair feet. Fade towards B and the uphill shoulder."""
    mask=(abs(X-ORIGIN[0])<127)&(abs(Y-ORIGIN[1])<53)
    x,y=local(X[mask],Y[mask])
    dx=np.maximum(0,np.abs(x)-31.85)
    dy=np.maximum.reduce([0*y,y-11.2,-y-14.7])
    # The neighbouring blocks are close. Keep their central pads unchanged.
    ax=np.where((x>0)&(y>-10),6.8,17.0)
    t=np.clip(np.hypot(dx/ax,dy/13.5),0,1)
    h=z[mask]+(BASE-z[mask])*(1-t*t*(3-2*t))
    # A narrow flat apron must not compress the street's climb to B
    # into the few metres between neighbouring building footprints.
    r=np.clip((x-24)/88,0,1)
    profile=BASE+4.57*r*r*(3-2*r)+.52*np.sin(np.pi*r)**2
    w=np.clip(np.minimum.reduce([(x-20)/9,(111-x)/16,(9.-np.abs(y+15.67))/4.35]),0,1)
    z[mask]=h+(profile-h)*w*w*(3-2*w)


def landing_grade(x,y,z):
    # The east steps are only a few metres from block B. Interpolating
    # between 4 m samples alone buries their first two treads.
    scalar=np.isscalar(x) and np.isscalar(y)
    if scalar:
        if abs(x-ORIGIN[0])>44 or abs(y-ORIGIN[1])>26:return z
        u,v=local(x,y)
        t=min(1,max(0,(abs(u)-31.85)/3.3,(v-11.2)/5,(-v-14.9)/4))
    else:
        x,y,h=np.broadcast_arrays(x,y,z)
        mask=(abs(x-ORIGIN[0])<44)&(abs(y-ORIGIN[1])<26)
        if not np.any(mask):return z
        u,v=local(x[mask],y[mask])
        t=np.clip(np.maximum.reduce([(np.abs(u)-31.85)/3.3,(v-11.2)/5,(-v-14.9)/4]),0,1)
    f=t*t*(3-2*t)
    if scalar:return BASE+(z-BASE)*f
    out=h.copy()
    out[mask]=BASE+(h[mask]-BASE)*f
    return out


@dataclass(frozen=True)
class Bay:
    side:int
    grid:int
    duty:bool=False

    @property
    def x(self):return (self.grid+.5)*P['pitch']

    @property
    def y(self):return .15 if self.side==1 else -1.95

    @property
    def door(self):
        sign=1 if self.grid%2==0 or (self.side<0 and self.grid==1) else -1
        return sign*(.62 if self.side>0 and self.grid in (-7,1) else .56)

    @property
    def depth(self):
        return 7.5 if self.side<0 or self.grid in P['inset_north'] else 9.3

    @property
    def balcony(self):
        if self.side<0:return 1.5
        if self.grid==1:return 0
        return 1.8 if self.depth==7.5 else 1.5

    @property
    def count(self):
        if self.duty:return 2
        return 6 if self.side==1 and self.grid in P['deep_bays_north'] else 4

    @property
    def angle(self):return pi if self.side<0 else 0

    def point(self,u,v,z):
        return at(self.x+self.side*u,self.y+self.side*v,z)


def rooms(n):
    for side,label in [(1,'north'),(-1,'south')]:
        for i in P['wash_bays'][label]:
            if n==1 and side<0 and i in P['wash_bays']['omit_first_south']:continue
            yield Bay(side,i,n==1 and side<0 and i==P['first_duty_south'])


def arc(x,y,r,edge,count=20):
    a=acos((y-edge)/r)
    return [(x+r*sin(t),y-r*cos(t)) for t in np.linspace(-a,a,count+1)]


def shell(n=2):
    body=[box(-28.92,-3.27,28.92,9.57),box(-21.72,-9.57,21.72,2)]
    for s in (-1,1):
        body.append(box(s*23.28,-4.77,s*28.92,-3.1))
        body.append(box(s*10.68,7.53,s*25.32,11.07))
        body.append(box(s*3.48,-11.07,s*21.72,-9.33))
    if n>1:
        for x,y,r,edge in FACES:body.append(Polygon(arc(x,y,r+.12,edge)))
    return sh.union_all(body)


def stair_voids(n):
    return [box(x-WELL[0]/2,START,x+WELL[0]/2,START+WELL[1])
            for x in STAIRS if n<=6 or x!=-1.8]


def entrance_steps():
    """Inner platform to outer edge, one ring per riser."""
    for s in (-1,1):
        for j in range(6):
            r=4.166+.3*j
            outline=[(s*21.72,-4.65),(s*28.92,-4.65)]
            edge=[(s*x,-4.095-(r*r-(x-25.355)**2)**.5) for x in np.linspace(28.92,21.72,27)]
            yield s,j,Polygon(outline+edge),edge
    for j,r in enumerate([5.149,5.419,5.749]):
        width=3.6+.3*j
        edge=[(x,-7.275-(r*r-x*x)**.5) for x in np.linspace(width,-width,27)]
        outline=[(-width,-11.06),(-3.47,-11.06),(-3.47,-9.45),
                 (3.47,-9.45),(3.47,-11.06),(width,-11.06)]
        yield 0,j,Polygon(outline+edge),edge
    for j in range(3):
        v=-13.624-.30*j
        yield 0,j+3,box(-5.4,v,5.4,-11.07),[(-5.4,v),(5.4,v)]
