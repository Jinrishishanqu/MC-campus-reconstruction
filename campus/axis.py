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


def library(m,e,l):
    """Five ribbon-window tiers, two red columns, deep rooftop colonnade."""
    m.prism(e.shape,-1.34,6.1,'wall')
    l.block(0,0,21.34,42,2,34.26,'glass')
    for side in (-1,1):
        l.block(side*10.83,0,.86,23.5,.17,34.81,'tinted')
        for j in range(8):
            z=3.7+j*3.86
            l.block(side*10.94,0,1.07,24.33,z,z+.64,'tile')
        for p in np.arange(-9,10,2.58):
            l.block(side*11.29,p,.28,.16,4.07,34.53,'pewter')
    for s in (-1,1):
        v=17.68*s
        front=25.62*s
        # The dark band beneath the overhanging facade sets off the plinth.
        l.block(0,v,69.77,15,5.32,8.67,'shade')
        l.block(0,front,72.27,2.13,4.49,5.45,'tile')
        l.block(0,front-1.15*s,67.61,2.12,.22,4.24,'iron')
        for x in np.linspace(-34.2,34.2,13):
            l.block(x,front,.75,1.45,-.56,8.64,'tile')
        l.block(0,v,20.38,15.15,7.92,36.9,'tinted')
        # Upper and lower exposed portions of the curtain wall.
        for x in np.linspace(-9,9,13):
            l.block(x,front,.07,.09,7.59,35.96,'iron')
        l.block(0,front-s*.33,19.23,.64,15.41,37.7,'tinted')
        for j,z in enumerate(np.arange(18.36,37.56,2.1)):
            l.block(0,front+.05*s,19.51,.11,z,z+.064,'metal')
            for i in range(-4,5):
                if (i-j*3)%7 in (0,3):
                    l.block(i*2.05,front+s*.075,1.93,.064,z+.1,z+.98,'glass')
        l.block(0,front+.63*s,19.83,1.72,18.66,20.72,'tile')
        l.block(0,front+.68*s,21.08,2.09,11.52,17.22,'pearl')
        for u in [-5.62,5.62]:
            shaft(l,u,front+.94*s,.431,4.11,18.01,'copper')
        for sign in (-1,1):
            x=sign*22.19
            l.block(x,v,25.89,16.1,7.42,30.1,'pearl')
            l.block(22.19*sign,v,25.94,15.51,30.1,34.65,'glass')
            l.block(sign*31.95,v,6.47,16.04,29.8,35.52,'pearl')
            # Photos YL1-04 and YL3-08 both give 0.40 of the width for this band.
            for row in range(5):
                z=9.27+4.08*row
                for edge in (-1,1):
                    a=v+edge*8.106
                    l.block(sign*20.38,a,13.72,.19,z,z+2.04,'sky' if row%2==1 else 'glass')
                    l.block(sign*29.95,a,1.86,.19,z,z+2.04,'smoke')
                    for dx in range(-6,7):
                        l.block(sign*20.38+dx,a+.13*edge,.083,.13,z,z+2.04,'white')
                    l.block(sign*20.38,a+.13*edge,13.84,.135,z+1.54,z+1.61,'tile')
                    l.block(x,a+.09*edge,25.98,.33,z-.18,z,'coping')
                # Recessed vent on the return.
                l.block(sign*35.16,v,.125,9.15,z,z+1.95,'glass')
                for j in range(5):
                    l.block(sign*35.26,v+(j-2)*1.86,.13,.139,z,z+1.95,'tile')
            for dx in (12.13,20.1,27.06):
                shaft(l,sign*dx,front-.39*s,.328,29.74,33.17,'tile')
            l.block(22.86*sign,v,24.42,16.1,32.51,34.7,'tile')
            l.block(22.86*sign,v,24.54,16.31,34.32,34.84,'coping')
        # Recessed central core, photograph-visible open gallery and crown.
        l.block(0,v,33.22,11.8,32.14,38.33,'smoke')
        for x in np.linspace(-19.5,19.5,7):
            shaft(l,x,v+6.07*s,.364,31.76,38.67,'tile')
        l.block(0,v,43.45,17.69,38.26,40.47,'tile')
        l.hip(0,v,43.6,17.83,40.5,2.89,'zinc')
        for x in (-13.41,13.41):
            l.block(x,v,3.07,17.31,40.14,43.6,'tile')
            l.block(x,v,3.17,17.48,43.49,43.66,'coping')
    for x in (-13.41,13.41):
        l.block(x,0,3.07,20,39.31,43.6,'tile')
    # Public entrance and its staircase.
    l.block(0,-25.92,18.76,.44,4.13,11.65,'shade')
    for j in range(-5,6):
        l.block(j*1.8,-26.17,.077,.14,4.14,11.6,'pewter')
    for i in range(3):
        l.block(0,-26.19,18.63,.14,6.04+1.91*i,6.13+1.91*i,'pewter')
    l.block(0,-26.37,8.9,.44,4.16,6.83,'iron')
    for x in np.linspace(-4.47,4.47,7):l.block(x,-26.67,.103,.17,4.14,6.87,'tile')
    l.block(0,-26.67,9.12,.23,6.65,6.96,'light')
    l.sign('图书馆',0,-26.48,9.13,1.62,'limestone',spacing=1.82)
    l.block(0,-28,21.89,4.13,-1.3,4.34,'paver')
    for j in range(31):
        v=-46.1+j*.526
        z=-.92+(j+1)*5.26/31
        l.block(0,v,20.1,.55,-1.5,z,'stone' if j%6 else 'paver')
        l.block(0,v-.248,20.17,.052,z-.047,z+.022,'coping')
        for s in (-1,1):
            l.block(10.38*s,v,1,.55,-1.56,z+.67,'tile')
            l.block(10.38*s,v,1.1,.559,z+.67,z+.78,'coping')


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
