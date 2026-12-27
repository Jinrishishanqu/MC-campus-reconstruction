"""Topographic northern sites, planted avenues, courts and water landmarks."""
from math import floor as math_floor, atan2, ceil, cos, hypot, radians, pi, sin
import random
import grove
import waterside
import skybridge
import trails
import residence
from trees import plant

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, box

from layout import (BORDERS, ENTRIES, FEATURES, GEOM, NORTH_ROADS, TRACKS, NAMES,
                    PONDS, PIERS, PAVILIONS, NORTH_WATER, SPAN, width, FOOTHILLS, ASCENT)
from buildings import Local
from crossings import OPEN,BELT
from works import SITES
from geometry import Mesh, ring, disk, rot, polygons, lines
from sport import football

LAND='12 | 北部地形与水系'
ROAD='13 | 北部路网与前坪'
DECOR='14 | 水榭与地标'
SPORT='15 | 运动场与球场'
TREES='16 | 北部植被'
LINK='17 | 校区间通道'
AXIS=radians(8.2)


def surface(m,area,ground,offset,key):
    """Split at regular intervals so that long roads follow the height field."""
    if area.is_empty:return
    x1,y1,x2,y2=area.bounds
    X,Y=np.meshgrid(np.arange(x1,x2,32),np.arange(y1,y2,32))
    cells=sh.box(X,Y,X+32,Y+32).ravel()
    sh.prepare(area)
    parts=sh.get_parts(sh.intersection(cells[sh.intersects(area,cells)],area))
    parts=parts[sh.area(parts)>.01]
    # A triangulation with local edge lengths follows the same field as the terrain sections.
    tri=sh.get_parts(sh.constrained_delaunay_triangles(sh.segmentize(parts,8)))
    if not len(tri):return
    pts=sh.get_coordinates(tri).reshape(-1,4,2)[:,:3,:]
    xy,ids=np.unique(pts.reshape(-1,2),axis=0,return_inverse=True)
    heights=ground(xy[:,0],xy[:,1])+offset
    m.add(np.column_stack((xy,heights)).tolist(),ids.reshape(-1,3)[:,::-1].tolist(),key)


def bank(m,area,ground,top=0,bottom=-5.7):
    for poly in polygons(area):
        for line in (poly.exterior,*poly.interiors):
            pts=sh.get_coordinates(sh.segmentize(line,6))
            z=ground(pts[:,0],pts[:,1])+top
            n=len(z)
            m.add([(x,y,bottom) for x,y in pts]+[(x,y,t) for (x,y),t in zip(pts,z)],
                  [(i,i+1,i+1+n,i+n) for i in range(n-1)],'soil')


