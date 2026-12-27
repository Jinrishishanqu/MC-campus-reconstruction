"""Tracks and fields. Roof and grandstand geometry are registered separately."""
from math import cos,sin,pi,tau,radians
import numpy as np
import shapely as sh
from shapely.geometry import LineString,Polygon,Point
from geometry import Mesh,ring,rot,PALETTE
from buildings import Local
from layout import GEOM,TRACKS,TRACK_LEVEL
from courts import GROUP,linked,outline,stripe,circle

PALETTE.update(grasslight='89ad61',grassdark='608944',matchgrass='b1ac68',sandbed='d6bb8e',
               running='b55649',edgered='a75346',rubbergreen='438676')
XFIELD=(-796.21,315.99,radians(20.965),.966)
STADIUM=(-672.12,-81.91,radians(.455),1.0)


def outline_track(x,y,a,s,r=47.5):
    return LineString([rot(x,y,a,0,-41*s),rot(x,y,a,0,41*s)]).buffer(r*s,quad_segs=45)


def markings(l,c,z,s,mini=False):
    w=68*s;d=105*s
    # End lines, goal areas, penalty arc and corner arcs.
    scheme='matchgrass' if c=='XX' and l.y<0 else 'grasslight'
    turf=outline_track(l.x,l.y,l.a,s,36.33)
    for j in range(16):
        y0=(j-8)*d/16
        xy=[l.xyz(u,v,0)[:2] for u,v in [(-w/2,y0),(w/2,y0),(w/2,y0+d/16),(-w/2,y0+d/16)]]
        l.m.flat(Polygon(xy).intersection(turf),z,scheme if not j%2 or scheme=='matchgrass' else 'grassdark')
    outline(l,w,d,z+.018,.124)
    stripe(l,0,0,w,.126,z+.022)
    circle(l,0,0,z+.02,9.15*s,.114)
    circle(l,0,0,z+.02,.18,None)
    def arc(x,y,r,a,b):
        path=[l.xyz(x+r*cos(t),y+r*sin(t),0)[:2] for t in np.linspace(a,b,29)]
        l.m.flat(LineString(path).buffer(.058,join_style=2),z+.021,'white')
    for sign in (-1,1):
        end=d*sign/2
        for breadth,depth in [(40.32*s,16.5*s),(18.32*s,5.5*s)]:
            stripe(l,0,end-sign*depth,breadth,.114,z+.019)
            for k in (-1,1):stripe(l,k*breadth/2,end-sign*depth/2,.122,depth,z+.022)
        mark=end-11*s*sign
        alpha=np.arccos(5.5/9.15)
        arc(0,mark,9.15*s,-sign*pi/2-alpha,-sign*pi/2+alpha)
        circle(l,0,mark,z+.019,.151,None)
        for k in (-1,1):
            a=(k+1)*pi/2
            arc(w*k/2,end,1.0,a,a+sign*k*pi/2)
        stripe(l,0,end+sign*.98,8.22,1.96,z,scheme)
        linked(c,'goal',l.xyz(0,end,z),l.a+(pi if sign>0 else 0),0)
    if mini:
        for q in (-1,1):
            for v in (-26.25,0,26.25):
                linked(c,'goal',l.xyz(q*34.14*s,v*s,z-.064),l.a+q*pi/2,1)


def draw(m,c,pose,h,mini=False):
    x,y,a,s=pose
    l=Local(m,x,y,a)
    outer=outline_track(x,y,a,s)
    inner=outline_track(x,y,a,s,36.5)
    m.prism(outer,h-.37,h+.133,'base','edgered')
    m.flat(outer.difference(inner),h+.161,'running')
    for j in range(9):
        lane=outline_track(x,y,a,s,36.5+j*1.236)
        m.flat(ring(lane,.088 if j not in (0,8) else .127),h+.184,'white')
    # Drainage channel and the two straight finish marks.
    for j in (36.45,46.79):
        m.flat(ring(outline_track(x,y,a,s,j),.199),h+.16,'dark')
    for side in (-1,1):
        stripe(l,side*41.41*s,-side*40.95*s,9.79*s,.132,h+.191)
        for j in range(8):
            u=(37.1+1.235*j)*s*side
            for v in (-36,25,39):
                stripe(l,u,v*s*side,.58,.087,h+.194)
            phi=side*j*.048
            t=(37.1+1.236*j)*s
            l.m.block(*l.xyz(side*t*cos(phi),side*41*s+t*sin(phi),0)[:2],1.07,.113,
                      h+.173,h+.194,'white',a+phi)
    markings(l,c,h+.197,s,mini)
    return l


