"""First Teaching Building forecourt. Layout follows the north-facing LN2-04 view.

The lane is the existing service way. Wireframes fit both kerbs to terrain.
Parked vehicles are generic scale references, not a historical inventory.
"""
from math import cos,sin,radians,pi,tau,atan
import numpy as np
from shapely.geometry import box
from shapely.affinity import rotate,translate

from buildings import Local
from craft import pipe
from geometry import Mesh,PALETTE
from fixtures import LIBRARY,place
from layout import NORTH
from trees import plant

OWNER=382786877
ANCHOR=NORTH[OWNER].shape.centroid.coords[0]
ANGLE=radians(4.7)
ROW=-.57
Y=29.913
PITCH=2.652
STALLS=7
PALETTE.update(tyre='27282a',windscreen='354554',lacquer='bfc7cf',brightwork='c5cdd8',
               navycoat='27384c',rearred='a72c21',petrol='476167',coalsilver='494952')


def region(poly):
    return translate(rotate(poly,ANGLE,origin=(0,0),use_radians=True),*ANCHOR)


def paving():
    # A transverse apron and two perpendicular bays, replacing a rectangle
    # of paving that occupied the planted areas in the photograph.
    return region(box(-50.4,16.,49.24,23.143).union(box(-14.467,21.,13.1,29.63)))


def parking():
    return region(box(ROW-8.477,Y-.247,ROW+8.477,Y+STALLS*PITCH+.409))


def limit():
    return region(box(-44.,19.,43.,47.).union(box(-13.,38.,12.,51.)))


def car(l,k):
    key=('acwhite','navycoat','lacquer','coalsilver','petrol')[k%5]
    suv=k>=5
    def shell(rows,panels):
        vertices=[]
        for z,width,rear,nose,r in rows:
            vertices.extend([l.xyz(x,y,z) for x,y in [(width-r,rear),(width,rear+r),
                (width,nose-r),(width-r,nose),(-width+r,nose),(-width,nose-r),
                (-width,rear+r),(-width+r,rear)]])
        n=len(rows)
        for j in range(n-1):
            m=j*8
            for i in range(8):
                a,b=i+m,(i+1)%8+m
                l.m.add([vertices[t] for t in [a,b,b+8,a+8]],[(0,1,2,3)],panels[j])
        l.m.add(vertices[-8:],[tuple(range(8))],key)
        l.m.add(vertices[:8],[tuple(range(7,-1,-1))],'graphite')
    shell([(.19,.818,-2.21,2.119,.226),(.367,.893,-2.27,2.234,.206),
           (.732,.893,-2.252,2.178,.203),(.883,.842,-2.123,2.057,.218)],
          ['graphite',key,key])
    rear=-2.07 if suv else -1.849
    t=1.679 if suv else 1.442
    shell([(.867,.831,rear,1.474,.129),(.982,.82,rear+.091,1.245,.143),
           (t-.082,.683,-1.672 if suv else -1.134,.496,.175),
           (t,.607,-1.576 if suv else -1.032,.384,.15)],[key,'windscreen',key])
    for side in (-1,1):
        for y in [-.19,1.186,rear+.212]:
            t1=.475 if y>.2 else -.226 if y>-.34 else -1.497 if suv else -.972
            l.beam((side*.825,y,.95),(side*.681,t1,t-.057),.071,key)
        l.block(side*.889,.817,.15,.17,.926,1.039,key)
        for v in (-1.386,1.356):
            x=.87*side
            for w,r,finish in [(.211,.321,'tyre'),(.233,.213,'pewter')]:
                paths=[]
                for d in [-.48*w,.48*w]:
                    paths.append([(x+d,v+r*cos(i*tau/14),.32+r*sin(i*tau/14)) for i in range(14)])
                for i in range(14):
                    j=(i+1)%14
                    l.face([paths[0][i],paths[0][j],paths[1][j],paths[1][i]],finish)
                l.face(paths[1],finish)
                l.face(paths[0][::-1],finish)
            for k in range(6):
                l.beam((side*.996,v,.32),(side*.996,v+.173*cos(k*pi/3),.32+.173*sin(k*pi/3)),.023,'graphite')
        for v in [-.949,.002]:
            l.block(.889*side,v,.031,.192,.714,.755,'brightwork')
        l.block(.576*side,2.174,.409,.074,.502,.683,'pearl')
        l.block(.566*side,-2.225,.501,.121,.536,.73,'rearred')
    l.block(0,2.211,.664,.041,.451,.724,'frameblack')
    for i in range(4):l.block(0,2.244,.638,.037,.481+i*.058,.498+i*.058,'brightwork')


LIBRARY['parked']=('前坪停放车辆 · 比例示意',car)


