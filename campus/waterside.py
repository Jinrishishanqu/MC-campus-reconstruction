"""Walkable garden details in the two northern campuses."""
from math import sin,cos,tau,pi,radians,atan2,ceil
import numpy as np
import shapely as sh
from shapely.ops import nearest_points
from shapely.geometry import Point,LineString,box

from layout import GEOM,PONDS,PIERS,PAVILIONS,NAMES,NORTH_ROADS
from geometry import Mesh,ring,rot,dirside,lines
from buildings import Local
from craft import pipe,wall
from fixtures import lathe,place
import pavilions
import understory
from trees import plant

GROUP='14 | 水榭与地标'
REFS={'LN':'LN1-06 / LN1-09 / LN2-02 / LN2-03 / OFFICIAL26-86 / QUIZ-07 / WATER / GREEN',
      'YL':'YL2-03 / YL2-04 / GARDEN / WATER'}
HEIGHT={'LN':7.615,'YL':31.553}
MAIN=next(g for _,i,g,p in NORTH_ROADS if i==532664599)
MOON=(-315.65,870.65)
WALKS={'LN':[((-360.8,829.27),(-349.6,831.94)),
             ((-337.14,872.68),(-334.3,864.29)),((-311.18,868.86),PAVILIONS['LN'])],
       'YL':[((-1092.67,1965.814),(-1095.869,2006.743))]}
ANGL={'LN':atan2(2.67,22.31),'YL':radians(39.6)}
ENDPOINTS={'LN':[p for p,q in WALKS['LN']],'YL':list(WALKS['YL'][0])}


def waterline(ground,i):
    # One plane per pond, distinct from the variable elevation of its rim.
    return ground.base(GEOM[i])-.463


def mesh(c,title,**kw):
    return Mesh(GROUP,NAMES[c]+' · '+title,campus=c,role='detail',waterside=True,
                basis='航拍与校园相册拟合',refs=REFS[c],
                notes='根据岸线和俯拍图拟合桥位。檐部、石栏、门洞与铺地参考实景，间距与尺度估计。',**kw)


def path(coords,width):
    return LineString(coords).buffer(width*.5,cap_style=2,join_style=2)


def square(x,y,d,a):
    return sh.Polygon([rot(x,y,a,i*d,j*d) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]])


def deck(c):
    x,y=PAVILIONS[c]
    a=ANGL[c]
    if c=='YL':
        apron=square(x,y,3.21,a)
        main=path(WALKS[c][0],4.82)
        rest=path(PIERS[c],1.962)
        return sh.union_all([apron,main,rest,box(-1099.37,1980.39,-1094.2,1986.74)]),apron
    apron=square(x,y,4.038,a)
    shapes=[apron,path(PIERS[c],2.017)]
    shapes.extend(path(pair,1.95) for pair in WALKS[c][1:])
    for p,q,b in [((-346.1,850.09),(-350.11,850.27),-.034),((-324.84,859.86),(-324.18,856.04),a)]:
        shapes.extend([path([p,q],1.86),square(*q,1.354,b+pi/4)])
    return sh.union_all(shapes),apron


def carving(l,x,width,z):
    """Thin paired relief on the solid panels at the six-sided pavilion."""
    l.block(x,0,width,.092,z+.123,z+.551,'stone')
    for flip in (-1,1):
        d=flip*.056
        for side in (-1,1):
            loop=[(x-.36*width,d,z+.337),(x-.235*width,d,z+.337+side*.122),
                  (x+.23*width,d,z+.337+side*.122),(x+.36*width,d,z+.337)]
            for p,q in zip(loop,loop[1:]):l.beam(p,q,.018,'teatable')
        for j in range(4):
            a=j*pi/2
            l.beam((x+.122*cos(a),d,z+.337+.109*sin(a)),
                   (x-.122*sin(a),d,z+.337+.109*cos(a)),.022,'teatable')


def lattice(l,u,w,z):
    # Flower motif carved through the stone under the handrail (YL2-04).
    n=max(1,round(w/.533))
    for i in range(n):
        x=u+w*((i+.5)/n-.5)
        d=w/n
        h=z+.51
        l.block(x-.5*d,0,.049,.093,h-.22,h+.23,'concrete')
        l.block(x+.5*d-.017,0,.033,.093,h-.22,h+.23,'concrete')
        for k in range(4):
            a=pi*.25+pi*.5*k
            def petal(t,v):
                return (x+(cos(a)*t-sin(a)*v)*d,0,h+(sin(a)*t+cos(a)*v)*.457)
            flower=[petal(t,v) for t,v in
                    [(.07,.045),(.28,.13),(.408,.079),(.443,0),(.408,-.079),(.28,-.13),(.07,-.045)]]
            for p,q in zip(flower,flower[1:]):l.beam(p,q,.035,'stone',.064)
            l.beam(petal(.429,0),petal(.578,0),.046,'stone',.068)
        l.block(x,0,.108,.106,h-.049,h+.049,'teatable')


