"""North garage. Preserve the inside and outside radii at the buried bend."""
from math import atan2,cos,hypot,pi,sin
import numpy as np
import shapely as sh
from shapely.geometry import box

from . import earth_plan as g
from .core import pipe,rail,room,shift,solid,stair_barrier,turn_stair

Z=g.GARAGE
SOUTH=54.
RAMP_MIN,RAMP_MAX=78.91,86.41


def ribbon(l,path,w,h,key):
    # True three-dimensional markings instead of plan strips on a slope.
    a=np.array(path,float)
    v=np.gradient(a,axis=0)
    e=np.c_[-v[:,1],v[:,0],np.zeros(len(v))]
    e*=.5*w/np.linalg.norm(e,axis=1)[:,None]
    for u,t in zip(range(len(path)-1),range(1,len(path))):
        l.face([a[u]-e[u],a[t]-e[t],a[t]+e[t],a[u]+e[u]],key)
        if h:
            for k in (-1,1):
                x,y=a[u]+k*e[u],a[t]+k*e[t]
                l.face([x,y,y-[0,0,h],x-[0,0,h]],key)


def descent(l):
    xs=np.unique(np.r_[np.linspace(9.66,33.30,55),11.42,31.48])
    levels=g.ramp_level(xs)
    for a,b,p,q in zip(xs,xs[1:],levels,levels[1:]):
        l.face([(a,RAMP_MIN,p),(b,RAMP_MIN,q),(b,RAMP_MAX,q),(a,RAMP_MAX,p)],'parkfloor')
    for x in np.arange(9.84,33.26,.238):
        b=float(g.ramp_level(x))
        for y in (80.94,84.34):
            l.block(x,y,.061,2.74,b-.016,b+.009,'framegrey')
    for y in (79.27,82.65,86.04):
        ribbon(l,[(x,y,z+.012) for x,z in zip(xs,levels)],.082,0,'lemon')
    # The headwall remains open at driveway level under the forecourt.
    l.block(33.365,82.66,.23,7.64,-.75,.38,'citygrey')
    for a in np.arange(33.32,33.45,.125):
        l.block(a,82.66,.044,7.29,-.735,-.59,'grate')
    for y in (79.07,86.25):
        for a,b,p,q in zip(xs,xs[1:],levels,levels[1:]):
            cap=.32+.0048*(a-9.66)
            l.block((a+b)/2,y,b-a+.001,.296,min(p,q)-.18,cap,'citygrey')
            l.block((a+b)/2,y,b-a+.001,.34,cap,cap+.046,'lapjoint')
        rail(l,(9.74,y,.36),(33.3,y,.478),h=.94,pitch=1.79)
        for x in np.arange(9.78,33.26,.145):
            b=.36+.005*(x-9.66)
            l.block(x,y,.018,.021,b+.15,b+.91,'inox')
        for x in (14.,20.,26.,32.):
            h=float(g.ramp_level(x))
            l.block(x,y,.28,.344,h+.32,h+.502,'boardlight')
    rail(l,(33.28,79.02,.478),(33.28,86.31,.478),h=.94)


