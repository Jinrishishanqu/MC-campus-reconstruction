"""Nine crossings over water or the Houhu cut. Parallel ways share a slab
where the carriageways touch. All vertical curves and widths are estimates.
"""
from dataclasses import dataclass
from math import ceil
import numpy as np
import shapely as sh
from xiao_grade import fade


@dataclass(frozen=True)
class Crossing:
    key:str
    title:str
    ids:tuple
    axis:object
    width:float
    start:float
    end:float
    crown:float

    def height(self,s):
        """Smooth approaches, flat derivative at the crown and both ends."""
        f=np.clip(s/self.axis.length,0.,1.)
        w=fade(np.minimum(f,1.-f)*2.)
        return np.where(f<.5,self.start,self.end)*(1.-w)+self.crown*w

    @property
    def lands(self):
        return ((self.axis.coords[0],self.start),(self.axis.coords[-1],self.end))

    def trace(self,lead=9):
        a=np.array(self.axis.coords)
        d=np.diff(a,axis=0)[[0,-1]]
        v=d/np.linalg.norm(d,axis=1)[:,None]
        return sh.LineString(np.vstack((a[0]-lead*v[0],a,a[-1]+lead*v[1])))

    def station(self,s,offset=0):
        a=sh.get_coordinates(sh.line_interpolate_point(self.axis,np.maximum(0.,s-.78)))
        b=sh.get_coordinates(sh.line_interpolate_point(self.axis,s+.78))
        delta=b-a
        perp=delta[:,::-1]*[-1,1]/np.linalg.norm(delta,axis=1)[:,None]
        v=sh.get_coordinates(sh.line_interpolate_point(self.axis,s))
        return np.c_[v+perp*offset,self.height(s)]


def plans(geom):
    def join(key,name,ids,width,start,end,crown):
        axis=geom[ids[0]]
        if len(ids)==2:
            # Orient both lanes alike before averaging to keep the ends open.
            other=geom[ids[1]]
            p=sh.Point(axis.coords[0])
            assert p.distance(sh.Point(other.coords[-1]))<14
            f=np.linspace(0.,1.,max(2,ceil(axis.length/4)+1))
            a=sh.get_coordinates(sh.line_interpolate_point(axis,f,normalized=True))
            b=sh.get_coordinates(sh.line_interpolate_point(other,1.-f,normalized=True))
            axis=sh.LineString((a+b)*.5).simplify(.03)
        return Crossing(key,name,ids,axis,width,start,end,crown)
    return (
        join('Zhizhi','致知桥',(382813681,),6.25,.10,.15,.36),
        join('Yourong','有容桥',(382813619,1025796099),9.4,.18,.34,.36),
        join('Duxing','笃行桥',(382807524,1026958182),10.,-1.48,-1.26,-.86),
        join('Weimei','唯美桥',(382809373,1025796095),13.,-1.56,-.94,-.75),
        join('Qiuzhen','求真桥',(382809538,),7.1,-1.35,-.53,-.12),
        join('PondWalk','清水路天桥南侧跨水桥',(382796827,),5.1,-.67,.249,.27),
        join('Yudai','玉带路跨后湖路',(1025796091,1025796093),13.6,.34,-.44,2.91),
        join('MidNorth','教学中轴北跨线桥',(835206202,),9.3,.07,.84,2.19),
        join('MidSouth','教学中轴南跨线桥',(835206205,),9.3,.84,.07,2.19))


def approaches(grid,X,Y,bridges):
    """Fit the two ends separately. The graded shoulder runs onto land.
    The river surface stays below the abutments, including at a mapped
    endpoint on the shore of the northern pond.
    """
    for span in bridges:
        a=np.asarray(span.axis.coords)
        for i,((x,y),h) in enumerate(span.lands):
            t=a[1]-a[0] if i==0 else a[-2]-a[-1]
            u,v=t/np.linalg.norm(t)
            r=span.width*.5
            mask=(abs(X-x)<36)&(abs(Y-y)<36)
            x0,y0=X[mask]-x,Y[mask]-y
            w=x0*u+y0*v
            e=abs(y0*u-x0*v)-r
            strength=fade((22+w)/15)*fade((8-w)/5)*fade((12-e)/9)
            grid[mask]+=(h-grid[mask])*strength


def substructure(grid,X,Y,bridges):
    """Keep soil below the exposed part of raised decks, with a short
    transition at each joint. Do not raise the lake or the tunnel floor.
    """
    for span in bridges:
        hit=sh.intersects_xy(span.axis.buffer(span.width/2+10),X,Y)
        p=sh.points(X[hit],Y[hit])
        u=sh.line_locate_point(span.axis,p)
        offset=sh.distance(span.axis,p)-span.width/2
        t=fade((np.minimum(u,span.axis.length-u)-3.)/10)
        top=span.height(u)-.39*t
        grid[hit]+=np.minimum(top-grid[hit],0)*t*fade((9-offset)/7)
