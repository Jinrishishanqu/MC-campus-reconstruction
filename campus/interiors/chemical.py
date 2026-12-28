"""Yuelushan chemistry building. Three measured repair plans.
Exterior slots follow masonry. Laboratory benches are shown in two sample
bays, using the equipment drawings without reproducing their occupants.
"""
from math import pi,radians
import numpy as np
import shapely as sh
from shapely.geometry import box,shape,LineString
import craft
from buildings import Local
from .core import room,solid,shift,panel,passage,flight,rail,item
from . import academic
from .chemical_plan import *


def openings(walls,y,x0=-37.25,x1=37.25):
    cut=LineString([(x0,y),(x1,y)]).difference(walls.buffer(.007))
    return [(v.bounds[0],v.bounds[2])for v in sh.get_parts(cut) if v.length>.5]


def windows(a,walls,n,z,t):
    # Existing gaps reach the floor in a plan. Rebuild sills and heads,
    # and leave the void of each glazed opening between them.
    for y,s in ((-7.88,-1),(7.88,1)):
        for lo,hi in openings(walls,y):
            width=hi-lo
            if width>3.4 and not (s<0 and lo<0<hi):continue
            x=(lo+hi)/2
            q=shift(a,x,y)
            if n==1 and s<0 and lo<0<hi:
                passage(q,0,0,z,width,2.72,.37,leaf=None)
                craft.sash(q,0,0,z+2.70,width+.06,.625,5,1,pane='sheetglass')
                for k in (-1,1):
                    craft.sash(q,k*(width/4+.49),0,z,(width-1.88)/2,2.72,2,1,pane='earthclear')
                continue
            sill=1.02 if n==1 else .91
            panel(q,-width/2-.03,width/2+.03,0,z,t,'brick',
                  [(0,width,z+sill,z+3.16)],.37)
            craft.sash(q,0,0,z+sill-.021,width+.045,3.201-sill,max(2,round(width/.69)),2,
                       trim='acwhite',pane='sheetglass')
            q.block(0,s*.147,width+.14,.309,z+sill-.102,z+sill-.023,'stone')
            q.block(0,s*.127,width+.17,.306,z+3.15,z+3.25,'ivory')
    # Windows in the two shallow north projections.
    for x in STAIRS:
        width=2.85
        panel(a,x-2.51,x+2.51,9.445,z,t,'brick',[(x,width,z+.91,z+3.12)],.37)
        craft.sash(a,x,9.445,z+.889,width+.04,2.26,4,2,pane='sheetglass')
        a.block(x,9.64,width+.16,.354,z+.797,z+.892,'stone')


def stairs(a,n,z):
    if n==3:return
    for x in STAIRS:
        for s in (-1,1):
            q=shift(a,x+s*1.4075,3.21 if s<0 else 7.11,0 if s<0 else pi)
            flight(q,0,0,z+(R if s>0 else 0),1.94,3.9,R,13,'stone')
            rail(q,(-.92,.07,z+(R if s>0 else 0)),(-.92,3.81,z+R+(R if s>0 else 0)),1.02,light=True)
        a.block(x,7.91,4.76,1.62,z+R-.184,z+R,'creamfloor')
        rail(a,(x-2.32,8.659,z+R),(x+2.32,8.659,z+R),light=True)


def doors(a,walls,z,t):
    # Architectural FM1327 / 1022 doors. Coordinate bands differ between
    # the west and east laboratory groups.
    for y,lo,hi in ((-1.88,-37.25,37.25),(0.,-37.25,-5.8),(.38,-5.8,37.25)):
        for left,right in openings(walls,y,lo,hi):
            w=right-left
            if not .78<w<1.57:continue
            x=(right+left)/2
            panel(a,left-.019,right+.019,y,z+2.7,t,'roomwall')
            passage(a,x,y,z,w,2.7,.25,'cobalt',False)
            a.block(x,y-.147,w+.043,.039,z+2.375,z+2.447,'cobalt')


def lab(a,z):
    for y in (-4.46,-6.65):
        a.block(29.42,y,5.58,1.027,z+.071,z+.89,'acwhite')
        a.block(29.42,y,5.68,1.11,z+.89,z+.941,'graphite')
        for x in np.arange(27.2,32.1,.79):
            a.block(x,y-.524,.69,.025,z+.16,z+.817,'milk')
            a.block(x,y-.547,.272,.037,z+.742,z+.772,'inox')
    for x in (28.4,30.4):
        a.block(x,-4.41,.384,.24,z+.942,z+1.31,'projector')
        pipe=[(x+.13,-4.4,z+.947),(x+.13,-4.4,z+1.33),(x+.13,-4.56,z+1.33)]
        craft.pipe(a,pipe,.013,'inox',6)
        item(a,'council',x,-2.74,z,angle=pi,variant=2)
    a.block(29.4,-6.4,3.81,.23,z+1.44,z+1.491,'pewter')


