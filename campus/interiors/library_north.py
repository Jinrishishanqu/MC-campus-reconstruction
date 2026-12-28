"""Hillside entrance, using the second-floor print and November 2025 views."""
from math import pi
import numpy as np
from axis import shaft
from craft import sash
from . import library_plan as p
from .core import shift,room,panel,passage,item
from .library_skin import window_wall

HILL_END=44.5
HALF=7.28


def entry(l):
    """Two rows of doors, with a continuous walking line in the middle bay."""
    z,t=p.LEVELS[2],p.LEVELS[3]
    for s in p.SIDES:
        k=shift(l,5.625*s,0,pi/2)
        panel(k,20.059,25.69,0,z,t,'sectionwall')
        a,b=sorted((s*5.625,s*13.125))
        panel(l,a,b,20.145,z,t,'sectionwall',[(s*x,1.32,z,z+2.33) for x in (7.49,11.19)])
        for x in (7.49,11.19):
            passage(l,x*s,20.145,z,1.32,2.33,leaf='ylalu')
            item(l,'libdesk',s*x,23.083,z,variant=1)
        l.block(9.375*s,22.91,.181,5.622,z,t,'roomwall')
        shaft(l,s*5.625,17.776,.32,z,t,'ylstone',16)
        shaft(l,s*5.625,17.776,.34,z,z+.194,'ylbase',16)
    for y in (20.956,23.651):
        for x in (-4.12,4.12):
            sash(l,x,y,z,2.91,2.469,2,1,trim='ylalu',pane='iceglass')
        for x in (-2.68,-.86,.86,2.68):
            l.block(x,y,.082,.156,z,t,'ylalu')
        for x in (-1.77,0,1.77):
            passage(l,x,y,z,1.685,2.475,depth=.11,leaf='ylalu')
        sash(l,0,y,z+2.45,11.26,2.04,9,2,trim='ylalu',pane='sheetglass')
    for x in (-4.365,4.365):
        item(l,'libplant',x,21.981,z)
    # The north facade photo has a short hood under the transom.
    l.block(0,25.81,11.72,2.158,z+2.864,z+3.01,'ylindigo')
    for x in np.linspace(-5.746,5.746,13):
        l.block(x,25.811,.049,2.231,z+2.832,z+3.042,'ylalu')
    l.block(0,26.914,11.75,.095,z+2.809,z+3.062,'ylalu')
    for x in (-5.016,-2.51,2.51,5.016):
        l.beam((x,25.55,z+3.947),(x,26.872,z+3.017),.038,'inox')
    for x in (-4.215,0,4.215):
        l.block(x,25.339,1.749,.156,z+2.805,z+2.871,'striplight')


def facade(l,n,z,t):
    """Leave the hillside portal open on 2F and the smaller doorway below."""
    for s in p.SIDES:
        a,b=sorted((s*5.63,s*35.925))
        lights=[(s*x,w,.935,2.1,round(w/.96)) for x,w in
                ((8.325,2.1),(16.875,6.9),(24.375,6.9),(30.825,2.1))]
        window_wall(l,a,b,25.575,z,t,lights)
        for v in (.854,3.12):
            l.block((a+b)/2,25.7,b-a,.018,z+v,z+v+.019,'yljoint')
    if n==2:return
    if n==1:
        window_wall(l,-5.631,5.631,25.575,z,t,[(x,2.71,1.,2.05,3) for x in (-3.52,3.52)],
                    [(0,3.,2.2)])
        passage(l,0,25.575,z,3.,2.2,.215,leaf='ylalu')
        for s in p.SIDES:
            k=shift(l,2.605*s,0,pi/2)
            panel(k,20.96,25.456,0,z,t)
        panel(l,-2.609,2.609,22.585,z,t,holes=[(0,3.,z,z+2.2)])
        passage(l,0,22.585,z,3.,2.2,leaf='ylalu')
        return
    if n==3:
        sash(l,0,25.575,z,11.27,2.83,10,2,trim='ylalu',pane='sheetglass')
        l.block(0,25.575,11.29,.24,z+2.791,t,'ylstone')
    elif n==4:
        l.block(0,25.575,11.3,.24,z,t,'ylstone')
        l.sign('图书馆',0,25.773,z+1.932,1.505,'limestone',turn=pi,spacing=2.103)
        for row in range(4):
            l.block(0,25.696,11.3,.018,z+.328+row*1.05,z+.341+row*1.05,'yljoint')
    else:
        window_wall(l,-5.631,5.631,25.575,z,t,[(0,9.37,.941,2.104,10)])


def bridge(l):
    # The photo constrains the width at the door. The span and supports
    # are fit to the modelled north road, not measured bridge dimensions.
    z=4.50
    a,b=25.683,HILL_END
    mid=(a+b)/2
    l.block(0,mid,2*HALF,b-a,z-.561,z-.084,'ylstone')
    l.block(0,mid,2*HALF,b-a,z-.096,z,'stone')
    for x in np.arange(-6.6,6.71,.6):
        l.block(x,mid,.009,b-a,z-.004,z+.002,'yljoint')
    for y in np.arange(a+.49,b,.602):
        l.block(0,y,2*HALF,.008,z-.004,z+.002,'yljoint')
    for y in (29.612,35.74,42.468):
        l.block(0,y,2*HALF-.032,.591,z-.891,z-.533,'ylbase')
        for s in p.SIDES:
            l.block(s*5.421,y,.712,.72,-.512,z-.866,'ylbase')
    for s in p.SIDES:
        x=s*(HALF-.18)
        l.block(x,mid,.364,b-a,z-.574,z+.969,'ylstone')
        l.block(x,mid,.457,b-a,z+.925,z+1.073,'ylbase')
        for q in np.arange(a+.6,b,.60):
            l.block(x,q,.372,.009,z,z+.925,'yljoint')
        for h in (.314,.621):
            l.block(x,mid,.372,b-a,z+h,z+h+.012,'yljoint')
        l.block(s*6.699,mid,.133,b-a-.075,z+.002,z+.008,'ylbase')
        for y in (29.12,39.232):
            u=s*6.574
            shaft(l,u,y,.146,z,z+.34,'ylindigo',12)
            shaft(l,u,y,.055,z+.31,z+3.85,'ylindigo',12)
            for r,h in ((.255,3.54),(.347,3.66),(.239,3.77),(.081,3.9)):
                shaft(l,u,y,r,z+h,z+h+.096,'ylindigo',14)
            shaft(l,u,y,.178,z+3.47,z+3.609,'lampgold',16)


def build(l):
    with room(l,1,'后厅与下层平台',refs='YRCAD',evidence='现状图两个三米宽门洞',
              notes='首层门廊在北入口步桥下。室外台阶依图和拟合地面衔接。') as r:
        r.block(0,27.091,10.56,2.821,-.422,0,'stone')
        for j in range(2):
            r.block(0,28.69+j*.319,10.94+.44*j,.327,-.344,-.069*(j+1),'ylbase')
    with room(l,2,'北门厅与山侧步桥',refs='YRCAD',evidence='二层蓝图与鉴定报告北立面',
              notes='两道门、两旁房间和入口高差有依据。桥长、桥下支承、灯柱及地面过渡按地形推算。') as r:
        r.m.props['library_entry']=True
        entry(r)
        bridge(r)
