"""External stair and hall cutaways. GYMPHOTO-01, 06, 07, 08, 10 and 11."""
from math import atan2,cos,hypot,pi,radians,sin
import numpy as np
from shapely.geometry import LineString
from geometry import Mesh,disk,ring
from buildings import Local,PALETTE

GROUP='19 | 潇湘场馆剖看'
PALETTE.update(courtwood='d7ac72', bleacher='bd3432', amber='d78135', teal='207e75',
               upper='2775a4',aqua='56b6c9')
ARC=[((-539,36),(-527,55),(-505,55)),((-482,31),(-481,50),(-505,55))]


def arc():
    m=Mesh('06 | 场馆','两馆广场 · 弧形大阶梯',campus='XX',role='detail',
           refs='GYMPHOTO-01 / GYMPHOTO-12',basis='承建方航拍拟合',
           notes='两馆前坪的弧形梯，转折点和平台连接为示意。')
    for a,b,c in ARC:
        def p(t):return tuple(x*(1-t)**2+2*y*(1-t)*t+z*t*t for x,y,z in zip(a,b,c))
        def rail(t,s):
            x,y=p(t)
            u,v=p(t+.0001)
            d=hypot(u-x,v-y)
            return x-(v-y)*s/d,y+(u-x)*s/d
        for j in range(48):
            t=j/48
            x,y=p(t)
            u,v=p(t+1/48)
            angle=atan2(v-y,u-x)
            z=.14+5.87*(j+1)/48
            m.block((x+u)/2,(y+v)/2,hypot(u-x,v-y)+.24,4.3,max(0,z-.75),z,'paver',angle)
            if j%12==7:
                m.block(x,y,.7,3.75,0,z-.32,'tile',angle)
            for s in (-2.03,2.03):
                m.beam((*rail(t,s),z+1),(*rail(t+1/48,s),z+1.12),.15,'tile')
                if not j%2:m.block(*rail(t,s),.11,.11,z-.24,z+1,'pewter')
    m.block(-505,54,5,5,5.17,6.05,'tile')
    for p,q in [((-526,19),(-528,31)),((-515,20),(-518,35)),((-504,21),(-505,39)),((-491,21),(-493,32))]:
        m.prism(LineString([p,q]).buffer(.92),.04,.44,'wall','hedge')
    m.finish()


def courts():
    m=Mesh(GROUP,'体育馆 · 比赛场与看台示意',campus='XX',role='inside',
           parent_osm='way/983556518',unit='1F',storey=1,part='比赛场与看台',ceiling=False,
           refs='GYMPHOTO-06 / GYMPHOTO-08 / GYMPHOTO-10 / GYMPHOTO-11 / GYM-SPORT',
           basis='场地实景配色与功能示意',notes='只展示比赛区域，场地尺寸和座席排布为游览示意。')
    l=Local(m,-446,48.5,0)
    l.block(0,0,85,116,.1,.32,'base')
    l.block(0,0,34,58,.31,.42,'courtwood')
    for s in [-1,1]:
        l.block(s*7.5,0,.18,28,.42,.45,'white')
        l.block(0,s*14,15,.18,.42,.45,'white')
        l.block(0,s*11.07,4.9,5.8,.421,.44,'amber')
        m.flat(ring(disk(l.x,l.y+s*8.11,1.78),.16),.48,'white')
        l.block(0,16*s,.34,.32,.4,4.16,'inkblue')
        l.block(0,s*14,1.92,.16,2.91,4.14,'chalk')
        l.beam((0,16*s,3.5),(0,14*s,3.5),.27,'metal')
        m.flat(ring(disk(l.x,l.y+s*13.66,.33),.066),3.49,'red')
        for i in range(19):
            upper=i>=12
            u=(12.85+i*1.18+(4.09 if upper else 0))*s
            h=.5+i*.61+(3.72 if upper else 0)
            color=('upper' if i>=16 else 'teal') if upper else ('amber' if i>=7 else 'bleacher')
            l.block(u,0,1.19,54,.31,h,'tile')
            for z in [-20,-6.6,6.6,20]:
                l.block(u,z,.76,11.91,h,h+.44,color)
                l.block(u+s*.32,z,.16,11.91,h+.43,h+.95,color)
            if not upper:
                l.block(0,u+9*s,25.36,1.18,.31,h,'base')
                for v in (-6.39,6.39):
                    l.block(v,u+9*s,11.51,.84,h,h+.62,color)
    l.block(0,0,15,.18,.42,.46,'white')
    m.flat(ring(disk(l.x,l.y,1.83),.14),.47,'white')
    for v in np.arange(-52,55,8.68):
        l.beam((-44,v,24.18),(44,v,24.18),.46,'metal')
        l.beam((-44,v,27.32),(44,v,27.32),.34,'tile')
        for i in range(20):
            u=-44+i*4.4
            l.beam((u,v,27.23 if i%2 else 24.21),(u+4.4,v,24.21 if i%2 else 27.23),.21,'tile')
    m.finish()
    m=Mesh(GROUP,'游泳馆 · 泳道和出发台示意',campus='XX',role='inside',
           parent_osm='way/1253865410',unit='1F',storey=1,part='泳道与出发台',ceiling=False,
           refs='GYMPHOTO-07 / GYM-SPORT',basis='场地实景配色与功能示意',
           notes='主池十道按常见竞赛池布局示意。没有从照片量取池长或深度。')
    l=Local(m,-541,83,radians(20))
    l.block(0,0,44,69,.1,.42,'plaza')
    l.block(-3,0,25,50,.42,.45,'aqua')
    for i in range(11):
        x=-15.5+i*2.5
        l.block(x,0,.16,50,.46,.54,'blue' if i%2 else 'white')
        for side in (-1,1):
            l.block(x,side*22.5,.17,5,.54,.59,'bleacher')
            if i<10:
                l.block(x+1.25,side*25.83,.84,.63,.35,1.04,'light')
                l.block(x+1.25,side*25.83,1.04,.79,1,1.22,'upper')
    for i in range(6):
        l.block(13+i*1.34,0,1.35,49,.41,.91+.7*i,'base')
        l.block(13+i*1.34,0,1,49,.91+.7*i,1.58+.7*i,'upper')
    m.finish()


def generate():
    arc()
    courts()
