"""Lunan walkways and small retaining works traced from the terrain insets."""
from math import ceil,pi
import numpy as np
import shapely as sh
from buildings import Local
from geometry import Mesh
from fixtures import place
from trees import plant
from lunan import COURT,DORM,TWIN,HALL,FLIGHTS
from shapely.geometry import Point,LineString


def strip(xy,width):
    return LineString(xy).buffer(width/2,quad_segs=5)


def rect(f,x,y,w,d):
    return sh.Polygon([f.xy(x+u*w/2,y+v*d/2) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]])


LAWN=Point(-349.41,720.93).buffer(3.82,quad_segs=12)
STEPS=sh.union_all([rect(f,0,f.length/2,f.width+3.75,f.length+6.2) for f in FLIGHTS])
RETAIN=sh.union_all([rect(DORM,10,4.02,72,8.08),
                     sh.box(-325,649,-305,682),sh.box(-395,696,-369,718)])
FINE=sh.union_all([sh.box(-344,649,-300,795),sh.box(-266,592,-181,631),
                   sh.box(-453,679,-325,739),sh.box(-410,771,-374,806),RETAIN]).buffer(.14,join_style=2)


def paths():
    # Main walk, two long planting beds along the road and the curved
    # return toward the east entrance. Leave the interior as planted ground.
    for w,xy in [
        (3.71,[(-445,704),(-441.2,708),(-442.9,727),(-443.8,747),(-444.4,762)]),
        (4.48,[(-442.9,746),(-437,743),(-431,739),(-424,734.5),(-421,732),
               (-420.6,729),(-422.3,724.9),(-423,720.8),(-422.1,717.1),
               (-420,714.5),(-415.8,712.74),(-401.1,708.1),(-389.1,706.3),
               (-380.6,706.7),(-352,708.9),(-333.8,710.8),(-329,711.4)]),
        (3.19,[(-435.8,742),(-432.1,717.5),(-431.1,712.2),(-428.1,709.7),
               (-407.1,701.7),(-399,700.5),(-390,700.8),(-366.3,702.7),(-331,705)]),
        (2.43,[(-422.7,733.7),(-417,738),(-412.4,739.9),(-408.4,739.7),
               (-406.3,737.9),(-406.3,734.6),(-408,730.5),(-411.74,724.7),
               (-413.1,721.7),(-412.3,718.7),(-408.6,713)]),
        (4.23,[(-392,711.6),(-377,712.4),(-343.7,715.4),(-335.8,716.1)]),
        (4.9,[(-374,737),(-363,737.2),(-344,739.4),(-335,741),(-331.2,744.5)]),
        (5.8,[(-334.1,754.2),(-334.9,744.7),(-333.6,727.1),(-330.9,702.7),(-325,699.7)]),
        (3.12,[(-365.9,736.1),(-356.8,726.2),(-352.6,721.1),(-352,715.3)]),
        (2.80,[(-364.2,735.1),(-359,731.2),(-349.7,728.3),(-342.4,725.9),(-342.9,738.8)]),
        (3.1,[(-320,651.6),COURT.xy(0,-2.2),COURT.xy(0,21.39)]),
        (3.28,[(-260.7,603.06),DORM.xy(-18,-2.2),DORM.xy(20,-2.2),(-214.1,602.28)]),
        (3.29,[(-258,562.7),(-250.7,562.9),(-244.35,566.2),(-242.3,568.6),
               (-224.3,570.37),(-214.7,569.3),(-207.1,565.5)]),
        (3.62,[(-252,505),(-299,500.63),(-300.6,492),(-297,487.8)]),
        (3.04,[(-250.9,505.6),(-241,504.1),(-229.2,502.5),(-223,488.1),(-216.4,481.4)])]:
        yield strip(xy,w)
    yield LAWN.buffer(2.21).difference(LAWN)
    for f in FLIGHTS:
        yield rect(f,0,f.length/2,f.width+.58,f.length+5.48)


def plazas():
    yield rect(HALL,0,-1.98,11.45,4.28)
    yield rect(TWIN[0],3.5,4.87,13.37,2.83)
    yield rect(TWIN[0],3.5,-1.99,14.46,4.21)
    yield rect(DORM,0,-1.5,16.6,3.4)
    yield rect(DORM,0,5.47,15.83,2.56)
    # Reconnect all three apron entrances on the north side of Eight.
    # The architectural north arrow faces down on this sheet.
    from interiors.dorm_plan import EIGHT
    for u,w in [(-7.05,4.52),(21.75,4.67),(27.15,9.34)]:
        points=[EIGHT.world(u+dx,-v,0)[:2] for dx,v in
                [(-w/2,8.6),(w/2,8.6),(w/2,16.25),(-w/2,16.25)]]
        yield sh.Polygon(points)


