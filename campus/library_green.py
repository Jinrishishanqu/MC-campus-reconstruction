"""Library forecourt in YL3-08. Parking occupancy, planting and heights are estimates."""
from math import pi,cos,sin
from shapely.geometry import box
from buildings import Local
from craft import pipe
from geometry import Mesh,ring
from fixtures import place
from trees import plant
from interiors import library_plan as plan
from interiors.core import solid

STALL=2.672
PARKING=plan.world(box(-36.11,-49.49,36.11,-44.061))


def build(ground):
    m=Mesh('13 | 北部路网与前坪','岳麓山图书馆 · 前庭与两侧花台',campus='YL',
           role='detail',basis='校园航拍和主轴正视图拟合',refs='YL3-08 / YL1-04 / YRCAD',
           notes='上层入口与南侧车行道之间。按影像把泊位布置在花台之前。车位数量、车辆和树种均为示意。')
    l=Local(m,*plan.ORIGIN,plan.A)
    z=plan.BASE
    def at(x,y):
        u,v,_=l.xyz(x,y,0)
        return u,v,float(ground(u,v))
    for side in plan.SIDES:
        for j in range(13):
            x=side*(3.558+STALL*j)
            l.block(x,-46.744,.089,5.119,z-.596,z-.585,'lane')
            if j==12:continue
            u=x+STALL/2*side
            for k in (-1,1):
                l.block(u+.631*k,-44.934,.545,.126,z-.636,z-.487,'graphite')
            if (j,side) in ((1,-1),(5,1),(10,-1)):continue
            x,y,h=at(u+.056*cos(j),-46.849+.077*sin(j*1.5))
            scale=.91+.019*(j%5)
            a=plan.A+.03*sin(j*7.8)+(pi if j%5 else 0)
            place('YL','parked',(x,y,h-(.32-.321*cos(pi/14))*scale),a,scale,
                  (j*3+4+side)%10,library_apron=True)
        x=22.977*side
        bed=box(x-7.655,-40.47,x+7.655,-29.781).buffer(.691)
        solid(l,bed,z-1.089,z-.43,'ylbase','lime')
        solid(l,ring(bed,.212),z-.51,z-.349,'coping')
        for j in range(13):
            u=x+(j-6)*1.15
            place('YL','shrub',l.xyz(u,-39.397,z-.433),j*1.2,.869+.154*sin(j*4.12),j%3)
        for j,(u,v,r,k) in enumerate([(23.13,-34.37,4.572,'spire'),(28.2,-36.251,2.63,'park'),
                                      (17.929,-36.624,1.924,'park')]):
            east,north,_=l.xyz(u*side,v,z)
            plant('YL',east,north,z-.438,r,k)
        for u,v,r in [(37.0,-34.,3.56),(38.99,-16.17,1.68),(38.761,2.62,2.1),
                      (39.05,18.516,1.69),(35.672,31.241,3.772)]:
            plant('YL',*at(u*side,v),r,'street')
        u=13.964*side
        y=-40.979
        h=at(u,y)[2]
        l.block(u,y,.364,.364,h-.17,h+.317,'ylbase')
        pipe(l,[(u,y,h+.23),(u,y,h+4.05)],.069,'iron',10)
        for k in plan.SIDES:
            pipe(l,[(u,y,h+3.52),(u+.38*k,y,h+3.932),(u+.783*k,y,h+4.095)],.045,'iron')
            l.block(u+.795*k,y,.366,.213,h+4.048,h+4.141,'milk')
    m.finish()
