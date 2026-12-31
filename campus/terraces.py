"""Regrade the legacy southern plan while keeping rigid structures upright."""
from collections import defaultdict
import math
import numpy as np
import shapely as sh
from shapely.geometry import Point, LineString
from layout import BORDERS,GEOM,PADS,HILLSIDE,BRIDGES,YUDAI,WATER_Z
from crossings import OPEN,BELT,PASSAGES
from interiors import arena_plan as halls, alumni_plan as centre
from landscape import bank,surface
from terrain_cells import Cells
from geometry import Mesh,lines,rot
from buildings import Local
import siteplan
import northwest
import earth_site
from trees import plant


def site(ground,reserve):
    from interiors import fan_plan
    layers=defaultdict(list)
    campus=BORDERS['XX']

    class Paving(Mesh):
        def flat(self,g,z,key):
            if key=='stone':
                surface(self,g,ground,.17,key)
            else:
                layers[key].append(g)

        def prism(self,g,z0,z1,key,cap=None):
            if cap=='lawn' or key=='soil':return
            # Short raised planter edges, bridge decks and their abutments.
            g=sh.segmentize(g,4)
            a=len(self.v)
            super().prism(g,z0,z1,key,cap)
            for i in range(a,len(self.v)):
                x,y,z=self.v[i]
                self.v[i]=x,y,z+ground(x,y)

        def block(self,x,y,l,w,z0,z1,key,a=0):
            if key=='lane' and sh.intersects_xy(OPEN,x,y):return
            h=ground(x,y)
            super().block(x,y,l,w,z0+h,z1+h,key,a)

    from bridgework import build
    data=siteplan.details(skip={382796826},surface_mesh=Paving,road_lines=earth_site.align(GEOM),
                          east_garden=fan_plan.EAST_GARDEN,
                          bridge_builder=lambda ways:build(ways,BRIDGES,ground))
    links=[LineString(pts).buffer(1.72) for pts in [
        [(-644,325),(-650,337),(-644,351),(-627,371),(-626,389)],
        [(-622,330),(-632,365),(-627,371)],[(-622,330),(-615,326),(-605,320)],
        [(-584,311),(-581,325),(-579,334)],
        [(-916,600),(-916,578),(-919,556)],
        [(316,-539),(342,-539)],
        [(-671,323),(-681,334),(-683,360)],
        [(-205,-471),(-205,-512)], [(-446,-23),(-446,-38),(-449,-40)],
        [(640,-336),(628,-334),(619,-334)],[(358,-367),(358,-387)],
        [(385,-417),(409,-417)],[(434,-470),(450,-469)]]]
    court_walks,court_aprons=northwest.access(GEOM)
    links.extend(court_walks)
    # From Zhiyuan Road to the north terrace and along the corner facing
    # Qiuzhen. The south landing itself is included in the modelled ramp.
    landing=centre.geo(centre.pad())
    plaza=centre.geo(sh.Polygon([(-39,29),(38,29),(54,20),(42,-24),
             (30,-45),(18,-43),(-32,-33),(-38,-29)]))
    links.extend([centre.geo(sh.LineString([(6,26),(8,38),(12,52)]).buffer(2.04)),
                  centre.geo(sh.LineString([(-34,2.5),(-44,2.5),(-45,30)]).buffer(1.64)),
                  centre.geo(sh.LineString([(27,-39),(17,-52),(6,-64)]).buffer(1.83))])
    layers['paver'].extend(links)
    layers['plaza'].append(plaza)
    layers['plaza'].extend(court_aprons)
    apron=halls.footprint().buffer(3.7,join_style=2)
    # xxp4-04. The paving extends south-west to the foot of the name
    # wall. Keep the local grade continuous under both colours of stone.
    square=halls.plan(sh.Polygon([(-105,14),(-84,27),(-40,24),(-40,-77.8),
                                   (-89,-77.8),(-95,-49),(-102,-22)]))
    layers['plaza'].extend([apron,square,halls.plan(sh.box(-48,-77.8,51,63))])
    for y,x0,x1,w in [(-69.5,-89.7,21.92,4.61),(-62.92,-91.32,21.92,3.61),
                      (-45.52,-94.35,-55.16,3.21),(-30.12,-97.7,-48.05,3.58),
                      (-14.13,-101.38,-53.2,3.4)]:
        layers['paver'].append(halls.plan(sh.box(x0,y-w*.5,x1,y+w*.5)))
    layers['plaza'].extend([sh.box(147,-884,169,-871),sh.box(185,-885,209,-871)])
    # Light paving in front of A and on the circuit around D (T02, P7-05).
    lawncut=sh.box(34,-389,86,-373)
    layers['plaza'].extend([lawncut,sh.box(56,-377,64,-363)])
    lowerwalk=GEOM[382816117].buffer(2.64,quad_segs=4)
    layers['road']=[g.difference(lowerwalk) for g in layers['road']]
    layers['paver'].extend([lowerwalk,LineString([(165,-675),(173,-661),(169,-651)]).buffer(1.84)])
    lake=data[0]
    earth=earth_site.g
    block=earth.world(sh.box(-4.,-6.,94.5,94.))
    garage=earth.world(earth.RAMP)
    siteplan.plants(data,reserve=[*reserve,landing.buffer(1.8),plaza.buffer(-1.6),apron,square.buffer(2.),halls.plan(sh.box(-48,-77,53,-54)),*links,*court_aprons,lawncut.buffer(8.2),sh.box(38,-381,83,-340),
                    sh.box(-10,-484,157,-461),HILLSIDE.buffer(3),BELT.buffer(2),
                    PASSAGES.buffer(6),Point(-805,-82).buffer(9),
                    sh.box(-654,312,-578,340),block,
                    sh.box(145,-890,211,-866)],ground=ground,tree_sink=plant,east_garden=fan_plan.EAST_GARDEN)
    for i,(x,y,w) in enumerate(halls.BEDS):
        for j,u in enumerate(np.linspace(x-w/2+1.32,x+w/2-1.32,3)):
            plant('XX',*halls.world(u,y,.326),3.26+.45*math.cos(i*2+j),'park')
    # Subtract the next patch from the remaining ground. This also keeps
    # the larger triangles under curving streets from cutting through them.
    m=Mesh(siteplan.LAND,'潇湘校区 | 滨水地形',basis='公开高程平滑、校舍平台与水岸调整',
           refs='TERRAIN / RLXXB / HILL / HILLS-07 / HILLC-03 / ATDOC / XDCAD',
           notes='全区参考总图室外标高。西南宿舍用地参照施工前的高程分布，玉带河东岸另据测图校正。')
    bank(m,campus,ground)
    bank(m,lake,ground,0,-5.36)
    left=campus.difference(OPEN).difference(halls.excavation()).difference(landing).difference(garage)
    # The D foyer owns the surface and its ramp all the way to the doors.
    left=left.difference(fan_plan.FOYER.union(sh.box(43.31,-660.07,80.57,-657.1)))
    road=Mesh(siteplan.ROADS,'校园路网 | 潇湘路网与前坪',basis='地图轮廓、分级估宽，随地形起伏',
              refs='OSM / ATDOC / XDCAD / RUNMAP / GEO-HALL',notes='地信楼三段环路及楼间路接总图轴线，转弯和场地高差拟合。')
    from courts import XXCOURTS
    bed=sh.union_all([*XXCOURTS,GEOM[1184141286].convex_hull])
    joints=sh.union_all([Point(p).buffer(span.width/2+1.7)
                         for span in BRIDGES for p,_ in span.lands])
    edge=landing.boundary.buffer(1.3).union(garage.boundary.buffer(.74))
    fine=sh.union_all([joints.buffer(10),BELT.buffer(4),plaza.buffer(4),block.buffer(21.)])
    cells=Cells(campus.bounds,fine,edge.union(joints))
    surface(m,bed.intersection(left),ground,0,'base',cells)
    left=left.difference(bed)
    for key in ['water','road','paver','path','gravel','plaza','edge','field','lime']:
        g=sh.union_all(layers[key])
        if key=='water':
            # The 2023 drawing includes water line elevations east of the library.
            # Calibrate the connected pools only, leaving the sports ponds separate.
            pond=Mesh(siteplan.LAND,'玉带湖、天鹅湖与场馆水岸',basis='地图水体与东岸工程图的水线，水位分区示意')
            lower=sh.union_all([GEOM[i] for i in YUDAI])
            pond.flat(g.intersection(lower),WATER_Z,'water')
            pond.flat(g.difference(lower),-1.48,'water')
            pond.finish()
        else:
            mesh=m if key in ('edge','lime') else road
            surface(mesh,left.intersection(g),ground,0,key,cells)
        left=left.difference(g)
    surface(m,left,ground,0,'lawn',cells)
    m.finish()
    road.finish()


