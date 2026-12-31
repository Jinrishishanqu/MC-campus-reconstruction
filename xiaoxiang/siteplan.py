"""Landscape, roadway geometry and planted context."""
from geometry import *
from shapely import prepare
import random
LAND='01 | 场地与水系'
ROADS='02 | 道路广场'
PLANTS='08 | 乔木示意'
widths={'footway':3.25,'path':2.4,'residential':6.45,'service':5.1,'tertiary':8,'unclassified':6.6,
        'primary':10,'secondary':8.5,'pedestrian':4}
special={382809538:7.1,382846121:11,1026539896:7,382813681:6.25,835206202:9.3,835206205:9.3,382816117:4.8}
stats={}
rng=random.Random(33)
EAST_GARDEN=((103,-598),(118,-593))
def details(*,skip=(),surface_mesh=Mesh,deck_heights=None,bridge_builder=None,road_lines=None,east_garden=EAST_GARDEN):
    lake=union_all([G[i] for i,t in tags.items() if t.get('natural')=='water']).intersection(CAMPUS)
    buildings=union_all([G[i] for i,t in tags.items() if t.get('building')])
    lawns=union_all([G[i] for i,t in tags.items() if t.get('landuse') in ('grass','meadow','forest')]).intersection(CAMPUS)
    limit=CAMPUS.buffer(-.35)
    sports=union_all([G[i] for i,t in tags.items() if t.get('leisure')=='pitch' or t.get('sport')=='running' or
                      i in (1184149788,966198401)] + [Polygon(G[17880215].exterior).buffer(9)])
    draught=CAMPUS.difference(lake)
    m=surface_mesh(LAND,'潇湘校区 | 界内基座',osm=source[966198402],basis='地图校区界，统一假定地坪')
    m.prism(CAMPUS,-5.7,-1.24,'soil')
    m.prism(draught,-1.24,0,'edge','lawn')
    m.flat(lawns.difference(lake),.012,'lime')
    m.flat(lake.buffer(1.45).intersection(draught),.03,'edge')
    m.finish()
    m=surface_mesh(LAND,'玉带湖、天鹅湖与场馆水岸',basis='地图六处水体，统一水位示意')
    m.flat(lake,-.48,'water')
    m.finish()
    stats['site_m2']=round(CAMPUS.area,1);stats['water_m2']=round(lake.area,1)
    routes=[];paths=[];centres=[];bridges=[]
    for i,t in tags.items():
        if i in skip or not t.get('highway') or t.get('tunnel')=='yes':continue
        w=special.get(i,widths.get(t['highway'],5.2))
        foot=t['highway'] in ['footway','path']
        feature=G[i]
        if road_lines and i in road_lines:
            feature,w=road_lines[i]
        for l in lines(feature.intersection(CAMPUS)):
            if l.length<.5:continue
            centres.append((l,w,foot,i))
            p=l.buffer(w*.5,quad_segs=4)
            if t.get('bridge')=='yes':bridges.append((i,l,w))
            if foot:paths.append(p)
            else:routes.append(p)
    stats['road_features']=len(set(i for l,w,f,i in centres))
    stats['bridge_features']=len(set(i for i,l,w in bridges))
    stats['mapped_m']=round(sum(l.length for l,w,f,i in centres),1)
    # Paths within compounds are schematic and independent from map line lengths.
    extra=[(3.2,[(-24,-416),(-32,-439),(-60,-447)]),(4.4,[(61,-368),(61,-452)]),
           (5.5,[(61,-486),(61,-548)]),(5.7,[(62,-555),(62,-677)]),
           (3.7,[(61,-704),(44,-747),(55,-790),(134,-852)]),
           (4.1,[(-611,-218),(-640,-252),(-768,-255),(-815,-220),(-816,-146)]),
           (3.8,[(-551,35),(-529,66),(-536,157),(-558,190),(-610,232),(-649,236)]),
           (4.6,[(-516,128),(-495,135),(-445,139),(-398,128),(-379,101)]),
           (4.1,[(-654,328),(-622,333),(-563,293),(-509,260),(-501,223),(-516,160),(-500,112)]),
           (4.5,[(-54,-560),(-109,-551),(-141,-560)]),(3.8,[(783,-398),(779,-440)]),
           (5.8,[(545,-501),(508,-518),(460,-549),(397,-627),(368,-671)]),
           (3.1,[(238,-408),(258,-425),(276,-449)]),(3.6,[(220,-497),(249,-593),(202,-660),(166,-674)])]
    for w,coords in extra:paths.append(LineString(coords).buffer(w/2,quad_segs=5).intersection(draught))
    veh=union_all(routes).intersection(CAMPUS)
    ped=union_all(paths).intersection(CAMPUS)
    total=veh.union(ped)
    m=surface_mesh(ROADS,'校园路网 | 行车道路与人行道',basis='地图裁切和道路等级估宽，含少量示意步道')
    m.flat(total.buffer(1.38,quad_segs=3).intersection(draught),.072,'path')
    m.flat(ped,.099,'paver')
    m.flat(veh,.12,'road')
    for l,w,foot,i in centres:
        if foot or w<6.2 or l.length<46 or tags[i].get('bridge'):continue
        if road_lines and i in road_lines:continue
        for q in np.arange(6,l.length-4,11):
            a,b=l.interpolate(q-1.7),l.interpolate(q+1.7)
            m.block((a.x+b.x)/2,(a.y+b.y)/2,3.4,.16,.124,.147,'lane',math.atan2(b.y-a.y,b.x-a.x))
    # Boulevards between opposing one-way lanes.
    median=LineString([(-616,-523),(-455,-521),(-262,-520),(-50,-518),(195,-514),(272,-514)]).buffer(3)
    m.flat(median.intersection(draught).difference(veh),.082,'field')
    m.finish()
    m=surface_mesh(ROADS,'桥面、栏板与桥墩',basis='地图 bridge 标签，结构和坡度概化')
    decks=[]
    if bridge_builder:
        bridge_builder(bridges)
    for i,l,w in (() if bridge_builder else bridges):
        if deck_heights is not None:
            m.deck_height=deck_heights[i]
        buf=l.buffer(w/2+.3,cap_style=2,quad_segs=3)
        # One exposed top surface even where two parallel carriageways overlap.
        m.prism(buf.difference(union_all(decks)),-.34,.22,'base','paver' if w<6.35 or i==382809538 else 'road')
        decks.append(buf)
        for s in [-1,1]:
            r=l.offset_curve(s*w*.5)
            for v in lines(r):
                m.stripe(list(v.coords),.28,1.56,'tile')
                m.stripe(list(v.coords),.34,.46,'tile')
                for d in np.arange(.3,v.length,3.5):
                    q=v.interpolate(d)
                    m.block(q.x,q.y,.25,.26,.22,1.56,'tile')
        for d in np.arange(7.5,l.length-4,14):
            pt=l.interpolate(d)
            m.block(pt.x,pt.y,1.4,1.4,-1.12,.04,'base')
    m.finish()
    plazas=[box(274,-543,329,-411),disk(304,-510,30),box(-126,-608,-66,-532),
            box(-12,-489,152,-388),box(36,-575,90,-485),Polygon(G[17880215].exterior).buffer(7),
            box(-506,-23,-390,125),G[1253865410].buffer(9),box(-145,-493,-32,-400),
            box(179,-530,331,-486),box(895,-412,974,-334)]
    parking=union_all([G[i] for i,t in tags.items() if t.get('amenity') in ('parking','bicycle_parking')]).intersection(draught)
    forecourt=union_all(plazas).intersection(draught)
    m=surface_mesh(ROADS,'前坪、园路与停车地坪',basis='地图停车区与照片拟合前坪')
    m.flat(forecourt,.042,'plaza')
    m.flat(parking,.056,'gravel')
    for x,y,r in [(298,-513,15),(232,-514,16),(62,-517,10)]:
        for d in [r,r*.66,r*.33]:m.flat(ring(disk(x,y,d,20),.46),.06,'stone')
    for i in (382796824,382796825,382863571,382891461):
        if i not in G:continue
        park=G[i].intersection(draught).difference(forecourt)
        m.flat(park,.023,'field')
        m.flat(ring(park,2.45).difference(buildings),.05,'path')
    # Steps, circular planters and a shaded promenade on the library square.
    for x,y,r in [(292,-488,6.5),(290,-538,5),(238,-461,9),(218,-413,6)]:
        m.prism(disk(x,y,r),.055,.57,'wall','field')
    for y in (-502,-530):
        for x in np.arange(-30,195,15.6):
            m.block(x,y,9,2.2,.03,.63,'hedge')
    xx,yy=east_garden[0]
    for r in (4,10,16):
        m.flat(ring(disk(xx+2,yy,r,20),.55),.07,'plaza')
    for x,y,r in [(14,-473,5),(111,-472,5),(137,-471,3.8),(34,-427,5),(xx,yy,6.5),(22,-596,5.7)]:
        m.prism(disk(x,y,r),.04,.37,'edge','field')
    for y in (-499,-532):
        for x in np.arange(-29,190,16):
            m.block(x,y,.22,.22,0,4.3,'metal')
            m.block(x,y,.55,.55,4.25,4.7,'tile')
    m.finish()
    gate=entrance()
    return lake,buildings,sports,total,forecourt,parking,centres,gate

