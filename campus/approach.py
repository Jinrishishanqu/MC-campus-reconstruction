"""Entrance avenue, pool parterres and the sloping edge of the vehicle yard.

The local origin is at the south bank, halfway between the two outside corners.
YL3-06 (near nadir), YL2-07 (oblique) and YL3-09 (reverse) jointly constrain
the paths. Historical levels run out south of the pond. Slopes here are fitted.
"""
from math import cos,sin,tau,atan2,ceil,radians
import numpy as np
import shapely as sh
from shapely.affinity import affine_transform
from shapely.geometry import box,Point,LineString,Polygon

from layout import GEOM
from geometry import Mesh,PALETTE,disk
from trees import plant

GROUP='14 | 水榭与地标'
A=atan2(10.56,71.94)
C,S=cos(A),sin(A)
X,Y=-884.3,1422.8
PALETTE.update(yew='3d631f',plumhedge='542432',springbud='859c32',azalea='974458',
               calendula='e99930',gardensoil='533c32',clipped='536f2a',mortar='8c8887')


def world(g):
    return affine_transform(g,[C,-S,S,C,X,Y])


def gardens():
    # South exedra and two axial walks. Do not pave the whole north lawn.
    outer=Point(0,2).buffer(43.4,quad_segs=27).intersection(box(-44,-45,44,-8))
    path=sh.union_all([outer,box(-37.3,-10.4,37.3,2),box(-14,-6,13,6.45),
                       box(-38.3,81.2,37.8,128.9),box(-3.2,122,4,132.5)])
    return world(path)


def road_shapes():
    # Pavement widens around the existing island, then funnels into two
    # separate mapped one-way lanes. Keep both lanes visible at the throat.
    p=GEOM[1023634498].centroid
    a=radians(7.42)
    extra=Polygon([(-14,-11),(-9,-14),(10,-14),(15,-8),(15,6),(11,18),
                   (5.4,34),(-5.4,34),(-11,18),(-15,5)])
    return [affine_transform(extra,[cos(a),-sin(a),sin(a),cos(a),p.x,p.y]),
            GEOM[712603885].buffer(-.55)]


def verge():
    """Reserve space for trees and avoid duplicate randomized placements."""
    return sh.union_all([gardens(),world(box(-43,0,43,123)),
        LineString([(-853,1159),(-880,1362)]).buffer(15.4)]).buffer(1.1)


def ellipsoid(m,x,y,z,r,h,key,n=12):
    pts=[]
    faces=[]
    for j,t in enumerate([-.83,-.42,.12,.63,.938]):
        for i in range(n):
            u=i*tau/n
            a=r*(1-t*t)**.42*(1+.031*sin(u*5+t*3))
            pts.append((x+a*cos(u),y+a*sin(u),z+t*h))
            if j:
                k=(j-1)*n+i
                b=(j-1)*n+(i+1)%n
                faces.append((k,b,b+n,k+n))
    faces.extend([tuple(reversed(range(n))),tuple(range(4*n,5*n))])
    m.add(pts,faces,key)


def line(m,points,ground,w,b,t,key,step=2.2):
    for p,q in zip(points,points[1:]):
        xy=np.linspace(p,q,1+max(1,ceil(np.linalg.norm(np.subtract(p,q))/step)))
        h=ground(*xy.T)+(b+t)*.5
        xyz=np.column_stack((xy,h))
        for i,j in zip(xyz,xyz[1:]):m.beam(i,j,w,key,t-b)


