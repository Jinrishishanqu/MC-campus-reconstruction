"""Xiaoxiang sports halls. See 工程图件.md and interiors/arena_plan.py."""
from math import cos,pi,radians,sin
from fixtures import place
import numpy as np
from shapely.geometry import Point,Polygon,box
from architecture import register,SPORT
from geometry import Mesh
from buildings import Local
from interiors import arena_plan as p,aquatics,competition
from interiors.core import shift,rail,solid,flight
import arena_skin

H=p.TOP
IDS=(p.MAIN,p.ANNEX,p.LINK)


def walk(l,w,turn=False):
    """Three runs separated by broad landings. Both edges are modelled."""
    l.block(0,-.86,w,1.72,-.21,.18,'paver')
    runs=list(p.flights(turn))
    for j,(b,y,n,dz) in enumerate(runs):
        flight(l,0,y,b,w,n*.3,n*dz,n,material='gymapron',sides=())
        e=y+n*.3
        t=b+n*dz
        if j!=2:l.block(0,e+.6,w,1.204,t-.324,t,'gymapron')
        for u in (-w/2+.065,w/2-.065):
            l.beam((u,y,b-.07),(u,e,t-.077),.22,'ribs',.56)
            rail(l,(u,y,b+.08),(u,e,t+.08),finish='white',light=True)
            if j!=2:
                l.block(u,e+.6,.22,1.21,t-.34,t+.185,'ribs')
                rail(l,(u,e,t+.08),(u,e+1.2,t+.08),finish='white',light=True)
        if w>=4:
            for x in ((-w/4,0,w/4) if w>10 else (0,)):
                rail(l,(x,y+.047,b+.105),(x,e-.062,t),.91,pitch=.94,light=True)
                if j!=2:l.block(x,e+.584,.414,.712,-.06,t-.316,'arenaedge')
        if j!=2:
            for x in (-w*.401,w*.401):l.block(x,e+.58,.508,.533,-.072,t-.31,'ribs')


def platform():
    x,y,r,a=p.SPEC['link_arc']
    arc=[(x+r*cos(v),y+r*sin(v)) for v in np.linspace(0,radians(a),21)]
    west=Polygon([(-44,-9),(-53.1,-9),*arc,p.swing(-71.02,30.55),p.swing(-71.02,40.01),
                  p.swing(-46.62,40.01),p.swing(-46.62,74.2),p.swing(-32.62,74.2),
                  (-46.9,33.49),(-44,33.49)])
    west=west.union(box(-47.05,-53.48,-44.24,-8.95))
    # A daylight opening is visible behind the curved flight in GYMPHOTO-01.
    # Only the outer arc is dimensioned in the campus background.
    cut=Polygon([*((x+10.62*cos(t),y+10.62*sin(t))
                   for t in np.linspace(radians(27),radians(96),17)),
                 (-56.46,17.144),(-50.36,15.655),(-49.35,12.06)]).buffer(.625,quad_segs=4)
    assert west.contains(cut.buffer(2.6))
    west=west.difference(cut)
    east=box(44.21,16.2,52.15,30.2).union(box(44.21,-60.9,49.35,30.2))
    front=box(-43.46,-60.9,46.62,-56.41)
    return west,east.union(front),arc,cut


