"""Hillside planting for the two ascent corridors, not a tree inventory."""
from math import cos, sin, tau
import random
import numpy as np
import shapely as sh
from shapely.geometry import LineString
from fixtures import LIBRARY,place
from layout import ASCENT,GEOM,ENTRIES,NORTH_ROADS
from grove import WALKS,TOP,PLAZA
from trees import plant,POSITIONS


def fronds(l,k):
    rng=random.Random(654*k+6542)
    for i in range(26):
        a=i*2.39996
        length=rng.uniform(.29,.94)
        x,y=rng.uniform(-.22,.22),rng.uniform(-.22,.22)
        h=rng.uniform(.32,.73)
        def p(t,u=0):
            r=length*t
            w=u*.071
            return l.xyz(x+r*cos(a)-w*sin(a),y+r*sin(a)+w*cos(a),
                         -.18+h*(2.84*t-2.11*t*t)+.094*t-.041*abs(u))
        mat=rng.choice(['bamboogreen','vinewood','fernleaf','laurelgreen','hedgerow','fernleaf'])
        pts=[p(0)]
        for t in [.28,.58,.81]:
            pts.extend((p(t,.79 if t==.28 else 1),p(t),p(t,-.79 if t==.28 else -1)))
        pts.append(p(1.05))
        l.m.add(pts,[(0,2,1),(0,3,2),(1,2,5,4),(2,3,6,5),(4,5,8,7),(5,6,9,8),
                      (7,8,10),(8,9,10)],mat)


def cover(ground):
    from geometry import PALETTE
    PALETTE['laurelgreen']='517447'
    LIBRARY['fronds']=('林下草丛',fronds)
    rng=random.Random(86445)
    blockers=sh.union_all([e.shape.buffer(3.1) for e in ENTRIES if e.code=='YL']+
              [g.buffer(4.75) for c,i,g,p in NORTH_ROADS if c=='YL']+[TOP.buffer(1),PLAZA.buffer(1)])
    sh.prepare(blockers)
    nearby=[(x,y) for code,x,y,z,r,k,ct in POSITIONS if code=='YL' and y>1880]
    walks=[LineString(points) for points in WALKS]
    for garden,path in [(False,ASCENT),*[(True,line) for line in walks]]:
        keep=sh.union_all(walks).buffer(2.04) if garden else ASCENT.buffer(1.97)
        sh.prepare(keep)
        for side in (-1,1):
            s=3 if garden else 15
            while s<path.length-.7:
                s+=rng.uniform(1.23,3.12) if garden else rng.uniform(.87,1.48)
                p,q=path.interpolate(s-.4),path.interpolate(s+.4)
                a=np.arctan2(q.y-p.y,q.x-p.x)
                u=path.interpolate(s)
                for q in range(2 if garden else 4):
                    d=side*(rng.uniform(2.08,2.94) if q==0 else rng.uniform(3,4.72) if q==1 else
                            rng.uniform(4.95,10.92) if q==2 else rng.uniform(11.08,31.17))
                    x,y=u.x-sin(a)*d,u.y+cos(a)*d
                    if sh.contains_xy(blockers,x,y) or sh.contains_xy(keep,x,y): continue
                    if garden and not sh.contains_xy(GEOM[532664593],x,y):continue
                    z=ground(x,y)
                    if q>=1 and min((X-x)**2+(Y-y)**2 for X,Y in nearby)>(5.76 if garden else 4.98)**2:
                        plant('YL',x,y,z,rng.uniform(2.74,4.21),'wood',not garden)
                        nearby.append((x,y))
                    if q==0 or q==1 and rng.random()<.38:
                        height=rng.uniform(.79,1.38)*(.7 if garden else 1.)
                        place('YL','fronds',(x,y,z),rng.random()*tau,height,rng.randrange(3),'planting')
                    if q>0 and rng.random()<.43:
                        size=rng.uniform(.53,1.14)
                        place('YL','shrub',(x,y,z-.18),a,(size,size,size*rng.uniform(.74,1.29)),
                              rng.randint(0,2),'planting')