def landmarks(ground):
    waterside.model(ground)
    skybridge.draw(ground)
    m=Mesh(DECOR,'岳麓山 · 校碑、观云池与云麓园',role='detail',campus='YL',
           basis='校方相册拟合',refs='YL2-07 / YL3-06 / YL3-09 / GARDEN / TOUR / FLAGC-02')
    # Hedge parterres on both sides of the principal axis.
    l=Local(m,-899,1527,AXIS)
    for s in [-1,1]:
        u=s*20.9
        x,y,_=l.xyz(u,0,0)
        m.prism(disk(x,y,3.44),ground(x,y)-.44,ground(x,y)+1.08,'hedge')
        for dx in [-15,0,15]:
            for dy in [-9,0,9]:
                if dx==dy==0:continue
                x1,y1,_=l.xyz(u+dx,dy,0)
                m.beam((x,y,ground(x,y)+.44),(x1,y1,ground(x1,y1)+.46),1.11,'hedge',1.08)
        for dy in [-9,9]:
            x1,y1,_=l.xyz(u,dy,0)
            m.block(x1,y1,30,1,ground(x1,y1)-.4,ground(x1,y1)+.84,'moss',AXIS)
    z=ground(-891,1379)
    m.block(-891,1379,22,4,z-.75,z+.42,'base',AXIS)
    m.block(-891,1379,18,2.16,z+.41,z+3.88,'tile',AXIS)
    Local(m,-891,1379,AXIS).sign('中南大学',0,-1.11,z+2.36,1.71,'ink',spacing=2.02)
    # White balustrades on the two viewing sides of the pond.
    for edge in [[(-936,1499),(-920,1416)],[(-862,1512),(-846,1427)],
                 [(-920,1416),(-897,1419),(-892,1427),(-879,1429),(-872,1423),(-846,1427)]]:
        run=LineString(edge)
        for d in np.linspace(0,run.length,round(run.length/2.44)+1):
            p=run.interpolate(d)
            t=ground(p.x,p.y)
            m.block(p.x,p.y,.29,.29,t-.5,t+1.17,'stone')
        for p,q in zip(edge,edge[1:]):
            for off in [.34,.96]:
                m.beam((*p,ground(*p)+off),(*q,ground(*q)+off),.22,'tile')
    z=ground(-902,1550)
    m.block(-902,1550,9.6,2.06,z-.17,z+.98,'stone',AXIS)
    m.block(-904,1549.8,4.96,2.29,z+.81,z+1.74,'stone',AXIS)
    Local(m,-904,1549.8,AXIS).sign('云麓园',0,-1.17,z+1.24,.77,'red',spacing=1.11)
    for side in (-1,1):
        for j in range(9):
            x,y=rot(-908,1589,AXIS,side*37,8*j-31)
            m.prism(disk(x,y,1.94,3),ground(x,y)-.18,ground(x,y)+1.7,'hedge')
    m.finish()
    m=Mesh(DECOR,'岳麓山 · 升华雕塑',campus='YL',role='detail',basis='相册拟合',
           refs='YL1-06 / YL6-01 / YL6-02',notes='雕塑外形及前坪位置按照片近似。')
    x,y=-1121,1818
    z=ground(x,y)
    l=Local(m,x,y,radians(6.9))
    l.block(0,0,8.55,5.2,z-.31,z+.57,'charcoal')
    l.block(0,0,7.53,4.8,z+.57,z+2.23,'ink')
    l.sign('升华',0,-2.43,z+1.42,.89,'gold',spacing=1.47)
    for k in range(17):
        a=k*2*pi/17
        height=7.4+2.48*cos(2*a+.21)+1.22*sin(4*a)
        x1,y1=cos(a)*2.9,sin(a)*1.78
        l.beam((x1,y1,z+2.2),(x1*1.54,y1*1.52,z+height),.11,'pewter')
        for j in range(2):
            v=z+2.12+j*(height-2.1)/2
            def blade(i,t):
                b=a+(i-3)*.059
                r=2.81+.9*(j+t)
                return (r*cos(b),r*.67*sin(b),v+(height-2.1)*.43*t+.083*(i-3)**2)
            for i in range(6):
                l.face([blade(i,0),blade(i+1,0),blade(i+1,1),blade(i,1)],'red')
    for j in range(13):
        def sphere(u,v):
            a=u*2*pi/24
            r=1.84*sin(v*pi/13)
            return (x+r*cos(a),y+r*sin(a),z+7.63-1.84*cos(v*pi/13))
        for k in range(24):
            m.face([sphere(k,j),sphere(k+1,j),sphere(k+1,j+1),sphere(k,j+1)],'pewter')
    # Memorial and stone markers: positions are approximate, based on garden history.
    px,py=-1126.7,1865.6
    z=ground(px,py)
    m.block(px,py,6.4,1.57,z-.25,z+2.84,'tile',AXIS)
    m.block(px,py-.78,4.8,.37,z+.44,z+2.51,'ink',AXIS)
    px,py=-1036,1813
    z=ground(px,py)
    m.prism(disk(px,py,1.85),z-.22,z+.42,'hedge')
    m.block(px,py,1.91,1.32,z+.35,z+2.92,'stone',AXIS)
    Local(m,px,py,AXIS).sign('琢',0,-.694,z+2.1,.68,'red')
    m.finish()


