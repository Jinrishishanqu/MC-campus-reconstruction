"""Mining Building. The repair drawing's -v points out of the NORTH entrance.

Face the building from the forecourt. Drawing +u is right (west). Keep the
historic south/north and west/east JSON keys as sheet-edge labels only. The
campus transform is a rigid rotation, also used for signs, chairs and stairs.
The fitted west teaching floor is independent of stair 1's -2.080 landing.
"""
import json
from math import cos, sin, radians
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import rotate, translate
from shapely.geometry import box, LineString

D=json.loads((Path(__file__).parents[1]/'data/mining.json').read_bytes())
OWNER=218454589
ANGLE=8.93+180.
A=radians(ANGLE)
C,S=cos(A),sin(A)
# Allow a 1.3 m return at the low side door beside the mapped law building.
# Offset along the short axis only. Street centrelines remain in world space.
ORIGIN=(-1086.9-S*.55,1408.88+C*.55)
BASE=25.57
SIDE_DOOR=D['stairs'][0]
LAB=-3.24
GROUND=-.51
LOW=LAB-.28
LEVELS=(*D['stairs'][1::2],D['attic'])
EAVE,BREAK,RIDGE,HIGH,CORNER,TOP=D['roof']
X=D['long']/2+.185
Y=D['wing']/2+.185
CY=D['centre']/2+.185
CX=8.785
MAIN=sh.union_all([box(-X,-Y,X,Y),box(-CX,-CY,CX,CY)])
ATTIC=box(-CX,-CY,CX,CY)
# Last four window bays open to the lower yard. The dimension chain runs
# farther east, through two blind foundation bays. Do not furnish them.
CELLAR=box(29.015,-Y,X,Y)
FOOT=box(-7.68,-13.19,7.68,-8.55)
LIFT=box(4.94,2.91,8.26,4.89)
STAIR_1=box(-43.815,-6.99,-39.73,-2.59)
STAIR_C=box(-4.415,1.32,4.415,8.215)
STAIR_3=box(42.985,-7.015,46.215,-2.45)
# Stair 1 descends directly from the passage to the low east door.
LOW_1=box(-46.215,-7.405,-44.185,-1.08)
MONUMENT=(0.,-18.945)
APRON=box(-9.43,-26.7,9.43,-8.55)
SLOPE=(21.25,27.77)
STEP_Y=-12.73
STEP_W=4.62
STEP_N=18
STEP_MID=.98
STEP_RUN=(SLOPE[1]-SLOPE[0]-STEP_MID)/STEP_N
GATE=box(46.28,-1.71,48.445,1.71)
REFS='MINCAD / MINING26 / E5934 / E6699 / RM2048 / ZMINH / PR1214-01 / PR1214-02 / SAFETY'
NOTE=('主入口和纪念球雕像朝北。四层主楼、中央闷顶和西侧局部夹层。墙轴、楼梯及屋面依据加固图。'
      '一号东梯与电梯按维修设计展示，尚无竣工证明。地坪、夹层净高、房号落位与陈设为拟合。')


def at(u,v,h=0.):
    return ORIGIN[0]+C*u-S*v,ORIGIN[1]+S*u+C*v,BASE+h


def local(x,y):
    a,b=x-ORIGIN[0],y-ORIGIN[1]
    return a*C+b*S,b*C-a*S


def world(p):
    return translate(rotate(p,ANGLE,origin=(0,0)),*ORIGIN)


def outline(n):
    return CELLAR if n<0 else ATTIC if n==5 else MAIN


def floor(n):
    cuts=[]
    if n>=1:
        cuts.append(LIFT)
    if n>=2:
        cuts.append(STAIR_C)
    if 2<=n<=4:
        cuts.append(STAIR_1)
    if 1<=n<=4:
        cuts.append(STAIR_3)
    if n==1:
        cuts.append(LOW_1)
    return outline(n).difference(sh.union_all(cuts))


def wing(n):
    if n<0:
        return D['lower_windows']
    *xs,width=D[f'wing_{n}']
    return [(x,width) for x in [*(-v for v in reversed(xs)),*xs]]


def passage(n,side):
    """The large centre and end voids open onto stairs and lobbies."""
    name='south' if side<0 else 'north'
    j=max(n,0)
    openings=D[f'{name}_{j}']
    cols=D[f'{name}_columns_{j}']
    return openings,cols