def build(m):
    l=Local(m,*ORIGIN,A)
    solid(l,OUTLINE,-2.5,-.001,'base')
    for n,lev in enumerate(DATA['levels'],1):
        z=LEVELS[n-1];t=LEVELS[n]-.20
        walls=shape(lev['walls'])
        outline=shape(lev['outline'])
        with room(l,n,'实测墙线、楼板与门窗',refs=REFS,evidence='三张修缮平面，结构与装修互校',notes=NOTE) as a:
            a.m.props['outer_shell']=True
            plate=outline.difference(WELL)if n>1 else outline
            solid(a,plate,z-.2,z,'creamfloor')
            # Outer walls retain the red brick of the reference photos.
            shell=walls.intersection(outline.difference(outline.buffer(-.51,join_style=2)))
            solid(a,walls.difference(shell),z,t,'roomwall')
            solid(a,shell,z,t,'brick')
            windows(a,walls,n,z,t)
            doors(a,walls,z,t)
        with room(l,n,'双跑楼梯与平台',refs=REFS,notes=NOTE)as a:
            stairs(a,n,z)
        with room(l,n,'公共走廊墙裙、踢脚与灯具',refs='CHCAD',notes=NOTE)as a:
            # Thin blue lining from the finish elevations. Leave all
            # observed doorways clear by following the actual wall strips.
            strips=walls.intersection(box(-37,-2.02,37,.53))
            solid(a,strips.buffer(.013,join_style=2).difference(strips),z+.095,z+1.365,'cobalt')
            solid(a,strips.buffer(.019,join_style=2).difference(strips),z,z+.080,'graphite')
        with room(l,n,'顶棚与实验室照明',refs=REFS,notes=NOTE,ceiling=True)as a:
            solid(a,outline.difference(WELL),t-.06,t,'ceiltile')
            for x in np.arange(-34,36,4.89):
                a.block(x,-.79,.289,1.178,t-.079,t-.045,'striplight')
                a.block(x,0,.188,15.32,t-.28,t-.06,'roomwall')
        if n==1:
            with room(l,n,'实验台示例',refs='CHCAD',notes='按建筑实验家具底图示意一个开间。设备型号、管线和修缮后的实物未核。')as a:lab(a,z)
    # Three occupied floors, a shallow hipped roof within the stated height.
    l.block(0,0,75.1,16.39,12.55,12.85,'ivory')
    l.hip(0,0,75.24,16.55,12.85,.83,'slate')
    for x in STAIRS:
        l.block(x,8.73,5.39,1.79,12.52,13.01,'ivory')
    # Porch and the change from the annotated -0.600 to the first floor.
    with room(l,1,'南侧门前台阶',refs='CHCAD / PR1218-01',notes=NOTE)as a:
        a.m.props['outer_shell']=True
        a.block(0,-8.82,5.26,1.82,-.78,-.60,'paver')
        flight(a,0,-9.72,-.60,4.46,1.76,.60,4,'stone',sides=(),full=True)
        a.block(0,-9.17,5.23,2.39,3.14,3.29,'pewter')


def views(register):
    cut,eye=register(OWNER,*ORIGIN,DATA['angle'],BASE)
    for n in (1,2,3):
        z=LEVELS[n-1]
        cut('ChemOld'+str(n),n,'岳麓山化学楼 · '+str(n)+' 层',(0,0,z+1.1),88,15,62,.62)
    eye('ChemOldHall',1,'岳麓山化学楼 · 蓝白墙裙走廊',(-32.4,-.83,1.62),(13.19,-.83,1.61),20,
        [((x,-.78,3.88),110,1.65,(1,.956,.896))for x in np.arange(-32,33,5.4)])
    eye('ChemOldStair',2,'岳麓山化学楼 · 双跑楼梯',(-18.3,1.55,5.88),(-18.3,7.3,6.43),19,
        [((-18.3,y,7.94),180,2.4,(1,.956,.9))for y in (2.1,6.4,8.7)])
    eye('ChemOldFront',1,'岳麓山化学楼 · 南门',(-8.3,-24.4,3.44),(0,-3.5,6.22),23)
