"""The two pools, east gallery, changing wing and upper badminton hall."""
from math import pi,cos,sin
import numpy as np
import shapely as sh
from shapely.geometry import box
from . import arena_plan as p
from .arena_parts import lattice,window,row
from .core import (flight,item,pipe,rail,room,shift,solid,turn_stair,stair_barrier,
                   panel,passage,LIBRARY)

D=p.GROUND
W=p.WATER
H=p.TOP
STEP=box(18.4,-19.2,22.6,-11.4)


def start(l,k):
    # Origin on the coping. Front of the stand is local -Y.
    l.block(0,.34,.406,.485,0,.52,'white')
    l.block(0,.09,.4,.032,.294,.48,'netblue')
    l.block(0,.35,.623,.793,.481,.562,'white')
    l.block(0,.35,.618,.792,.562,.589,'netblue')
    l.beam((-.285,.451,.593),(-.285,.686,.717),.033,'white',.046)
    l.beam((.285,.451,.593),(.285,.686,.717),.033,'white',.046)
    l.beam((0,.45,.587),(0,.69,.712),.53,'netblue',.041)
    pipe(l,[(-.208,.29,.454),(-.266,.04,.424),(-.266,-.055,.257),
            (.266,-.055,.257),(.266,.04,.424),(.208,.29,.454)],.021,'inox')
    for s in [-1,1]:
        l.beam((s*.201,.126,.338),(s*.201,-.053,.077),.029,'inox')
    l.sign(str(k),0,.087,.151,.158,'score')


def ladder(l,x,y,side):
    for s in (-1,1):
        v=y+s*.312
        a=[(x-.225*side,v,W-1.45),(x-.225*side,v,D+.483)]
        a.extend((x+side*(.114-.339*cos(t)),v,D+.483+.313*sin(t))
                 for t in np.linspace(pi/9,pi,9))
        a.append((x+side*.453,v,D))
        pipe(l,a,.025,'inox')
    for step in range(6):
        z=D-.083-step*.281
        l.block(x-.225*side,y,.138,.624,z-.04,z,'inox')


def basin(l,k):
    length,width,depth=p.SPEC['basins'][k]
    x,y=(p.COURT,p.TRAIN)[k]
    b=shift(l,x,y,pi/2 if k else 0)
    a,t=width/2,length/2
    floor=W-depth
    num=round(width/2.5)
    b.m.props.update(pool_length=length,pool_width=width,water_depth=depth,lanes=num)
    b.block(0,0,width+.76,length+.76,floor-.255,floor,'poolbottom')
    hole=box(-a,-t,a,t)
    outer=hole.buffer(.382,join_style=2)
    solid(b,outer.difference(hole),floor,D,'poolbottom','poolshell')
    solid(b,outer.buffer(.147,join_style=2).difference(outer),D-.016,D+.001,'arenaedge')
    # One surface with a visible basin below. Cut the actual land in terraces.site.
    b.face([(-a,-t,W),(a,-t,W),(a,t,W),(-a,t,W)],'poolwater')
    for i in range(num):
        u=-a+1.25+i*2.5
        b.block(u,0,.225,length-4,floor,floor+.009,'poolline')
        for s in [-1,1]:
            b.block(u,s*(t-2),1.01,.235,floor,floor+.01,'poolline')
            b.block(u,s*(t-.004),.238,.017,floor,D-.077,'poolline')
            b.block(u,s*(t-.006),.809,.02,W-.422,W-.205,'poolline')
            if not k:
                item(b,'startblock',u,s*t,D,0 if s==1 else pi,variant=(num-i-1 if s==1 else i))
    # The end marking, centre markers and links are separate from the floor stripes.
    for i in range(num+1):
        u=(-a+2.5*i) if 0<i<num else (1 if i else -1)*(a-.094)
        col='teal' if i in (0,num) else ('netyellow' if abs(i-num/2)<=1 else 'netblue')
        points=[-t,-t+4.99,-.168,.168,t-4.99,t]
        for j,(start,end) in enumerate(zip(points,points[1:])):
            pipe(b,[(u,start,W+.024),(u,end,W+.024)],.063,
                 col if j in (1,3) else 'bleacher',7)
        for m in np.arange(-t+.44,t,.56):
            b.block(u,m,.137,.025,W+.009,W+.076,'poolwall')
    for s in [-1,1]:
        for v in (-t+1.62,t-1.62):ladder(b,s*a,v,s)
        for v in np.arange(-t+2,t,4):
            b.block(s*(a-.022),v,.047,.38,W-.63,W-.445,'lanelight')
    for u in np.arange(-a+.25,a,.25):
        b.block(u,0,.009,length,floor,floor+.003,'poolwall')
    for v in np.arange(-t+.501,t,.5):
        b.block(0,v,width,.009,floor,floor+.004,'poolwall')