def games(ground):
    for c,(x,y,a,s) in TRACKS.items():
        m=Mesh(SPORT,NAMES[c]+' · 田径场',campus=c,role='pitch',
               basis='航拍与相邻道路拟合' if c=='YL' else '地图轮廓与实景',
               refs='YL1-07 / YL3-07' if c=='YL' else 'LN1-08 / OSM',
               notes='线宽及场地标记按标准比例示意。')
        football(m,x,y,a,s)
        obj=m.finish()
        obj.location.z=ground(x,y)+.14
    for c,k,i,g,p in FEATURES:
        if k!='sport' or i in (382786872,1029568856):continue
        m=Mesh(SPORT,NAMES[c]+' · '+{'swimming':'泳池','basketball':'篮球场',
               'volleyball':'排球场','badminton':'羽毛球场','soccer':'小球场'}.get(p.get('sport'),'球场')+' '+str(i),
               campus=c,role='pitch',basis='地图定位，标线示意',refs='way/'+str(i))
        x,y=g.centroid.coords[0]
        m.prism(g,-1.8,.24,'base',{'swimming':'pool','soccer':'turf','basketball':'play'}.get(p.get('sport'),'court'))
        if p.get('sport')!='swimming':
            m.flat(ring(g.buffer(-.6),.19),.27,'white')
            rect=list(g.minimum_rotated_rectangle.exterior.coords)
            a,b=max(zip(rect,rect[1:]),key=lambda e:hypot(e[1][0]-e[0][0],e[1][1]-e[0][1]))
            theta=np.arctan2(b[1]-a[1],b[0]-a[0])
            l=hypot(b[1]-a[1],b[0]-a[0])
            w=g.area/l
            m.block(x,y,.21,w-1,.24,.29,'white',theta)
            m.flat(ring(disk(x,y,w*.13),.16),.32,'white')
        m.finish().location.z=ground.base(g)