def pond(ground):
    from buildings import Local
    m=Mesh(GROUP,'岳麓山 · 校碑、观云池两岸与云麓园',role='detail',campus='YL',
        basis='俯拍对位、地图水线与反向地面照',
        refs='YL2-07 / YL2-08 / YL3-06 / YL3-09 / YL4-02 / GARDEN / FLAGC-02 / FLEETG-03 / ANNIVERSARY-01',
        notes='水池西南、东南角定向。半圆园地和北岸花坛按近垂直俯拍估算。花色、灯杆、坡型为示意，节庆摆件未固定。')
    l=Local(m,X,Y,A)
    def xy(u,v):return l.xyz(u,v,0)[:2]
    def z(u,v):return ground(*xy(u,v))
    def border(coords,w,h,key='clipped',base=-.19):
        line(m,[xy(*k) for k in coords],ground,w,base,h,key)
    def shrub(u,v,r,h=1,key='yew'):
        x,y=xy(u,v)
        ellipsoid(m,x,y,ground(x,y)+h*.55,r,h*.61,key)
    def row(a,b,y,count,r,h):
        for j,u in enumerate(np.linspace(a,b,count)):
            shrub(u,y,r,h,('clipped','yew','springbud')[j%3])
    # Fit the eight edges including the projecting belvedere on the south bank.
    # A single offset polygon avoids a discontinuity at its two obtuse corners.
    edge=GEOM[218455262].buffer(.54,join_style=2).exterior
    for p,q in zip(edge.coords,list(edge.coords)[1:]):
        count=round(np.linalg.norm(np.subtract(p,q))/2.16)
        pts=np.linspace(p,q,count+1)
        line(m,pts,ground,.43,-.34,.11,'pewter')
        for r,t in zip(pts,pts[1:]):
            x,y=r
            h=ground(x,y)
            m.block(x,y,.234,.234,h-.23,h+1.062,'stone',A)
            m.block(x,y,.313,.313,h+.99,h+1.11,'ivory',A)
            v=ground(*t)
            for low,high,width in [(.19,.27,.185),(.92,1.036,.178)]:
                m.beam((x,y,h+(low+high)/2),(*t,v+(low+high)/2),width,'tile',high-low)
            for j in range(1,6):
                a,b=r+(t-r)*j/6
                base=h+(v-h)*j/6
                m.block(a,b,.085,.115,base+.24,base+.94,'stone',A)
    # Sloped southern parterre. The inscribed stone is offset to the left of
    # the axial flower bed when seen from the one-way loop.
    for side in (-1,1):
        def uv(seq):return [(side*u,v) for u,v in seq]
        border(uv([(10.35,-14),(31.5,-14),(34.8,-15),(35,-18),
                   (32,-23),(25.5,-29),(17.6,-33.3),(10.3,-34.3),(10.35,-27)]),.76,.84)
        border(uv([(12,-16),(29,-16),(32,-18.4),(28,-24),(21,-28.1),
                   (13.5,-30.4),(13.4,-27.5),(16.6,-21),(12,-16)]),1.22,.5,'springbud')
        for u,v,r in [(17.6,-20.8,2.95),(21,-23.1,2.36),(26.4,-19.9,2.61),(15.8,-27,1.4)]:
            shrub(side*u,v,r,2.27,'clipped')
        for j in range(5):shrub(side*(7.54+3.55*j),-15.95,1.635,1.55,'plumhedge')
        for xs in [(3.5,14.8),(15.8,31)]:
            a,b=[t*side for t in xs]
            border([(a,-3.47),(b,-3.47)],3.75,.214,'gardensoil')
            row(a+side*1.25,b-side*1.25,-3.47,3 if abs(b)<15 else 4,1.475,1.24)
        row(4.9*side,30.6*side,-11.37,9,.98,.83)
        border(uv([(6,-12.95),(32,-12.95)]),1.2,1.05,'yew')
        for i in range(8):
            u=side*(7.7+3.14*i)
            # Trellis posts and shallow slatted beams on the south bank.
            l.block(u,-13.12,.11,.135,z(u,-13.12)-.12,z(u,-13.12)+2.67,'pewter')
            for k in range(3):
                l.block(u+k*side,-13.12,.142,1.57,z(u,-13.12)+2.56,z(u,-13.12)+2.72,'yew')
        border(uv([(7.68,-13.12),(31.68,-13.12)]),.173,2.5,'iron',2.32)
    x,y=xy(0,-22.55)
    h=ground(x,y)
    for r,top,key in [(4.73,.28,'pewter'),(4.56,.37,'stone'),(4.44,.47,'gardensoil'),(4.35,.58,'plumhedge')]:
        m.prism(disk(x,y,r,42),h-.64,h+top,key)
    for j in range(5):
        u,v=cos(j*tau/5),sin(j*tau/5)
        m.beam((x+.74*u,y+.74*v,h+.62),(x+3.7*u,y+3.7*v,h+.62),.87,'springbud',.23)
    border([(-6.7,-32.63),(6.7,-32.63)],6.44,.278,'stone')
    border([(-6.61,-32.63),(6.61,-32.63)],6.08,.363,'plumhedge')
    # Three planted initials are low relief, in the plane of the bed.
    seq=[(-2.39,-31.38),(-3.04,-30.93),(-4.77,-30.93),(-5.52,-31.72),
         (-5.52,-33.48),(-4.73,-34.17),(-3.02,-34.17),(-2.33,-33.65)]
    border(seq,.54,.64,'calendula',.33)
    border([(1.46,-31.18),(.87,-30.94),(-.93,-30.94),(-1.48,-31.44),(-1.48,-32.13),
            (-.85,-32.58),(.82,-32.58),(1.37,-33),(1.37,-33.75),(.76,-34.2),
            (-1.11,-34.2),(-1.53,-33.77)],.53,.64,'calendula',.33)
    border([(2.47,-30.85),(2.47,-33.62),(3.1,-34.2),(4.86,-34.2),
            (5.44,-33.61),(5.44,-30.85)],.53,.64,'calendula',.33)
    # White stone panels and dark plinth visible in YL4-02 and YL2-08.
    u,v=-9.78,-37.42
    h=z(u,v)
    l.block(u,v,10.44,2.14,h-.93,h+.55,'charcoal')
    l.block(u,v,9.62,1.68,h+.55,h+1.45,'iron')
    for j in range(8):
        l.block(u+(j-3.5)*1.15,v,1.139,1.19,h+1.45,h+4.25,'limestone')
    l.sign('中南大学',u,v-.61,h+3.15,1.36,'ink',spacing=1.674)
    l.sign('CENTRAL SOUTH UNIVERSITY',u,v-.62,h+2.05,.50,'redwood')
    # North garden. The central walk, two circular bushes and triangular
    # radial beds are individually fitted, rather than repeated crosses.
    for s in (-1,1):
        center=20.51*s
        for du,dv in [(0,10.96),(0,-9.71),(13.96,0),(-13.96,0),(13.87,8.24),
                      (-13.87,8.24),(14.2,-7.66),(-14.2,-7.66)]:
            length=np.hypot(du,dv)
            border([(center+du*t,98.13+dv*t) for t in (3.5/length,1)],1.1,.72,'yew')
        for du in (-1,1):
            for dv in (-1,1):
                def pt(a,b):return center+du*a,98.13+dv*b
                border([pt(4,9.38),pt(16.21,1.9),pt(16.21,9.38),pt(4,9.38)],.91,.65,'plumhedge')
                border([pt(6.85,8.13),pt(14.88,3.57),pt(14.88,8.16),pt(6.85,8.13)],1.12,.61,'springbud')
                shrub(*pt(13.86,7.29),.97,.87)
        border([(center+3.1*cos(t),98.13+3.1*sin(t)) for t in np.linspace(0,tau,25)],.64,.79,'springbud')
        shrub(center,98.13,2.79,1.83,'plumhedge')
        border([(3*s,84.11),(34.52*s,84.11)],1.81,.64,'springbud')
        row(12.9*s,31.9*s,120.55,5,1.9,1.7)
        border([(11.06*s,120.42),(34.19*s,120.42)],4.23,.18,'gardensoil')
        for k in range(9):
            a,b=xy(s*(39.88+.3*sin(k)),1.8+9.6*k)
            plant('YL',a,b,ground(a,b),4.8+.22*sin(k),'street')
    u,v=1.06,127.65
    h=z(u,v)
    l.block(u,v,9.6,2.06,h-.31,h+.98,'stone')
    l.block(u-.9,v-.25,4.96,2.29,h+.81,h+1.74,'stone')
    l.sign('云麓园',u-.9,v-1.41,h+1.24,.77,'red',spacing=1.11)
    for s in (-1,1):
        for j in range(9):shrub(37*s,136+j*8,1.72,1.74)
    m.finish()