def links():
    west,east,arc,cut=platform()
    deck=west.union(east)
    m=register(p.LINK,'两馆连接平台与观众大阶梯',SPORT,'二层室外',H,'总图二层与航拍',
               'XDCAD / GYMPHOTO-01 / GYMPHOTO-12 / xxp3-03 / xxp4-04',
               '五组梯段按图中外包框。西南转角梯、矮平台与馆名墙按航拍拟合，标高与踏步数为估值。',
               geom=p.plan(deck))
    l=Local(m,*p.CENTRE,0)
    solid(l,deck,H-.586,H,'ribs','gymapron')
    for x in np.arange(-76,53,6.88):
        for y in np.arange(-58.64,58.6,6.87):
            if -44<x<21 and y<-56:continue
            if deck.buffer(-.46).contains(Point(x,y)):
                l.block(x,y,.628,.628,-.063,H-.412,'light')
                l.block(x,y,.86,.86,H-1.055,H-.57,'arenaedge')
    for x in (-37.46,-24.61,-11.76,1.09,13.94):
        l.block(x,-56.977,.612,.632,-.085,H-.518,'arenaedge')
    for x,y,a,w,d in p.stairs():
        walk(shift(l,x,y,a),w)
    def edge(a,b,h=H):
        rail(l,(*a,h),(*b,h),finish='arenasteel',light=True,pitch=1.46)
        l.beam((*a,h-.055),(*b,h-.055),.163,'light',.25)
    return_corner(l,edge)
    edge((-43.44,-60.846),(22.22,-60.846))
    edge((47.39,-60.847),(49.28,-60.847))
    edge((49.28,-60.847),(49.28,16.21))
    edge((52.098,16.23),(52.098,30.12))
    edge((52.098,30.12),(44.36,30.12))
    edge((-53.04,-8.96),arc[0])
    edge(arc[-1],p.swing(-71.02,30.62))
    rim=list(cut.exterior.coords)
    for a,b in zip(rim,rim[1:]):edge(a,b)
    for i,(a,b) in enumerate(zip(arc,arc[1:])):
        l.beam((*a,H-.18),(*b,H-.18),.34,'ribs',.729)
        for z in (.33,.65,1.09):l.beam((*a,H+z),(*b,H+z),.051,'metal')
        if not i%2:l.block(*a,.075,.075,H,H+1.105,'metal')
    edge(p.swing(-32.62,74.2),(-46.9,33.49))
    edge(p.swing(-46.62,74.2),p.swing(-36.12,74.2))
    edge((-48.87,-9),(-47.05,-9))
    edge((-46.975,-9),(-46.975,-53.48))
    # Lit soffit reveals the curve above the open ground-level shortcut.
    for x in (-73.1,-66.3,-59.5,-52.7,-45.9):
        for y in range(0,52,5):
            if west.buffer(-1.02).contains(Point(x,y)):
                l.block(x,y,1.41,.34,H-.671,H-.58,'striplight')
    m.finish()


def return_corner(l,edge):
    """Split landing seen between the low ticket wall and the main gallery."""
    low=p.LANDING
    west=box(-54.96,-60.92,-46.46,-47.295).union(box(-46.47,-56.48,-44.24,-47.295))
    west=west.difference(box(-47.05,-56.48,-44.2,-47.2))
    west=west.union(box(-46.46,-56.94,-44.24,-56.48))
    solid(l,west,low-.565,low,'ribs','gymapron')
    x,y,a,w=p.RETURN
    walk(shift(l,x,y,a),w,turn=True)
    for x,y,a,w in p.SHORT:
        lane=shift(l,x,y,a)
        flight(lane,0,0,low,w,3,H-low,10,'gymapron')
        if a==0:rail(lane,(0,.05,low+.167),(0,2.96,H),light=True)
    for x,y in [(-53.6,-47.86),(-48.29,-47.86),(-48.29,-58.23)]:
        l.block(x,y,.61,.615,-.09,low-.49,'light')
    edge((-50.5,-47.35),(-47.119,-47.35),low)
    edge((-47.091,-47.35),(-47.091,-56.29),low)
    edge((-54.906,-47.35),(-54.906,-50.7),low)
    # The face tapers away from the platform. Back and east edges extend
    # beyond the footing. Vertical joints run between horizontal courses.
    for b,width,caption in [(shift(l,-54.946,-61.031),9.67,'中南大学体育馆'),
                            (shift(l,-54.946,-61.031,-pi/2),9.94,'中南大学')]:
        h=low+1.129
        sign=1 if caption=='中南大学体育馆' else -1
        def column(r,z,v=0):
            return (sign*r*(width+z*.197),v,z)
        for j in range(5):
            z0,z1=j*h/5-.018,(j+1)*h/5
            for i in range(5):
                a,c=i/5,(i+1)/5
                b.face([column(a,z0),column(c,z0),column(c,z1),column(a,z1)],'creamfloor')
                b.beam(column(c,z0,-.006),column(c,z1,-.006),.026,'pewter')
            b.beam(column(0,z1,-.007),column(1,z1,-.007),.033,'pewter')
        b.face([column(0,h,.23),column(1,h,.23),column(1,0,.23),column(0,0,.23)],'ribs')
        b.face([column(1,0),column(1,0,.23),column(1,h,.23),column(1,h)],'ribs')
        b.block(sign*(width+1.256)/2,.096,width+1.256,.28,h,h+.073,'charcoal')
        c=width*.5+.083 if caption=='中南大学体育馆' else -width*.393
        b.sign(caption,c,-.039,4.259,.861,'cocoa',spacing=1.205)
        b.sign('CENTRAL SOUTH UNIVERSITY',c,-.046,3.715,.223,'cocoa')