def frame(ground,l):
    def p(x,y,h):
        i,j,_=l.xyz(x+ROW,y,0)
        return (x+ROW,y,ground(i,j)+h)
    def edge(x,y,u,v,w,h,base,key):
        n=max(1,int(np.ceil(np.hypot(x-u,y-v)/1.36)))
        chain=[p(x+(u-x)*s/n,y+(v-y)*s/n,base+h*.5) for s in range(n+1)]
        for a,b in zip(chain,chain[1:]):l.beam(a,b,w,key,h)
    for side in [-1,1]:
        for i in range(STALLS+1):
            y=Y+i*PITCH
            edge(3.385*side,y,8.284*side,y,.092,.012,.034,'lane')
        for k in range(STALLS):
            y=Y+(k+.5)*PITCH
            for u in (-.622,.622):
                edge(7.538*side,y+u-.223,7.538*side,y+u+.223,.157,.166,-.028,'graphite')
            if (k,side) in ((2,1),(5,-1),(6,1)):continue
            x=side*(5.838+sin(k*3.573)*.111)
            p0=p(x,y,0)
            world=l.xyz(*p0)
            place('LN','parked',world,l.a+side*pi/2+sin(k)*.044,
                  .949+.019*(k%4),int((k*3+2*side)%10),forecourt=True)
        edge(side*8.461,Y-.268,side*8.461,Y+STALLS*PITCH+.195,.217,.251,-.09,'pewter')
        edge(side*8.516,Y-.161,side*14.63,Y-.161,.161,.232,-.092,'ivory')
        edge(side*14.27,Y-.161,side*21.06,23.316,.169,.219,-.101,'pewter')
        edge(side*21.06,23.316,side*43.34,23.316,.162,.237,-.103,'pewter')
        for i in range(14):
            x,y,h=p(side*9.083,Y+.78+i*1.328,0)
            place('LN','shrub',l.xyz(x,y,h),l.a,.763,(2+i//6)%3,forecourt=True)
        for x,y,r,kind in [(14.733,26.093,4.15,'spire'),(21.942,27.834,4.894,'spire'),
                           (30.161,27.161,3.802,'street'),(38.13,27.436,3.454,'street'),
                           (14.39,39.818,3.561,'street')]:
            eastoff,northoff,h=p(side*x,y,0)
            east,north,_=l.xyz(eastoff,northoff,h)
            plant('LN',east,north,h,r,kind)
        for i in range(12):
            k=18.64+i*1.84
            u,v,h=p(k*side,22.29,0)
            place('LN','bike',l.xyz(u,v,h+.024),l.a+pi*.084*(i%4-2),.986,i%5,forecourt=True)
        x=side*10.998
        y=38.323
        u,v,z=p(x,y,0)
        l.block(u,v,.381,.381,z-.203,z+.231,'base')
        pipe(l,[(u,v,z+.115),(u,v,z+.767),(u,v,z+5.141)],.067,'acwhite',10)
        for s in (-1,1):
            pipe(l,[(u,v,z+4.59),(u+.45*s,v,z+5.158),(u+1.147*s,v,z+5.325)],.041,'acwhite',8)
            l.block(u+1.103*s,v,.451,.228,z+5.28,z+5.412,'pearl')


def draw(ground):
    m=Mesh('13 | 北部路网与前坪','麓南 · 第一教学楼 · 北门前坪',campus='LN',role='detail',forecourt=True,
           refs='LN2-04 / BUS-2 / way/970154490',basis='入口北面照片及地图支路',
           notes='泊位、树木、车辆和路灯按比例拟合。站点用作空间核对，不表示当前通勤方案。')
    frame(ground,Local(m,*ANCHOR,ANGLE))
    m.finish()


def seat(objects):
    """Fit every wheel contact to the actual triangles, after instancing."""
    road=next(o for o in objects if o.name=='车行道 · 北部')
    origin=road.location
    # The tyre mesh has fourteen facets. Its bottom edge sits just above
    # its pivot. Fit pitch and roll to the four contacts, allowing 2 mm sag.
    bottom=.32-.321*cos(pi/14)
    count=0
    matched=0
    for o in objects:
        x,y,_=o.location
        if o.get('canopy')=='spire':
            dx,dy=x-ANCHOR[0],y-ANCHOR[1]
            u=abs(dx*cos(ANGLE)+dy*sin(ANGLE)-ROW)
            v=dy*cos(ANGLE)-dx*sin(ANGLE)
            for i,j,h in [(14.733,26.093,13.23),(21.942,27.834,12.46)]:
                if abs(u-i)>.01 or abs(v-j)>.01:continue
                o.scale.z=h/max(v[2] for v in o.bound_box)
                o['forecourt']=True
                matched+=1
        if o.get('family')!='parked' or not o.get('forecourt'):continue
        count+=1
        a=o.rotation_euler.z
        q=np.array([(u*o.scale.x,v*o.scale.y,1.) for u in (-.87,.87) for v in (-1.386,1.356)])
        levels=[]
        for u,v,_ in q:
            b=x+u*cos(a)-v*sin(a)
            c=y+u*sin(a)+v*cos(a)
            ok,p,_,_=road.ray_cast((b-origin.x,c-origin.y,70),(0,0,-1))
            if not ok:raise ValueError(('No paving at front wheel',o.name,b,c))
            levels.append(p.z+origin.z)
        dx,dy,height=np.linalg.lstsq(q,levels,rcond=None)[0]
        o.rotation_euler=(atan(dy),-atan(dx),a)
        o.location.z=height-bottom*o.scale.z-.002
    assert count==11 and matched==4,(count,matched)