def stairs(f):
    court=f==COURT
    if court:
        name='球场西南入口'
        note='台阶位置、方向、宽度和图示分格取总图，级数按图示解释。坡顶与场地按附近标高拟合，栏杆推定。'
    elif f==DORM:
        name='五舍至六舍 · 宽梯'
        note='保留约 12.9 米宽、4.3 米深。图上九格为地形图示意，按两侧标高另估十二级。'
    else:
        name='一教后栋南阶' if f==HALL else '一教南侧并列下阶'
        note='图上轮廓与邻近高程点约束平台，级数按模型净高推测。后栋台地高度随建筑拟合。'
    m=Mesh('07 | 运动场地' if court else '13 | 北部路网与前坪','麓南 · '+name,
           campus='LN',role='pitch' if court else 'detail',
           basis='总图地形线和相邻注记',refs='S58CAD' if f==DORM else 'LNCAD',
           notes=note,field_steps=f.treads)
    l=Local(m,f.x,f.y,f.angle)
    depth=f.length/f.treads
    rise=(f.top-f.bottom)/f.treads
    for k in range(f.treads):
        v=depth*(k+.5)
        h=f.top-k*rise
        l.block(0,v,f.width,depth+.012,f.bottom-.37,h-.016,'base')
        l.block(0,v,f.width+.036,depth+.024,h-.057,h+.006,'stone')
        l.block(0,v+.5*depth-.046,f.width-.07,.047,h+.005,h+.012,'ivory')
        if f==DORM:
            for u in (-4.3,0,4.3):l.block(u,v,.019,depth-.15,h+.002,h+.009,'pewter')
    for v,z in [(-.334,f.top),(f.length+.348,f.bottom)]:
        l.block(0,v,f.width+.048,.706,z-.465,z+.006,'paver')
    for s in (-1,1):
        x=s*(f.width/2-.037)
        l.beam((x,0,f.top+.104),(x,f.length,f.bottom+.104),.141,'tile',.266)
        if not (court or f==DORM):continue
        for off in (.579,.97):
            l.beam((x,0,f.top+off),(x,f.length,f.bottom+off),.052,'galv')
            for v,h,d in [(0,f.top,-1),(f.length,f.bottom,1)]:
                l.beam((x,v,h+off),(x,v+d*.328,h+off),.052,'galv')
        for t in np.linspace(0,1,1+ceil(f.length/1.3)):
            h=f.top-(f.top-f.bottom)*t
            l.block(x,t*f.length,.049,.049,h-.05,h+.97,'galv')
    m.finish()


def draw(ground):
    for f in (DORM,*TWIN,HALL):stairs(f)
    m=Mesh('14 | 水榭与地标','麓南 · 一教弧道、圆池与五舍南侧挡墙',
           campus='LN',role='detail',basis='两幅总图地形及交通线',
           refs='LNCAD / S58CAD',notes='铺地按图线转折拟合，挡墙高度取平台高差。花池、树种、坐凳与栏杆推定。')
    # A small circular planter at the foot of the north-south walk.
    x,y=LAWN.centroid.coords[0]
    z=ground(x,y)
    m.prism(LAWN,z-.67,z+.287,'stone')
    m.prism(LAWN.buffer(-.23),z+.283,z+.31,'soil')
    plant('LN',x,y,z+.3,3.18,'street')
    for j in range(18):
        theta=j*pi/9
        place('LN','shrub',(x+2.833*np.cos(theta),y+2.833*np.sin(theta),z+.309),
              theta,(.86,.812,.799),j%4,'planting')
    for x,y,r in [(-415.6,730.5,3.44),(-409.7,718.45,2.65),(-421.29,708.33,2.43),
                  (-402.2,704.31,2.84),(-396.67,704.6,2.44),(-362.23,705.7,2.04),
                  (-353.49,706.24,2.37),(-342.64,707.31,2.02),(-433.63,726.33,2.58)]:
        plant('LN',x,y,ground(x,y),r,'street')
    # The landing adjacent to the hall is wider than its steps. Use a
    # separate plinth so the upper flight does not end above a grass bank.
    l=Local(m,HALL.x,HALL.y,HALL.angle)
    l.block(0,-3.27,11.45,5.19,3.84,4.747,'base')
    l.block(0,-3.27,11.51,5.202,4.745,HALL.top+.006,'stone')
    l.block(0,-.339,11.46,.697,3.84,HALL.top-.038,'base')
    for s in (-1,1):
        l.block(s*3.99,-.336,3.27,.681,HALL.top-.04,HALL.top+.006,'stone')
        l.block(s*4.03,-.116,3.26,.21,4.81,5.027,'pewter')
        l.block(s*5.62,-2.21,.18,4.29,4.8,5.028,'pewter')
        for j in range(4):
            place('LN','shrub',l.xyz(s*4.02,-.85-j*.838,4.83),j*.78,
                  (1.23,.77,.685),j,'planting')
    # The two parallel lower flights flank a short planted strip.
    l=Local(m,TWIN[0].x,TWIN[0].y,TWIN[0].angle)
    l.block(3.48,1.53,2.51,3.89,3.924,5.09,'base')
    l.block(3.48,1.53,2.594,3.922,5.075,5.173,'stone')
    l.block(3.48,1.53,2.19,3.51,5.165,5.21,'soil')
    for j in range(4):
        place('LN','shrub',l.xyz(3.48,.187+j*.91,5.206),j*pi,
              (1.48,.916,.621),j,'planting')
    # End returns follow the edge of the lower apron in S58CAD. Leave
    # the stair opening and both landings free of rail and coping.
    l=Local(m,DORM.x,DORM.y,DORM.angle)
    for a,b in [(-21.78,-6.53),(6.53,46.36)]:
        u=.5*(a+b)
        l.block(u,4.04,b-a,.364,2.68,5.184,'base')
        l.block(u,4.04,b-a,.426,5.174,5.272,'stone')
        for x in np.linspace(a,b,1+ceil((b-a)/1.71)):
            l.block(x,4.04,.066,.066,5.25,6.23,'iron')
        for z in (5.59,6.216):l.block(u,4.04,b-a,.088,z,z+.061,'iron')
    m.finish()
