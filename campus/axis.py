"""South-facing facades around the former main entrance and historic axis."""
from math import atan2,cos,sin,pi,tau
import numpy as np
import shapely as sh
from shapely.affinity import rotate
from shapely.geometry import Point,box

from geometry import PALETTE,ring,dirside
PALETTE.update(sandbrick='b16949',softbrick='be7250',copper='9b4c38',iron='435562',
    trim='dca867',signblue='1a6493',limestone='e8d9be',porphyry='b78373',
    rose='db8a80',lemon='dfb865',redwood='954b3a',vanilla='ebdeb1',
    pearl='eee9df',bronze='7c6756',tinted='537482',smoke='526878',deep='203541')


def shaft(l,x,y,r,b,t,color,n=12):
    a=np.arange(n)*tau/n
    p=[l.xyz(x+r*cos(u),y+r*sin(u),z) for z in (b,t) for u in a]
    f=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    f.extend([tuple(reversed(range(n))),tuple(range(n,2*n))])
    l.m.add(p,f,color)


def gate(m,e,l):
    """From YL4-01 and YL1-01. The pier spacing is anchored to the map."""
    for side in (-1,1):
        x=4.72*side
        for z,t,w,d,material in [(-.31,.41,2.24,2.71,'charcoal'),(.41,.53,2.32,2.83,'iron'),
          (.53,.71,2.18,2.6,'ink'),(.71,.87,2.01,2.39,'dark'),
          (.87,7.08,1.65,1.97,'cream'),(7.08,7.45,1.78,2.19,'trim'),
          (7.45,7.61,1.96,2.44,'gold'),(7.61,7.91,2.04,2.47,'cream'),
          (7.91,8.08,2.24,2.72,'redwood'),(8.08,9.82,1.69,2.09,'rose'),
          (9.82,9.97,1.88,2.25,'cream'),(9.97,10.21,1.43,1.99,'redwood'),
          (10.21,10.41,1.9,2.27,'trim'),(10.41,10.62,2.06,2.33,'redwood')]:
            l.block(x,0,w,d,z,t,material)
        for f in (-1,1):
            # A half-round face with a pale winding stem and raised leaves.
            shaft(l,x,.976*f,.587,.87,6.98,'rose',16)
            for z,r in [(.87,.614),(6.97,.65),(7.11,.686)]:
                shaft(l,x,.976*f,r,z,z+.09,'lemon',16)
            for j in range(6):
                z=1.03+j*.994
                def curl(k):
                    theta=(k-.5)*pi*.95
                    return (x+side*sin(theta)*.604,f*(.976+.605*cos(theta)),z+k*.994)
                for k in range(10):
                    l.beam(curl(k/10),curl((k+1)/10),.054,'vanilla')
                for t in (.32,.62):
                    p=curl(t)
                    for u in (-1,1):
                        a=np.array([p[0],p[1],p[2]])
                        v=np.array([side*.23,f*(.08 if t<.5 else -.09),u*.29])
                        right=np.array([u*.103*side,-.018*f,-.069])
                        c=a+v*.5+np.array([0,f*.054,0])
                        pts=[a,a+v*.38+right,a+v,a+v*.59-right]
                        for k in range(4):l.face([pts[k],pts[(k+1)%4],c],'pearl')
            l.block(x,f*1.057,1.23,.06,8.29,9.58,'limestone')
            for k in range(4):
                z=8.48+.262*k
                for u in (-1,1):
                    l.beam((x+.47*u,f*1.116,z+.112),(x,f*1.139,z-.11),.087,'porphyry')
            for sign in (-1,1):
                l.block(x+sign*.735,f*1.06,.16,.22,8.16,9.74,'redwood')
                l.block(x+sign*.735,f*1.055,.244,.27,9.59,9.72,'trim')
                l.beam((x+sign*.15,f*1.45,7.74),(x+sign*.44,f*1.73,8.11),.081,'charcoal')
                l.block(x+sign*.44,f*1.76,.2,.21,8.04,8.42,'bronze')
                l.block(x+sign*.44,f*1.76,.14,.23,8.18,8.34,'vanilla')
    l.block(0,0,9.46,1.21,7.85,9.83,'redwood')
    for z,t,w,d,key in [(7.98,8.08,8.57,1.34,'trim'),(8.06,8.19,8.32,1.39,'cream'),
                        (8.19,9.38,8.06,1.41,'cream'),(9.38,9.56,8.55,1.47,'trim'),
                        (9.73,9.89,8.8,1.42,'cream')]:
        l.block(0,0,w,d,z,t,key)
    for face in (-1,1):
        l.sign('中南大学',0,.741*face,8.8,.87,'deep',turn=pi if face>0 else 0,spacing=1.87)
    for x in np.linspace(-3.27,3.27,4):
        l.block(x,0,.12,.14,9.89,10.06,'iron')
        l.block(x,0,.34,.31,10.02,10.24,'charcoal')


def island(ground):
    from geometry import Mesh
    from buildings import Local
    from layout import GEOM
    m=Mesh('14 | 水榭与地标','岳麓山 · 牌楼前安全岛与隔离柱',role='detail',campus='YL',
           basis='校方近照拟合',refs='YL4-01 / YL1-01',
           notes='近照可见半圆形端头、双色铺装和隔离柱。长度与具体排布待核。')
    p=GEOM[1023634498].centroid
    l=Local(m,p.x,p.y,5.4*pi/180)
    centers=[l.xyz(0,v,0)[:2] for v in (-5.6,2.24)]
    g=sh.LineString(centers).buffer(6.76,quad_segs=16)
    # A shallow level plinth. Ring faces are disjoint even at oblique views.
    top=ground(p.x,p.y)+.306
    m.prism(g.buffer(.96),top-.84,top,'charcoal')
    for outside,inside,key in ((.96,.85,'lane'),(.85,.39,'road'),(.39,.2,'iron'),
                               (.2,.035,'tile'),(.035,-.64,'porphyry')):
        m.flat(g.buffer(outside).difference(g.buffer(inside)),top+.021,key)
    m.flat(g.buffer(-.64),top+.021,'plaza')
    for x in (-3.87,3.87):
        l.block(x,-2.18,.115,12.5,top+.022,top+.043,'porphyry')
    for i in [-1,1]:
        for k in range(12):
            x,y,_=l.xyz(7.58*i,-6.3+k*1.92,0)
            z=ground(x,y)
            shaft(l,7.58*i,-6.3+k*1.92,.12,z-.39,z+.72,'pewter',8)
            for j in [0,1]:
                shaft(l,7.58*i,-6.3+k*1.92,.127,z+.46+.123*j,z+.535+.123*j,'tile',8)
    m.finish()
