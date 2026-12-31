"""D block. Shared geometry for the teaching rooms, route checks and MC.

T46 shows three zones: axial rooms with aisles on both sides, two inner
fans and two outer fans. Fit tier runs between the observed roof notches.
The seating layout, internal steps and gallery heights are reconstructions.
"""
from dataclasses import dataclass
from math import radians, degrees, sin, cos, floor, pi
from shapely.geometry import box

from fan import WINGS, Wing
from . import teaching_plan as tp

Z,UP,_=tp.FLOORS['D']
THRESHOLD=1.248
AXIS=61.9
LANES=(47.45,76.35)
CROSSINGS=(-594.53,-617.1,-638.35)
BAYS=((-583.27,16.72,11.7),(-606,17.1,13.6),(-628,16.7,11.54),
      (-649.06,17.6,9.28),(-665.81,12.33,6.8))
NOTES=('T46 看内外弧带、各排教室和交通空间，P7-05 核对屋面分段、院落及入口。'
       '楼梯、门位、层高、阶梯教室分隔、坡度、座椅和标识为模型推定。')
PITCH=1.19
STEP=.165
FRONT=3.96
AISLE=4.88
RECESS=13.65
GATE_RUN=3.03
GATE_STEPS=7
# The southern promenade reaches +0.099 m at the start of the Zhizhi
# section. Fit the rise within the last lobby bay, clear of the cross-aisle.
RAMP_START,RAMP_END=-660.06,-667.80
SOUTH_Y=-672.025
SOUTH_Z=.099-tp.BASE
SOUTH_BAYS=(55.12,61.8,68.49)
FOYER=box(44.09,-672.32,79.71,RAMP_START)
EAST_GARDEN=((103.,-591.),(105.,-581.5))


def south_doors():
    for x in SOUTH_BAYS:
        for offset in (-1.105,1.105):
            yield x+offset,SOUTH_Y,SOUTH_Z


def slope(y):
    return Z+(SOUTH_Z-Z)*max(0.,min(1.,(y-RAMP_START)/(RAMP_END-RAMP_START)))


def reach(w):
    return LANES[1] if w.sign>0 else LANES[0]


def lane(w,outer,up):
    r0,r1=w.band(outer)
    if up and not outer:return r1-2.53
    return r0+2.62


def opening(w,outer,up):
    return w.y-lane(w,outer,up)


def gallery_edges():
    """Both inner edges open at the three cross halls. The outer edges
    open independently where each wing meets the elevated promenade."""
    for w in WINGS:
        for side in (-1,1):
            if side==w.sign:
                gaps=[(opening(w,outer,True),1.827) for outer in (False,True)]
            else:
                gaps=[(y,1.6) for y in CROSSINGS]
            x=reach(w)+side*3.10
            start=-591.54
            for centre,d in sorted(gaps,reverse=True):
                yield (x,start,UP),(x,centre+d,UP)
                start=centre-d
            yield (x,start,UP),(x,-646.34,UP)


def outside(w):
    angle=sum(w.entrance)/2
    return *w.xy(angle,w.r-RECESS),radians(w.sign*angle)


@dataclass(frozen=True)
class Room:
    name:str
    front:tuple
    width:float
    depth:float
    height:float
    wing:Wing=None
    theta:float=0.
    radius:float=0.

    @property
    def count(self):
        return floor((self.depth-FRONT-1.04)/PITCH)

    def half(self,d):
        return self.width/2*(1+d/self.radius) if self.wing else self.width/2

    def pose(self,u,d):
        if self.wing:
            t=self.theta+self.wing.sign*degrees(u/(self.radius+d))
            return *self.wing.xy(t,self.radius+d),radians(self.wing.sign*t)
        return self.front[0]+u,self.front[1]-d,0.

    def xyz(self,u,d,z):
        return *self.pose(u,d)[:2],z

    def shape(self,a,b,inset=0):
        if self.wing:
            half=degrees((self.half(0)-inset)/self.radius)
            return self.wing.shape(self.radius+a,self.radius+b,self.theta-half,self.theta+half)
        x,y=self.front
        w=self.half(0)-inset
        return box(x-w,y-b,x+w,y-a)

    def doors(self):
        for side in (-1,1):
            yield self.pose(side*(self.width/2-1.51),0)

    def row(self,i):
        return FRONT+(i+.5)*PITCH,Z+(i+1)*STEP

    def pairs(self,i):
        d,z=self.row(i)
        for j in range(floor((self.half(d-.48)-1.86)/1.5)):
            for side in (-1,1):
                u=side*(1.54+1.5*j)
                x,y,a=self.pose(u,d)
                yield x,y,z,a


def rooms():
    # Longitudinal corridors serve the central bank through transverse lobbies.
    for j,(y,d,h) in enumerate(BAYS[1:4]):
        yield Room('中轴 '+str(j+1),(AXIS,y+d/2-.15),21.71,d-.32,h-.86)
    for w in WINGS:
        for outer in (False,True):
            r0,r1=w.band(outer)
            front=r0+AISLE
            height=7.19 if outer else 10.36
            name=w.label+('外' if outer else '内')
            # The straight tail on the west is long enough for two smaller bays.
            if w.sign<0:
                for j in range(2):
                    yield Room(name+'直段 '+str(j+1),(19.35+11.35*j,w.y-front),11.21,
                               r1-front-.87,height)
            elif outer:
                yield Room(name+'直段',(92.36,w.y-front),11.54,r1-front-.88,height)
            if outer:
                cuts=[(0.,0.),*w.cuts,(90.,90.)]
                sections=[(b+.49,c-.49) for (_,b),(c,_) in zip(cuts,cuts[1:])
                          if radians(c-b)*front>10.75]
            elif w.sign>0:sections=[(3.1,26.45),(26.68,50.23),(50.46,74.02)]
            else:sections=[(1.,43.),(43.38,88.63)]
            for j,(a,b) in enumerate(sections):
                theta=(a+b)/2
                yield Room(name+'弧段 '+str(j+1),w.xy(theta,front),radians(b-a)*front,r1-front-.86,
                           height,w,theta,front)


HALLS=tuple(rooms())
