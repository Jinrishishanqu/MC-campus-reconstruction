"""Centre B. The outer grid is the origin, not the south door or the roof."""
import json
from math import cos, sin, radians
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import rotate, translate
from shapely.geometry import Polygon, box

P=json.loads((Path(__file__).parents[1]/'data'/'alumni.json').read_bytes())
OWNER=P['owner']
ORIGIN=P['centre']
ANGLE=P['angle']
A=radians(ANGLE)
C,S=cos(A),sin(A)
H=P['hall']
TOP=P['top']
FIRST,SECOND,THIRD,FOURTH=P['floor_z']
# The west pavement spot 35.000 pairs with -0.150 on the entrance detail.
# Here 35 m coincides with the outdoor datum of the master plan.
OUTSIDE=P['outside']
BASE=-OUTSIDE
FORECOURT=-.90
PIT=H['pit']
STAGE=H['stage']
DECK=P['deck']
WELL=box(2.5,-4,15.5,4)
VOID=box(-17,-11.5,-7,11.5)
FLOOR=box(-33.1,-25.1,33.1,25.1)
LOWER=box(-25,-25.12,1.1,-2.5).difference(box(-7,-15.01,1.12,-2.49))
RISER=box(-15.7,-27.86,-6.97,-25.07)
REFS=' / '.join(P['sources']+['P2-01','P6-06','XDCAD','XHHUM-01','XHCIV-01','XHSPA-01','XHTRA-02'])
BASIS='潇湘总图、B 栋施工图与馆方实景'
NOTE='地上四层。校史馆据开馆实景，校友之家按装修设计。二层标高、展墙及屋面坡度推定。地下室缺平面，未按面积猜建。'


def at(u,v,z=0.):
    return ORIGIN[0]+C*u-S*v,ORIGIN[1]+S*u+C*v,BASE+z


def local(x,y):
    x,y=x-ORIGIN[0],y-ORIGIN[1]
    return C*x+S*y,C*y-S*x


def geo(g):
    return translate(rotate(g,ANGLE,origin=(0,0)),*ORIGIN)


def boundary():
    return geo(box(-36,-28,36,28))


def pad():
    # Only the occupied apron is replaced. Continue the surrounding grade
    # underneath the ramp shoulders, not inside the sunken auditorium.
    return sh.union_all([box(-34.3,-26.1,34.5,26.1),box(-25.4,-29.7,9.31,-24.95),
                         box(33.95,-19.6,38.48,20.2)])


def terrace(z,X,Y):
    mask=(abs(X-ORIGIN[0])<65)&(abs(Y-ORIGIN[1])<59)
    x,y=local(X[mask],Y[mask])
    # Western and northern entrances are level with the platform.
    # A lower public square extends towards the bend in the eastern road.
    east=np.clip((x-29)/6,0,1)
    north=np.clip((29-y)/7,0,1)
    south=np.clip((-y-20)/5,0,1)
    turn=np.clip((x-10)/12,0,1)
    low=np.minimum(1,np.maximum(east*north,south*turn))
    near=np.maximum(np.maximum(-x-37,x-42),np.maximum(y-29,-y-30))
    blend=np.clip((10-near)/9,0,1)
    # The door below the hall has a separate drop. Do not lower the
    # entire perimeter in order to reach the accessible ramp.
    dip=np.clip((x+26)/7,0,1)*np.clip((6.8-x)/12.8,0,1)*np.clip((-y-19)/7,0,1)
    level=(BASE+FORECOURT)*low+(BASE+P['south_entry'])*dip
    z[mask]+=(level-z[mask])*blend*blend*(3-2*blend)


