"""Yuelu Shan library. Physical storeys, open light courts and a shared base."""
import numpy as np
from shapely.geometry import box
from . import library_plan as p,library_skin as skin,library_flow as flow,library_roof,library_north
from . import library_rooms as rooms,library_furniture,furnish,academic
from .core import room,solid,item


def lighting(l,n,t):
    with room(l,n,'梁格、吊顶与灯具',refs='YRCAD',ceiling=True,evidence='顶面和灯距示意') as r:
        clear=p.slab(n).buffer(-.973)
        for x in np.arange(-32.5,34,5.):
            for y in np.arange(-22.25,24.6,4.):
                if not clear.contains(box(x-.15,y-.1,x+.15,y+.1)):continue
                if 8<abs(x)<13.1 and -15<y<-8:continue
                if n==1 and abs(x)<8 and -8<y<10:continue
                if n==2 and abs(x)<9 and (-8<y<11 or y<-16):continue
                item(r,'liblamp',x,y,t-.221)
        for x in (-28.125,-20.625,-13.125,-5.625,5.625,13.125,20.625,28.125):
            if n==9 and abs(x)>14:continue
            if n<7:
                r.block(x,17.892,.301,14.721,t-.534,t-.213,'ceiltile')
            if n in (1,2,3) and abs(x)<10:continue
            start=-23.17 if n==8 else -24.56 if n>=6 else -21.19 if n<3 or abs(x)<9 else -25.447
            r.block(x,(start-16.82)/2,.299,-16.82-start,t-.501,t-.213,'ceiltile')
        if n==1:
            for v in (-5.83,-1.91,2.01,5.93):
                for x in (-5.322,0,5.322):item(r,'liblamp',x,v,t-.243)
        if n==3:
            # Only the narrow entrance void has a ceiling here.
            for x in (-6.822,-2.391,2.391,6.822):item(r,'liblamp',x,-20.14,12.259)


def build(m,e,l):
    if e.i in p.TOWERS:
        skin.tower(l,p.TOWERS[e.i])
        return
    # The terrain surface is cut at the basement, not at the two outdoor
    # gardens. Below-grade skirts close the other exposed foundations.
    for poly in (box(-35.92,10.1,35.92,25.675),box(-8.138,-8.92,8.138,10.35)):
        solid(l,poly,-1.263,-.211,'ylbase')
    with room(l,2,'大台阶与双柱门廊',refs='YRCAD / YL1-04 / YL3-08',evidence='原蓝图、维修平面和实景',
              notes='台阶两段及中间平台按二层蓝图校准。与馆前铺地的最后衔接、级数及踏面宽按图拟合。') as r:
        r.m.props['library_entry']=True
        skin.entrance(r)
    library_roof.build(l)
    library_north.build(l)
    roof=p.plan(8).difference(p.plan(9))
    solid(l,roof,33.975,34.2,'ylbase')
    for n,z in p.LEVELS.items():
        t=p.TOP[n]
        with room(l,n,'主体与楼梯' if n<2 else '结构、梯厅与连廊',refs='YRCAD / YRWORK',
                  evidence='现状 CAD、原蓝图与外景对位',
                  notes='以首层为零，双侧梯廊对齐。楼板处留出实际井口。楼梯平台、门扇开度、未标尺寸依图拟合。') as r:
            if n==2:r.m.props['library_entry']=True
            flow.floor(r,n,z)
            flow.stairs(r,n,z,t)
            if 1<=n<=9:
                skin.south(r,n,z,min(39.70,t))
                skin.rear(r,n,z,t)
                if 2<=n<=6:flow.gallery(r,n,z,t)
                if n==1:flow.side_halls(r,z,t)
            if n==7:flow.terrace(r)
        if n==-1:rooms.basement(l,z,t)
        if n==1:
            with room(l,n,'露天阅读花园',refs='YRCAD',evidence='花园位置和高差有据',
                      notes='两侧花园低于首层 0.60 米，步道、花池、座椅和绿植为示意。') as r:
                flow.garden(r)
            rooms.assembly(l,z,t)
        if n==2:
            rooms.services(l,z,t)
            rooms.reading(l,z,t)
        if 3<=n<=6:rooms.collections(l,n,z,t)
        if 7<=n<=9:rooms.offices(l,n,z,min(t,39.70))
        if n<10:lighting(l,n,min(t,39.70))
