"""East of Yudai Lake. See RLXXB for *neighbouring* finish and roof datums.

The 2023 exhibit predates construction of the medical building. The latest
photographs, map and proposed elevations constrain different parts of the scene.
"""
from math import pi, cos, sin, atan2, radians
import numpy as np
import shapely as sh
from shapely.affinity import rotate
from shapely.geometry import box,LineString,Point

from buildings import Local
from geometry import dirside,ring,Mesh,rot
from layout import GEOM

REVISIONS={
    21214696:('医学生命科学大楼',5,22.35,'封顶照＋设计效果图',
              'RLXXB / MEDBASE / MEDTOP-01 / MEDENG-02 / MEDLIFT / MRENDER-02',
              '北邻玉带湖，地上五层。天井据封顶照和底图，门廊、竖向窗带与绿化屋顶取设计意向，未核实竣工饰面。'),
    382863581:('物理学院（物理大楼）',6,22.48,'局部屋面标注＋影像拟合',
              'RLXXB / MEDBASE-01 / MEDTOP-01 / MEDENG-06 / PHYST',
              '北翼图载 ±0 为 34.67 米，局部五、六层屋面 53.40、57.15 米。翼段交界与南侧按轮廓和照片近似。'),
    382863583:('建筑与艺术学院（艺术楼）',4,20.19,'局部屋面标注＋影像拟合',
              'RLXXB / MEDTOP-01 / ARTALUM-01 / ARTG24-10 / DESIGN / ARTG23-02',
              '图载南侧两段四层。楼面基准分别为 33.35 和 33.92 米，屋面 51.78 和 51.82 米。北段高度与门廊位置推定。'),
    382873097:('化学化工学院（化学楼）',6,24.13,'局部屋面标注＋影像拟合',
              'RLXXB / CHEMWALK-01 / MEDENG-02 / MEDTOP-01 / CHEMT-02',
              '图载 ±0 为 34.94 米。北翼六层、中央五层及局部六层，屋面高程 54.71 至 59.07 米。未测部分沿用相邻段。')
}


def frame(m,p,theta):
    return Local(m,p.centroid.x,p.centroid.y,radians(theta))


