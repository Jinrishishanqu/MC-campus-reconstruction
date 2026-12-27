"""Outdoor games courts. Fixtures are shared meshes with separate transforms."""
from math import atan2,ceil,cos,hypot,pi,sin
import numpy as np
import shapely as sh
from shapely.geometry import Point,LineString,box
from buildings import Local
from geometry import Mesh,ring,disk
from fixtures import place
from trees import plant
import court_parts
from layout import GEOM,LNGAMES,LNCOURTS,TRACKS,TRACK_LEVEL,court_edge

GROUP='07 | 运动场地'
XXREF='OSM / ATDOC / xx5-05 / xx5-07 / xx5-09 / xxp3-02 / GXVOL'
LNREF='OSM / TENNISB / TENNISQ / DLBBALL-01 / LMBBALL-01 / LABBALL-08'
TENNIS=(382796819,*range(1547744236,1547744243))
PAVING=sh.Polygon([(-820,95.5),(-658,95.5),(-658,127),(-680,127),(-680,192.5),(-820,192.5)])
XXCOURTS=(PAVING,box(-837,198,-702,232),GEOM[1029568860])
# Digitised centrelines are about the size of the painted play areas. The
# common run-off is also surfaced. No assertion that this is the bill perimeter.


def linked(c,name,point,angle=0,variant=0,scale=1,**more):
    refs=XXREF if c=='XX' else LNREF if c=='LN' else 'YTRACK / YL1-07'
    place(c,name,point,angle,scale=scale,variant=variant,role='pitch',group=GROUP,refs=refs,
          basis='实景与场地轮廓拟合，数量及构造示意',**more)


def fence(c,a,b,z,h=4.,gaps=()):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    d=hypot(dx,dy)
    u,v=dx/d,dy/d
    t=atan2(dy,dx)
    spans=[0]
    for center,w in gaps:
        assert w>0 and spans[-1]<center-w*.5<center+w*.5<d
        spans.extend((center-w*.5,center+w*.5))
    spans.append(d)
    for l,r in zip(spans[::2],spans[1::2]):
        n=ceil((r-l)/3.36)
        for a0 in np.linspace(l,r,n,endpoint=False):
            linked(c,'courtframe',(x+u*a0,y+v*a0,z),t,h,((r-l)/(3*n),1,1))
        if r<d:linked(c,'courtframe',(x+u*r,y+v*r,z),t,h,(.019,1,1))


def circle(l,x,y,z,r,w,key='white'):
    p=disk(*l.xyz(x,y,0)[:2],r,48)
    l.m.flat(p if w is None else ring(p,w),z,key)


def stripe(l,x,y,w,d,z,color='white'):
    l.face([(x-w/2,y-d/2,z),(x+w/2,y-d/2,z),
            (x+w/2,y+d/2,z),(x-w/2,y+d/2,z)],color)


def outline(l,w,d,z,t=.068):
    for s in (-1,1):
        stripe(l,s*w/2,0,t,d+t,z)
        stripe(l,0,s*d/2,w-t,t,z)


def basket(l,z,c,stand=True,w=15,d=28,fill='acrylic',paint='keypaint',variant=0):
    """Inlaid keys, no-charge semicircle, three-point arc and a 3D hoop."""
    stripe(l,0,0,w+.31,d+.31,z+.004,fill)
    circle(l,0,0,z+.01,1.82,None,paint)
    circle(l,0,0,z+.02,1.82,.066)
    stripe(l,0,0,w,.066,z+.021)
    outline(l,w,d,z+.022)
    for s in (-1,1):
        line=s*d/2
        center=line-s*1.575
        free=line-s*5.8
        stripe(l,0,line-s*2.9,4.9,5.8,z+.009,paint)
        circle(l,0,free,z+.019,1.8,.066)
        for r,cut in [(6.75,6.56),(1.25,1.25)]:
            alpha=np.arccos(cut/r)
            pts=[l.xyz(r*cos(t),center-s*r*sin(t),0)[:2] for t in np.linspace(alpha,pi-alpha,40)]
            l.m.flat(LineString(pts).buffer(.034,join_style=2),z+.02,'white')
            for side in (-1,1):
                o=center-s*(r*r-cut*cut)**.5
                stripe(l,side*cut,(o+line)/2,.067,abs(line-o),z+.02)
        for side in (-1,1):
            stripe(l,side*2.45,line-s*2.9,.064,5.8,z+.018)
            for t in [1.756,2.605,3.65,4.53]:
                stripe(l,side*2.556,line-s*t,.21,.06,z+.02)
        stripe(l,0,free,4.93,.067,z+.021)
        if stand:linked(c,'hoop',l.xyz(0,line,z+.004),l.a+(pi if s>0 else 0),variant)