def main_field():
    m=Mesh(GROUP,'潇湘 · 体育场田径与投掷区',role='pitch',campus='XX',
           refs='OSM / ATDOC / xxp4-05 / xxp7-08 / GXTRACK / RUNMAP',
           basis='场地轮廓、实景与维修改造范围',notes='东侧跳远、北侧铅球的方位参照维修文件。细部尺寸与线位推定。')
    m.prism(Polygon(GEOM[17880215].exterior).buffer(5),-.21,.101,'base','play')
    l=draw(m,'XX',STADIUM,0)
    for w,v in [(51,-7),(55,9)]:
        s=1 if w==51 else -1
        l.block(w,v,1.26,43,.109,.135,'running')
        for k in (-1,1):stripe(l,w+k*.63,v,.066,43,.148)
        l.block(w,v+s*19.7,1.23,.24,.122,.153,'white')
        l.block(w,v+s*26.36,3.19,9.32,.10,.143,'white')
        l.block(w,v+s*26.36,2.95,9.06,.132,.162,'sandbed')
    for u in [-11.,11.]:
        circle(l,u,60,.149,1.167,None,'base')
        circle(l,u,60,.16,1.139,.095)
        for k in (-1,1):
            l.beam((u+.35*k,61.09,.16),(u+5.87*k,76.7,.16),.079,'white',.013)
    m.finish()


def north_field(ground):
    from landscape import surface
    m=Mesh(GROUP,'潇湘 · 北田径场',role='pitch',campus='XX',refs='OSM / ATDOC / xxp3-02 / xx5-07 / xxp4-07',
           basis='旋转场地边界、球门及草地照片',notes='沿足球场长轴放置跑道，东侧保留开阔草面。场灯及训练门布置为近似。')
    p=GEOM[1184149788]
    turf=outline_track(*XFIELD,r=53.)
    cutoff=sh.Polygon([(-756,233),(-828,404),(-932,434),(-870,233)])
    edge=p.intersection(cutoff.union(turf).union(sh.box(-901,230,-635,258)))
    surface(m,edge,ground,.048,'rubbergreen')
    surface(m,p.difference(edge),ground,.046,'field')
    l=draw(m,'XX',XFIELD,.11,True)
    for u in (-1,1):
        for v in (-1,1):
            x,y,_=l.xyz(40.7*u,70.45*v,0)
            linked('XX','mast',(x,y,ground(x,y)+.022),l.a+(pi if v>0 else 0)-.4*u*v,21)
    for k in (0,1):
        x0=(-834 if not k else -739)
        path=LineString([(x0,242),(x0+1.2,269)])
        surface(m,path.buffer(.79,cap_style=2).intersection(edge),ground,.062,'running')
    m.finish()


def tracks():
    for c,pose in TRACKS.items():
        yl=c=='YL'
        m=Mesh(GROUP,('岳麓山' if yl else '麓南')+' · 田径场',role='pitch',campus=c,
               basis='航拍与相邻道路拟合' if yl else '地图、体育活动及球场实景',
               refs='YL1-07 / YL3-07 / YTRACK' if yl else 'LN1-08 / DLBBALL-01 / LMBBALL-01 / OSM',
               notes='球场划线、球门和跑道比例示意。')
        draw(m,c,pose,TRACK_LEVEL[c],not yl)
        m.finish()
