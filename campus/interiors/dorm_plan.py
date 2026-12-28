"""Measured grid, local axes and circulation of the two repaired residences.

Five and Eight have opposite north arrows on the architectural sheets.
Use the centre of the corridor as Y=0, in the direction shown on each sheet.
Dimensions are in metres. The registration fits the dated OSM footprint.
"""
from dataclasses import dataclass
from math import ceil,cos,sin,radians
from shapely.affinity import rotate,translate
from shapely.geometry import box
from shapely import union_all


@dataclass(frozen=True)
class Plan:
    number:int
    owner:int
    origin:tuple
    angle:float
    levels:int
    rise:float
    grade:float
    plinth:float
    width:float
    joint:int
    depth:float
    stair_bays:tuple

    @property
    def five(self):
        return self.number==5

    @property
    def span(self):
        return 19*self.width+.30

    def end(self,k):
        return -self.span/2+self.width*k+(.30 if k>=self.joint else 0)

    def axis(self,k):
        return self.end(k)+self.width/2

    def elevation(self,n):
        return self.plinth+(n-1)*self.rise

    def world(self,x,y,z):
        a=radians(self.angle)
        return (self.origin[0]+x*cos(a)-y*sin(a),self.origin[1]+x*sin(a)+y*cos(a),self.grade+z)

    def shell(self):
        """Registration outline before cutting stair wells and individual balconies."""
        if self.five:
            return union_all([box(-36.37,-9.52,36.37,9.52),
                              box(-37.88,-3.18,-36.2,3.17),box(-21.18,-11.79,-5.73,-8)])
        return union_all([box(-34.47,-1.16,34.47,9.18),box(-12.57,-6.27,34.47,0),
                          box(-8.97,-8.97,34.47,-6),box(-8.97,-10.17,-5.13,-8),
                          box(19.83,-10.17,23.67,-8),box(30.63,-10.17,34.47,-8)])

    def overlap(self,g,angle=None):
        r=rotate(self.shell(),self.angle if angle is None else angle,origin=(0,0))
        q=translate(r,*self.origin)
        return g.intersection(q).area/g.union(q).area

    def bays(self,n):
        # Maintenance floor plans. Do not replicate the ground floor's
        # laundry, duty room or entrance hall all the way up the building.
        for k in range(19):
            if self.five:
                if k not in (4,5,13):yield k,1
                if k not in (4,5,6,7):yield k,-1
            else:
                yield k,1
                if (9 if n==1 else 8)<=k<=14:yield k,-1

    @property
    def stairs(self):
        return [self.axis(k) for k in self.stair_bays]

    @property
    def side(self):
        return 1 if self.five else -1

    @property
    def well(self):
        return (3.33,4.72) if self.five else (3.16,5.70)

    @property
    def hall(self):
        # Centre, glazing line, edge of porch and inner landing.
        return (-13.45,-9.45,-11.67,-1.83) if self.five else (27.15,-7.65,-10.17,-3.15)

    def probes(self,level=None):
        """Inspect all flight centres, landings, the corridor and bedroom approaches."""
        w,d=self.well
        steps=ceil(self.rise/.349)
        run=d-1.57
        s=self.side
        for n in range(1,self.levels+1):
            if level is not None and n!=level:continue
            z=self.elevation(n)
            for k in range(19):
                for dx in (-1.38,0,1.38):
                    yield self.world(self.axis(k)+dx,0,z)
            for k,side in self.bays(n):
                sign=1 if k%2==0 else -1
                # Aisle turns into the middle after the bathroom door.
                # Sample both edges of a 0.60 m strip as well as its centre.
                for h in (-.3,0,.3):
                    for y,offset in ((.812,.238*self.width),(1.065,.238*self.width),
                                     (1.792,.238*self.width),(2.062,.216*self.width),
                                     (2.49,.564),(2.94,.466),(3.236,.36),(3.69,.07),
                                     (4.02,0),(4.98,0),(5.53,0),(6.54,0),(7.18,0)):
                        yield self.world(self.axis(k)+side*(sign*offset+h),side*y,z)
            if n==1:
                mid,front,edge,end=self.hall
                drop=.30 if self.five else .47
                for dx in (-.58,0,.58):
                    for j in range(3):
                        yield self.world(mid+dx,edge-.45+j*.30,(self.plinth-drop)*(j+1)/3)
                    count=2 if self.five else 3
                    for y in (edge+.18,front-.34,front,front+.37,-6.733,-5.11,end-count*.3-.07):
                        yield self.world(mid+dx,y,z-drop)
                    for j in range(count):
                        yield self.world(mid+dx,end+.30*(j+1.5-count),z-drop+drop*(j+1)/count)
                    for y in (end+.08,-1.49,-.97):
                        yield self.world(mid+dx,y,z)
                if not self.five:
                    for j in range(5):
                        yield self.world(mid+7.91,-7.425+j*.25,(z+.02)*(j+1)/5)
                    yield self.world(mid+7.91,-5.36,z+.02)
                if self.five:
                    for x in self.stairs:
                        for j in range(4):
                            yield self.world(x-.833,4.042-(j+.5)*1.362/4,z-.7+(j+1)*.175)
                        yield self.world(x-.833,4.54,z-.70)
                        for u,v in ((-.83,5.42),(-.83,6.71),(0,6.71),(0,7.48)):
                            yield self.world(x+u,v,z-.70)
                else:
                    for x in self.stairs:
                        for v in (10.312,9.854,8.612,7.431,6.151,5.361):
                            yield self.world(x-.778,-v,z-.6)
                        for j in range(4):
                            yield self.world(x-.778,-5.202+(j+.5)*1.282/4,z-.6+(j+1)*.15)
                        for v in (3.863,3.264,2.69,1.885):
                            yield self.world(x-.778,-v,z)
            else:
                # Test the actual offsets of the activity room doors instead
                # of predicting an opening in the middle of the corridor.
                mid=self.hall[0]
                for x,y in ([(-4.73,-1.95),(5.70,-1.95),(3.8,-2.68)] if self.five else
                            [(-2.74,-1.05),(5.58,-1.05)]):
                    for offset in (-.23,0,.23):
                        for a in (-.28,0,.28):
                            u,v=(a,offset) if x==3.8 else (offset,a)
                            yield self.world(mid+x+u,y+v,z)
            if n==self.levels:continue
            for x in self.stairs:
                for i in range(steps):
                    v=(i+.5)*run/steps
                    b=z+(i+1)*.5*self.rise/steps
                    yield self.world(x+w/4,s*(2.68+v),b)
                    yield self.world(x-w/4,s*(2.68+run-v),b+self.rise/2)
                yield self.world(x,s*(2.68+d-.79),z+self.rise/2)
                for direction in [-1,1]:
                    for v in (1.55,2.41):
                        yield self.world(x+direction*w/4,s*v,z)


FIVE=Plan(5,382863608,(-221.195,629.850),5.275,7,3.2,3.10,.75,3.8,11,7.95,(5,13))
EIGHT=Plan(8,383029265,(-265.800,481.572),185.233,6,3.4,5.15,.92,3.6,6,7.65,(7,15))
PLANS={p.owner:p for p in (FIVE,EIGHT)}
