"""South 5 and 8 entrance bays. Widths and returns from the April sheets,
columns and beam directions from the May plans. The roof over the porch is
not an occupied slab. The reference photo precedes the 2025 alterations.
"""
from math import pi,hypot,atan2
from shapely.geometry import Polygon
import craft
from .core import shift,room,passage,panel,rail,flight,pipe,item
from . import academic

REF='S58CAD / S58DONE'
NOTE='门厅开口、斜角、雨棚和分间取修缮图，柱梁平面取五月图。梁高、窗台、门扇及灯具拟合。未逐处核实竣工变更。'


def crest(l,p,z):
    # Recessed front pediment and two short pitched stair roofs. Heights
    # are relative to the 22.40 m deck, not to the street.
    m=shift(l,p.hall[0],0)
    for s in (-1,1):
        m.block(s*4.69,-11.499,1.91,.262,z+.074,z+3.59,'ivory')
        m.block(s*4.69,-11.499,1.99,.341,z+3.55,z+3.6,'pewter')
        m.block(s*3.8,-9.77,.22,3.69,z+.072,z+2.033,'light')
    m.block(0,-7.928,7.603,.322,z+.074,z+1.72,'creambrick')
    craft.wall(m,Polygon([(-3.8,z+1.7),(0,z+3.60),(3.8,z+1.7)]),-8.09,-7.75,'ivory')
    for s in (-1,1):m.beam((0,-8.10,z+3.539),(s*3.81,-8.1,z+1.652),.107,'pewter')
    for x in p.stairs:
        a=shift(l,x,0)
        a.block(0,4.943,3.79,6.13,z+.052,z+3.20,'light')
        a.block(0,4.949,4.01,6.39,z+3.044,z+3.19,'pewter')
        for s in (-1,1):
            a.face([(s*2,4.96-3.19,z+3.19),(s*2,4.96+3.19,z+3.19),
                    (0,7.49,z+3.6),(0,2.43,z+3.6)],'slate')
            a.face([(-2,4.96+s*3.19,z+3.19),(2,4.96+s*3.19,z+3.19),
                    (0,4.96+s*2.53,z+3.6)],'slate')


def corners(a,p,n,z,t):
    # The window is in the chamfer. Only Five has a matching left return.
    front=p.hall[2]+.12
    face='light' if p.five else 'ivory'
    for s in ((-1,1) if p.five else (1,)):
        low=z-.47 if n==1 and not p.five else z
        x,y=(5.8,-9.90) if p.five else (6.,-8.85)
        w=p.width
        length=hypot(2*w-x,y-front)
        a.block(s*(w+x)*.5,front,x-w+.09,.24,low-.156,t,face)
        q=shift(a,s*(x+2*w)*.5,(y+front)*.5,atan2(y-front,s*(2*w-x)))
        aperture=1.20
        panel(q,-length/2-.035,length/2+.035,0,low-.156,t,face,[(0,aperture,low+.57,t-.29)],.24)
        craft.sash(q,0,0,low+.542,aperture+.04,t-low-.801,2,3,trim='acwhite',pane='sheetglass')
        q.block(0,-.118*s,1.37,.216,low+.476,low+.555,'pewter')
        if p.five:
            a.block(2*w*s,(-1.91+y)/2,.225,-1.85-y,z-.156,t,face)
        elif n>1:
            a.block(2*w,(-1.05+y)/2,.24,-1.04-y,z-.156,t,face)
        else:
            q=shift(a,2*w,0,pi/2)
            q.block((y-6.15)*.5,0,-6.15-y,.24,low-.156,t,face)
            panel(q,-6.15,-1.05,0,z-.156,t,face,
                  [(-2.94,1.20,z+1.17,z+2.50),(-5.37,1.20,z,z+2.70)],.24)
            craft.sash(q,-2.94,0,z+1.15,1.24,1.37,2,2,pane='sheetglass')
            passage(q,-5.37,0,z,1.20,2.70,.24,'pewter',False)
            a.block(7.92,-5.475,1.20,1.65,-.16,z+.02,'stone')
            flight(a,7.92,-7.55,0,1.20,1.25,z+.02,5,'stone',sides=(),full=True)
            rail(a,(8.47,-7.41,.18),(8.47,-6.32,z+.02),.93,light=True)
            rail(a,(8.47,-6.32,z+.02),(8.47,-4.71,z+.02),.93,light=True)
        if n>1:a.block(s*w,(front-p.depth)/2,.24,-p.depth-front,z-.156,t,face)


