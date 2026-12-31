"""Topographic northern sites, planted avenues, courts and water landmarks."""
from math import floor as math_floor, atan2, ceil, cos, hypot, radians, pi, sin
import random
import approach
import forecourt
import library_green
import lunan_gardens as terraces
import west_road
from layout import WEST
from terrain_cells import Cells
from interiors import library_plan as ylib, taohua_plan as peach
from interiors import mining_plan as mine
from interiors import chemical_plan as chem
import grove
import lunan_cycle as cycle
from lunan import eight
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
import courts
import athletics

LAND='12 | 北部地形与水系'
ROAD='13 | 北部路网与前坪'
DECOR='14 | 水榭与地标'
SPORT='15 | 运动场与球场'
TREES='16 | 北部植被'
LINK='17 | 校区间通道'
AXIS=radians(8.2)


def surface(m,area,ground,offset,key,cells=None):
    """Split neighbouring layers on the same grid, finer at retaining edges."""
    if area.is_empty:return
    if cells is None:
        cells=Cells(area.bounds,terraces.FINE,terraces.STEPS)
    parts=cells.pieces(area)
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
    approach.pond(ground)
    approach.drive(ground)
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
    courts.lunan(ground)
    athletics.tracks()
    for c,k,i,g,p in FEATURES:
        if k!='sport' or i in (382786872,1029568856) or i in courts.LNGAMES:continue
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
    roads=[*approach.road_shapes(), WEST.asphalt]
    paths=[WEST.walks]
    roadside=[]
    for c,i,g,p in NORTH_ROADS:
        if i==382796826 or i in west_road.PAIR:continue
        if i==602551072:
            from shapely.ops import substring
            g=substring(cycle.TRACE,cycle.TURN-.1,cycle.TRACE.length)
        if i==970154490:
            roads.extend([forecourt.parking(),LineString([g.coords[0],g.interpolate(g.length-2.958)]).buffer(2.44,cap_style=2)])
            continue
        if i==532664599:g=g.difference(waterside.path(waterside.WALKS['YL'][0],6.8))
        w=width(p)
        foot=w<4.51
        (paths if foot else roads).append(g.buffer(w/2,quad_segs=3))
        if not foot and g.length>31 and c!='LINK' and i not in (601172632,601512554):
            roadside.append((g,w))
    # Entrances of the two libraries, pool perimeter and the dormitory square.
    paths.extend([LineString(xy).buffer(w/2) for w,xy in [
        (4.4,[(-884,1654),(-870,1654)]),
        (3.4,[(-942,1977),(-938,1984),(-931,1998),(-931,2008)]),
        (3.2,[(-931,1997),(-947,1997),(-964,1994)]),
        (4,[(-393,807),(-375,798),(-346,798),(-321,786)]),
        (5,[(-863,1112),(-848,1124),(-849,1142)]),
        (3,[(-1183,1782),(-1190,1833)]),(5,[(-1120,1796),(-1126,1838)]),
        (3.7,[(-1017,1797),(-1017,1835)]),
        (4,[(-862,1821),(-865,1849)]),(4,[(-490,503),(-485,570)]),
        (2.62,[(-361,829),(-367,827),(-376,825),(-382,813)]),
        (2.75,[(-337.3,872.73),(-340,880),(-332,892),(-313,895)]),
        (2.745,[(-311.18,868.86),(-311.6,872.52),(-307,881),(-300,887)]),
        (3.4,[(-552,698),(-552,713)]),(4.3,[(-324,955),(-324,983)]),
        (4.1,[(-337,495),(-337,504)]),(4.1,[(-337,553),(-337,577)]),
        (3.9,[(-386,336),(-386,380)]),
        (3.5,[(-404,303),(-404,323)]),(3.1,[(-410,510),(-373,519)]),
        (3.25,[(-480,283),(-476,298)]),
        (3.1,[(-486,291),(-479,302),(-473,305)]),
        (3.6,[(-852,1140),(-861,1150),(-850,1153)]),
        (4.5,[(-895,1818),(-891,1832),(-879,1832)]),
        (3.2,[(-1103,2007),(-1097,2008)]),
        (3.6,[(-320,869),(-312,877),(-307,905),(-306,937),(-314,960)]),
        (3.3,[(-1102,2006),(-1101,2012),(-1132,2015),(-1183,2006),(-1195,2008)])]])
    lawn=GEOM[532664588]
    greens=[g for _,k,i,g,p in FEATURES if k=='green']
    roads.extend([cycle.ASPHALT,library_green.PARKING])
    paths.extend([cycle.PAVING,cycle.PARK,eight.PAVING])
    paths.extend(grove.TRAIL)
    paths.extend([ylib.world(box(-7.28,43.962,7.28,57.53)),
                  ylib.world(box(-36,26.125,36,29.726))])
    paths.extend(residence.CROSSINGS)
    paths.extend(terraces.paths())
    paths.append(ASCENT.buffer(1.49))
    plazas=[g for _,k,i,g,p in FEATURES if k=='paving']
    plazas.append(WEST.seats)
    plazas.extend(residence.courts())
    plazas.extend(terraces.plazas())
    plazas.extend([grove.TOP,grove.PLAZA,box(-956,1983,-910,2010),
                   box(-568,359,-486,374),box(-493,363,-486,370)])
    plazas.extend([GEOM[218455262].buffer(5),lawn.buffer(5),GEOM[153312635].buffer(3),
        approach.gardens(),disk(-848,1123,10.4),box(-959,1630,-869,1682),
        box(-1163,1806,-1079,1838),forecourt.paving(),
        box(-529,495,-435,544),box(-394,1014,-367,1047),box(-1141,1957,-1083,1992),
        box(-593,503,-524,556),box(-569,497,-534,513),box(-1113,1618,-1080,1642),
        box(-1044,1806,-1002,1830),box(-882,1831,-847,1852),mine.PAVING,
        box(-543,712,-525,722.7),box(-330,961,-314,970),
        box(-400,341,-376,351),box(-349,497,-321,505)])
    tr=[LineString([rot(x,y,a,0,-41*s),rot(x,y,a,0,41*s)]).buffer(47.55*s)
        for x,y,a,s in TRACKS.values()]
    paths.append(peach.apron())
    paths.append(mine.PATHS)
    roads=sh.union_all(roads)
    paths=sh.union_all(paths)
    wet=sh.union_all(list(NORTH_WATER.values()))
    walk=sh.union_all([paths,roads])
    from northwest import commons
    junction=commons(NORTH_ROADS,BORDERS['XX'])
    # The triangular green in ATDOC is project context. Do not add it
    # to any of the three measured campus footprints.
    grass=junction.difference(walk.buffer(7)).buffer(-3)
    rng=random.Random(4127)
    for x0 in np.arange(-976,-824,10):
        for y0 in np.arange(917,1083,10):
            x,y=x0+rng.uniform(-2.4,2.4),y0+rng.uniform(-2.6,2.6)
            if grass.contains(Point(x,y)) and rng.random()<.71:
                plant('LINK',x,y,ground(x,y),rng.uniform(2.62,4.06),'park')
    total=sh.union_all([BORDERS['YL'],BORDERS['LN'],walk.buffer(3.5),BELT.buffer(3),junction]).difference(BORDERS['XX'])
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
    gardens=sh.union_all([WEST.island,WEST.triangle,WEST.garden])
    shoulders=walk.buffer(1.16).difference(sh.union_all([woodland,gardens,WEST.seats]))
    layers=[(wet,'water'),(roads,'road'),(paths.difference(WEST.seats),'paver'),(shoulders,'path'),
            (plaza,'plaza'),(sh.union_all([gardens,*greens]),'lime')]
    layers.insert(0,(sh.union_all([*tr,courts.LNCOURTS]),'base'))
    # The edge stripe replaces road triangles. Adjacent surfaces share
    # the same grade even through bends and where the side lanes join.
    layers.insert(0,(cycle.EDGE,'cycleedge'))
    flights=list(trails.flights(ground))
    # The basement now has an open stair to the ground floor.
    left=total.difference(OPEN).difference(ylib.PIT).difference(mine.PIT).difference(chem.footprint())
    left=left.difference(sh.union_all([f[1] for f in flights]))
    groundmesh=Mesh(LAND,'岳麓山与麓南 · 地形',role='land',campus='LINK',
                    basis='公开高程平滑、工程附图局部校正与平台调整',refs='TERRAIN / EXPLOT / MMPLAN / ATDOC / LNCAD / S58CAD / YRCAD',
                    notes='南门和麓南东部以历史图校正。转盘西南的三角形绿地为跨校区环境，未扩张校界。')
    bank(groundmesh,total,ground)
    # End and side faces must follow the crossfall at the cut, even where
    # the hillside rises above one edge of a horizontal riser.
    for _,bed,*_ in flights:
        bank(groundmesh,bed,ground,.003,ground(*bed.centroid.coords[0])-4.8)
    tc=peach.apron().buffer(.9)
    cells=Cells(total.bounds,terraces.FINE.union(WEST.fine).union(ylib.SITE).union(tc.buffer(3)).union(mine.SITE).union(cycle.FINE).union(eight.FINE).union(chem.footprint().buffer(3)),
                terraces.STEPS.union(ylib.BANKS).union(tc).union(mine.BANKS).union(eight.DETAIL))
    for patch,key in layers:
        s=left.intersection(patch)
        left=left.difference(patch)
        m=Mesh(ROAD if key in ('road','paver','path','plaza') else LAND,
               {'road':'车行道','paver':'步行道','path':'路肩','plaza':'铺地','water':'湖池','lime':'草坪','base':'运动场基层','cycleedge':'麓南西侧骑行道边线'}[key]+' · 北部',
               role='ground',campus='LINK')
        if key=='water':
            for i,g in NORTH_WATER.items():
                z=waterside.waterline(ground,i)
                m.flat(g,z,'water')
                bank(m,g,ground,0,z-.062)
        else:
            surface(m,s,ground,0,key,cells)
            if key=='road':
                west_road.furnish(WEST,ground,roads,paths,ENTRIES,np.asarray(m.v)[np.asarray(m.f)])
        m.finish()
    surface(groundmesh,left,ground,0,'lawn',cells)
    groundmesh.finish()
    m=Mesh(ROAD,'主要道路标线',role='ground',campus='LINK')
    for c,i,g,p in NORTH_ROADS:
        if width(p)<7.2 or g.length<40:continue
        for d in np.arange(5,g.length-3,12):
            a,b=g.interpolate(d-1.6),g.interpolate(d+1.6)
            m.beam((a.x,a.y,ground(a.x,a.y)+.084),(b.x,b.y,ground(b.x,b.y)+.084),.17,'lane',.04)
    m.finish()
    forecourt.draw(ground)
    library_green.build(ground)
    terraces.draw(ground)
    games(ground)
    landmarks(ground)
    ascent(flights)
    grove.draw(ground,flights)
    cycle.draw(ground)
    eight.draw(ground)
    residence.furniture(ground)
    excludes=[e.shape.buffer(3.7) for e in ENTRIES]
    excludes.append(WEST.fine.buffer(1.6))
    excludes.append(mine.world(box(-49,-35.5,51,17)))
    excludes.append(ylib.world(box(-42.15,-43,42.15,32.34)))
    excludes.append(ylib.world(box(-11.,31.,11.,57.72)))
    excludes.extend([forecourt.limit(),approach.verge(),wet.buffer(2),walk.buffer(2.44),plaza,lawn,box(-969,1493,-853,1553)])
    excludes.extend([g.buffer(2) for g in tr])
    excludes.extend([g.buffer(3.7) for g in SITES.values()])
    excludes.extend([cycle.FINE.buffer(3.2),cycle.boundary().buffer(2),eight.PAVING.buffer(2)])
    excludes.extend([Point(*grove.PAV).buffer(12.2),box(-1311,2022,-1292,2037)])
    excludes.extend([LineString(pts).buffer(3.75) for pts in PIERS.values()])
    excludes.extend([box(-321,866,-301,876),LineString(waterside.WALKS['YL'][0]).buffer(3)])
    excludes.extend([g.buffer(1.6) for _,k,i,g,p in FEATURES if k=='sport'])
    excludes.append(courts.LNCOURTS.buffer(1.64))
    excludes.extend([terraces.STEPS.buffer(1.6),terraces.RETAIN,terraces.LAWN.buffer(3.5)])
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