def circulation(l):
    # The centre of the bend follows both closing arcs of the source polygon.
    for r in (4.02,7.03,10.04):
        path=[(33.25,75.63+r,Z+.008)]
        path.extend((36.67+r*cos(a),75.63+r*sin(a),Z+.008)
                    for a in np.linspace(pi/2,0,31))
        path.append((36.67+r,63.46,Z+.008))
        ribbon(l,path,.093,0,'lemon')
    for x in (13.,30.,53.,72.):
        for y,d in ((60.6,1),(63.53,-1)):
            l.block(x,y,2.,.129,Z+.002,Z+.009,'parking')
            for s in [-1,1]:
                l.beam((x+d,y,Z+.007),(x+.39*d,y+.41*s,Z+.007),.117,'parking',.011)
    for y in (59.07,64.84):
        for a,b in [(1.2,36.8),(49.,81.9)]:
            l.block((a+b)/2,y,b-a,.071,Z+.003,Z+.008,'parking')
    for side,start,stop,x0 in [(1,3,14,1.4),(1,19,29,1.4),(-1,1,14,1.4),(-1,20,29,1.4)]:
        for j in range(start,stop):
            x=x0+j*2.7
            y=61.954+side*5.4
            slot=box(x-1.366,y-2.36,x+1.366,y+2.36)
            if any(slot.intersects(g.stairhole(u,v).buffer(.52)) for u,v in g.STAIRS[2:]):continue
            if not g.CELLAR.contains(slot):continue
            for s in (-1,1):
                l.block(x+1.347*s,y,.046,4.63,Z+.001,Z+.007,'parking')
                l.block(x+s*.783,y+side*1.66,.532,.18,Z,Z+.112,'grate')
                l.block(x+s*.783,y+side*1.66,.342,.188,Z+.112,Z+.122,'lemon')
    for x,y in g.STAIRS[2:]:
        stair_barrier(l,x,y,Z,g.SW,g.SD,entry=True)
        turn_stair(l,x,y,Z,g.NORTH-Z,g.SW,g.SD)
        l.block(x,y+g.SD-.17,2.1,.119,Z+2.64,Z+3.08,'lapjoint')
        l.sign('B1',x,y+g.SD-.24,Z+2.86,.29,'milk')


def structure(l):
    plate=g.CELLAR
    solid(l,plate,Z-.32,Z,'base','parkfloor')
    opening=box(33.1,79.01,33.8,86.29)
    solid(l,plate.difference(plate.buffer(-.234,join_style=2)).difference(opening),Z,.018,'citygrey')
    for z,h,k in ((.22,.12,'framegrey'),(.91,.24,'lemon')):
        band=plate.buffer(-.227,join_style=2).difference(plate.buffer(-.253,join_style=2))
        solid(l,band.difference(opening),Z+z,Z+z+h,k)
    for x in np.arange(4.1,90.,8.1):
        for y in (48.6,58.5,65.32,73.58,81.68):
            column=box(x-.34,y-.34,x+.34,y+.34)
            if not plate.contains(column) or (36.<x<49. and y>60):continue
            if any(column.intersects(g.stairhole(u,v).buffer(.6)) for u,v in g.STAIRS[2:]):continue
            if 60<x<73 and 64<y<70:continue
            l.block(x,y,.507,.507,Z,.036,'parking')
            l.block(x,y,.517,.517,Z+.13,Z+1.12,'grate')
            for a in range(4):
                l.block(x,y,.521,.521,Z+.23+.224*a,Z+.334+.224*a,'lemon')


def draw(l):
    with room(l,-1,'地下车库 · 前场直坡与内外弧壁',refs='XDCAD / JJWP1107 / GOPEN-01',
              evidence='图上地库边线和入口＋内部推定',
              notes='14EF 两段弧和 121B 入口轮廓。净高、路面纵断面、柱间距、楼梯及停车分格为复原假设。') as k:
        descent(k)
        structure(k)
        circulation(k)
    with room(l,-1,'地下车库 · 车道顶板与管线',ceiling=True,refs='XDCAD',
              evidence='构造示意') as k:
        holes=sh.union_all([g.stairhole(x,y) for x,y in g.STAIRS[2:]])
        solid(k,g.CELLAR.difference(holes),-.069,.094,'parking')
        for y in (59.55,64.54):
            for x0,x1 in ((.48,14.76),(19.1,62.3),(66.7,82.62)):
                k.block((x0+x1)/2,y,x1-x0,.43,-.365,-.07,'citygrey')
                pipe(k,[(x0,y-.54,-.462),(x1,y-.54,-.462)],.071,'cherryred')
                for x in np.arange(x0+1.,x1,5.55):
                    k.block(x,y,1.38,.114,-.455,-.34,'striplight')