def entrance(a,p,z,t):
    _,front,edge,end=p.hall
    w=p.width
    h=z-(.30 if p.five else .47)
    count=2 if p.five else 3
    # The drawing gives riser lines, including the one at the top landing.
    flight(a,0,end-.3*(count-1),h,w*2-.24,count*.3,z-h,count,'stone',sides=(),full=True)
    flight(a,0,edge-.60,0,9. if p.five else 6.96,.90,h,3,'stone',sides=(),full=True)
    a.block(0,end,2*w-.24,.095,h-.11,z-.02,'base')
    # Operable transom above glazed panels. The centre is open for the walk.
    opening=7.36 if p.five else 5.4
    panel(a,-w,w,front,h,t,'light',[(0,opening,h,h+2.987)],.24)
    craft.sash(a,0,front,h+2.258,opening+.019,.754,8 if p.five else 6,1,pane='sheetglass')
    for s in (-1,1):
        u=opening/4+.46
        craft.sash(a,s*u,front,h,opening/2-.90,2.285,3 if p.five else 2,1,pane='earthclear')
        a.block(s*.923,front,.085,.183,h,h+2.29,'inox')
        a.block(s*1.102,front-.108,.062,.046,h+.747,h+1.288,'inox')
        a.block(s*u,front-.041,opening/2-.9,.039,h+.915,h+.962,'inox')
    if p.five:
        # Narrow exterior returns at the panel of the former duty office.
        for s in (-1,1):
            q=shift(a,s*w,0,pi/2)
            panel(q,-11.55,-1.95,0,h,t,'roomwall',
                  [(-4.35,1.80,z+.888,z+2.175),(-10.5,1.20,z,z+2.20)],.24)
            passage(q,-10.5,0,z,1.20,2.20,.24,'pewter',False)
            craft.sash(q,-4.35,0,z+.87,1.836,1.337,3,1,pane='earthclear')
            a.block(s*3.774,-4.35,.42,1.963,z+.811,z+.887,'paver')
        panel(a,-7.6,-3.8,-1.95,z,t,'roomwall',[(-4.47,.9,z,z+2.7)],.24)
        passage(a,-4.47,-1.95,z,.9,2.7,.24,'pewter',False)
        panel(a,3.8,7.6,-1.95,z,t,'roomwall',[(6.98,1.,z,z+2.38)],.24)
        passage(a,6.98,-1.95,z,1.,2.38,.24,'pewter',False)
        craft.sash(a,5.20,-6.75,z,2.56,2.68,3,2,pane='earthclear')
        x,y,b=4.52,-4.36,z
    else:
        # 9F43/44 separate the two labelled rooms. The upper of the two
        # opens to the side stair, the lower to the sunken vestibule.
        q=shift(a,w,0,pi/2)
        panel(q,-10.05,-1.05,0,h,t,'roomwall',
              [(-6.75,.90,h,h+2.28),(-8.85,1.2,h+.91,h+2.16)],.24)
        passage(q,-6.75,0,h,.90,2.28,.24,'timber',False)
        craft.sash(q,-8.85,0,h+.89,1.24,1.288,2,1,pane='earthclear')
        a.block(3.60,-8.85,.421,1.27,h+.83,h+.919,'paver')
        a.block(5.4,-6.15,3.57,.12,h-.121,t,'roomwall')
        panel(a,3.60,7.2,-1.05,z,t,'roomwall',[(4.34,.9,z,z+2.7)],.24)
        passage(a,4.34,-1.05,z,.9,2.7,.24,'pewter',False)
        a.block(-w,-5.55,.20,9.,h-.14,t,'roomwall')
        x,y,b=4.29,-8.74,h
    a.block(x,y,.812,1.73,b,b+.784,'bookcase')
    a.block(x,y,.888,1.80,b+.784,b+.847,'paleoak')
    a.block(x-.079,y,.055,.54,b+.951,b+1.302,'graphite')
    a.block(x-.08,y,.043,.084,b+.844,b+1.18,'inox')
    a.block(x+.201,y,.187,.412,b+.847,b+.877,'graphite')
    a.block(x+.958,y,.49,.49,b+.02,b+.427,'fabric')
    a.block(x+1.195,y,.051,.49,b+.412,b+.891,'aqua')
    a.block(w-.135,y,.029,.787,b+2.232,b+2.48,'graphite')
    a.sign('值班室',w-.16,y,b+2.35,.159,'milk',turn=-pi/2)


