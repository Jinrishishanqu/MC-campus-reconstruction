"""Lunan Third Teaching Building. The furniture procurement explicitly rules out a lift."""
from math import pi
import numpy as np

from .core import room,shift,item,ceiling_grid,from_world
from . import immersive,seating
from .college_plan import THIRD as PLAN
from .school_shell import foundation,shell
from .classroom import suite,lobby_door,wall_to

CAP=24.268
STUDY='M3CLR-01 / B55'
MEETING='M3SET / M3SIZE / M3A-01 / M3A-07 / LNOPEN-01 / LNGRAD-02'
BOOKS='M3CAR / M3SPEC'
SOURCES='LNTHIRD-01 / LNTHIRD-02 / LNTHIRD-03 / LN6'


def stacks(l,n,z,t):
    archives=n==1
    label='过刊室' if archives else '图书阅览室'
    note=('首层 38 组双面与 12 组单面书架。' if archives else '三层 8 组双面书架、8 组期刊展示架。')
    with room(l,n,label,refs=BOOKS,evidence='采购清单＋布置推定',
              notes=note+'数量为采购计划，不等于交付验收或现存量。柜体包络和双面层数按中标规格，排布方向、颜色与阅览位置为拟合。') as r:
        lobby_door(r,-25.69,-4.03,-1.81,-1,z,t,label,[-23.96,-5.694])
        u=shift(r,-14.86,-1.81,pi)
        if archives:
            for i,x in enumerate((-8.622,-6.493,-4.364,-2.235,.871,3.247,5.623,7.999)):
                for j in range(5):
                    if j==0 and i in (0,7):continue
                    item(u,'shelf',x,2.436+j*1.298,z,pi/2,(5,(j+i)%4))
            for s in [-1,1]:
                for i in range(6):
                    item(u,'singleshelf',s*(2.54+1.067*i),9.745,z,variant=i%2)
        else:
            for i in range(8):
                item(u,'periodical',-4.284+1.224*i,9.742,z,variant=i%3+2)
            for s in [-1,1]:
                for j in range(4):item(u,'shelf',s*8.199,3.42+j*1.043,z,pi/2,(6,j%3))
                for j in [0,1,2]:
                    for k in range(2):
                        item(u,'tables',s*(1.761+1.695*k),2.33+j*1.782,z,variant=0)
                        item(u,'tables',s*(1.761+1.695*k),3.205+j*1.782,z,pi,0)
                        u.block(s*(1.761+1.695*k),2.768+j*1.782,1.276,.043,z+.718,z+1.036,'bookcase')
        u.block(0,1.624,2.138,.534,z,z+.946,'walnut')
        u.block(0,1.624,2.211,.616,z+.939,z+1.029,'paleoak')
        u.block(.352,1.686,.168,.144,z+1.017,z+1.323,'pendant')
        u.block(.352,1.686,.521,.076,z+1.204,z+1.522,'graphite')
        u.block(.352,1.732,.468,.011,z+1.232,z+1.496,'inkblue')
    with room(l,n,label+' · 顶面',refs=BOOKS,ceiling=True) as r:
        ceiling_grid(r,-14.86,-6.945,t-.058,21.358,9.934)


def gallery(l,n,z,t):
    with room(l,n,'主走廊与两端休息区',evidence='交通空间拟合') as r:
        for x in [-4.03,4.03]:
            wall_to(r,(x,-12.04),(x,-1.81),z,t+.044)
        for x in [-17.27,0,17.27]:
            wall_to(r,(x,1.781),(x,12.29),z,t+.044)
        for s in [-1,1]:
            for k in range(2):
                a=s*(8.19+3.19*k)
                r.block(a,-1.669,2.74,.078,z+1.033,z+2.301,'brass')
                r.block(a,-1.618,2.631,.027,z+1.073,z+2.26,'creamfloor')
                for i in range(3):
                    r.block(a-.839+i*.841,-1.594,.761,.013,z+1.141,z+2.19,
                            'indigo' if i==0 else 'lectern' if i==1 else 'pewter')
            for v in (-7.41,-3.972):
                if n!=1:
                    for j in [-1,0,1]:item(r,'council',s*3.328,v+.795*j,z,s*pi/2,2)
            for j in [-1,1]:
                item(r,'council',s*24.578,.759*j,z,s*pi/2,1)
            r.block(s*24.592,0,.448,.498,z,z+.592,'oak')
            r.block(s*24.592,0,.473,.531,z+.589,z+.638,'pewter')
        for y in (-1.379,1.379):r.block(0,y,50.702,.099,z+.001,z+.008,'brass')
        if n>1:
            r.block(0,-10.79,4.582,.712,z,z+.475,'paleoak')
            r.block(0,-10.79,4.591,.731,z+.473,z+.564,'denim')
    with room(l,n,'走廊灯与门厅顶面',ceiling=True) as r:
        ceiling_grid(r,0,0,t-.054,50.486,3.38,size=1.)
        ceiling_grid(r,0,-6.941,t-.05,7.69,10.02,size=1.12)
        for x in [-20.28,20.28]:
            r.block(x,8.998,.387,1.244,t-.081,t-.012,'striplight')


