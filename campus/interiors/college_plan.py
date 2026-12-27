"""Parametric fits for the three original teaching buildings of Lunan.

No local-space dimensions in this module are measured. Use one definition
for stair wells in slabs, geometry, clearance probes and room cameras.
"""
from dataclasses import dataclass
from math import cos,sin,radians,ceil,pi
import shapely as sh


@dataclass(frozen=True)
class School:
    owner:int
    angle:float
    levels:tuple
    wells:tuple
    sw:float
    run:float

    def cuts(self):
        return sh.union_all([sh.box(x-self.sw/2,min(y,y+d*self.run),x+self.sw/2,max(y,y+d*self.run))
                             for x,y,d in self.wells])

    def probes(self,origin,base):
        a=radians(self.angle)
        def point(u,v,h):
            return origin[0]+u*cos(a)-v*sin(a),origin[1]+u*sin(a)+v*cos(a),base+h
        for z,top in zip(self.levels,self.levels[1:]):
            rise=top-z
            n=ceil(rise/.349)
            length=self.run-1.57
            for x,y,d in self.wells:
                for j in range(n):
                    v=(j+.5)*length/n
                    h=(j+1)*rise/(2*n)
                    yield point(x-d*self.sw/4,y+d*v,z+h)
                    yield point(x+d*self.sw/4,y+d*(length-v),z+.5*rise+h)
                yield point(x,y+d*(self.run-.78),z+.5*rise)
                for s in (-1,1):
                    yield point(x+s*self.sw/4,y-.68*d,z)
                    yield point(x+s*self.sw/4,y-.68*d,top)


FIRST=School(382786877,4.7,(.724,4.334,7.944,11.554),
             ((-34.,6.31,-1),(34.,6.31,-1),(11.77,-20.6,-1)),3.49,6.23)
SECOND=School(382863566,6.5,(.514,4.326,8.138,11.95),((-29.,1.85,1),(29.,1.85,1)),3.65,6.41)
THIRD=School(382796820,5.44,(.438,4.41,8.382,12.354,16.326,20.298),
             ((-20.28,1.882,1),(20.28,1.882,1)),3.79,6.32)
PLANS={p.owner:p for p in (FIRST,SECOND,THIRD)}
