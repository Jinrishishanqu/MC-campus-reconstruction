"""Centre lines through the physical model, in east, north and metres above pad.

Reuse complete runs between intersections. Each leg includes its first point
so a viewer can enter there while the rest of the campus is still loading.
"""
from math import ceil, degrees, dist, radians

from . import teaching_plan as p, fan_plan as f
from .teaching_index import classrooms


def flight(wing,core,low):
    x,y=p.STAIRS[wing][core]
    a,b=p.FLOORS[wing][low-1:low+1]
    turn=y-p.RUN-p.LANDING/2
    w=p.STAIR_W/4
    return [(x+w,y+.8,a),(x+w,turn,(a+b)/2),(x-w,turn,(a+b)/2),(x-w,y+.8,b)]


class Route:
    def __init__(self):
        self.end=(67.9,-374.,0.)
        self.legs=[]

    def go(self,label,*points):
        path=[self.end]
        for point in points:
            if dist(point,path[-1])>.001:path.append(point)
        if len(path)>1:
            self.legs.append((label,tuple(path)))
            self.end=path[-1]

    def along(self,label,*nodes):
        self.go(label,*[(x,y,self.end[2]) for x,y in nodes])

    def change(self,wing,core,source,target,lane):
        direction=1 if source<=target else -1
        for n in range(source,target,direction):
            k=n+direction
            pts=flight(wing,core,min(n,k))[::direction]
            self.go(f'{wing} 座 · 从 {n} 层到 {k} 层',(pts[0][0],lane,pts[0][2]),*pts,
                    (pts[-1][0],lane,pts[-1][2]))


def ordinary(r,room):
    """Enter from the rear door, turn to face the board from the back aisle."""
    k=room.wing
    b=p.bays(k)[room.number-1]
    x=b.x+b.face*b.doors[1]
    if k=='A' and room.number>=16:
        u,y=(-2.4,-422.05) if room.number==19 else (133.4,-417.88)
        r.along('A 座 · 南侧廊道',(u,-403.52),(u,y))
    if k=='B' and room.number>=7:
        u=p.BC[int(x>61)][0]
        r.along('B 座 · 沿庭院到南廊',(u,-462.06),(u,-481.78))
    r.along(k+' 座 · 教室后门',(x,r.end[1]),(x,b.edge+.66*b.face))
    r.go(f'进入 {room.number:02} 号开间',room.back)


def lecture(r,room,side):
    h=f.HALLS[room.number-1]
    lane=f.LANES[side]
    if h.name.startswith('中轴'):
        u=h.width/2-1.51
        v=h.front[1]+2.18
        r.along('D 座 · 中轴横廊',(lane,v),(h.front[0]+u,v))
    else:
        w=next(w for w in f.WINGS if w.label==h.name[0])
        outer='外' in h.name
        y=f.opening(w,outer,False)
        u=-w.sign*(h.width/2-1.51)
        r.along('D 座 · '+w.label+'通廊',(lane,y))
        if h.wing:
            radius=f.lane(w,outer,False)
            angle=h.theta+w.sign*degrees(u/h.radius)
            n=ceil(radius*radians(angle)/1.5)
            r.along(h.name[:2]+'弧廊',*[w.xy(angle*i/n,radius) for i in range(n+1)])
        else:
            r.along(w.label+'翼直廊',(h.front[0]+u,y))
    r.go(h.name+' · 由侧门到讲台',h.xyz(u,0,f.Z),h.xyz(u,2.99,f.Z),room.front)
    r.go('沿阶梯到后排',room.middle,room.back)


def journey(room=None):
    """With no classroom selected, follow the central axis to Zhizhi bridge."""
    k,n=(room.wing,room.floor) if room else ('D',1)
    east=True if not room else room.back[0]>=61.
    side=int(east)
    r=Route()
    r.go('A 座北门 · 进入门厅',(58.25,-385.,0.),(58.25,-403.52,p.FLOORS['A'][0]))
    r.change('A',1+side,1,n if k=='A' else 3,-403.52)
    if k!='A':
        if not east:r.along('A 座 · 西廊',(-2.4,-403.52),(-2.4,-428.3))
        x=p.AB[side][0]
        r.along('A–B · 三层连廊',(x,r.end[1]),(x,-462.06))
    if k=='B':r.change('B',1+side,3,n,-462.06)
    if k in 'CD':
        x=p.BC[side][0]
        r.along('B 座 · 从庭院到南廊',(x,-462.06),(x,-481.78))
        r.along('B–C · 玻璃桁架桥',(x,-545.06))
        r.change('C',1+side,3,n if k=='C' else 2,-545.06)
    if k=='D':
        x=p.CD[side][0]
        r.along('C–D · 二层连廊',(x,-545.06),(x,-580.08))
        r.change('D',side,2,1,-580.08)
        r.along('D 座 · 北厅',(f.LANES[side],-580.08))
        if room:
            lecture(r,room,side)
        else:
            r.along('D 座 · 沿中轴到南厅',(f.LANES[side],-659.60),(62.91,-659.60))
            r.go('出南门 · 致知桥',(62.91,f.RAMP_START,f.Z),(62.91,f.RAMP_END,f.SOUTH_Z),
                 (62.91,-677.,f.SOUTH_Z))
    else:
        ordinary(r,room)
    return r.legs


def point(pt):
    x,y,h=pt
    return [round(x,4),round(y,4),round(h+p.BASE,4)]


def routes():
    unique={}
    targets={}
    for room in [None,*classrooms()]:
        ids=[unique.setdefault(leg,len(unique)) for leg in journey(room)]
        targets[room.code if room else 'Zhizhi']=ids
    return dict(legs=[[label,list(map(point,points))] for label,points in unique],targets=targets)