def rails(m,c,perimeter,apron):
    z=HEIGHT[c]
    cuts=sh.union_all([Point(p).buffer(1.51 if c=='LN' else 2.81) for p in ENDPOINTS[c]])
    pillars=set()
    for edge in lines(perimeter.difference(cuts)):
        for p,q in zip(edge.coords,edge.coords[1:]):
            x,y=p
            length=Point(p).distance(Point(q))
            if length<.16:continue
            a=atan2(q[1]-p[1],q[0]-p[0])
            l=Local(m,x,y,a)
            panel=apron.boundary.distance(Point(l.xyz(length*.5,0,0)[:2]))<.171
            stone=c=='YL' or panel
            divisions=max(1,round(length/(2.55 if stone else 3.541)))
            delta=length/divisions
            for i in range(divisions+1):
                u=i*delta
                key=tuple(round(v,2) for v in l.xyz(u,0,0)[:2])
                if key in pillars:continue
                pillars.add(key)
                if c=='YL':
                    l.block(u,0,.205,.217,z-.189,z+.994,'stone')
                    l.block(u,0,.236,.247,z+.895,z+.996,'coping')
                    lathe(l,u,0,[(z+.996,.094),(z+1.023,.11),(z+1.112,.069),
                                 (z+1.171,.076),(z+1.244,.027)],'stone',8)
                elif panel:
                    l.block(u,0,.203,.221,z-.166,z+.68,'stone')
                    for s in (-1,1):l.block(u,.082*s,.116,.104,z+.044,z+.597,'coping')
                else:
                    lathe(l,u,0,[(z-.13,.084),(z+.129,.088),(z+.64,.072),(z+.714,.067),
                                 (z+.77,.046),(z+.789,.01)],'stone',8)
            if stone:
                for h,t in ([(.253,.092),(.797,.14)] if c=='YL' else [(.141,.077),(.594,.124)]):
                    l.block(length*.5,0,length+.12,.207,z+h-t*.5,z+h+t*.5,'stone')
                for i in range(divisions):
                    if delta<.564:continue
                    if c=='YL':lattice(l,(i+.5)*delta,delta-.204,z)
                    else:carving(l,(i+.5)*delta,delta-.179,z)
            else:
                for h in (.227,.637):pipe(l,[(0,0,z+h),(length,0,z+h)],.024,'coral',7)
                for i in range(divisions):
                    for f in (.42,.58):
                        l.block((i+f)*delta,0,.016,.019,z+.216,z+.643,'terracotta')


def bridge(ground,c):
    z=HEIGHT[c]
    m=mesh(c,'半月湖 · 折桥、侧挑台与石墩' if c=='LN' else '求实路 · 跨池主桥和曲桥')
    shape,apron=deck(c)
    m.prism(shape,z-.268,z,'base','paver')
    m.prism(ring(shape,.136),z,z+.054,'stone','coping')
    supports=[(PIERS[c],2.02)]
    if c=='LN':supports.extend((coords,1.95) for coords in WALKS[c][1:])
    else:supports.append((WALKS[c][0],4.84))
    for pts,w in supports:
        for p,q in zip(pts,pts[1:]):
            l=Local(m,*p,atan2(q[1]-p[1],q[0]-p[0]))
            length=Point(p).distance(Point(q))
            for u in np.linspace(.0,length,max(1,round(length/4.94)),endpoint=False):
                if not GEOM[PONDS[c]].contains(Point(l.xyz(u,0,0)[:2])):continue
                l.block(u,0,.614,w-.426,z-2.38,z-.31,'base')
                l.block(u,0,.77,w-.045,z-.455,z-.255,'stone')
                l.block(u,0,.85,w-.297,z-1.627,z-1.043,'stone')
            for d in np.arange(1.26,length-.98,1.32):
                l.block(d,0,.016,w-.32,z-.006,z+.006,'base')
    for x,y in list(apron.exterior.coords)[:-1]:
        u,v=PAVILIONS[c]
        m.block(x*.83+u*.17,y*.83+v*.17,.85,.85,z-2.52,z-.245,'base',ANGL[c])
    for x,y in ENDPOINTS[c]:
        mid=next((q if p==(x,y) else p) for p,q in WALKS[c] if (x,y) in (p,q))
        a=atan2(y-mid[1],x-mid[0])
        l=Local(m,x,y,a)
        base=ground(*rot(x,y,a,1.98,0))
        n=max(2,ceil((z-base)/.157))
        for j in range(n):
            w=2.14 if c=='LN' else 4.92
            l.block((j+.5)*.361,0,.374,w,base-.57,z-(z-base)*j/n,'paver')
    m.finish()
    m=mesh(c,'水榭 · 透花石栏' if c=='YL' else '曲桥 · 红栏与亭基石栏')
    rails(m,c,shape.buffer(-.095,join_style=2).boundary,apron)
    m.finish()
    if c=='LN':
        for i,(x,y) in enumerate([(-350.11,850.27),(-324.18,856.04)]):
            b=.12 if i else -.031
            m=mesh(c,'曲桥 · 侧台 '+str(i+1))
            m.block(x,y,1.31,1.31,z-2.1,z-.262,'stone',pi/4+b)
            for u in (-.67,.67):
                m.block(*rot(x,y,b,u,.14),.431,1.02,z,z+.307,'stone',b)
            m.finish()
    lights=[(-348.78,842.8),(-340.43,861.33),(-311.49,857.55),(-320.42,861.273)] if c=='LN' else []
    for xy in lights:
        q=nearest_points(Point(xy),shape.buffer(-.196).boundary)[1]
        place(c,'light',(q.x,q.y,z),variant=1,waterside=True,refs=REFS[c])
    return shape


