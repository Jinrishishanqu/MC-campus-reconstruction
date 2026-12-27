"""Longitudinal grades for the two depressed roads and the raised lake decks."""
from dataclasses import dataclass
import math
import numpy as np
import shapely as sh
from shapely.geometry import LineString
from layout import GEOM


@dataclass(frozen=True)
class Trench:
    name:str
    ids:str
    half:int
    points:tuple  # (south, east) on the centre median
    covers:tuple  # covered intervals in south metres
    level:int     # floor elevation in model metres

    @property
    def start(self):
        return self.points[0][0]

    @property
    def end(self):
        return self.points[-1][0]

    def centre(self,z):
        return float(np.interp(z,*zip(*self.points)))

    def profile(self,z,entry,exit):
        # Gently graded approach at each portal. Level through the cut-and-cover.
        a,b=self.covers[0][0],self.covers[-1][1]
        t=max(0.,(a-z)/(a-self.start),(z-b)/(self.end-b))
        return self.level+(entry-self.level if z<a else exit-self.level)*t

    def covered(self,z):
        return any(a<=z<b for a,b in self.covers)

    def footprint(self,open_only=False):
        sets=[]
        for z in range(self.start,self.end):
            if open_only and self.covered(z):continue
            x,u=self.centre(z),self.centre(z+1)
            h=self.half+.5
            sets.append(sh.Polygon([(x-h,-z),(x+h,-z),(u+h,-z-1),(u-h,-z-1)]))
        return sh.union_all(sets).simplify(.02)


TUBES=[
    Trench('玉带路下穿靳江路','way/1024671591 / way/1025796089 / RUNMAP',7,
           ((231,-586),(264,-595),(315,-609),(349,-618)),((264,315),),-5),
    Trench('后湖路下沉段','B-MUSEUM / LOWER-05 / LOWER-06 / way/785842363 / way/1026755246',9,
           ((449,-359),(507,-360.5),(536,-361),(565,-362),(600,-363),(630,-363.5),
            (665,-364.5),(713,-366),(769,-368)),((507,536),(565,600),(630,665),(680,714)),-5),
]
OPEN=sh.union_all([t.footprint(True) for t in TUBES])
BELT=sh.union_all([t.footprint() for t in TUBES])
GATES=[(-613,82,-569,82),(-799,82,-718,82),(-708,149,-754,194),(-709,18,-760,-25)]
PASSAGES=sh.union_all([LineString([(x,-z),(u,-v)]).buffer(3.28)
                       for x,z,u,v in GATES])


def build(ground):
    from geometry import Mesh
    for t in TUBES:
        m=Mesh('17 | 校区间通道',t.name,campus='XX',role='underpass',basis='地图道路与竖向推定',
               refs=t.ids,notes='道路中线和交叉层次取地图。下沉深度、开口长度、挡墙与净空为估计。')
        first=ground(t.centre(t.start),-t.start)
        last=ground(t.centre(t.end),-t.end)
        def p(z,d,h=0):
            return (t.centre(z)+d,-z,t.profile(z,first,last)+.04+h)
        w=t.half+.54
        for z in range(t.start,t.end):
            roof=t.covered(z)
            m.face([p(z,-w),p(z+1,-w),p(z+1,w),p(z,w)],'road')
            for s in (-1,1):
                a,b=p(z,w*s),p(z+1,w*s)
                u,v=[(*q[:2],ground(*q[:2])+.23) for q in (a,b)]
                m.face([a,b,v,u],'base')
                if not roof:m.beam(u,v,.32,'tile',.45)
                if z%8<4:m.beam(p(z,s*3.92,.035),p(z+1,s*3.92,.035),.15,'lane',.04)
                if roof and z%6==0:
                    m.block(*p(z,s*4)[:2],.8,.9,-.94,-.68,'chalk')
            m.beam(p(z,0,.09),p(z+1,0,.09),.43,'tile',.19)
            if roof:
                m.face([p(z,w,4.35),p(z+1,w,4.35),p(z+1,-w,4.35),p(z,-w,4.35)],'base')
                if not t.covered(z-1) or not t.covered(z+1):
                    q=z if not t.covered(z-1) else z+1
                    m.block(t.centre(q),-q,w*2+.75,.56,-.71,ground(t.centre(q),-q)+.24,'tile')
        m.finish()