def racket(l,z,c,kind,small=1,net=True):
    w,d=[(10.97,23.77),(9.,18.),(6.10,13.4)][kind]
    d*=small
    w*=small
    if kind==0:
        stripe(l,0,0,w+1.74,d+1.98,z+.004,'sportsblue')
        for sign in (-1,1):
            stripe(l,sign*4.115,0,.065,d,z+.014)
            stripe(l,0,sign*6.40,8.23,.067,z+.014)
            stripe(l,0,sign*11.8,.063,.16,z+.014)
        stripe(l,0,0,.064,12.8,z+.016)
    if kind==1:
        for sign in (-1,1):stripe(l,0,sign*3*small,w,.076,z+.014)
        stripe(l,0,0,w,.073,z+.014)
    if kind==2:
        for sign in (-1,1):
            stripe(l,sign*2.59*small,0,.052,d,z+.014)
            for y in [1.98,5.94]:stripe(l,0,sign*y*small,w,.057,z+.014)
            stripe(l,0,sign*4.34*small,.053,4.72*small,z+.015)
    outline(l,w,d,z+.017)
    if net:linked(c,'net',l.xyz(0,0,z+.008),l.a,kind,(small,1,1))


def pave(m,p,z,key):
    m.prism(p,-.66,z,'base',key)


def xiaoxiang(ground):
    # Court positions inferred in research/court_fit.py. Only the eastern
    # five columns can be calibrated. Extend the pattern toward the west.
    z=.121
    m=Mesh(GROUP,'潇湘 · 室外篮球场',campus='XX',role='pitch',basis='航拍透视校正与地图轮廓',
           refs=XXREF,notes='三排中圈按航拍校准。西端两列与东侧加宽处的排布仍为推定。')
    west,middle,east=box(-820,95.5,-781,192),box(-777.1,95.5,-721.8,192),box(-716.5,95.5,-680.7,192)
    east=east.union(box(-684,95.5,-659,126.7))
    for patch in (west,middle,east):pave(m,patch,z,'tarcourt')
    for j,y in enumerate([112.2,143.7,175.13]):
        xs=[-809.8,-791.45,-767.9,-749.33,-730.77,-707.9,-689.63]
        if j==0:xs.append(-670.31)
        for x in xs:basket(Local(m,x,y,0),z,'XX')
    for a,b in [(-820,-781),(-777.1,-721.8),(-716.5,-680.7)]:
        fence('XX',(a,192),(b,192),z,gaps=[(3.2,2.35)])
        fence('XX',(a,95.5),(b if b!=-680.7 else -659,95.5),z,gaps=[(6.6,2.1)])
        fence('XX',(a,95.5),(a,192),z,gaps=[(34.35,2.36),(64.9,2.19)])
        if b!=-680.7:fence('XX',(b,95.5),(b,192),z,gaps=[(34.35,2.36),(64.9,2.19)])
    fence('XX',(-680.7,126.7),(-680.7,192),z,gaps=[(32.1,2.22)])
    fence('XX',(-680.7,126.7),(-659,126.7),z)
    fence('XX',(-659,95.5),(-659,126.7),z,gaps=[(16.2,2.12)])
    for x in (-815.84,-782.35,-775.89,-722.67,-715.43,-681.95):
        for y in (129.42,160.02):linked('XX','mast',(x,y,z),0 if y<143 else pi,10)
    m.finish()

    m=Mesh(GROUP,'潇湘 · 八片网球场',role='pitch',campus='XX',refs=XXREF,basis='地图八个独立球场与航拍',
           notes='蓝色比赛区、绿地外缘、高围网、分组遮雨椅。网及标线取通行尺度。')
    pave(m,XXCOURTS[1],z,'apron')
    for i,oid in enumerate(TENNIS):
        x,y=GEOM[oid].centroid.coords[0]
        racket(Local(m,x,y,0),z,'XX',0)
        if i%2==0:linked('XX','courtshelter',(x+8.33,215,z),pi/2)
        if i and not i%2:fence('XX',(x-8.48,198),(x-8.48,232),z,4.8)
        for d in (-15,15):
            linked('XX','mast',(x-6.9,215+d,z),0 if d<0 else pi,9)
    for y in [198,232]:
        fence('XX',(-837,y),(-702,y),z,4.8,gaps=[(7.33+34*i,2.22) for i in range(4)] if y==198 else ())
    for x in [-837,-702]:fence('XX',(x,198),(x,232),z,4.8)
    m.finish()

    m=Mesh(GROUP,'潇湘 · 体育场北侧室外排球场',role='pitch',campus='XX',refs=XXREF+' / GXVOL-01 / GXVOL-04 / xx5-04',
           basis='体育教研部活动实景及总图',source_sport='badminton',
           notes='校方活动场景见体育场外墙和篮球架。沿用地图场地外界，功能按排球场处理。分格参照旧图，局部球网可拆。')
    pave(m,XXCOURTS[2],z,'volbase')
    for j,y in enumerate((59.66,80.65)):
        for i in range(11 if j else 12):
            x=-798.7+i*15.65
            racket(Local(m,x,y,0),z,'XX',1,net=i%3!=1)
    for line in [((-807,50.2),(-614,50.2)),((-807.5,90.6),(-629,90.6))]:
        fence('XX',*line,z,3.6,[(12,2.75),(94,3.6),(165,2.9)])
    fence('XX',(-807,50.2),(-807.5,90.6),z,3.6,[(20.2,2.9)])
    for a,b in [((-614,50.2),(-614,70)),((-614,70),(-629,70)),((-629,70),(-629,90.6))]:
        fence('XX',a,b,z,3.6)
    m.finish()
    for x in np.arange(-830,-705,10):
        if abs((x+830)%34-2)>3:plant('XX',x,197.07,ground(x,197.07),2.51,'street')
    for x in [-780.25,-721.18]:
        for y in [103,114,123,137,147,155,168,178,187]:
            plant('XX',x,y,ground(x,y),2.27,'park')


