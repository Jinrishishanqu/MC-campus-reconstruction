"""Registration of YRCAD (existing condition sheets), independent of Blender.

The model origin is the centroid of the main OSM outline, not a surveyed
control point. X runs along the entrance. Heights use the first floor as 0.
"""
from dataclasses import dataclass
from math import cos,pi,radians,sin
import numpy as np
import shapely as sh
from shapely.affinity import rotate,translate
from shapely.geometry import box

OWNER=791601351
TOWERS={1032071233:1,1032071234:-1}
ANGLE=8.2
ORIGIN=(-922.4684497564,1698.1957999377)
BASE=21.
LEVELS={-1:-6.,1:0.,2:4.50,3:9.,4:13.20,5:17.40,6:21.60,7:25.80,8:30.,9:34.20,10:40.80}
TOP={**dict(zip(list(LEVELS)[:-1],list(LEVELS.values())[1:])),10:44.4}
# The south rises to a partial tenth floor. The north ends at six.
HALF=35.925
SIDES=(-1,1)
WELL=box(-5.468,-5.869,5.50,10.139)
LOBBY=box(-9.375,-21.74,9.375,-17.57)
COURTS=[box(min(s*10.91,s*27.83),-8.775,max(s*10.91,s*27.83),10.095) for s in SIDES]
CELLAR=box(-35.925,-23.55,35.925,-8.775)
# Keep changes to subgrade local. Both side corridors were previously
# independent uphill buildings several metres above the entrance.
A=radians(ANGLE)
C,S=cos(A),sin(A)


def world(p):
    return translate(rotate(p,ANGLE,origin=(0,0)),*ORIGIN)


def enu(u,v,z):
    return ORIGIN[0]+u*C-v*S,ORIGIN[1]+u*S+v*C,BASE+z


def profiles(ground):
    marks=np.arange(-72.,58.,2.)
    def road(x):
        return ground.interpolate(ground.z,*enu(np.full_like(marks,x),marks,0)[:2])
    return marks,road(-48.45),road(44.75)


def grade(x,y,height,curves):
    """Tie the two side streets to their centrelines outside the cut.

    Restoring the footprint in the 4 m DEM alone would tilt Xinmin Road
    across its width. Sample this transition after terrain interpolation.
    """
    scalar=np.isscalar(x) and np.isscalar(y)
    if scalar:
        if abs(x-ORIGIN[0])>74 or abs(y-ORIGIN[1])>83:return height
        e,n=x-ORIGIN[0],y-ORIGIN[1]
    else:
        x,y,h=np.broadcast_arrays(x,y,height)
        sel=(abs(x-ORIGIN[0])<74)&(abs(y-ORIGIN[1])<83)
        if not np.any(sel):return height
        e,n=x[sel]-ORIGIN[0],y[sel]-ORIGIN[1]
        height=h[sel]
    u,v=e*C+n*S,-e*S+n*C
    def ease(t):
        t=np.clip(t,0,1)
        return t*t*(3-2*t)
    marks,west,east=curves
    road=np.where(u<0,np.interp(v,marks,west),np.interp(v,marks,east))
    shoulder=ease((58-abs(u))/7)*ease((abs(u)-34)/5)*ease((55-abs(v+7))/13)
    height=height+(road-height)*shoulder
    # The print gives -0.60 outside the lower four steps. Transition to
    # the broad lawn south of the parked cars, not under the first tread.
    z=np.interp(v,[-53,-41,-30,-24,27],[-.60,-.60,-.65,-.21,-.21])
    garden=np.clip((13-abs(v-.6))/3,0,1)*np.clip((abs(u)-3)/6,0,1)*np.clip((36-abs(u))/6,0,1)
    z-=.58*garden
    edge=np.where(u<0,44.9,40.1)
    t=ease((edge-abs(u))/(edge-36.8))*ease((39-v)/12)*ease((v+61)/8)
    result=height+(BASE+z-height)*t
    # Grade to the hillside end of the upper bridge only. A tight falloff
    # at its west and east edges would leave a lip on the approach path.
    tie=ease((23.-abs(u))/13.)*ease((v-35.)/9.)*ease((56.-v)/6.)
    result+=(BASE+4.486+(v-44.5)*.012-result)*tie
    if scalar:return float(result)
    out=h.copy()
    out[sel]=result
    return out