def grounds(ground):
    roads=[]
    paths=[]
    roadside=[]
    for c,i,g,p in NORTH_ROADS:
        if i==382796826:continue
        if i==532664599:g=g.difference(waterside.path(waterside.WALKS['YL'][0],6.8))
        w=width(p)
        foot=w<4.51
        (paths if foot else roads).append(g.buffer(w/2,quad_segs=3))
        if not foot and g.length>31 and c!='LINK':
            roadside.append((g,w))
    # Entrances of the two libraries, pool perimeter and the dormitory square.
    paths.extend([LineString(xy).buffer(w/2) for w,xy in [
        (4.4,[(-884,1654),(-870,1654)]),
        (3.4,[(-942,1977),(-938,1984),(-931,1998),(-931,2008)]),
        (3.2,[(-931,1997),(-947,1997),(-964,1994)]),
        (4,[(-395,807),(-391,770)]),(4,[(-393,807),(-375,798),(-346,798),(-321,786)]),
        (5,[(-895,1380),(-897,1419)]),(6,[(-898,1505),(-905,1556)]),
        (5,[(-863,1112),(-848,1124),(-849,1142)]),
        (3,[(-1183,1782),(-1190,1833)]),(5,[(-1120,1796),(-1126,1838)]),
        (4,[(-979,1750),(-922,1749),(-919,1723)]),(3.7,[(-1017,1797),(-1017,1835)]),
        (4,[(-862,1821),(-865,1849)]),(4,[(-490,503),(-485,570)]),
        (2.62,[(-361,829),(-367,827),(-376,825),(-382,813)]),
        (2.75,[(-337.3,872.73),(-340,880),(-332,892),(-313,895)]),
        (2.745,[(-311.18,868.86),(-311.6,872.52),(-307,881),(-300,887)]),
        (4.2,[(-566,778),(-566,731),(-564,714),(-534,713),(-534,727)]),
        (3.4,[(-552,698),(-552,713)]),(4.3,[(-324,955),(-324,983)]),
        (4.1,[(-337,495),(-337,504)]),(4.1,[(-337,553),(-337,577)]),
        (3.9,[(-386,336),(-386,380)]),
        (3.5,[(-404,303),(-404,323)]),(3.1,[(-410,510),(-373,519)]),
        (3.25,[(-480,283),(-476,298)]),
        (3.1,[(-486,291),(-479,302),(-473,305)]),
        (3.6,[(-852,1140),(-861,1150),(-850,1153)]),
        (4.2,[(-896,1399),(-886,1405),(-886,1411),(-881,1410)]),
        (4.5,[(-895,1818),(-891,1832),(-879,1832)]),
        (3.2,[(-1103,2007),(-1097,2008)]),
        (3.6,[(-320,869),(-312,877),(-307,905),(-306,937),(-314,960)]),
        (3.3,[(-1102,2006),(-1101,2012),(-1132,2015),(-1183,2006),(-1195,2008)])]])
    lawn=GEOM[532664588]
    greens=[g for _,k,i,g,p in FEATURES if k=='green']
    roads.append(grove.RIDE.buffer(1.87))
    paths.extend(grove.TRAIL)
    paths.extend(residence.CROSSINGS)
    paths.append(ASCENT.buffer(1.49))
    plazas=[g for _,k,i,g,p in FEATURES if k=='paving']
    plazas.extend(residence.courts())
    plazas.extend([grove.TOP,grove.PLAZA,box(-956,1983,-910,2010),
                   box(-568,359,-486,374),box(-493,363,-486,370)])
    plazas.extend([GEOM[218455262].buffer(5),lawn.buffer(5),GEOM[153312635].buffer(3),
        disk(-891,1388,18),disk(-848,1123,10.4),box(-959,1630,-869,1682),
        box(-1163,1806,-1079,1838),box(-444,774,-341,793),
        box(-529,495,-435,544),box(-394,1014,-367,1047),box(-1141,1957,-1083,1992),
        box(-593,503,-524,556),box(-569,497,-534,513),box(-1113,1618,-1080,1642),
        box(-1044,1806,-1002,1830),box(-882,1831,-847,1852),box(-1108,1383,-1071,1402),
        box(-543,712,-525,730),box(-330,961,-314,970),
        box(-400,341,-376,351),box(-349,497,-321,505)])
    tr=[LineString([rot(x,y,a,0,-41*s),rot(x,y,a,0,41*s)]).buffer(47.55*s)
        for x,y,a,s in TRACKS.values()]
    roads=sh.union_all(roads)
    paths=sh.union_all(paths)
    wet=sh.union_all(list(NORTH_WATER.values()))
    walk=sh.union_all([paths,roads])
    total=sh.union_all([BORDERS['YL'],BORDERS['LN'],walk.buffer(3.5),BELT.buffer(3)]).difference(BORDERS['XX'])
    apron=FOOTHILLS.difference(total)
    foothill=Mesh(LAND,'岳麓山 · 校外山麓地形',role='land',campus='YL',context=True,
                  basis='校界外约 82 米内的地图林地范围',refs='way/57009806 / TERRAIN',
                  notes='局部背景。云麓山庄背后保留约 124 米山径。其余山体单独归入校外背景。')
    surface(foothill,apron,ground,0,'bank')
    bank(foothill,apron,ground)
    foothill.finish()
    plaza=sh.union_all(plazas).difference(lawn.buffer(-.1))
    # One mutually exclusive subdivision avoids coincident surface triangles.
    woodland=ASCENT.buffer(17).difference(ASCENT.buffer(1.62))
    layers=[(wet,'water'),(roads,'road'),(paths,'paver'),(walk.buffer(1.16).difference(woodland),'path'),
            (plaza,'plaza'),(sh.union_all(greens),'lime')]
    flights=list(trails.flights(ground))
    left=total.difference(OPEN).difference(sh.union_all([f[1] for f in flights]))
    groundmesh=Mesh(LAND,'岳麓山与麓南 · 地形',role='land',campus='LINK',basis='公开高程平滑、平台调整')
    bank(groundmesh,total,ground)
    # End and side faces must follow the crossfall at the cut, even where
    # the hillside rises above one edge of a horizontal riser.
    for _,bed,*_ in flights:
        bank(groundmesh,bed,ground,.003,ground(*bed.centroid.coords[0])-4.8)
    for patch,key in layers:
        s=left.intersection(patch)
        left=left.difference(patch)
        m=Mesh(ROAD if key in ('road','paver','path','plaza') else LAND,
               {'road':'车行道','paver':'步行道','path':'路肩','plaza':'铺地','water':'湖池','lime':'草坪'}[key]+' · 北部',
               role='ground',campus='LINK')
        if key=='water':
            for i,g in NORTH_WATER.items():
                z=waterside.waterline(ground,i)
                m.flat(g,z,'water')
                bank(m,g,ground,0,z-.062)
        else:
            surface(m,s,ground,0,key)
        m.finish()
    surface(groundmesh,left,ground,0,'lawn')
    groundmesh.finish()
    m=Mesh(ROAD,'主要道路标线',role='ground',campus='LINK')
    for c,i,g,p in NORTH_ROADS:
        if width(p)<7.2 or g.length<40:continue
        for d in np.arange(5,g.length-3,12):
            a,b=g.interpolate(d-1.6),g.interpolate(d+1.6)
            m.beam((a.x,a.y,ground(a.x,a.y)+.084),(b.x,b.y,ground(b.x,b.y)+.084),.17,'lane',.04)
    m.finish()
    games(ground)
    landmarks(ground)
    ascent(flights)
    grove.draw(ground,flights)
    residence.furniture(ground)
    excludes=[e.shape.buffer(3.7) for e in ENTRIES]
    excludes.extend([wet.buffer(2),walk.buffer(2.44),plaza,lawn,box(-969,1493,-853,1553)])
    excludes.extend([g.buffer(2) for g in tr])
    excludes.extend([g.buffer(3.7) for g in SITES.values()])
    excludes.extend([Point(x,y).buffer(6.5) for x,y,a in grove.BIKES])
    excludes.extend([Point(*grove.PAV).buffer(12.2),box(-1311,2022,-1292,2037)])
    excludes.extend([LineString(pts).buffer(3.75) for pts in PIERS.values()])
    excludes.extend([box(-321,866,-301,876),LineString(waterside.WALKS['YL'][0]).buffer(3)])
    excludes.extend([g.buffer(1.6) for _,k,i,g,p in FEATURES if k=='sport'])
    return roadside,sh.union_all(excludes)