def drive(ground):
    """Curb lines, tree strips and painted median on the divided avenue."""
    from buildings import Local
    m=Mesh(GROUP,'岳麓山 · 求知路与牌楼前坪',role='detail',campus='YL',
        basis='地图中心线与双向地面照',refs='OSM / EXPLOT / YL1-01 / YL4-01 / QUIZ-03 / ROADS25Y',
        notes='校门南侧为石铺安全岛。道路、树带宽度和岗亭据照片推定，具体改造区段未核。')
    p=GEOM[1023634498].centroid
    l=Local(m,p.x,p.y,radians(7.43))
    def xy(u,v):return l.xyz(u,v,0)[:2]
    def z(u,v):return ground(*xy(u,v))
    for s in [-1,1]:
        for first,last in [(37,122),(136,205),(219,229)]:
            line(m,[xy(s*4.83-.26,first),xy(s*4.83-.26,last)],ground,.24,-.32,.163,'tile')
            line(m,[xy(s*4.34-.26,first),xy(s*4.34-.26,last)],ground,.114,.043,.085,'lane')
            line(m,[xy(s*6.81-.26,first),xy(s*6.81-.26,last)],ground,3.48,-.22,.096,'paver')
            line(m,[xy(s*8.59-.26,first),xy(s*8.59-.26,last)],ground,.14,-.16,.153,'pewter')
            for k,v in enumerate(np.arange(first+1,last,8.32)):
                x,y=xy(s*10.01-.26,v)
                plant('YL',x,y,ground(x,y),4.22+.37*sin(.7*v),'street')
        line(m,[xy(s*.102-.26,37),xy(s*.102-.26,231)],ground,.066,.039,.086,'trim')
        # Two small pale pavilions flank the broad entrance in YL4-01.
        u,v=s*13.65,15.8
        h=z(u,v)
        l.block(u,v,2.34,2.45,h-.46,h+.98,'tile')
        l.block(u,v,2.26,2.32,h+.98,h+2.16,'tinted')
        for dx in (-1.079,1.079):
            for dy in (-1.15,1.15):l.block(u+dx,v+dy,.14,.15,h+.93,h+2.38,'tile')
        for dx in (-.52,.52):l.block(u+dx,v-1.167,.071,.075,h+.93,h+2.38,'tile')
        l.hip(u,v,2.75,2.66,h+2.45,.423,'slate')
        for j in range(3):
            a,b=xy(s*(7.92+j*.73),12.44)
            v0=ground(a,b)
            m.block(a,b,.266,.284,v0-.19,v0+.54,'calendula',l.a)
            m.block(a,b,.29,.3,v0+.23,v0+.34,'tile',l.a)
        for j in range(3):
            a,b=xy(s*(17.34+.64*j),21.3+6*j)
            plant('YL',a,b,ground(a,b),3.33,'spire')
            ellipsoid(m,a,b,ground(a,b)+.54,2.12,.73,'clipped')
    # Slender central refuge at the mouth of the avenue.
    for s in (-1,1):
        line(m,[xy(.31*s,13.72),xy(.31*s,32.82)],ground,.124,-.08,.199,'tile')
    line(m,[xy(0,13.72),xy(0,32.82)],ground,.53,-.115,.124,'pewter')
    for k in range(8):
        h=z(0,15.07+2.32*k)
        l.block(0,15.07+2.32*k,.09,.09,h+.13,h+.92,'ivory')
    line(m,[xy(0,15.07),xy(0,31.31)],ground,.093,.882,.96,'ivory')
    m.finish()