def canopy(a,p,z):
    _,front,edge,_=p.hall
    w=p.width
    # Separate projecting slab at second-floor sill level.
    b=z-p.rise+(2.827 if p.five else 3.)
    depth=-edge-p.depth+.30
    a.block(0,-p.depth-.5*depth,2*w+.024,depth,b,b+.206,'ivory')
    a.block(0,edge-.235,2*w+.115,.162,b-.013,b+.342,'pewter')
    for x in (-2.134,2.134):
        a.block(x,front-.836,1.176,.254,b-.074,b,'striplight')
    if not p.five:a.block(7.827,-5.457,1.48,1.92,b,b+.16,'ivory')


def upper(a,p,n,z,t):
    if n==2:canopy(a,p,z)
    w=p.width
    y=-p.depth
    if p.five:
        holes=[(-4.73,.90,z,z+2.28),(5.7,2.,z,z+2.7)]
        panel(a,-7.6,7.6,-1.95,z,t,'roomwall',holes,.24)
        passage(a,-4.73,-1.95,z,.9,2.28,.24,leaf=None)
        passage(a,5.7,-1.95,z,2.,2.70,.24,leaf=None)
        q=shift(a,3.8,0,pi/2)
        panel(q,-7.95,-1.95,0,z,t,'roomwall',[(-2.68,.90,z,z+2.24)],.20)
        passage(q,-2.68,0,z,.90,2.24,.2,leaf=None)
        windows=[(0,4.2,1.28,6)]
        u,v=-3.49,-1.81
    else:
        holes=[(-2.815,1.33,z,z+2.315),(5.595,1.20,z,z+2.315)]
        panel(a,-3.6,7.20,-1.05,z,t,'roomwall',holes,.24)
        for x,b,_,_ in holes:passage(a,x,-1.05,z,b,2.315,.24,leaf=None)
        windows=[(-2.2,1.2,.901,2),(0,1.8,.901,3),(2.2,1.2,.901,2)]
        u,v=-1.51,-.91
        if n==2:rail(a,(-3.43,-10.1,z-.18),(3.43,-10.1,z-.18),.90,'inox','inox',.77,True)
    panel(a,-w,w,y,z-.156,t,'ivory',[(x,b,z+sill,t-.361) for x,b,sill,_ in windows],.24)
    for x,b,sill,k in windows:
        craft.sash(a,x,y,z+sill-.022,b+.042,t-z-sill-.309,k,2,trim='acwhite',pane='sheetglass')
        a.block(x,y-.032,b+.168,.394,z+sill-.081,z+sill-.021,'paver')
    a.block(u,v,.871,.028,z+1.624,z+1.918,'graphite')
    a.sign('活动室',u,v+.019,z+1.771,.171,'milk',turn=pi)


def ceiling(l,p,n,z,t):
    a=shift(l,p.hall[0],0)
    back=-1.95 if p.five else -1.05
    mid=.5*(back-p.depth)
    depth=back+p.depth
    for u in (-p.width,p.width):
        a.block(u,mid,.20,depth,t-.42,t,'roomwall')
    for v in (back,-p.depth):
        a.block(0,v,2*p.width,.20,t-.415,t,'roomwall')
    if p.five:a.block(0,mid,7.4,.20,t-.349,t,'roomwall')
    else:a.block(0,mid,.2,depth,t-.349,t,'roomwall')
    for s in (-1,1):
        for k in (-1,1):
            x=s*1.87
            y=mid+k*1.41
            if p.five and n==2:academic.fan(a,x,y,t-.059)
            d=x-s*1.08
            a.block(d,y,.158,1.226,t-.147,t-.052,'paver')
            for side in (-1,1):
                a.block(d+.042*side,y,.041,1.187,t-.171,t-.145,'striplight')