def move(ob,ground):
    if ob.get('parent_osm'):
        i=int(ob['parent_osm'].split('/')[1])
        z=PADS.get(i,ground.base(GEOM[i]))
        ob['base_m']=float(z)
    elif ob['role']=='building':
        i=int(ob['osm'].split('/')[1])
        z=PADS.get(i,ground.base(GEOM[i]))
        ob['base_m']=float(z)
    elif ob['role']=='attachment':
        # D's radiating wings and the elevated A/B link.
        z=PADS[381902395]
    elif '东门' in ob.name:
        z=1
    else:return
    ob.location.z=z


def hillside(ground):
    """Schematic bankside promenade, seats and drooping willow canopies."""
    from understory import riverside
    riverside()
    m=Mesh('14 | 水榭与地标','潇湘 · D 座情人坡与柳岸',campus='XX',role='ground',
           refs='HILL / HILL-CS / HILL-T / HILLS-03 / HILLS-07 / HILLS-12 / HILLH-01 / XDCAD / RIVER',
           basis='校园号与多学院活动照片',
           notes='草坡自 D 座向玉带河下降。高差按东侧岸线、教学楼总图场坪与坡面插值拟合，柳树、长椅位置示意。')
    path=LineString([(81,-702),(108,-711),(139,-714),(167,-713),(186,-700),
                     (202,-677),(213,-654),(222,-628)])
    surface(m,path.buffer(1.46),ground,.105,'redpath')
    m.finish()
    m=Mesh('14 | 水榭与地标','情人坡 · 沿河长椅',campus='XX',role='detail',
           refs='HILLS-12 / HILLH-02',basis='校园号影像拟合')
    from fixtures import place
    for i,d in enumerate(np.arange(9,path.length-2,13.8)):
        p=path.interpolate(d)
        q=path.interpolate(d+1)
        a=math.atan2(q.y-p.y,q.x-p.x)
        x,y=rot(p.x,p.y,a,0,3.3)
        z=ground(x,y)
        if i%2==0:
            place('XX','bench',(x,y,z),a,refs='HILLS-12')
        x,y=rot(p.x,p.y,a,3.2,-2.47)
        if GEOM[382863603].distance(Point(x,y))<.33:
            x,y=rot(p.x,p.y,a,3.2,2.54)
        z=ground(x,y)
        if i not in (4,6,7):
            plant('XX',x,y,z,4.59+1.08*math.sin(i*1.7),'willow')
        if i%2:
            u,v=rot(p.x,p.y,a,-3.27,1.861)
            place('XX','light',(u,v,ground(u,v)),a,variant=1)
    m.finish()
    m=Mesh(siteplan.ROADS,'潇湘体育场 · 西南与西侧出入步道',campus='XX',role='ground',
           refs='RUN / RUNMAP',basis='环线出入方向，铺装与坡长为拟合值')
    surface(m,LineString([(-754,-194),(-764,-214)]).buffer(2.43),ground,.11,'paver')
    surface(m,LineString([(-795,-82),(-811,-82)]).buffer(1.93),ground,.11,'paver')
    m.finish()


