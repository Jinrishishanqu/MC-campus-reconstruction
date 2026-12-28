"""Three occupied levels of the main hall. Room positions are illustrative."""
from math import pi
import numpy as np
import shapely as sh
from shapely.geometry import box
from . import arena_plan as p,arena_games,bleachers
from .arena_parts import lattice
from .bleachers import UPPER
from .core import (room,solid,rail,flight,turn_stair,stair_barrier,shift,panel,
                   passage,item,LIBRARY)
from .furnish import theatre_row

D=p.GROUND
H=p.TOP
EXTENT=box(-44.286,-56.47,44.286,56.47)
MID=box(-27.392,-42.02,27.392,42.02)
HIGH=box(-34.532,-42.25,34.532,42.25)
X0=37.35
Y0=37.1
W=4.25
RUN=7.83
WELLS=sh.union_all([box(x-W/2,y,x+W/2,y+RUN) for x in (-X0,X0)
                     for y in (Y0,-Y0-RUN)])


def stairs(l,k):
    for x in (-X0,X0):
        for sign in (-1,1):
            b=shift(l,x,sign*Y0,0 if sign>0 else pi)
            if k<3:
                z,dz=[(D,H-D),(H,UPPER-H)][k-1]
                turn_stair(b,0,0,z,dz,W,RUN)
            if k>1:stair_barrier(b,0,0,H if k==2 else UPPER,W,RUN,top=k==3)


def press(l):
    # Local X spans the room, -Y at the concourse entrance.
    l.block(0,4.89,12.337,8.1,D-.011,D+.019,'wallpanel')
    l.block(0,7.93,10.315,2.159,D+.018,D+.266,'walnut')
    l.block(0,7.458,7.85,.824,D+.266,D+1.033,'timber')
    l.block(0,7.458,8.,.919,D+1.03,D+1.099,'paleoak')
    for x in np.arange(-3.226,3.3,1.61):
        l.block(x,8.15,.594,.406,D+.266,D+.715,'interiorrug')
        l.block(x,8.301,.59,.094,D+.714,D+1.288,'interiorrug')
        l.beam((x,7.25,D+1.09),(x,7.351,D+1.34),.022,'charcoal')
        l.beam((x,7.351,D+1.34),(x,7.476,D+1.372),.043,'rubber')
    l.block(0,8.989,11.467,.155,D+.26,D+4.56,'inkblue')
    l.sign('中南大学',0,8.89,D+3.278,.796,'white',spacing=1.3)
    l.sign('CENTRAL SOUTH UNIVERSITY',0,8.89,D+2.537,.261,'white')
    for x in (-2.293,2.293):
        for j in range(5):
            item(l,'pressrow',x,1.49+j*1.07,D+.019,variant=(6,.593))


def athletes(l,officials):
    for sign in (-1,1):
        for j in range(11):
            y=1.48+j*.65
            u=sign*5.634
            l.block(u,y,.668,.643,D,D+2.27,'timber')
            l.block(u-sign*.346,y,.052,.587,D+.169,D+2.14,'paleoak')
            l.block(u-sign*.387,y,.051,.164,D+.984,D+1.13,'midnight')
            for z in (1.744,1.788,1.832):l.block(u-sign*.385,y,.043,.403,D+z,D+z+.012,'walnut')
        l.block(sign*3.9,4.4,.598,6.68,D+.34,D+.437,'wallpanel')
        for y in (1.5,4.4,7.3):l.block(sign*3.9,y,.478,.138,D,D+.345,'charcoal')
    if officials:
        l.block(0,3.384,3.09,1.469,D+.696,D+.783,'oak')
        for x in (-1.25,1.25):
            for y in (2.82,3.93):l.block(x,y,.088,.088,D,D+.715,'midnight')
        for i in (-1,1):
            item(l,'pressrow',0,3.384+i*1.237,D,0 if i<0 else pi,variant=(3,.746))
    l.block(0,9.08,4.123,.084,D+1.387,D+2.663,'chalkboard')
    l.block(0,9.01,4.19,.122,D+1.304,D+1.404,'galv')