def forecourt():
    m=Mesh(SPORT,'门前广场 · 树池、铺地和车位',campus='XX',role='detail',
           parent_osm='way/'+str(p.LINK),refs='xxp3-03 / xxp4-04 / GYMPHOTO-01',
           basis='两幅招生网航拍对照屋角与外梯',
           notes='三排树池、铺地图案和灯柱按照片推定。自行车为示意，不记录车辆信息。')
    l=Local(m,*p.CENTRE,0)
    for j,(x,y,w) in enumerate(p.BEDS):
        l.block(x,y,w,2.262,-.12,.334,'cocoa')
        l.block(x,y,w-.24,2.035,.334,.392,'soil')
        l.block(x,y,w-.3,1.934,.39,.595,'hedgerow')
        for i in range(15):
            if (i+j)%6 not in (0,2):
                u=x+(i-7)*.957
                place('XX','bike',l.xyz(u,y+2.43+.12*sin(i),.018),pi/2+.123*cos(i+j),variant=(i+j)%5)
        for i in range(j+1,9):
            place('XX','bike',l.xyz(x+(i-2)*.873,y-2.391,.018),-pi/2+.23*sin(i),variant=i%5)
    for i in range(20):
        if i in (9,18):continue
        place('XX','bike',l.xyz(-56.354+.225*sin(i),-58.31+i*1.021,.018),.169*cos(i),variant=i%5)
    for x in [-45.35,-25.46,-5.57,14.32]:
        l.block(x,-65.518,.513,.51,-.04,.223,'base')
        l.block(x,-65.518,.25,.257,.205,2.732,'pewter')
        l.block(x,-65.518,.243,.249,2.732,3.72,'lanelight')
        l.block(x,-65.518,.271,.273,3.692,3.824,'metal')
    for i in range(25):
        x=-44.71+i*2.711
        if i in (4,9,14,20):continue
        l.block(x,-60.437,.079,4.81,.009,.019,'markwhite')
        l.block(x+.29,-62.846,.663,.074,.009,.019,'markwhite')
    # Small "I love CSU" installation in front of the westernmost tree.
    l.block(-75.85,-46.945,5.817,.445,-.06,.201,'red')
    l.block(-78.399,-46.916,.181,.147,.199,1.33,'white')
    for sign in (-1,1):
        r=[(-77.477,-46.939,z) for z in (.316,1.072)]
        outline=[(x*sign-77.477,-47.054,z) for x,z in
                 [(0,.283),(.586,.854),(.613,1.114),(.477,1.339),(.206,1.359),(0,1.21)]]
        for a,b in zip(outline,outline[1:]):
            l.face([(r[1][0],-47.054,r[1][2]),a,b],'red')
            l.beam(a,b,.1,'red',.18)
    l.block(-74.923,-46.976,3.15,.173,.201,1.395,'inkblue')
    l.sign('CSU',-74.936,-47.087,.805,1.129,'white',spacing=.914)
    m.finish()


def pool():
    m=register(p.ANNEX,'游泳馆与羽毛球馆',SPORT,'地上 2 · 地下池槽',p.SPEC['heights'][1],
               '屋盖图及实景','XDCAD / BIM / GYMPHOTO-01 / GXSINA-07 / GXWATER / GXOPEN',
               '外形按总图轴线校正。池槽向下开挖，地下设备用房分隔待核。',geom=p.footprint())
    l=Local(m,*p.POOL,p.ANGLE)
    arena_skin.aquatics(l)
    m.finish()
    aquatics.interior(l)


def halls():
    m=register(p.MAIN,'体育馆 · 综合比赛馆',SPORT,'大跨 · 局部分层',p.SPEC['heights'][0],
               '屋盖平面与开馆资料','XDCAD / GYM / BIM / GYMPHOTO-01 / GXSINA / GXOPEN',
               '主跨 92.1 米，首层比赛场、二层环廊和三层训练区。未细分局部四、五层配套。',
               geom=p.podium())
    l=Local(m,*p.CENTRE,0)
    arena_skin.arena(l)
    m.finish()
    competition.interior(l)
    pool()
    links()
    forecourt()