def ascent(flights):
    """Short stone flights between landings. The DEM controls total rise."""
    m=Mesh(DECOR,'岳麓山 · 云麓山庄登山口与青石步道',role='detail',campus='YL',context=True,
           basis='地图步行线、学院登山路线与平滑地表',
           refs='way/601741614 / YOUTH / CLIMB14 / GIPH / QUIZ / CSEH / STTEH-02 / SFLH-01 / TERRAIN',
           notes='仅保留山庄后方至山林衔接带边缘。照片用于推定材质、宽度与环境，具体踏步未测。')
    trails.draw(m,flights,False)
    m.finish()


def plants(ground,roadside,exclude):
    rng=random.Random(1586)
    count={}
    for code in ('LN','YL','foothills'):
        context=code=='foothills'
        area=(FOOTHILLS.buffer(-3).difference(ASCENT.buffer(5.2)) if context else
              BORDERS[code].buffer(-3).difference(exclude))
        sh.prepare(area)
        cells={}
        def tree(x,y,rad,kind="park"):
            if not area.contains(Point(x,y)):return
            u,v=math_floor(x/5),math_floor(y/5)
            if any((x-xx)**2+(y-yy)**2 < (.85*(rad+r))**2
                   for i in range(u-2,u+3) for j in range(v-2,v+3)
                   for xx,yy,r in cells.get((i,j),[])):return
            cells.setdefault((u,v),[]).append((x,y,rad))
            plant('YL' if context else code,x,y,ground(x,y),rad,kind,context)
            # Preserve the seeded distribution used by earlier plan checks.
            rng.choice(range(4 if context else 7))
            for _ in range(20):rng.random()
        for g,w in ([] if context else roadside):
            for side in (-1,1):
                for ln in lines(g.offset_curve(side*(w/2+5.25))):
                    for d in np.arange(3,ln.length,10.5):
                        p=ln.interpolate(d)
                        tree(p.x,p.y,rng.uniform(3.12,4.09),'street')
        x0,y0,x1,y1=area.bounds
        if context:
            for x in np.arange(x0,x1,7.5):
                for y in np.arange(y0,y1,7.5):
                    tree(x+rng.uniform(-2.6,2.6),y+rng.uniform(-2.6,2.6),rng.uniform(3.5,6.1))
        for _ in range(round(area.area/40)):
            x,y=rng.uniform(x0,x1),rng.uniform(y0,y1)
            if area.contains(Point(x,y)):
                for j in range(rng.randint(2,7)):
                    tree(x+rng.gauss(0,9),y+rng.gauss(0,9),rng.uniform(2.65,5.61))
        count[code]=sum(map(len,cells.values()))
    return count


def generate(ground):
    roadside,exclude=grounds(ground)
    count=plants(ground,roadside,exclude)
    import woodland
    woodland.cover(ground)
    return count