def medical(m,p,n,h):
    a=radians(22.62)
    l=frame(m,p,22.62)
    def rect(x,y,u,v):
        return rotate(box(l.x+x,l.y+y,l.x+u,l.y+v),a,origin=(l.x,l.y),use_radians=True)

    # Retain the irregular recesses on the inner face of the roof. Between
    # the two main volumes, the western slot is from the design image only.
    base=p.difference(rect(-37,-5.6,-12.8,5.14))
    base=base.difference(rect(-37,29.82,-16.37,36.55))
    base=base.difference(rect(-16.5,29.42,8.56,37.24))
    m.prism(p,-1.83,.06,'base','plaza')
    m.prism(base,.06,8.44,'wall')
    m.prism(p,8.44,h-.49,'tile','roof')
    m.prism(ring(p,.37),h-.5,h+.04,'pearl')
    m.prism(p.buffer(-1.5,join_style=2),h-.49,h-.3,'turf')
    for x,y,ang,length in dirside(p):
        if length<3.8:continue
        wall=Local(m,x,y,ang)
        # The courtyard has two setback corners and a continuous grid.
        if length<45:
            levels=range(5)
            for j in levels:
                b=(0,4.24,8.56,13,17.39)[j]
                wall.block(length*.5,-.067,length-.48,.212,b+.7,b+3.36,'tinted')
            for x in np.linspace(.27,length-.27,round(length/3.77)+1):
                wall.block(x,-.21,.27,.31,.84,h-.76,'light')
    # Local +Y faces Yudai Lake, -X faces the street by the bridge.
    for sign in (-1,1):
        side=sign*34.37
        for j in range(3):
            b=8.74+j*4.29
            for i in range(-5,6):
                mid=i*4.41
                l.block(mid,side,4.08,.33,b+.41,b+3.79,'tinted' if j<2 else 'sky')
                for dx in (-1.17,0,1.17):
                    l.block(mid+dx,side+sign*.21,.091,.165,b+.41,b+3.79,'iron')
                l.block(mid,side+sign*.23,4.08,.147,b+2.85,b+2.96,'metal')
                l.block(mid,side+sign*.27,4.16,.43,b-.12,b+.45,'base')
        for i in range(-4,5):
            l.block(i*4.41+2.21,side+.42*sign,.78,1.38,8.44,h-.56,'light')
        for i in (-1,1):
            l.block(i*29.2,side+sign*.11,9.68,.86,8.44,h-.24,'tile')
            l.block(i*29.2,side+sign*.58,.14,.16,8.63,h-.39,'wall')
        for z in (8.36,h-.94):
            l.block(0,side+.16*sign,69.14,.79,z,z+.43,'coping')
        # Long elevations are more closely subdivided at the rear.
        for u in np.linspace(-27.65,27.65,13):
            if sign==1 and u<10:continue
            l.block(u,side,3.16,.47,.9,7.75,'glass')
            l.block(u,side+sign*.26,3.22,.26,4.1,4.42,'pewter')
        # Adjacent volumes have different pier widths.
        for msign in (-1,1):
            for j in range(5):
                z=(0,4.24,8.58,12.98,17.39)[j]
                for u in np.linspace(8.37,30.85,6):
                    l.block(34.43*sign,u*msign,.46,2.89,z+.82,z+3.55,'glass')
                    l.block(34.69*sign,u*msign,.16,.128,z+.82,z+3.57,'metal')
                    l.block(34.74*sign,u*msign,.21,2.9,z+2.74,z+2.86,'base')
            for u in np.linspace(6.23,33.12,7):
                l.block(34.65*sign,u*msign,.94,.52,.46,h-.22,'pearl')
    l.block(-34.49,-.26,.78,11.37,8.45,h-1.85,'sky')
    for u in range(-5,6):
        l.block(-34.94,u,.16,.073,8.45,h-1.97,'iron')
    l.block(-4,29.54,23.15,.32,.29,8.32,'shade')
    for u in np.linspace(-15.48,7.45,13):
        l.block(u,29.83,.16,.42,.25,8.38,'metal')
    l.block(-4,30.1,24.18,.39,4.18,4.43,'base')
    l.block(18.22,35.66,31.67,5.45,.05,8.4,'wall')
    for u in np.arange(5.31,33.49,3.24):
        l.block(u,38.45,1.42,.27,1.47,7.27,'smoke')
        l.block(u,38.65,.12,.18,1.45,7.27,'pewter')
    l.block(-7.31,34.7,26.82,7.46,7.84,8.36,'pearl')
    for u in (-16.4,2.36):l.block(u,36.75,.78,.87,-.16,8.22,'plaster')
    for j in range(5):
        l.block(-6.87,40.71-j*.746,21.61,.81,-1.75,-.47+j*.16,'tile')
    l.block(-6.87,33.55,21.62,7.14,-1.56,.17,'paver')
    l.sign('医学生命科学大楼',-29.34,34.99,14.57,1.02,'gold',
           vertical=True,turn=pi,spacing=1.23)
    for u,v in [(-21,-5.89),(19.77,7.33)]:
        l.block(u,v,4.45,6.22,h-.32,h+.83,'pewter')
        l.block(u,v,4.75,6.54,h+.84,h+1.13,'coping')