def landing_grade(x,y,z):
    """Meet both stair feet and both ends of the low lobby after DEM interpolation."""
    scalar=np.isscalar(x) and np.isscalar(y)
    if scalar:
        if abs(x-ORIGIN[0])>61 or abs(y-ORIGIN[1])>56:return z
        u,v=local(x,y)
        height=z
    else:
        x,y,h=np.broadcast_arrays(x,y,z)
        mask=(abs(x-ORIGIN[0])<61)&(abs(y-ORIGIN[1])<56)
        if not np.any(mask):return z
        u,v=local(x[mask],y[mask])
        height=h[mask]
    # Work at the edge of the paving, where the 4 m elevation grid
    # otherwise rounds off several risers at the south-west end of the flight.
    cap=np.clip((u-9.97)/5.40,0,1)
    ramp=np.clip((7.905-u)/14.05,0,1)*np.clip((u+25.35)/6.06,0,1)
    south=(BASE+FORECOURT)*cap+(BASE+P['south_entry'])*ramp
    edge=np.clip(np.minimum(np.minimum(u+31,42-u),np.minimum(v+36,-20-v))/5,0,1)
    height=height+(south-height)*edge*edge*(3-2*edge)
    # North of the east stairs the original walk turns west onto the high apron.
    east=np.clip(np.minimum(np.minimum(47-u,32+v),np.minimum(25-v,u-30))/5,0,1)
    height=height+(BASE+FORECOURT-height)*east*east*(3-2*east)
    if scalar:return float(height)
    out=h.copy()
    out[mask]=height
    return out


def columns(first=True):
    for x in P['x_axes']:
        for y in P['y_axes']:
            if first and (x,y)==(1,5):continue
            core=x in (-7,-17) and abs(y)==5
            small=first and (x>=1 or x==-7 and abs(y)==25)
            if x==-33 or x==33 and not first:u=np.sign(x)*32.75
            else:u=x
            v=y if abs(y)<25 else np.sign(y)*(24.8 if small else 24.75)
            yield u,v,'round' if small else 'large' if core else 'square'


def audience():
    skip=H['gap']
    for k,(x,n,y) in enumerate(H['rows']):
        for j in range(n):
            jump=skip['pitches'] if k+1==skip['row'] and j>=skip['after'] else 0
            yield k,j,x,y+(j+jump)*H['pitch'],max(PIT,-.15*k)


def lights():
    d=TOP['pitch']
    for i in range(7):
        for j in range(5):
            if [i,j] not in TOP['missing']:
                x,y=TOP['first']
                yield i,j,x+i*d,y+j*d


def folds():
    # The north and south core walls interrupt the diagonal rhythm.
    q=TOP['tooth']
    def end(s):
        return [(u,v*s) for u,v in [
            (-23,17.5+q),(-19.5,14+q),(-17.1,16.4+q),
            (-17.1,22.45 if s==1 else 22.95),(-6.9,22.45 if s==1 else 22.95),
            (-6.9,15.4+q),(-5.5,14+q),(-2,17.5+q),(1.5,14+q),
            (5,17.5+q),(8.5,14+q),(12,17.5+q),(15.5,14+q),(19,17.5+q),
            (22.5,14+q),(26,17.5+q)]]
    east=[(22.5+q+3.5*(j%2==0),17.5-j*3.5) for j in range(11)]
    west=[(3-x,y) for x,y in east]
    outer=Polygon([*end(1),*east,*end(-1)[::-1],*west[::-1]])
    inner=Polygon([(-3.45,0),(3.57,6.98),(5,5.55),(8.5,9.05),(12,5.55),
                   (13.43,6.98),(20.45,0),(13.43,-6.98),(12,-5.55),
                   (8.5,-9.05),(5,-5.55),(3.57,-6.98)])
    return outer,inner


OUTER,COURT=folds()
assert OUTER.is_valid and OUTER.contains(COURT) and COURT.contains(WELL)
# The two corner stairs connect 1F to 3F. Two new landings and the
# long wrapped central flight lead from the gallery to the roof floor.
WEST=[box(-32.02,20.5,-26.1,24.82),box(-32.02,-24.82,-26.1,-20.5)]
CORES=[box(-14.36,18.05,-7.3,22.16),box(-14.36,-22.6,-7.3,-18.49)]
CABINS=[box(-31.6,-2.08,-26.94,-.08),box(-14.4,15.02,-9.08,17.94),
        box(-16.9,-22.22,-14.5,-20.14)]