def gallery(l):
    # Six rows with breaks for real aisle steps. Photo-based allocation of the
    # opening-day capacity. The six ranks themselves have not been surveyed.
    l.m.props['seat_type']='pool'
    b=shift(l,10.44,-5.9,-pi/2)
    b.block(0,-.6,44.6,1.2,D,1.961,'light')
    b.block(0,-1.13,44.6,.186,1.96,2.473,'light')
    rail(b,(-22.2,-1.13,2.468),(22.2,-1.13,2.468),.49,pitch=2,light=True)
    groups=[19,20,19,19]
    for j in range(6):
        z=1.96+j*.39
        v=.445+j*.89
        b.block(0,v,44.6,.891,D,z,'light')
        u=-21.44
        for i,n in enumerate(groups):
            row(b,u+n*.25,v,z,n,'waterseat')
            u+=n*.5
            if i<3:
                if j:
                    b.block(u+.712,v-.665,1.425,.445,z-.396,z-.195,'poolshell')
                u+=1.425
    for x in (-22.24,22.24):
        rail(b,(x,-.3,1.96),(x,5.3,4.02),pitch=1.2)
    # Both side stairs lead to the gallery front walkway.
    for sign in [-1,1]:
        step=shift(b,sign*25.5,-.59,sign*pi/2)
        flight(step,0,0,D,1.2,3.2,1.96-D,10)
    b.block(0,5.98,44.6,1.28,D,3.91,'poolshell')
    rail(b,(-22.3,6.56,3.91),(22.3,6.56,3.91),light=True)
    assert l.m.props['seat_count']==p.SEATS['pool']


LIBRARY.update(startblock=('泳池出发台',start))

def changing(l):
    # Separate wet-side entries and a screened row of lockers. The tender
    # confirms the type of room, but does not locate the individual partitions.
    side=shift(l,17.11,0,pi/2)
    for y in (-27.25,5.52,15.72):
        l.block(20.58,y,6.9,.14,D,H-.39,'roomwall')
    panel(side,-27.25,15.72,0,D,H-.39,'roomwall',
          [(y,1.93,D,D+2.36) for y in (-23.4,1.65,11.3)])
    for y in (-23.4,1.65,11.3):
        passage(side,y,0,D,1.93,2.36,leaf=None)
    for v in (-23.4,1.65):
        l.block(19.48,v,.144,3.6,D,D+2.45,'roomwall')
        l.block(21.2,v,.66,3.7,D+.31,D+.424,'timber')
        for j in [-1,1]:l.block(21.2,v+j*1.351,.37,.22,D,D+.325,'charcoal')
        for j in range(14):
            y=v+(j-6.5)*.41
            l.block(23.04,y,.553,.397,D,D+1.95,'poolwall')
            for z in (D+.03,D+.99):
                l.block(22.747,y,.051,.39,z,z+.926,'white' if j%4 else 'poolshell')
                l.block(22.69,y+.09,.065,.058,z+.452,z+.571,'score')
        side.sign('更衣室',v,.117,D+2.724,.34)
    turn_stair(l,20.5,-19.2,D,H-D,4.2,7.8)


def soffit(l):
    w,d=p.WIDTH,p.DEPTH
    solid(l,box(-w,-d,w,d-13.08).union(box(-21.4,d-13.08,17.4,d)).difference(STEP),
          H-.55,H-.44,'poolwall')
    for x in np.arange(-20.95,16.64,.277):
        l.block(x,0,.042,74.9,H-.632,H-.545,'arenaedge')
    for y in (-29,-17,-5,7,19,30.4):
        l.block(-3.3,y,34,.105,H-.861,H-.741,'charcoal')
        for x in np.arange(-19,13,3.6):
            l.block(x,y,.299,.287,H-1.147,H-.83,'midnight')
            l.block(x,y,.236,.231,H-1.183,H-1.145,'striplight')
        for x in (-16,-7,2,11):
            l.block(x,y,.038,.038,H-.85,H-.55,'arenaedge')