def depot(m,e,l,ground):
    """Simple open-sided parking runs on a sloping yard. No room count."""
    base=ground.base(e.shape)
    def here(u,v):
        x,y=l.xyz(u,v,0)[:2]
        return x,y,ground(x,y)-base
    def points(u,v,h=0):
        x,y,z=here(u,v)
        return x,y,z+h
    for y in [-20.04,18.03]:
        # Split the roof at two bays to follow the grade across the yard.
        for j in range(5):
            u=11*(j-2)
            h=here(u,y)[2]
            l.block(u,y,10.88,10.76,h+4.93,h+5.22,'zinc')
            l.block(u,y,10.91,10.68,h+4.73,h+4.93,'stone')
            for v in [y-4.83,y+4.83]:
                l.block(u,v,10.82,.26,h+4.32,h+4.78,'metal')
                for r in [u-5.1,u+5.1]:
                    g=here(r,v)[2]
                    l.block(r,v,.264,.28,g-.38,h+4.68,'pewter')
                    l.block(r,v,.5,.59,g-.31,g+.46,'stone')
            for u0 in (u-5,u-1.7,u+1.7):
                for a in np.arange(y-4.5,y+4.4,1.5):
                    m.beam(points(u0,a,.077),points(u0,a+1.5,.077),.124,'lane',.045)
    for j in range(-5,6):
        for k in range(2):
            m.beam(points(j*5,2+k*3,.089),points(j*5,5+k*3,.089),.1,'lane',.04)