def strength(l):
    # GXQ2106, HZ20210204-0199 lot two.
    l.block(-2.93,5.25,4.127,4.297,D,D+.111,'rubber')
    l.block(-2.93,5.25,2.02,4.28,D+.11,D+.118,'paleoak')
    for s in [-1,1]:
        x=-2.93+s*1.221
        l.block(x,6.13,.108,.108,D+.111,D+2.27,'inkblue')
        l.block(x,5.85,.179,1.5,D+.113,D+.247,'charcoal')
        l.block(x,5.985,.149,.275,D+1.342,D+1.394,'inox')
        for i in range(3):
            x0=-2.93+s*(1.39+i*.105)
            for j in range(16):
                y=5.938+.199*np.sin(j*pi/8)
                z=D+1.45+.199*np.cos(j*pi/8)
                l.beam((x0,5.938,D+1.45),(x0,y,z),.085,'midnight' if i!=1 else 'bleacher')
    l.beam((-4.84,5.938,D+1.45),(-1.02,5.938,D+1.45),.059,'inox')
    l.block(-2.93,5.25,.422,1.5,D+.513,D+.617,'shade')
    for y in (4.71,5.79):l.block(-2.93,y,.11,.11,D+.11,D+.542,'charcoal')
    for x in (1.57,4.47):
        for y in (2.823,6.747):
            l.block(x,y+.52,.931,.858,D,D+1.703,'charcoal')
            for u in (-.509,.509):
                l.block(x+u,y,.085,.72,D,D+2.355,'inox')
                l.beam((x+u,y-.78,D+.939),(x+u,y,D+2.023),.074,'inkblue')
            l.block(x,y,1.17,.34,D+2.22,D+2.365,'inkblue')
            l.block(x,y-.481,.594,.57,D+.412,D+.547,'midnight')
            l.block(x,y-.371,.269,.279,D,D+.416,'charcoal')
            for q in range(12):l.block(x,y+.069,.739,.18,D+.152+.117*q,D+.24+.117*q,'pewter')


LIBRARY.update(pressrow=('发布厅排椅',theatre_row))


def support(l):
    # Each of the two flank corridors is connected both to a stair and to
    # the main floor. Group the rooms by use. No inferred room numbers.
    refs='GXOPEN / GXBUILD / GXQ2106 / GXQ1557'
    for sign,titles in [(1,['运动员休息室','新闻发布厅']),(-1,['裁判休息室','健身房'])]:
        for i,title in enumerate(titles):
            with room(l,1,title+' · 布置推定',refs=refs,evidence='设施见校方资料，位置与陈设推定') as m:
                b=shift(m,sign*32.,-16.4+i*32.8,-sign*pi/2)
                panel(b,-6.601,6.601,0,D,H-.423,'roomwall',[(0,2.171,D,D+2.61)])
                passage(b,0,0,D,2.171,2.61)
                b.sign(title,0,-.125,D+3.114,.414,'inkblue',spacing=1.17)
                for s in (-1,1):
                    b.block(6.605*s,4.645,.188,9.412,D,H-.419,'roomwall')
                b.block(0,9.304,13.34,.188,D,H-.424,'roomwall')
                if title=='新闻发布厅':press(b)
                elif title=='健身房':strength(b)
                else:athletes(b,'裁判' in title)
                for x in (-4.5,0,4.5):
                    for y in (2,4.7,7.4):b.block(x,y,1.226,.611,H-.508,H-.41,'striplight')


def lower(l):
    with room(l,1,'首层环廊与南北门厅',refs='GXFLOOR / GXQ1557 / GXSINA-08') as b:
        solid(b,EXTENT.difference(box(-28,-49.22,28,49.22)),-.075,D,'base','plaza')
        stairs(b,1)
        for side in (-1,1):
            q=shift(b,28.179*side,0,-side*pi/2)
            holes=[(u,4.136,D,D+3.4) for u in (-37.5,-27.13,0,27.13,37.5)]
            panel(q,-42.21,42.21,0,D,H-.431,'roomwall',holes,.251)
            for y in np.arange(-47.63,50,8.644):
                q.block(y,2.273,.67,.675,D,H-.42,'white')
            for u in (-37.5,-27.13,0,27.13,37.5):
                passage(q,u,0,D,4.136,3.4,leaf=None)
            for x in (-34.,34.):
                q.block(x,11.32,4.56,1.026,D,D+1.102,'tile')
                q.block(x,11.32,4.72,1.146,D+1.088,D+1.194,'charcoal')
            for x in (-29,-12.5,12.5,29):
                # Simplified floor-directory panels in the two lobbies.
                b.block(x,52.6*side,1.783,.582,D,D+.16,'base')
                b.block(x,52.6*side,1.629,.121,D+.16,D+2.593,'inkblue')
                for z in (.6,.91,1.22,1.53):b.block(x,52.6*side,1.244,.153,D+z,D+z+.109,'ribs')
        b.sign('体育馆',0,-56.751,H-1.301,.891,'white',spacing=1.534)
    support(l)