def plate(m,p,n,h,*,floor=0,top=.51,style='science',gap=3.9):
    """Separate roof, parapet, reveal and flanking piers for one wing."""
    if p.is_empty:return
    wall='pewter' if style=='art' else 'wall' if style=='physics' else 'tile'
    m.prism(p,-1.9,floor+.5,'base')
    m.prism(p,floor+.5,h-.22,wall)
    m.prism(p.buffer(.14,join_style=2),h-.22,h,'coping','roof')
    m.prism(ring(p,.29),h,h+top,wall)
    for x,y,a,d in dirside(p.simplify(.235)):
        if d<3.6:continue
        l=Local(m,x,y,a)
        bays=max(1,round(d/gap))
        pitch=d/bays
        dz=(h-floor-.54)/n
        def panel(mid,v,w,z,t,color):
            l.face([(mid-w/2,v,z),(mid+w/2,v,z),(mid+w/2,v,t),(mid-w/2,v,t)],color)
        for i in range(bays):
            mid=(i+.5)*pitch
            w=pitch*(.82 if style=='art' else .65)
            for j in range(n):
                z=floor+dz*j+(.63 if style=='art' else .98)
                t=floor+dz*(j+1)-.49
                panel(mid,-.061,w,z,t,'smoke' if (i+j)%3 else 'glass')
                panel(mid,-.087,.088,z,t,'iron')
                panel(mid,-.091,w,t-.72,t-.64,'metal')
                if style=='science':
                    panel(mid,-.072,w*.95,z-.66,z,'base')
                    for b in np.arange(.12,.64,.177):
                        panel(mid,-.089,w*.95,z-b-.032,z-b+.032,'pearl')
            if i and style!='art' and i%3==0:
                l.block(i*pitch,-.246,.45,.65,floor+.5,h+.01,'pearl')
        if style=='art':
            l.block(d/2,-.19,d,.59,h-.78,h+.33,'pewter')
        else:
            for j in range(1,n+1):
                z=floor+j*dz
                l.block(d/2,-.13,d,.34,z-.25,z+.06,'light' if j==n else 'wall')


def wing(l,p,x1,y1,x2,y2):
    rect=rotate(box(l.x+x1,l.y+y1,l.x+x2,l.y+y2),l.a,origin=(l.x,l.y),use_radians=True)
    return sh.intersection(p,rect)


def physics(m,p,n,h):
    l=frame(m,p,21.7)
    high=wing(l,p,-42.2,17.6,31,40.18)
    plate(m,high,6,22.48,style='physics')
    rest=p.difference(high)
    plate(m,rest,5,18.73,style='physics')
    # The visible stair tower has two banks of high vertical panes.
    for x in (-28.27,16.45):
        l.block(x,39.82,10.1,5.12,-.45,23.67,'wall')
        for i in np.linspace(-3.75,3.75,6):
            l.block(x+i,42.47,.92,.22,.97,22.73,'tinted')
        for z in np.arange(2.53,22.77,1.86):
            l.block(x,42.61,9,.18,z,z+.11,'metal')
        l.block(x,39.8,10.84,5.62,23.67,24.21,'base')
    l.block(1,42.02,30,.72,-.24,1.52,'base')
    for i in range(6):
        l.block(-15.07+i*5.76,41.8,.67,1.12,.07,19.24,'tile')
    l.sign('物理学院',-37.28,39.61,20.75,1.33,'inkblue',turn=pi,spacing=1.22)
    for x,y in [(-24.3,21.22),(-6,-26.74)]:
        l.block(x,y,10.64,4.35,18.48 if y<0 else h,20.88 if y<0 else h+1.76,'tile')


def chemistry(m,p,n,h):
    l=frame(m,p,21.85)
    high=wing(l,p,-48,37.91,52,73)
    plate(m,high,6,24.13)
    rest=p.difference(high)
    limb=wing(l,rest,-19.81,-45,3.71,-19.1)
    plate(m,limb,6,23.45)
    rest=rest.difference(limb)
    east=wing(l,rest,3.71,-21.2,48,4.25)
    plate(m,east,5,19.86)
    plate(m,rest.difference(east),5,19.77)
    # Glazed canopy, mullions and fascia in CHEMWALK-01.
    l.block(-35.23,48.32,.617,15.39,.1,7.26,'glass')
    for v in np.arange(41.48,55.83,1.14):
        l.block(-35.54,v,.18,.113,.15,7.52,'charcoal')
        l.beam((-35.44,v,7.48),(-39.4,v,5.86),.081,'metal')
    l.block(-35.67,48.4,.18,15.73,3.15,4.38,'base')
    l.block(-37.42,48.4,4.56,16.14,5.64,5.77,'sky')
    l.sign('化学化工学院',-35.83,48.4,3.81,.78,'red',turn=-pi/2,spacing=1.44)
    for v in np.arange(40.56,56.52,1.57):
        l.block(-37.42,v,4.74,.14,5.45,5.67,'iron')
    for x,y,z in [(3,50.51,24.13),(-13,-6,19.77),(-7,-58,19.77)]:
        l.block(x,y,10.3,7.25,z,z+2.12,'wall')
        l.block(x,y,10.65,7.65,z+2.11,z+2.39,'coping')