@dataclass(frozen=True)
class Stair:
    x:float
    y:float
    angle:float
    w:float
    d:float
    low:int
    high:int
    swap:bool=False

    @property
    def hole(self):
        return translate(rotate(box(-self.w/2,0,self.w/2,self.d),self.angle,
                                origin=(0,0),use_radians=True),self.x,self.y)

    def point(self,x,y,z):
        c,s=cos(self.angle),sin(self.angle)
        return self.x+c*x-s*y,self.y+s*x+c*y,z


# The old prints give a pair of transverse stairs, two side stairs and a
# central stair projecting into the atrium. The intermediate flights are fit.
FRONT=[Stair(s*7.975,-10.435,-s*pi/2,2.84,5.03,-1,10,s<0) for s in SIDES]
SIDE=[Stair(s*31.175,3.575,pi,2.26,5.14,1,7,s<0) for s in SIDES]
MIDDLE=Stair(.016,10.139,pi,3.70,4.95,2,6)
STAIRS=FRONT+SIDE+[MIDDLE]
# Existing drawings show the full top flight and only the upper portion of
# the lower flight. The paper second-floor plan shows two complete flights.
ENTRANCE=[(-42.23,-41.04,-.60,-.092,4),(-39.095,-33.995,-.092,2.194,18),
          (-32.054,-26.954,2.194,4.50,18)]


def north_pier(x):
    # The two long third-floor runs leave a shorter transverse gap. Keep
    # the fitted columns on a common line through all six lower storeys.
    return 17.155 if abs(x)==28.125 else 17.775


def plan(n):
    if n==-1:return CELLAR
    if n==10:return box(-13.245,-25.695,13.245,-7.275)
    if n==9:return box(-16.995,-24.7,16.995,-8.775)
    front=box(-HALF,-21.455 if n<=2 else -25.695,HALF,-8.775)
    if n==1:front=front.union(box(-5.745,-22.695,5.745,-21.1))
    if n==2:front=front.union(box(-HALF,-26.954,HALF,-21.1))
    if n>=3:
        front=front.difference(box(-9.375,-26,9.375,-21.74 if n<=5 else -24.565))
    if n>=7:return front
    spine=box(-10.9 if n>1 else -8.145,-9.01,10.10 if n>1 else 8.145,10.34)
    north=box(-HALF,10.095,HALF,25.695)
    walk=[box(min(27.83*s,34.4*s),-8.895,max(27.83*s,34.4*s),10.215) for s in SIDES]
    return sh.union_all([front,spine,north,*walk])


def slab(n):
    holes=[]
    if 3<=n<=6:holes.append(WELL)
    if n==3:holes.append(LOBBY)
    holes.extend(s.hole for s in STAIRS if s.low<n<=s.high)
    return plan(n).difference(sh.union_all(holes))


SITE=world(box(-52,-62,50,58))
BANKS=world(sh.union_all([box(-16,36,16,56),box(35.6,-61,41,31),box(-46,-61,-35.6,31),box(-36,-51,36,-39)]))
PIT=world(CELLAR.buffer(-.12,join_style=2))

def stacks(n):
    """Rows from the repeated 600 mm outlines. Returns centre X and both ends.

    A through aisle and the non-uniform terminal pitches are deliberately
    retained. Do not mirror the fourth and sixth floors in the rear wing.
    """
    if n not in range(3,7):return
    def pair(x,count,lo,hi,step=1.5):
        for s in SIDES:
            for i in range(count):yield s*(x+i*step),lo,hi
    yield from pair(13.125,15,11.285,16.645)
    if n==3:
        yield from pair(7.125,10,19.145,24.505)
        yield from pair(22.125,9,17.595,24.505)
    elif n==4:
        for i in range(19):yield -34.125+i*1.5,19.145,24.505
        for i in range(27):yield -4.875+i*1.5,19.145,24.505
    elif n==5:yield from pair(5.625,20,19.145,24.505)
    else:
        for i in range(20):yield -34.125+i*1.5,18.195,24.505
        for i in range(24):yield -.375+i*1.5,18.195,24.505
    if n in (3,4):
        yield from pair(14.625,10,-15.685,-10.325)
        yield from pair(29.625,4,-16.909,-10.325)
    if n==3:
        yield from pair(20.625,10,-23.775,-18.415)
        yield from pair(15.182,3,-24.435,-18.415,1.8)
    if n==4:
        yield from pair(16.125,13,-23.775,-18.415)
        yield -14.625,-23.775,-18.415