def entrance():
    # P6-08/09, east gate. Piers follow two shallow arcs behind the entry lanes.
    m=Mesh(ROADS,'东门 | 成对石柱与门廊',basis='照片拟合',refs='P6-08 / P6-09')
    x,y=954,-367.5;a=radians(11.6)
    for s in (-1,1):
        last=None
        for k in range(6):
            t=17+13*k
            p=rot(x,y,a,-.0024*t*t,t*s)
            m.block(*p,3.1,3.25,.07,9.8 if k<5 else 11.1,'stone',a)
            m.block(*p,3.44,3.65,9.6,10.05,'cream',a)
            if last:
                for z in [1,5.9]:m.beam((*last,z),(*p,z),2.5 if z<3 else 1.25,'wall',1.4 if z<3 else .83)
                for j in range(1,4):
                    m.beam((last[0]+(p[0]-last[0])*j/4,last[1]+(p[1]-last[1])*j/4,4.44),
                           (last[0]+(p[0]-last[0])*j/4,last[1]+(p[1]-last[1])*j/4,6.1),.21,'gold')
            last=p
    m.block(x,y,11,3.4,0,3.6,'glass',a)
    m.block(x,y,13,4.8,3.6,4.04,'tile',a)
    m.finish()
    return affinity.rotate(box(x-22,y-85,x+10,y+85),11.6,origin=(x,y))

