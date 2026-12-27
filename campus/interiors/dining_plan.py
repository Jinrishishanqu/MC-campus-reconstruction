"""Geometric constraints for the fan-shaped dining hall. Pure metres."""
from math import cos,sin,radians
import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Polygon,Point,box
from shapely.affinity import rotate
import shapely as sh

ORIGIN=(-553.54,524.39)
ANGLE=radians(-31.74)
LEVELS=(-3.74,.47,5.15,9.78,14.42)
TOP=19.31
HALF=16.9
DEPTH=16.2
# The fan has two approximately perpendicular straight sides. Keep the
# official overall E-W and N-S dimensions. Smooth only the arc between them.
def local(e,n):
    x,y=e-ORIGIN[0],n-ORIGIN[1]
    return x*cos(ANGLE)+y*sin(ANGLE),y*cos(ANGLE)-x*sin(ANGLE)


NW=local(-587.54,571.94)
NE=local(-509.54,571.94)
SE=local(-509.54,511.54)
spine=np.array([NW,(-51.7,19.64),(-41.68,13.19),(-33.61,9.2),
                (-16.9,1.61),(-13.42,.01),(.1,-.84),(13.43,-.01),
                (16.9,1.32),(29.2,6.31),(38.74,10.42),SE])
arc=PchipInterpolator(*spine.T)
x=np.linspace(NW[0],-HALF,12)
WEST=list(zip(x,arc(x)))
x=np.linspace(HALF,SE[0],9)
EAST=list(zip(x,arc(x)))
BODY=Polygon([*WEST,(-HALF,DEPTH),(HALF,DEPTH),*EAST,NE])
GROUND=Polygon([*WEST,(-HALF,1.31),(HALF,1.31),*EAST,NE])
# The depth of the partial basement is inferred from the reported area,
# not a known outline. Its access is shared with the other levels.
STAIR_X=(-23.41,22.54)
Y=20.85
SW,SD=3.66,6.56
STAIRS=[box(x-SW/2,Y,x+SW/2,Y+SD) for x in STAIR_X]
LIFTS=[box(x-1.344,24.14,x+1.344,26.92) for x in (-19.84,19.02)]
INDOOR_AREA=12815
def basement():
    size=INDOOR_AREA-4*BODY.area
    low,high=34.,48.
    for _ in range(25):
        top=(low+high)/2
        g=BODY.intersection(box(-27,18.14,26,top))
        if g.area<size:low=top
        else:high=top
    return g

BASE=basement()
# Avoid the main aisles and lift approaches. Furniture gets a true footprint
# test in addition to row pitch, so clipped end bays stay usable.
COLUMNS=[(x,y) for x in np.arange(-43.2,43.3,7.2) for y in (8.15,16.21,28.86,37.3,45.62,53.94)
         if BODY.buffer(-.6).contains(Point(x,y)) and not (abs(x)<16 and y==16.21)]
SERVE=[(-14.175+4.05*j) for j in range(8)]


def dining_area(level):
    protected=[*STAIRS,*LIFTS,*(s.buffer(.93,join_style=2) for s in STAIRS),
               box(-25.52,19.11,-18.21,21.1),box(17.37,19.11,24.92,21.1),
               box(-21.27,22.96,-18.42,24.22),box(17.58,22.96,20.47,24.22)]
    protected.extend(box(x-.43,y-.43,x+.43,y+.43) for x,y in COLUMNS)
    protected.extend([box(-17,15.71,17,18.27),box(-1.19,17,1.19,33)])
    if level==4:
        protected.extend([box(-.36,17.9,.36,31),box(-14.61,18.11,-13.29,29.25),
                          box(13.29,18.11,14.61,29.25),box(6.34,21,10.55,26.37)])
    limit=34.55 if level==2 else 30.39
    protected.append(box(-1.19,30,1.19,limit))
    return BODY.buffer(-.61).intersection(box(-55,-1,48,limit)).difference(sh.union_all(protected))


def tables(level):
    area=dining_area(level)
    sh.prepare(area)
    # Four narrower tables per 7.2 m structural bay in the fast-service
    # hall. Preserve long aisles between columns, not between every table.
    places=[]
    cols,pitch,dy,front={1:(3,1.69,2.359,18.34),2:(4,1.346,2.02,18.28),
                         3:(3,1.76,2.481,18.43),4:(2,2.41,2.74,18.36)}[level]
    for s in (-1,1):
        for k in range(7):
            center=(k+.5)*7.2
            for i in range(cols):
                u=s*(center+(i-(cols-1)/2)*pitch)
                for j in range(-10,10):
                    v=front+dy*j+.98
                    w,r=(.686,.98) if level==4 else (.655,.927)
                    if area.contains(box(u-w,v-r,u+w,v+r)):places.append((float(u),float(v)))
    if level==2:
        # DINE2 gives an opening-day capacity of 1,500. Remove the
        # tables nearest the angled walls, leaving more clearance there.
        assert len(places)>=375
        places=sorted(places,key=lambda p:BODY.boundary.distance(Point(*p)),reverse=True)[:375]
    return places


def metrics():
    shape=rotate(GROUND,ANGLE,origin=(0,0),use_radians=True)
    bounds=np.array(shape.bounds).reshape(2,2)
    assert np.allclose(bounds[1]-bounds[0],[78,60.4])
    assert abs(BASE.area+4*BODY.area-INDOOR_AREA)<.015
    assert all(BASE.contains(p) for p in STAIRS+LIFTS)
    for level in range(1,5):
        seats=tables(level)
        w,r=(.686,.98) if level==4 else (.655,.927)
        boxes=[box(u-w,v-r,u+w,v+r) for u,v in seats]
        combined=sh.union_all(boxes)
        assert abs(combined.area-len(boxes)*4*w*r)<.001
        assert dining_area(level).contains(combined)
    print('Body, basement, upper rooms only (no external circulation)',
          np.round([BODY.area,BASE.area,4*BODY.area+BASE.area],1))
    print('Dimensions EW/NS',np.round(bounds[1]-bounds[0],3),'valid',BODY.is_valid)
    print('Table places',[(j,4*len(tables(j))) for j in range(1,5)])
    print('Stairs and lifts in all floors',[BASE.contains(p) for p in STAIRS+LIFTS])


if __name__=='__main__':metrics()