def upper(l):
    w,d=p.WIDTH,p.DEPTH
    area=box(-w,-d,w,d-13.08).union(box(-21.4,d-13.08,17.4,d))
    solid(l,area.difference(STEP),H-.44,H,'arenaedge','pooldeck')
    stair_barrier(l,20.5,-19.2,H,4.2,7.8,top=True)
    solid(l,box(-21.26,-27.15,17.27,37.45),H,H+.09,'courtwood')
    for j,(x,y) in enumerate(p.badminton()):
        item(l,'shuttle',x,y,H+.108,pi/2,variant=1)
    l.m.props['court_count']=j+1
    # Glazed south lobby, two tall long walls and return grilles.
    panel(l,-21.36,17.36,-27.21,H,H+1.1,'gymapron',[(-2.91,4.92,H,H+3)])
    window(l,-21.32,-5.37,-27.21,H+1.1,20.67,bars=(10.7,14.5,18.24))
    window(l,-.45,17.35,-27.21,H+1.1,20.67,bars=(10.7,14.5,18.24))
    window(l,-5.37,-.45,-27.21,10.08,20.67,bars=(10.7,14.5,18.24))
    passage(l,-2.91,-27.21,H,4.92,3.16,leaf=None)
    l.sign('羽毛球馆',-2.91,-27.405,H+3.512,.429,'inkblue')
    for s in [-1,1]:
        x=-2+s*17.766
        b=shift(l,x,0,pi*.5)
        doors=(-22.6,-6.03,10.5,21.6) if s>0 else (-22.6,-6.03)
        panel(b,-27.25,37.42,0,H,10.943,'roomwall',[(y,2.023,H,H+2.47) for y in doors])
        for y in doors:
            passage(b,y,0,H,2.023,2.47,leaf=None)
            b.block(y,.136*s,2.601,.137,H+2.55,H+2.937,'netblue')
        for y in np.arange(-25.37,35.66,4.11):
            b.block(y,.021*s,2.6,.14,11.28,13.84,'charcoal')
            for z in np.arange(11.3,13.81,.21):
                b.block(y,.105*s,2.583,.07,z,z+.047,'pewter')
        for y in doors:
            for u in (-1,1):
                b.block(y+u*1.124,s*.118,.191,.11,H,H+2.83,'netblue')
    for x in (-21,17):
        for y in (-28.4,-33.7):
            l.block(x,y,.41,.45,H,15.281,'white')
    for x in (-16.8,-7.9,1.0):
        l.block(x,-29.27,4,.65,H+.39,H+.495,'timber')
        for u in (-1,1):l.block(x+u*1.85,-29.27,.173,.584,H,H+.42,'inkblue')


def interior(l):
    with room(l,1,'泳池大厅与更衣翼',refs='GYMPHOTO-07 / GXQ1557 / GXSINA-05 / GXSINA-06',
              notes='泳池方向据池畔照片推定。更衣室和楼梯位置、照明和顶棚高度为示意。') as b:
        area=box(-p.WIDTH,-p.DEPTH,p.WIDTH,102.37-p.V).union(box(-21.4,102.37-p.V,17.4,p.DEPTH))
        solid(b,area.difference(p.basin(0).union(p.basin(1)).buffer(.38,join_style=2)),
              -.092,D,'base','pooldeck')
        changing(b)
    for k,title in enumerate(('十道比赛池与出发台','横置训练池')):
        with room(l,1,title,refs='GXWATER / GXSINA-06 / GXOPEN-07 / GYMPHOTO-07',
                  evidence='设备项目资料和实景',
                  notes='水长、宽和深度据设备方资料。池壁厚与池间走道为示意。') as b:
            basin(b,k)
    with room(l,1,'池畔看台',refs='GXOPEN / GXSINA-05',
              evidence='开馆总数，分排拟合') as b:gallery(b)
    with room(l,1,'泳池吊顶与灯架',refs='GYMPHOTO-07',ceiling=True) as b:soffit(b)
    with room(l,2,'羽毛球馆 · 十四片场地与前廊',
              refs='GXOPEN / GXSINA / GXQ1833 / GXART-06 / GXOPEN-05 / GXOPEN-08 / GXBADMIN',
              evidence='楼层和场地数量见报道，分排推定') as b:upper(b)
    with room(l,2,'通高屋架和场灯',ceiling=True,refs='XDCAD / GXOPEN-08') as b:
        for v in p.SPEC['annex_folds'][1::2]:
            y=v-p.V-.23
            lattice(b,-21.37,17.37,y,18.42,20.773,10,depth=.68,r=.159)
            if v>110:continue
            for x in (-17.6,-9.5,-2,5.5,13.6):
                b.block(x,y,.08,.08,17.94,18.482,'galv')
                b.block(x,y,1.226,.524,17.851,17.953,'arenaedge')
                b.block(x,y,1.05,.44,17.824,17.85,'striplight')