def concourse(l):
    with room(l,2,'室外平台入口与中层环廊',refs='XDCAD / GXSINA-01 / GXOPEN-10') as b:
        solid(b,EXTENT.difference(MID).difference(WELLS),H-.411,H,'ribs','gymapron')
        stairs(b,2)
        for sign in (-1,1):
            q=shift(b,0,0,-sign*pi/2)
            # The middle access galleries pass under the green ranks.
            panel(q,-42.34,42.34,31.12,H,9.8,'roomwall',
                  [(u,3.463,H,H+2.257) for u in (-36,-24,-12,0,12,24,36)])
            half,rows=bleachers.split('teal',sign,True)
            for i,(u,d,n) in enumerate(rows[:-1]):
                a=u+d/2+bleachers.AISLE/2
                face=1 if a<0 else -1
                stair=shift(q,a-face*5.73,30.148,-face*pi/2)
                flight(stair,0,0,H,1.533,4.947,9.673-H,17,sides=())
                rail(stair,(-.741*face,.05,H+.121),(-.741*face,4.901,9.718),light=True)
                q.block(a,30.171,1.623,1.84,9.396,9.673,'gymapron')
            # Short half steps at the rear of each fixed sector.
            for side in (True,False):
                half,sectors=bleachers.split('amber',sign,side)
                _,count,x,y,z,tread,rise=bleachers.RANKS['amber']
                a=(sign*x,0,-sign*pi/2) if side else (0,y*sign,0 if sign>0 else pi)
                edge=shift(b,*a)
                for x,w,_ in sectors[:-1]:
                    edge.block(x+w/2+bleachers.AISLE/2,count*tread-.217,bleachers.AISLE,
                               .44,H-rise,H-rise*.5,'arenaedge')
            for x in (-31.63,31.63):
                b.block(x,48.615*sign,4.687,1.174,H,H+1.04,'tile')
                b.block(x,48.615*sign,4.931,1.262,H+1.04,H+1.146,'inkblue')
            for y in np.arange(-41.23,42.,8.246):
                q.block(y,42.521,.543,.707,H,UPPER-.328,'white')
                if abs(y)<36.33:
                    q.block(y,36.01,1.267,.568,UPPER-.425,UPPER-.346,'striplight')
            # The brighter side behind the retracted divider is kept as a lobby.
            r=shift(b,0,0,0 if sign==1 else pi)
            panel(r,-31.21,31.21,42.31,H,UPPER-.26,'roomwall',
                  [(u,2.6,H,H+2.62) for u in (-27.1,-18,-9,0,9,18,27.1)])
    with room(l,3,'高区平台与角部回转梯',refs='GXOPEN / GXSINA / GXSINA-01 / GXOPEN-10',
              evidence='上层活动看台与球场共用，层高示意') as b:
        solid(b,EXTENT.difference(HIGH).difference(WELLS),UPPER-.346,UPPER,'light','courtwood')
        stairs(b,3)
        for sign in (-1,1):
            q=shift(b,0,0,-sign*pi/2)
            for x in (-37.563,37.563):
                rail(q,(x-4.391,34.576,UPPER),(x+4.391,34.576,UPPER),light=True)
            for _,(x,w,n) in enumerate(bleachers.split('teal',sign,True)[1][:-1]):
                q.block(x+w/2+bleachers.AISLE/2,34.326,bleachers.AISLE,.419,
                        UPPER-.403,UPPER-.201,'arenaedge')
            r=shift(b,0,0,0 if sign>0 else pi)
            # Perforated upper panels, vents and end-wall scoreboard.
            r.block(0,42.525,69.47,.426,UPPER,25.961,'roomwall')
            for y in np.arange(-31,32,2.05):
                r.block(y,42.284,.171,.119,19.571,19.737,'midnight')
            for x in (-18.533,-12.438,12.438,18.533):
                r.block(x,42.254,3.737,.221,14.211,15.769,'score')
                for z in np.arange(14.24,15.77,.159):
                    r.block(x,42.116,3.783,.055,z,z+.035,'pewter')
            if sign<0:
                r.block(0,42.103,12.52,.421,16.083,22.175,'score')
                r.block(0,41.871,11.957,.054,16.36,21.93,'inkblue')
                r.sign('中南大学',0,41.781,19.55,1.448,'white',spacing=1.272)
                r.sign('CENTRAL SOUTH UNIVERSITY',0,41.755,18.047,.543,'ribs')
            else:
                for x in np.linspace(-30.648,30.648,43):
                    r.block(x,42.251,.055,.22,UPPER,24.993,'arenaedge')
                r.block(0,42.208,43.345,.276,UPPER,13.862,'midnight')
                r.sign('中南大学',0,42.041,12.686,1.166,'arenaedge',spacing=1.512)
            # Opening-day photos show a continuous strip of side ventilation.
            q.block(0,44.169,84.675,.287,UPPER,26.652,'roomwall')
            for y in np.arange(-38.545,40.,1.992):
                q.block(y,44.0,.205,.108,20.89,21.103,'midnight')
                q.block(y,44.,1.847,.059,22.73,22.778,'arenaedge')
            for y in (42.258,-42.258):
                q.block(y,39.529,.242,9.34,UPPER+3.75,25.793,'roomwall')