def wenqu(ground):
    refs='WENQU / CANOPY-01 / MEDIA-01 / TERRACE-01 / RUNMAP / CULTURE'
    m=Mesh('14 | 水榭与地标','潇湘 · 问渠长廊',campus='XX',role='detail',refs=refs,
           basis='活动照片与环校路线图',
           notes='北侧水岸位置拟合。廊柱、木格顶和长凳按照片，段数、尺度与弧度为示意。')
    for i,(x,y,a) in enumerate([(-644,325,.23),(-623,329,.04),(-603,326,-.28)]):
        l=Local(m,x,y,a)
        z=ground(x,y)
        l.block(0,0,18.6,8.14,z-.58,z+.16,'tile')
        l.block(0,0,18.61,7.72,z+3.7,z+4.17,'honey')
        for u in np.arange(-8.7,8.71,.51):
            l.block(u,0,.22,7.66,z+3.47,z+3.74,'wood')
        for u in (-8.83,-4.42,0,4.42,8.83):
            l.block(u,-3.49,.48,.55,z+.12,z+4.29,'ivory')
            l.block(u,3.49,.58,.7,z+.12,z+4.29,'ivory')
            for j in range(9):l.block(u,-3.78,.092,.05,z+1.14+j*.212,z+1.24+j*.212,'ink')
        for u in np.arange(-8.61,8.64,.385):
            if abs(u-2.15)<1.18:continue
            l.block(u,3.4,.16,.3,z+.18,z+3.71,'honey')
        for u in (-5.8,.7,6.2):
            l.block(u,2.17,3.77,.67,z+.14,z+.61,'wood')
        if i!=1:
            for u in np.arange(-3.32,3.36,.39):
                l.block(-8.84,u,.31,.22,z+.19,z+3.94,'wood')
    x,y=-588,317
    z=ground(x,y)
    m.prism(Point(x,y).buffer(1.09,quad_segs=2),z-.51,z+2.7,'stone')
    m.block(x,y,1.3,1.1,z+2.22,z+2.98,'stone',.24)
    Local(m,x,y,0).sign('问渠',0,-1.116,z+1.55,.74,'red',vertical=True,spacing=1.49)
    m.finish()
    walk=Mesh(siteplan.ROADS,'问渠 · 沿河园路',campus='XX',role='ground',
              basis='照片拟合',refs=refs)
    coords=[(-680,328),(-661,319),(-646,317),(-624,322),(-604,319),
            (-591,313),(-580,309),(-569,302),(-557,290),(-546,277)]
    surface(walk,LineString(coords).buffer(1.57),ground,.091,'paver')
    surface(walk,LineString([(-654,325),(-644,325),(-623,329),(-603,326),(-587,318)]).buffer(1.54),ground,.09,'paver')
    for x,y in [(-644,325),(-623,329),(-603,326)]:
        surface(walk,LineString([(x,y),(x,y-10)]).buffer(1.36),ground,.096,'path')
    m=Mesh('14 | 水榭与地标','问渠 · 弧形坐凳',campus='XX',role='detail',basis='照片拟合',refs=refs)
    for a,b in zip(coords[2:5],coords[3:6]):
        for i in range(11):
            def p(j):
                u=j/11
                x=a[0]+(b[0]-a[0])*u
                y=a[1]+(b[1]-a[1])*u-3.23+.52*math.sin(math.tau*u)
                return x,y,ground(x,y)+.3
            m.beam(p(i),p(i+1),.88,'pewter',.46)
    walk.finish()
    m.finish()