def screen(ground):
    from shapely.geometry import Polygon
    x,y=MOON
    a=.122
    m=mesh('LN','半月湖 · 月洞门、扇窗与花架')
    zz=ground(x,y)+.148
    l=Local(m,x,y,a)
    l.block(0,0,7.03,3.28,zz-.41,zz,'stone')
    for v in (-1.374,1.376):
        outer=box(-3.14,zz,3.14,zz+3.096)
        # Fan light above a deep sill, and a separate gateway with folded returns.
        shape=Polygon([(u,zz+d) for u,d in [(1.741,0),(1.518,1.31),(1.83,2.716),
                              (2.65,2.716),(2.919,1.34),(2.724,0)]])
        outer=outer.difference(shape)
        def arc(r,sign):
            return [(-.913+r*sin(t),zz+.218+r*cos(t))
                    for t in np.linspace(-.472*sign,.472*sign,16)]
        fan=Polygon(arc(2.59,1)+arc(1.44,-1))
        outer=outer.difference(fan)
        wall(l,outer,v-.109,v+.109,'chalk')
        wall(l,fan.buffer(.089,join_style=2).difference(fan),v-.151,v+.149,'tile')
        l.block(-.773,v,4.74,.263,zz,zz+.195,'tile')
    for side in (-1,1):
        sideframe=Local(m,*rot(x,y,a,side*3.095,0),a+pi/2)
        profile=box(-1.478,zz,1.478,zz+3.092)
        moon=Point(0,zz+1.279).buffer(1.221,quad_segs=24)
        wall(sideframe,profile.difference(moon),-.107,.107,'chalk')
        wall(sideframe,moon.buffer(.089).difference(moon),-.159,.159,'tile')
    for side in (-1,1):
        l.block(4.41,side*1.411,15.94,.34,zz+3.027,zz+3.22,'stone')
        for u in (5.98,8.83,11.86):
            l.block(u,1.374*side,.243,.244,zz-.54,zz+3.16,'tile')
    for u in np.arange(-3.404,12.451,.355):
        l.block(u,0,.126,3.77,zz+3.214,zz+3.406,'stone')
    for i in range(21):
        u=-3.022+i*.731
        v=sin(4*i)*1.17
        for side in (-1,1):
            place('LN','vine',l.xyz(u,v*.44+side*.938,zz+3.388),.3*i,(1.12,1.33,.96+.303*cos(i)),
                  i%3,role='planting',waterside=True)
    m.finish()


def model(ground):
    for code in PONDS:
        shape=bridge(ground,code)
        key=PONDS[code]
        understory.banks(ground,code,shape,GEOM[key],waterline(ground,key))
        name='半月湖 · 六角重檐亭' if code=='LN' else '荷花池 · 四角单檐亭'
        n=6 if code=='LN' else 4
        m=mesh(code,name+' · 柱础与梁架',sides=n)
        l=Local(m,*PAVILIONS[code],ANGL[code])
        z=pavilions.structure(l,HEIGHT[code],n)
        m.finish()
        m=mesh(code,name+' · 飞檐、滴水与瓦脊')
        pavilions.tiles(Local(m,*PAVILIONS[code],ANGL[code]),z,n)
        m.finish()
    screen(ground)