def lunan(ground):
    z=TRACK_LEVEL['LN']+.112
    m=Mesh(GROUP,'麓南 · 操场西侧篮排羽球场',campus='LN',role='pitch',refs=LNREF,
           basis='地图分格、维修范围与校友赛实景',notes='八片篮球、三片排球和三片羽毛球按地图。边缘退让与照明位置近似。')
    x,y,a,s=TRACKS['LN']
    axis=LineString([(x+41*s*sin(a),y-41*s*cos(a)),(x-41*s*sin(a),y+41*s*cos(a))])
    slab=LNCOURTS.difference(axis.buffer(47.50*s))
    m.prism(slab,z-1.09,z,'base','tarcourt')
    for i in LNGAMES:
        g=GEOM[i]
        t=np.diff(g.minimum_rotated_rectangle.exterior.coords,axis=0)
        u,v=t[np.argmax(np.linalg.norm(t,axis=1))]
        a=(atan2(v,u)+pi/2)%pi
        if a>pi*.75:a-=pi
        center=g.centroid.coords[0]
        l=Local(m,*center,a)
        if i<=1554824321:
            basket(l,z,'LN',w=14.4,d=27.6,fill='tarcourt',paint='play')
        elif i<=1554824324:
            racket(l,z,'LN',1,.93)
        else:racket(l,z,'LN',2,.77)
    m.finish()
    for y in (706,748,783):
        x=court_edge(y)[1]+.94
        linked('LN','mast',(x,y,z),-pi/2,14)
    for y in (709,715,724,732,740,750,772,778):
        x=court_edge(y)[1]+.76
        place('LN','bench',(x,y,z),pi*.516,role='amenity',refs=LNREF)
    bank_steps()


def bank_steps():
    bottom=TRACK_LEVEL['LN']+.112
    for j,(y,n) in enumerate(((698.1,11),(761.6,17))):
        m=Mesh(GROUP,'麓南 · 球场西侧接坡 '+str(j+1),campus='LN',role='pitch',
               basis='两侧道路与运动场高差推定',refs='TERRAIN / OSM / TENNISQ',
               notes='在西侧作两段阶梯连接。位置、数量及扶手按模型高差推定，尚无现场尺寸。',
               field_steps=n)
        cx,west,z=court_edge(y)
        x0=cx+3.02
        x1=west+.123
        top=z+.032
        depth=(x1-x0)/n
        rise=(top-bottom)/n
        for k in range(n):
            x=x0+depth*k
            h=top-k*rise
            m.block(x+depth/2,y,depth+.016,3.18,bottom-.34,h,'base')
            m.block(x+depth/2,y,depth+.024,3.22,h-.055,h+.006,'stone')
            m.block(x+depth-.037,y,.043,3.18,h+.005,h+.012,'ivory')
        for s in (-1,1):
            py=y+s*1.538
            m.beam((x0,py,top+.134),(x1,py,bottom+.134),.189,'tile',.248)
            for off in (.579,.97):
                m.beam((x0,py,top+off),(x1,py,bottom+off),.052,'galv')
                for x,h,d in [(x0,top,-1),(x1,bottom,1)]:
                    m.beam((x,py,h+off),(x+d*.328,py,h+off),.052,'galv')
            for f in np.linspace(0,1,1+ceil((x1-x0)/1.3)):
                x=x0+(x1-x0)*f
                h=top-(top-bottom)*f
                m.block(x,py,.046,.046,h,h+.97,'galv')
        m.finish()
