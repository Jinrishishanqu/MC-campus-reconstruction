"""Longitudinal grades for the two depressed roads and the raised lake decks."""
from dataclasses import dataclass
import math
import numpy as np
import shapely as sh
from shapely.geometry import LineString


@dataclass(frozen=True)
class Trench:
    name:str
    ids:str
    half:int
    points:tuple  # (south, east) on the centre median
    covers:tuple  # covered intervals. Elevated spans have their own deck
    grades:tuple  # (south, relative finished road height in metres)

    @property
    def start(self):
        return self.points[0][0]

    @property
    def end(self):
        return self.points[-1][0]

    def centre(self,z):
        return float(np.interp(z,*zip(*self.points)))

    def profile(self,z,entry,exit):
        d,h=zip(*self.grades)
        return np.interp(z,(self.start,*d,self.end),(entry,*h,exit))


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
    Trench('玉带路下穿靳江路','way/1024671591 / way/1025796089 / RUNMAP / XDCAD',7,
           ((231,-586),(264,-595),(315,-609),(349,-618)),((264,315),),
           ((247,-.90),(264,-1.04),(289,-1.15),(315,-1.02),(328,-.69))),
    Trench('后湖路下沉段','B-MUSEUM / LOWER-05 / LOWER-06 / way/785842363 / way/1026755246 / XDCAD',9,
           ((449,-359),(507,-360.5),(536,-361),(565,-362),(600,-363),(630,-363.5),
            (665,-364.5),(713,-366),(769,-368)),((507,536),(565,600),(630,665)),
           ((476,-3.40),(500,-3.83),(538,-4.31),(564,-4.28),
            (613,-4.17),(660,-4.10),(683,-4.09),(706,-3.78),(738,-3.04))),
]
OPEN=sh.union_all([t.footprint(True) for t in TUBES])
BELT=sh.union_all([t.footprint() for t in TUBES])
GATES=[(-613,82,-569,82),(-799,82,-718,82),(-708,149,-754,194),(-709,18,-760,-25)]
PASSAGES=sh.union_all([LineString([(x,-z),(u,-v)]).buffer(3.28)
                       for x,z,u,v in GATES])


def build(ground):
    from geometry import Mesh
    for t in TUBES:
        m=Mesh('17 | 校区间通道',t.name,campus='XX',role='underpass',basis='公开总图、分层高程与地图道路',
               refs=t.ids,notes='道路中线、洞口按地图。靳江路口参考双数值标记，后湖路坡向按宿舍片区地形点。挡墙、灯具与净空为推定。')
        first=ground(t.centre(t.start),-t.start)
        last=ground(t.centre(t.end),-t.end)
        def p(z,d,h=0):
            return (t.centre(z)+d,-z,t.profile(z,first,last)+h)
        w=t.half+.54
        for z in range(t.start,t.end):
            roof=t.covered(z)
            m.face([p(z,-w),p(z+1,-w),p(z+1,w),p(z,w)],'road')
            for s in (-1,1):
                a,b=p(z,w*s),p(z+1,w*s)
                u,v=[(*q[:2],max(q[2]+.04,ground(*q[:2])+.03)) for q in (a,b)]
                m.face([a,b,v,u][::s],'base')
                if not roof:
                    m.beam(u,v,.34,'tile',.19)
                    def rail(v):return (*v[:2],v[2]+1.11)
                    m.beam(rail(u),rail(v),.089,'metal')
                    if z%2==0:m.beam(u,rail(u),.082,'charcoal')
                    if z%4==0:m.beam(a,u,.071,'stone')
                m.beam(p(z,s*(w-.26),.075),p(z+1,s*(w-.26),.075),.43,'stone',.15)
                if z%8<4:m.beam(p(z,s*3.92,.035),p(z+1,s*3.92,.035),.15,'lane',.04)
                if roof and z%6==0:
                    x,y,h=p(z,s*4,4.35)
                    m.block(x,y,.56,1.43,h-.15,h+.015,'metal')
                    m.block(x,y,.47,1.26,h-.173,h-.143,'chalk')
            m.beam(p(z,0,.09),p(z+1,0,.09),.43,'tile',.19)
            if roof:
                m.face([p(z,w,4.35),p(z+1,w,4.35),p(z+1,-w,4.35),p(z,-w,4.35)],'base')
                if not t.covered(z-1) or not t.covered(z+1):
                    q=z if not t.covered(z-1) else z+1
                    top=ground(t.centre(q),-q)
                    low=p(q,0,4.32)[2]
                    assert top>low,(t.name,q,top,low)
                    m.block(t.centre(q),-q,w*2+.75,.56,low,top+.19,'tile')
                    m.block(t.centre(q),-q,w*2+.91,.68,top+.19,top+.26,'stone')
        m.finish()
