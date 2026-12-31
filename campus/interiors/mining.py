"""Assemble the mine building in drawing space. All stair openings are voids."""
from math import pi
import numpy as np
from shapely.geometry import box

from . import mining_plan as p
from . import mining_skin as skin, mining_roof, mining_stairs, mining_court, mining_rooms
from . import mining_halls
from .core import panel,passage,room,shift,solid


def passage_wall(k,n,side,z,t):
    lo=29.385 if n<0 else -46.215
    hi=46.215
    y=side*1.2
    if n==5:
        lo,hi=-8.415,8.415
        openings=[(-6.55,1.),(0,8.83),(6.6,3.63)] if side>0 else [
            (-6.481,1.),(-3.516,1.091),(3.516,1.091),(6.601,1.)]
        columns=[]
    else:
        openings,columns=p.passage(n,side)
    # A continuous ground-floor opening behind the vestibule is interrupted
    # by two columns. It is not a row of separate small offices.
    holes=[(x,w,z,t if w>=2.03 else z+2.32) for x,w in openings]
    if n==3 and side==1:
        # No observed break in the wall line at the enlarged WC. Provide
        # a fitted access and an internal doorway at the short partition.
        holes.append((-40.87,1.051,z,z+2.32))
    panel(k,lo,hi,y,z,t,'roomwall',holes,.24)
    for x in columns:
        k.block(x,side*1.265,.66,.53,z,t,'sectionwall')
        k.block(x,side*1.265,.678,.547,z,z+.126,'granito')
    for x,w,_,h in holes:
        if h>z+2.5 or w>1.68:
            continue
        axis=shift(k,x,y,pi if side<0 else 0)
        passage(axis,0,0,z,w,2.32,.24,'oak',opened=True)
        axis.block(0,-.151,w,.055,z+2.32,z+2.382,'walnut')
        axis.block(0,-.188,.224,.035,z+2.33,z+2.371,'oldbrass')
    # Black skirting follows every break. It must not bridge a door.
    a=lo
    for x,w,*_ in sorted(holes)+[(hi,0)]:
        b=x-w/2
        if b>a:
            k.block((a+b)/2,side*1.062,b-a,.042,z,z+.167,'granito')
        a=x+w/2


def transverse(k,n,side,z,t):
    for x in p.partitions(n,side):
        if abs(x)==8.6:
            depth=.37
        elif abs(x) in (42.8,4.6,44.):
            depth=.37 if side>0 or abs(x)!=4.6 else .24
        else:
            depth=.24 if x in (-39.4,-25.8,-15.6,15.6,19.,29.2,36.) else .146
        ymax=8.215 if abs(x)<8.6 else 7.015
        inner=1.32
        if n==3 and side>0 and x==-42.8:
            inner=3.12
        if n==1 and side>0 and x==8.6:
            k.block(x,3.185,depth,3.73,z,t,'roomwall')
            k.block(x,7.195,depth,.58,z,t,'roomwall')
            k.block(x,5.978,depth,1.86,z+2.41,t,'roomwall')
        else:
            k.block(x,side*(inner+ymax)/2,depth,ymax-inner,z,t,'roomwall')
        # Brick returns below the windows are clad on the inside.
        if abs(x)==8.6 and n!=5:
            k.block(x,side*7.615,.37,1.2,z,t,'minegranite' if n==1 else 'minebrick')


def shell(l,n,z,t):
    names={-1:'西侧夹层 · 教学实验室及侧门',1:'首层 · 门厅与通廊',2:'二层 · 会议与教学',
           3:'三层 · 教研室与活动室',4:'四层 · 教研室',5:'中央闷顶 · 山花下方'}
    with room(l,n,names[n]+' · 外墙与楼板',refs='MINCAD / ZMINH-10 / ZMINH-13 / ZMINH-18 / ZMINH-41',
              evidence='结构图墙线与柱截面＋实景门窗',
              notes='外窗宽度与走道洞口从墙柱图切取。轻隔墙、洞口用途、窗高与装修推定。') as k:
        k.m.props.update(floor_z=z,outer_shell=True,level_name='夹层' if n<0 else '闷顶' if n==5 else str(n)+' 层')
        solid(k,p.floor(n),z-.189,z,'sectionwall','creamfloor' if n!=5 else 'base')
        if n!=5:
            skin.wing(k,n,z,t)
        if n>0:
            skin.centre(k,n,z,t)
        for side in (-1,1):
            passage_wall(k,n,side,z,t-.186)
            transverse(k,n,side,z,t-.185)
        if n<0:
            k.block(29.2,0,.37,14.1,z,t,'sectionwall')
        if n<5:
            for i in np.arange(-45.43 if n>0 else 30.1,46.,1.106):
                k.block(i,0,.012,2.056,z-.003,z+.004,'base')
            for s in (-1,1):
                k.block(-.01 if n>0 else 37.79,.858*s,92.428 if n>0 else 16.83,
                        .057,z-.011,z+.003,'mineplinth')
    with room(l,n,'过道 · 梁底、灯盘与标识',refs='MINCAD / ZMINH-41',
              ceiling=True,evidence='实景拟合') as k:
        if n==5:
            k.block(0,0,16.91,16.58,t-.244,t,'ceiltile')
        elif n==4:
            solid(k,p.MAIN.difference(p.ATTIC),t-.274,t-.201,'ceiltile')
        lo=-45.76 if 0<n<5 else -7.9 if n==5 else 29.874
        hi=45.76 if n!=5 else 7.913
        k.block((lo+hi)/2,0,hi-lo,2.16,t-.378,t-.189,'ceiltile')
        for x in np.arange(lo+1.99,hi,3.4):
            k.block(x,0,.282,2.15,t-.478,t-.346,'plaster')
            k.block(x-1.141,0,.493,.527,t-.412,t-.374,'base')
            k.block(x-1.141,0,.426,.478,t-.423,t-.403,'striplight')
            if x+2.16>hi:
                continue
            for s in (-1,1):
                if abs(x)<9 or (x<-38.4 and s<0) or (x>42.5 and s<0):
                    continue
                for y in (2.714,5.647):
                    k.block(x,s*y,1.216,.227,t-.346,t-.187,'galv')
                    k.block(x,s*y,1.172,.193,t-.371,t-.336,'striplight')


def build(l,ground):
    first_end=box(-46.215,-7.44,-44.185,-1.08)
    solid(l,p.MAIN.difference(p.CELLAR).difference(first_end),-4.111,-.185,'mineplinth')
    solid(l,p.CELLAR,-4.121,p.LAB-.188,'mineplinth')
    solid(l,first_end,-3.02,p.SIDE_DOOR-.185,'mineplinth')
    # Both roof masses stay in the exterior assembly, independent of the
    # attic cut. The floor slices own their own windows and stair flights.
    mining_roof.build(l)
    skin.outside(l)
    mining_court.build(l,ground)
    for n,z,t in zip((-1,1,2,3,4,5),(p.LAB,*p.LEVELS),(*p.LEVELS,p.HIGH)):
        shell(l,n,z,t)
        mining_stairs.build(l,n,z,t)
        mining_rooms.arrange(l,n,z,t-.189)
    mining_halls.build()