def truss(l):
    with room(l,3,'三角形空间桁架与灯桥',refs='XDCAD / GXSINA / GYMPHOTO-06 / GYMPHOTO-10',
              evidence='主跨与屋盖位置有据，弦杆、腹杆和灯桥据照片拟合',ceiling=True) as b:
        span=p.SPEC['span']
        half=span/2
        # Main joints follow the returns between the metal folds.
        f=p.SPEC['main_folds']
        runs=[(a+c)*.5 for a,c in zip(f[1:-1:2],f[2::2])]
        for i,y in enumerate(runs):
            lattice(b,-half,half,y,22.976,26.106,21,depth=1.317,r=.237)
            for s in [-1,1]:
                b.block(s*43.67,y,.788,1.155,UPPER,23.328,'white')
                b.beam((s*43.67,y,19.31),(s*40.1,y,23.01),.538,'ribs')
            if abs(y)>42:continue
            for x in np.arange(-33.186,35.,5.524):
                b.beam((x,y,22.136),(x,y,22.98),.062,'charcoal')
                b.block(x,y,.647,.571,22.089,22.296,'midnight')
                b.block(x,y,.498,.474,22.037,22.09,'striplight')
            if i%2==0:
                for s in (-1,1):
                    x=s*24.974
                    b.beam((x,y,20.54),(x,y,22.98),.059,'charcoal')
                    for k in range(5):
                        b.block(x+s*k*.071,y,.614,1.173,21.878-k*.38,22.234-k*.38,'midnight')
        for x in np.linspace(-43.22,43.22,17):
            b.block(x,0,.184,112.834,26.022,26.399,'arenasteel')
        for x in (-29,-15,15,29):
            b.block(x,.48,1.07,86.58,23.21,24.12,'busduct')
            for y in np.arange(-42.,43.,2.16):
                b.block(x,y,1.147,.064,23.16,24.143,'metal')
        for x in (-21.6,21.6):
            b.block(x,0,1.153,84.537,23.113,23.242,'charcoal')
            for s in (-1,1):
                rail(b,(x+s*.553,-42.15,23.241),(x+s*.553,42.15,23.241),light=True,pitch=1.827)


def interior(l):
    lower(l)
    concourse(l)
    arena_games.court(l)
    bleachers.assemble(l)
    truss(l)