def folded_runs(hole,z0,z1,count):
    """Paired flights, going west first. Emit two treads on separate lanes."""
    x0,y0,x1,y1=hole.bounds
    run=x1-x0-2.90
    w=(y1-y0)/2-.122
    for i in range(count):
        b=z0+(z1-z0)*i/count
        t=z0+(z1-z0)*(i+1)/count
        x=x0+1.45 if i%2 else x1-1.45
        y=(y0+y1)*.5+(w+.087)*(.5 if i%2 else -.5)
        direction=1 if i%2 else -1
        yield x,y,b,t,w,run,direction,round((t-b)/.165)


def returns(floor):
    if floor==1:
        for hole in WEST:yield hole,FIRST,SECOND,4
    elif floor==2:
        for hole in WEST+CORES:yield hole,SECOND,THIRD,2
    else:
        for hole in CORES:yield hole,THIRD,FOURTH,6


def promenade(floor):
    pitch_y,pitch_w,pitch_s=0.,radians(90),radians(180)
    if floor==2:
        yield -8.75,-7.3,SECOND,pitch_y,2.35,6.03,1.65,10
        yield -8.75,.65,8.25,pitch_y,2.35,6.23,1.65,10
    else:
        a,b,c,d=P['landings']
        for y,z,t in [(-7.65,THIRD,a),(-1.90,a,b),(3.85,b,c)]:
            yield -8.76,y,z,pitch_y,2.28,4.05,t-z,12
        yield -10.05,9.53,c,pitch_w,2.39,3.96,d-c,9
        yield -15.48,7.98,d,pitch_s,2.22,3.28,FOURTH-d,9

def windows():
    """Plan centres. The missing south-west half-pair meets the washroom."""
    for s in (-1,1):
        for x in (-19.5,-5.5,8.5,22.5):
            for dx in (-1.025,1.025):
                if s==-1 and x==-19.5 and dx<0:continue
                yield x+dx,s*19.975,.50
        for y in (-14,0,14):
            for dy in (-1.025,1.025):yield 1.5+s*26.975,y+dy,.50
        yield -12.90,(22.35 if s>0 else -22.85),1.80


def inner_windows():
    for s in (-1,1):
        yield 21.475,s*1.025,1.56
        for x in (.475,16.525,7.475,9.525):yield x,s*8.025,1.56
        for x in (7.475,9.525):yield x,s*12.975,1.56


def terraces():
    for s in (-1,1):
        # The stepped edges reach the two cross corridors.
        yield [(x,s*y) for x,y in [(3.55,7),(1.5,9.05),(1.5,11.95),(3.55,14),
               (6.45,14),(8.5,11.95),(10.55,14),(13.45,14),(15.5,11.95),
               (15.5,9.05),(13.45,7)]]
        yield [(x,s*y) for x,y in [(13.45,7),(15.50,9.05),(17.55,7),(20.45,7),
                (22.5,4.95),(22.5,2.05),(20.45,0)]]
        yield [(x,s*y) for x,y in [(3.55,7),(1.5,9.05),(-.55,7),(-3.45,7),
                (-5.50,4.95),(-5.50,2.05),(-3.45,0)]]


def light_hole(i,j):
    x,y=TOP['first']
    x+=i*TOP['pitch']
    y+=j*TOP['pitch']
    r=TOP['diagonal']*.5
    g=Polygon([(x,y+r),(x+r,y),(x,y-r),(x-r,y)])
    if i==1 and j in (0,4):
        g=g.intersection(box(-18,-15.4,-6,14.9))
    return g.difference(COURT)