def partitions(n,side):
    """Long wall pairs on structure sheets, then inferred light partitions
    at grid lines between *distinct* adjacent sets of doors.
    """
    if n<0:
        return [36,42.8] if side>0 else [42.8]
    if n==5:
        return [-4.6,4.6]
    if side<0:
        w=[-44.,-39.52,-8.6,8.6,19.,29.2,42.8]
        # The meeting room and lecture room both have a second door.
        w+={
            1:[-12.2,-4.6,4.6],
            2:[-36,-25.8,-4.6],
            3:[-32.6,-29.2,-22.4,-19,-15.6,-12.2,-4.6,22.4,25.8,32.6,36],
            4:[-36,-32.6,-25.8,-22.4,-19,-15.6,-12.2,-4.6,4.6,12.2,15.6,22.4,25.8,32.6,36]
        }[n]
    else:
        w=[-42.8,-39.4,-25.8,-8.6,-4.6,4.6,8.6,15.6,29.2,42.8]
        w+={
            1:[-15.6,36],
            2:[-29.2,-19,12.2,22.4,36],
            3:[-36,-32.6,-29.2,-22.4,-19,-15.6,-12.2,12.2,22.4,25.8,32.6,36,39.4],
            4:[-32.6,-29.2,-22.4,-19,-15.6,-12.2,12.2,19,22.4,25.8,32.6,36,39.4]
        }[n]
    return sorted(w)


def stair_step(j):
    # Upper grade at the first nosing. A landing interrupts the descent.
    a=SLOPE[0]+j*STEP_RUN+(STEP_MID if j>=STEP_N//2 else 0)
    return a,GROUND+(LOW-GROUND)*j/STEP_N


def grade(x,y,h):
    """An upper forecourt between the two sunken entries. Blend back to
    the terrain outside this parcel. The road and neighbouring pads stay put.
    """
    scalar=np.isscalar(x) and np.isscalar(y)
    if scalar:
        if abs(x-ORIGIN[0])>68 or abs(y-ORIGIN[1])>48:
            return h
        u,v=local(x,y)
        old=h
    else:
        x,y,old=np.broadcast_arrays(x,y,h)
        keep=(abs(x-ORIGIN[0])<68)&(abs(y-ORIGIN[1])<48)
        if not np.any(keep):
            return h
        u,v=local(x[keep],y[keep])
        h=old[keep]

    def ramp(t):
        t=np.clip(t,0.,1.)
        return t*t*(3.-2.*t)

    # Ease the north walk up to the street. Return to natural grade sooner
    # behind the building, clear of the south service road and activity centre.
    front=24.+12.*ramp((25.-abs(u))/14.)
    blend=ramp(np.minimum(np.minimum((u+51.)/5.,(57.-u)/7.),
                          np.minimum((v+front)/(front-17.),(20.-v)/11.)))
    # The side walls of the law and energy buildings flank the parcel.
    blend*=1-ramp((-u-42.)/2.)*ramp((-v-8.4)/2.8)
    blend*=1-ramp((u-48.55)/1.3)*ramp((-v-1.7)/2.7)
    upper=GROUND-.16*ramp((v+8)/16)+.16*ramp((-v-15.)/8.)
    first=ramp((-u-25.6)/18.3)
    third=ramp((u-20.65)/8.15)
    high=upper+first*(SIDE_DOOR-.19-upper)
    h0=high+third*(LOW-high)
    # Keep the land under the stair nosings, including the middle landing.
    d=u-SLOPE[0]
    run=STEP_RUN*STEP_N
    along=np.clip(d,0,run/2)+np.clip(d-run/2-STEP_MID,0,run/2)
    bed=GROUND+(LOW-GROUND)*along/run-.066*ramp(np.minimum(d,SLOPE[1]-u)/.22)
    patch=ramp((3.34-abs(v-STEP_Y))/.92)*ramp(np.minimum(u-20.,29.-u)/1.18)
    z=h+(BASE+h0+(bed-h0)*patch-h)*blend
    if scalar:
        return float(z)
    result=old.copy()
    result[keep]=z
    return result


SITE=world(box(-52,-37.,57,20))
BANKS=world(sh.union_all([box(19,-17,30,12),box(-48,-12,-37,5),
                          box(42,-10,53,3),box(-11,-17,11,-8)]))
PIT=world(sh.union_all([CELLAR.buffer(-.105,join_style=2),LOW_1.buffer(.108,join_style=2)]))
PAVING=world(sh.union_all([APRON,box(-46.32,-8.59,-41.2,-7.28),
                            box(28.13,-17.9,48.66,-7.27),box(46.46,-9.11,49.04,3.24),
                            box(48.91,-1.97,50.04,1.97),
                            box(-6.25,8.35,6.25,13.22)]))
PATHS=world(sh.union_all([
    box(-42.23,-14.93,30.1,-10.49),box(-42.23,-12.6,-39.82,-7.48),
    box(-48.99,-3.89,-46.46,11.08),box(-48.99,8.22,-6.24,11.08),
    box(6.24,8.15,42.7,10.23),
    LineString([(41.5,9.2),(47.8,7.),(47.8,2.7)]).buffer(1.12),
    LineString([(-47.8,9.7),(-51.,12.),(-55.68,14.08)]).buffer(1.42),
    LineString([(-3.5,-25.),(-3.5,-32.),(-9.25,-44.86)]).buffer(2.14),
    LineString([(0,12.3),(0,18.7),(-25.,20.),(-30.,29.05)]).buffer(1.24)
]))