def seminar(a,z):
    # Location within Five and lengths estimated. Do not duplicate the
    # photo's temporary displays, printed content or occupants.
    q=shift(a,-1.459,-4.95,pi/2)
    for s in (-1,1):
        q.block(s*.524,0,1.039,5.849,z+.704,z+.779,'armchair')
        q.block(s*.964,0,.081,5.74,z+.619,z+.716,'walnut')
        for i in (-1,0,1):
            q.block(s*.754,i*2.426,.109,.21,z,z+.709,'walnut')
        for i in range(8):
            item(q,'council',s*1.465,(i-3.5)*.706,z,angle=s*pi/2)
    for v in (-1.88,0,1.88):
        q.block(0,v,.201,.33,z+.779,z+.793,'inox')
    q.block(.04,-.888,.411,.286,z+.79,z+.912,'milk')
    pipe(q,[(.143,-.765,z+.862),(.143,-.714,z+.862)],.041,'projector')
    for s in (-1,1):
        q.beam((0,4.36,z+.36),(s*.468,4.02,z+.02),.034,'graphite')
    q.beam((0,4.36,z+.36),(0,4.88,z+.02),.034,'graphite')
    q.block(0,4.36,.065,.065,z+.239,z+2.383,'frameblack')
    q.block(0,4.27,2.748,.075,z+.678,z+2.39,'console')
    q.block(0,4.224,2.638,.023,z+.72,z+2.318,'boardlight')
    q.block(0,4.24,2.855,.105,z+.612,z+.727,'graphite')


def study(a,z):
    # Two groups from the previous schematic furnishing, retained in
    # one sample room only. Keep both doors and the corner return clear.
    for x in (-1.08,2.65):
        a.block(x,-4.755,1.25,2.48,z+.709,z+.766,'laminate')
        for u in (-1,1):
            for v in (-1,1):
                a.block(x+.495*u,-4.755+.926*v,.062,.062,z,z+.71,'inox')
                item(a,'council',x+1.084*u,-4.755+.579*v,z,angle=u*pi/2,variant=2)


def build(l,p,n,z,t):
    label='门厅、值班室与配电间' if n==1 else '活动室 220' if not p.five and n==2 else '活动室'
    with room(l,n,label,refs=REF,evidence='四月分层修缮图与五月梁柱图',notes=NOTE) as q:
        a=shift(q,p.hall[0],0)
        a.m.props.update(outer_shell=True,hall_columns=4)
        for x in (-p.width,p.width):
            for y in ((-1.95 if p.five else -1.05),-p.depth):
                b=z if n>1 else z-(.30 if p.five else .47)
                a.block(x,y,.40,.40,b,t,'roomwall')
        corners(a,p,n,z,t)
        if p.five:
            a.block(-6.52,-1.45,2.14,.944,z,t,'paver')
            for u in (-7,-6.032):
                a.block(u,-.965,.889,.091,z+.12,z+2.45,'pewter')
                a.block(u+.333,-.903,.043,.052,z+.89,z+1.21,'inox')
        if n==1:entrance(a,p,z,t)
        else:
            upper(a,p,n,z,t)
            a.m.props.update(drawing_area_m2=75.73 if p.five else 74.4,capacity_limit=50)
    if p.five and n==2:
        with room(l,n,'活动室 · 维修课堂长桌与幕布',refs='ZSH5-01 / S58CAD',evidence='维修前实景拟合',
                  notes='2024 年南五舍照片。示例放在二层，楼层、长桌朝向、椅数与修缮后陈设未核实。') as q:
            q.m.props.update(seat_count=16)
            seminar(shift(q,p.hall[0],0),z)
    if not p.five and n==2:
        with room(l,n,'活动室 · 桌椅示意',refs=REF,evidence='示意陈设',
                  notes='桌椅只示意活动区域，不代表实际布置或容量。') as q:
            q.m.props.update(seat_count=8)
            study(shift(q,p.hall[0],0),z)