def plants(data,*,reserve=(),ground=None,tree_sink=None,east_garden=EAST_GARDEN):
    lake,buildings,sports,total,forecourt,parking,centres,gate=data
    # Map traces do not give individual tree positions. Keep generated trees
    # in a switchable collection, clear of bridges, courts, roofs and lawns.
    space=CAMPUS.buffer(-4).difference(union_all([lake.buffer(2),buildings.buffer(4),sports.buffer(3.6),
             total.buffer(2.55),forecourt,parking,gate,box(-615,-673,-394,-321),box(-50,-690,180,-565)]))
    if reserve:space=space.difference(union_all(reserve))
    prepare(space)
    cells={}; count=0
    def tree(m,x,y,d,avenue=False):
        nonlocal count
        if not space.contains(Point(x,y)):return
        u,v=math.floor(x/6),math.floor(y/6)
        if any((x-a)**2+(y-b)**2<max(5.2,(r+d)*.84)**2 for i in range(u-2,u+3)
                  for j in range(v-2,v+3) for a,b,r in cells.get((i,j),[])):return
        cells.setdefault((u,v),[]).append((x,y,d))
        count+=1
        ht=d*rng.uniform(1.02,1.42);z=d*1.1+2.4
        key=rng.choice(['leaf1','leaf2','leaf3','leaf4','leaf5','leaf6']) if not avenue else rng.choice(['leaf3','leaf1','leaf6'])
        bottom=.025
        if ground is not None:
            h=ground(x,y)
            bottom=h-.14
            z+=h
        if tree_sink:
            tree_sink('XX',x,y,bottom+.14,d,'street' if avenue else 'park')
            # Consume the shape draws to preserve the original planting pattern.
            for _ in range(22):rng.random()
            return
        m.block(x,y,.45,.45,bottom,z,'wood')
        pts=[];fs=[]
        n=7;start=rng.uniform(0,pi)
        for h,r,shift in [(-.79,.61,0),(0,1,.38),(.69,.74,.06)]:
            for j in range(n):
                a=start+j*2*pi/n+shift;rad=d*r*rng.uniform(.91,1.08)
                pts.append((x+cos(a)*rad,y+sin(a)*rad,z+h*ht))
        pts.append((x+.27,y-.2,z+ht))
        fs.append(tuple(range(n))[::-1])
        for j in range(n):
            k=(j+1)%n
            for offset in [0,n]:fs.append((offset+j,offset+k,offset+n+k,offset+n+j))
            fs.append((2*n+j,2*n+k,3*n))
        m.add(pts,fs,key)
    m=Mesh(PLANTS,'行道树 | 规则采样',basis='示意种植，非逐株定位')
    for l,w,foot,i in centres:
        if w<4.5 or tags[i].get('bridge') or l.length<30:continue
        for s in [-1,1]:
            r=l.offset_curve(s*(w/2+5.1))
            for segment in lines(r):
                for d in np.arange(5,segment.length,11.9):
                    p=segment.interpolate(d)
                    tree(m,p.x,p.y,rng.uniform(2.7,3.65),True)
    m.finish()
    m=Mesh(PLANTS,'绿地及湖岸树群 | 分区抽样',basis='按地类与可用空地推定，非逐株定位')
    for l in polygons(lake.buffer(6.5)):
        for d in np.arange(4,l.exterior.length,12.5):
            p=l.exterior.interpolate(d)
            if rng.random()<.79:tree(m,p.x,p.y,rng.uniform(2.6,4.45))
    for k in range(2550):
        x=rng.uniform(-970,975);y=rng.uniform(-893,912)
        if not space.contains(Point(x,y)):continue
        for j in range(rng.randint(3,11)):
            tree(m,x+rng.gauss(0,13),y+rng.gauss(0,13),rng.uniform(2.6,5.75))
    m.finish()
    m=Mesh(PLANTS,'教学庭院与图书馆前坪 | 景观树',basis='照片辅助示意，非逐株定位')
    inside=[(14,-473,4.0),(111,-472,4.3),(137,-471,3.1),(34,-427,4),(*east_garden[0],5.6),(22,-596,4.6),
            (97,-582,3.1),(17,-582,3.4),(10,-590,4.7),(113,-585,4.4),(*east_garden[1],3.5),
            (292,-488,6.2),(290,-538,5.5),(238,-461,7.3),(218,-413,4.7)]
    space=union_all([disk(x,y,2) for x,y,d in inside])
    for x,y,d in inside:tree(m,x,y,d)
    m.finish()
    stats['trees']=count
