"""South head house. Deck and stair level 40.80, upper slab 44.40.

The original elevation documents the tall edge. The upper plant rooms
cover the landing between the two terraces, not the width of the eaves.
"""
from math import pi
import numpy as np
from shapely.geometry import box
from axis import shaft
from . import library_plan as p
from .core import panel,room,shift,solid


def partition(l,a,b,y,h,holes=(),key='ylstone'):
    z=p.LEVELS[10]
    panel(l,a,b,y,z,h,key,[(x,w,z,z+2.2) for x,w in holes],.24)
    for x,width in holes:
        for s in p.SIDES:
            l.block(x+s*(width/2-.028),y,.056,.287,z,z+2.2,'ylalu')
        l.block(x,y,width,.293,z+2.127,z+2.2,'ylalu')
        # Keep the service leaves closed. Room labels and wall locations
        # are known. Internal installations are not part of the model.
        n=2 if width>1.28 else 1
        span=(width-.13)/n
        for i in range(n):
            u=x+span*(i-(n-1)/2)
            l.block(u,y,span-.012,.065,z+.033,z+2.123,'pewter')
            for s in p.SIDES:
                l.block(u+(-1 if i else 1)*(span*.5-.085),y+s*.062,.037,.054,z+.9,z+1.127,'inox')


def service(l):
    """Two symmetric stair returns, an offset passage and two open decks."""
    z,h=p.LEVELS[10],p.TOP[10]
    partition(l,-13.245,13.245,-7.395,h)
    partition(l,-5.455,5.455,-14.431,h,[(4.104,1.12)],'roomwall')
    partition(l,-5.745,5.745,-16.575,h,[(-4.62,1.5),(4.52,1.02)])
    partition(l,-5.745,5.745,-25.575,h)
    for s in p.SIDES:
        k=shift(l,s*13.125,0,pi/2)
        partition(k,-16.555,-7.392,0,h)
        k=shift(l,s*8.025,0,pi/2)
        partition(k,-16.576,-11.96,0,h,[(-14.951,1.49)],'roomwall')
        k=shift(l,s*5.455,0,pi/2)
        partition(k,-14.439,-7.389,0,h,[(-12.781,1.045)],'roomwall')
        partition(l,*sorted((s*8.01,s*13.238)),-11.976,h,(), 'roomwall')
        partition(l,*sorted((s*5.73,s*13.238)),-16.575,h,[(s*6.866,1.156)])
        k=shift(l,s*5.628,0,pi/2)
        partition(k,-25.695,-16.575,0,h)
        # Split the broad exposed terraces into pavers, with a low coping
        # only along the two outer edges. No roof crosses their open area.
        u=s*9.491
        l.block(u,-25.575,7.514,.24,z,41.9,'ylstone')
        l.block(u,-25.575,7.561,.33,41.84,41.927,'ylbase')
        l.block(s*13.125,-21.036,.24,9.072,z,41.9,'ylstone')
        l.block(s*13.125,-21.036,.319,9.072,41.84,41.927,'ylbase')
        for v in np.arange(-25.25,-16.674,.61):
            l.block(u,v,7.022,.013,z+.003,z+.006,'yljoint')
        for x in np.arange(5.79,12.99,.611):
            l.block(s*x,-21.071,.012,8.752,z+.003,z+.006,'yljoint')
        for v in (-18.27,-20.91,-23.55):
            # Small raised louvres face the exterior terraces.
            l.block(s*5.759,v,.048,1.335,z+.75,z+2.318,'ylindigo')
            for i in range(11):
                zz=z+.778+i*.141
                l.block(s*5.814,v,.128,1.318,zz,zz+.051,'ylalu')


def shell(l):
    z=p.LEVELS[10]
    for s in p.SIDES:
        for u in (-20.625,-13.125,-5.625,5.625,13.125,20.625):
            shaft(l,u,-17.22+s*7.13,.345,34.19,39.81,'ylstone',16)
        l.block(s*22.85,-25.53,26.15,.347,34.16,35.60,'ylstone')
        l.block(s*31.78,-25.543,8.29,.369,35.6,36.6,'ylstone')
        l.block(s*35.78,-17.255,.29,16.88,34.16,36.6,'ylstone')
        l.block(s*26.42,-8.934,19.01,.36,34.16,35.6,'ylstone')
    # The underside is at 39.70 on the older elevation. Both flights
    # must penetrate the overhanging slab to arrive at 40.80.
    outer=box(-22.545,-25.695,22.545,-7.275)
    cut=outer
    for stair in p.FRONT:cut=cut.difference(stair.hole)
    solid(l,cut,39.7,z-.216,'ylstone')
    solid(l,outer.difference(p.plan(10)),z-.216,z,'ylstone','ylbase')
    # Mirrored roof pitches terminate against raised bands. The recessed
    # central roof is at 44.40 even though the outline reaches 46.30.
    roof=box(-13.245,-16.695,13.245,-7.275).union(box(-5.745,-25.695,5.745,-16.695))
    solid(l,roof,44.206,44.4,'ylstone','zinc')
    for s in p.SIDES:
        a,b=15.845*s,22.545*s
        l.block(s*14.545,-16.485,2.6,18.42,z,46.255,'ylstone')
        l.block(s*14.545,-16.485,2.697,18.491,46.227,46.30,'coping')
        l.block(s*19.195,-16.485,6.7,18.42,z,41.9,'ylstone')
        for v in (-25.695,-7.275):
            l.face([(a,v,44.30),(b,v,41.90),(a,v,41.90)],'ylstone')
        l.face([(a,-25.695,44.30),(b,-25.695,41.90),
                (b,-7.275,41.90),(a,-7.275,44.30)],'zinc')
        for v in np.linspace(-25.66,-7.31,28):
            l.beam((a,v,44.318),(b,v,41.924),.049,'ylalu')
        for v in (-25.61,-7.36):
            l.block(s*19.154,v,6.78,.175,41.784,41.9,'coping')
    for v in (-25.575,-7.395):
        l.block(0,v,26.49,.24,44.39,46.267,'ylstone')
        l.block(0,v,26.56,.314,46.235,46.3,'ylbase')
    for v in (-25.72,-7.25):
        l.block(0,v,45.124,.118,39.715,39.898,'ylbase')
        l.block(0,v,45.124,.159,41.805,41.90,'coping')


