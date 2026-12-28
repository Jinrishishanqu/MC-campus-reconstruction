"""Frame shared by terrain, building shells, storeys, cameras and GLB checks.

All coordinates in the drawing table are relative to the main roof centre.
The annex dimensions are projections on the rotated axes about that SAME
point. Room coordinates use the centre of the annex envelope instead.
"""
import json
from math import cos,pi,radians,sin
from pathlib import Path
from shapely.geometry import box
from shapely.affinity import translate,rotate

SPEC=json.loads((Path(__file__).resolve().parents[1]/'data'/'arenas.json').read_bytes())
MAIN,ANNEX,LINK=983556518,1253865410,1253865411
CENTRE=tuple(SPEC['main_center'])
ANGLE=radians(SPEC['annex_degrees'])
L,R,S=SPEC['annex_front']
U=(L+R)/2
V=(S+SPEC['annex_folds'][-1])/2
TOP=6.86
GROUND=.32
WIDTH=(R-L)/2
DEPTH=V-S
COURT=(-5.8,-5.9)
TRAIN=(-5.8,27.6)
WATER=.185
SEATS=SPEC['seats']


def swing(x,y):
    return cos(ANGLE)*x-sin(ANGLE)*y,sin(ANGLE)*x+cos(ANGLE)*y


def world(x,y,z,annex=False):
    if annex:x,y=swing(x+U,y+V)
    return CENTRE[0]+x,CENTRE[1]+y,z


POOL=world(0,0,0,True)[:2]


def plan(g,annex=False):
    if annex:return translate(rotate(g,ANGLE,origin=(0,0),use_radians=True),*POOL)
    return translate(g,*CENTRE)


def footprint():
    # The seven-metre east wing stops before the last roof bay.
    p=box(-WIDTH,-DEPTH,WIDTH,102.37-V)
    n=box(-21.4,102.37-V,17.4,DEPTH)
    return plan(p.union(n),True)


def basin(k):
    x,y=(COURT,TRAIN)[k]
    length,width,depth=SPEC['basins'][k]
    u,v=(length,width) if k else (width,length)
    return box(x-u/2,y-v/2,x+u/2,y+v/2)


def excavation():
    return plan(basin(0).union(basin(1)).buffer(.34,join_style=2),True)


def podium():
    length,depth=SPEC['roof']
    return plan(box(-length/2,-depth/2,length/2,depth/2))


def badminton():
    """Two banks of seven. Long axes span the narrow dimension of the hall."""
    for j in range(7):
        for sign in (-1,1):
            yield -2+sign*8.52,4.7+(j-3)*8.25


def stairs():
    # First tread, walking direction from local +Y, width, run.
    for i,(x0,y0,x1,y1) in enumerate(SPEC['stairs']):
        if i==3:
            yield *swing(x0,(y0+y1)/2),ANGLE-pi/2,y1-y0,x1-x0
        elif i==4:
            yield *swing((x0+x1)/2,y1),ANGLE+pi,x1-x0,y1-y0
        else:yield (x0+x1)/2,y0,0,x1-x0,y1-y0


# xxp3-03 and xxp4-04 show a later, lower landing behind the name wall.
# Keep this fit separate from the five sets of lines on the 2016 plan.
LANDING=5.19
RETURN=(-52.66,-35.9,pi,4.3)
SHORT=[(-45.645,-56.48,0,2.81),(-46.46,-58.92,-pi/2,3.96)]
BEDS=[(-72.15,-45.38,14.6),(-74.02,-29.95,16.6),(-75.05,-13.89,19.68)]


def flights(turn=False):
    # The 14.4 m flights contain two broad intermediate landings.
    step=((LANDING-.18)/30 if turn else (TOP-.18)/40)
    start=0
    for j,count in enumerate((10,10,10) if turn else (13,14,13)):
        yield .18+start*step,start*.3+j*1.2,count,step
        start+=count


def stair_samples():
    for x,y,a,width,run in (*stairs(),(*RETURN,11.4),*[(*s,3.) for s in SHORT]):
        runs=[(LANDING,0,10,(TOP-LANDING)/10)] if run==3 else flights(run==11.4)
        offsets=(-.375,-.125,.125,.375) if width>10 else (-.25,.25) if width>=4 or run==3 else (0,)
        for z,v,n,rise in runs:
            for axis in offsets:
                for i in range(n):
                    d=v+(i+.5)*.3
                    u=width*axis
                    yield world(x+cos(a)*u-sin(a)*d,y+sin(a)*u+cos(a)*d,z+(i+1)*rise)