def arts(m,p,n,h):
    l=frame(m,p,21.7)
    south=wing(l,p,-43,-61,30,-31.2)
    plate(m,south,4,18.47,floor=.57,top=1.69,style='art',gap=3.42)
    rest=p.difference(south)
    plate(m,rest,4,18.43,top=1.76,style='art',gap=3.64)
    # Position of the forecourt is an inference. The photograph constrains
    # the glass corner and round skylights, not the interior plan.
    q=Local(m,489.6,-612.7,radians(-69.84))
    q.block(0,-.67,22,2.01,.23,6.87,'glass')
    for u in np.linspace(-10.84,10.84,13):q.block(u,-1.74,.147,.216,.15,7.38,'charcoal')
    q.block(0,-1.72,21.95,.44,4,4.78,'pewter')
    for u in (-11.7,11.7):q.block(u,-1,1.22,3.86,-.49,7.63,'base')
    hood=rotate(box(q.x-12.4,q.y-7.21,q.x+12.4,q.y+1.5),q.a,origin=(q.x,q.y),use_radians=True)
    for u,diam in [(-8,.95),(-4.64,1.57),(.71,2.69),(6.77,2.18)]:
        g=Point(q.xyz(u,-4.07,0)[:2]).buffer(diam/2)
        hood=hood.difference(g)
        m.prism(g,7.72,7.84,'sky')
    m.prism(hood,7.08,7.93,'pewter')
    q.sign('建筑与艺术学院',0,-1.981,4.46,.56,'ivory',spacing=1.19)
    for k in range(5):q.block(0,-6.1+.56*k,22.52,.59,-1.41,-.29+.12*k,'stone')


def forecourt(ground):
    from landscape import surface
    m=Mesh('14 | 水榭与地标','潇湘 · 医学生命楼北侧前庭',campus='XX',role='detail',
           basis='设计效果图与地图拟合',refs='MRENDER-02 / MEDTOP-01 / RLXXB',
           notes='阶梯式铺地与草地参照设计图，台阶级数和建成情况待核。')
    l=frame(m,GEOM[21214696],22.62)
    def p(x,y):return l.xyz(x,y,0)[:2]
    approach=sh.Polygon([p(-17,40),p(4,40),p(4,76),p(-17,62.2)])
    def paving(poly,h,key):
        surface(m,poly,ground,h,key)
        for loop in (poly.exterior,*poly.interiors):
            path=sh.segmentize(loop,4)
            for (x,y),(a,b) in zip(path.coords,path.coords[1:]):
                t,u=ground(x,y)+h,ground(a,b)+h
                m.face([(x,y,t-.48),(a,b,u-.48),(a,b,u),(x,y,t)],'base')
    paving(approach,.056,'plaza')
    for j in range(5):
        pts=LineString([p(-15.2+4.36*j,40),p(-15.2+4.36*j,63+2.88*j)])
        paving(pts.buffer(.208,cap_style=2),.069,'base')
    for j in range(3):
        pts=LineString([p(4,47+j*8.19),p(36,47+j*8.19)])
        paving(pts.buffer(1.23,cap_style=2),.067,'tile')
    for x in (-19.9,7.24):
        for y in (46.47,54.44,62.65):
            u,v=p(x,y)
            z=ground(u,v)
            m.block(u,v,.28,.29,z-.65,z+5.29,'iron')
            m.block(u,v,1.53,.44,z+5.17,z+5.36,'pewter',l.a)
    m.finish()


CUSTOM={21214696:medical,382863581:physics,382863583:arts,382873097:chemistry}