def build(l):
    with room(l,10,'顶层两处平台与附属用房',refs='YRCAD',
              evidence='顶层现状及拆除平面、鉴定报告概况',
              notes='南翼局部顶层，平台标高 40.80 米。按图分间，不推定内部设备或开放状况。') as r:
        service(r)
    with room(l,10,'屋盖、斜檐和高出屋面的女儿墙',refs='YRCAD',ceiling=True,
              evidence='屋面图、剖面与报告交叉核对',
              notes='结构面 +44.40 米，最高边缘 +46.30 米。坡翼、收边和铺装细节近似。') as r:
        shell(r)

def arc_panel(l,x0,x1,y0,y1):
    """One shallow curved light with its own sill, gables and metal rim."""
    h=26.138
    x,y=(x0+x1)/2,(y0+y1)/2
    half=(x1-x0)/2
    xgrid=np.linspace(x0,x1,13)
    levels=h+.242*(1.-((xgrid-x)/half)**2)
    for v in (y0,y1):
        l.block(x,v,2*half+.103,.086,25.797,h+.009,'ylindigo')
        l.block(x,v,2*half+.115,.092,h-.048,h+.002,'ylalu')
    for u in (x0,x1):
        l.block(u,y,.089,y1-y0,25.807,h+.025,'ylindigo')
        l.block(u,y,.122,y1-y0,h-.047,h+.038,'ylalu')
    for i,(a,b) in enumerate(zip(xgrid,xgrid[1:])):
        r,t=levels[i:i+2]
        l.face([(a,y0,r),(b,y0,t),(b,y1,t),(a,y1,r)],'sheetglass')
        for v in (y0,y1):
            l.face([(a,v,h-.025),(b,v,h-.025),(b,v,t),(a,v,r)],'iceglass')
            l.beam((a,v,r+.015),(b,v,t+.015),.057,'ylalu')


def canopy(l):
    """3 across × 5 down on the 2025 inspection photo, report fig. 1.3."""
    a,b,c,d=p.WELL.bounds
    us=np.linspace(a,c,4)
    vs=np.linspace(b,d,6)
    for x in us:
        l.block(x,(b+d)/2,.351,d-b+.382,25.495,25.969,'ylstone')
        l.block(x,(b+d)/2,.36,d-b+.366,25.932,25.99,'ylgrout')
    for y in vs:
        l.block((a+c)/2,y,c-a+.379,.344,25.569,25.97,'ylstone')
        l.block((a+c)/2,y,c-a+.379,.35,25.94,25.99,'ylgrout')
    for left,right in zip(us,us[1:]):
        for lo,hi in zip(vs,vs[1:]):
            arc_panel(l,left+.127,right-.127,lo+.127,hi-.127)


def surface_grid(l,slab):
    """Weathered tiles stop at openings and continue around the light wells."""
    from shapely import get_parts
    from shapely.geometry import LineString
    from fixtures import lathe
    for i,values in enumerate((np.arange(-35.5,35.91,.61),np.arange(-8.76,25.69,.61))):
        for value in values:
            line=LineString([(value,-9.),(value,26.)] if not i else [(-36.,value),(36.,value)])
            for segment in get_parts(line.intersection(slab)):
                if segment.length<.04:continue
                x,y=segment.centroid.coords[0]
                w,h=(.015,segment.length) if not i else (segment.length,.015)
                l.block(x,y,w,h,25.798,25.804,'ylgrout')
    for s in p.SIDES:
        for x,y in ((26.3,13.485),(18.654,22.69),(7.463,15.897),(32.361,22.212)):
            u=s*x
            l.block(u,y,.842,.822,25.781,25.97,'ylbase')
            lathe(l,u,y,[(25.96,.275),(26.227,.251),(26.26,.378),(26.48,.381),
                         (26.595,.322),(26.678,.155),(26.682,.031)],'ylalu',16)
            for v in (26.268,26.365,26.465):
                lathe(l,u,y,[(v,.394),(v+.035,.394)],'pewter',16)
        l.block(s*20.07,10.25,19.85,.292,26.992,27.101,'coping')
        l.block(s*35.808,17.92,.311,15.623,27.284,27.373,'coping')
    l.block(0,25.526,71.917,.369,27.281,27.367,'coping')