def study_group(l,n,z,t,x0,x1,y0,y1,count):
    """Use fitted small groups where an exact room designation is unavailable."""
    with room(l,n,'小组研讨空间 · 推定',evidence='分隔和家具均为推定') as r:
        xs=np.linspace(x0,x1,count+1)
        side=1 if y1>y0 else -1
        for j,(a,b) in enumerate(zip(xs,xs[1:])):
            if j:wall_to(r,(a,y0),(a,y1),z,t)
            lobby_door(r,a,b,y0,side,z,t,doors=[a+1.291])
            high=abs(y1-y0)>8.46
            for k in range(2 if high else 1):
                q=shift(r,(a+b)/2,y0+side*((3.31+3.731*k) if high else abs(y1-y0)*.54))
                q.block(0,0,1.217,2.113,z+.676,z+.759,'paleoak')
                for s in [-1,1]:
                    for v in [-.586,.586]:
                        q.block(s*.481,v,.087,.082,z,z+.711,'walnut')
                        item(q,'council',s*1.061,v,z,s*pi/2,0)
            for s in [-1,1]:
                r.block((a+b)/2,y0+side*(abs(y1-y0)*(.5+.194*s)),1.129,.307,t-.074,t+.022,'striplight')


def build(m,e,l):
    poly=from_world(l,e.shape).simplify(.13,preserve_topology=True)
    foundation(l,poly,PLAN,CAP)
    for k in range(len(PLAN.levels)):
        n=k+1
        z,t=shell(l,poly,PLAN,k,CAP)
        gallery(l,n,z,t)
        sw=(-25.69,-4.03,-1.81,-12.024)
        se=(4.03,25.66,-1.81,-11.97)
        nw=(-17.27,0,1.781,12.256)
        ne=(0,17.27,1.781,12.256)
        if n in (1,3):stacks(l,n,z,t)
        elif n==4:suite(l,n,z,t,*sw,'407','407 会议室',MEETING,label='407',direct=True)
        elif n==5:study_group(l,n,z,t,*sw,3)
        elif n==6:suite(l,n,z,t,*sw,'six','六楼多功能报告厅',SOURCES,label='多功能报告厅',direct=True)
        else:suite(l,n,z,t,*sw,'chalk','普通教室 · 推定',STUDY)
        if n==4:
            suite(l,n,z,t,*se,'408','408 会议室','M3B-01 / M3B-03',label='408',flip=True,direct=True)
        elif n in (2,3):
            suite(l,n,z,t,*se,'chalk','教室 · 连排木桌椅',STUDY,flip=True,direct=n==3)
        else:study_group(l,n,z,t,*se,3)
        if n==3:immersive.lab(l,n,z,t)
        elif n==2:suite(l,n,z,t,*nw,'chalk','北侧教室 · 推定',STUDY)
        else:study_group(l,n,z,t,*nw,2)
        if n==5:suite(l,n,z,t,*ne,'520','520 会议室','M3V-01 / M3V-02',label='520',flip=True,direct=True)
        elif n==3:seating.carrels(l,n,z,t)
        elif n==4:suite(l,n,z,t,*ne,'403','403 教室',seating.REFS,label='403',flip=True)
        elif n==2:suite(l,n,z,t,*ne,'modern','北侧研讨教室 · 推定',STUDY,flip=True)
        else:study_group(l,n,z,t,*ne,2)
