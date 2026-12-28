"""Sports precinct: roof profiles, bowl, track and court linework."""
from architecture import *
FIELDS='07 | 运动场地'

def halls():
    # Main hall. A glazed podium and splayed upper metal skin below the long roof.
    m=register(983556518,'体育馆 | 大跨金属屋盖',SPORT,'大跨馆',29.15,'工程资料','GYM / BIM / P3-03 / P4-04','顶部控制高，外挑量和屋面折线拟合')
    x,y=-446,48.5
    m.block(x,y,89,121,0,5.9,'wall')
    m.block(x,y,91,122,5.9,8.6,'glass')
    m.block(x,y,91.8,123,8.6,9.25,'tile')
    for side in [-1,1]:
        for dy in range(-59,60,6):
            m.block(x+side*45.6,y+dy,.75,.94,.15,9.25,'tile')
        xx=x+side*45.8; xt=x+side*48.1
        vv=[(xx,y-61,8.8),(xx,y+61,8.8),(xt,y+63.5,28.25),(xt,y-63.5,28.25)]
        m.face(vv if side>0 else vv[::-1],'zinc')
        for dy in np.linspace(-61,61,16):
            m.beam((xx,y+dy,9),(xt,y+dy*1.034+2,28.45),.55,'metal',.62)
        yy=y+side*61
        m.block(x,yy,90,.6,9.2,27.65,'glass')
        for dx in range(-43,44,3):
            m.block(x+dx,yy+side*.49,.18,.42,9.3,27.65,'charcoal')
        for z in [10.7,14.2,18,21.8,25.6]:
            m.block(x,yy+side*.49,90,.45,z,z+.22,'metal')
        for dx in [-44.5,44.5]:
            m.beam((x+dx,yy,8.6),(x+dx*1.064,yy+side*2.5,28),2.7,'tile',4)
        m.block(x,yy+side*.9,96,3.6,26.35,28.55,'tile')
        m.block(x,yy+side*.8,94,2.4,8.85,10,'light')
        for j in range(16):
            m.block(x,yy+side*(13.4-j*.8),52,.86,0, .4+j*.345,'paver')
    m.block(x,y,96.4,127.8,27.9,28.7,'zinc')
    for dx in np.arange(-47,48,2.1):m.block(x+dx,y,.18,126.5,28.7,29.15,'ribs')
    for dy in [-45,-27,-9,9,27,45]:
        m.block(x,y+dy,77,2.7,28.7,29.1,'sky')
    m.finish()
    m=register(1253865410,'游泳馆 | 斜柱及玻璃幕墙',SPORT,2,23.65,'工程资料','BIM / P3-03 / P4-06','高度取 BIM 案例，地图的 29 m 是场馆共用值')
    x,y=-541,83;a=radians(20)
    def unit(l,w,b,h,key,u=0,v=0):m.block(*rot(x,y,a,u,v),l,w,b,h,key,a)
    unit(46,71,0,5.9,'tile')
    unit(48,72,5.9,22,'blue')
    unit(48.5,73,21.6,22.8,'light')
    for s in [-1,1]:
        unit(2.1,73,6.5,22.5,'tile',23.4*s)
        for du in np.arange(-22,23,4.4):
            m.beam((*rot(x,y,a,du,34*s),1),(*rot(x,y,a,du,37.6*s),22),.45,'metal')
        for dv in np.arange(-35,36,7):unit(1.9,1.4,.25,21.7,'light',s*24,dv)
    for du in np.arange(-22.5,23,5.5):unit(4.9,72,22.8,23.65,'ribs',du)
    m.finish()
    m=register(1253865411,'两馆连接平台',SPORT,1,6,'地图标注','OSM / P3-03','平台柱网为示意')
    m.prism(G[1253865411],5.3,6,'base','paver')
    for dx in range(-527,-494,7):
        for dy in range(46,102,7):
            if G[1253865411].contains(Point(dx,dy)):m.block(dx,dy,.9,.9,0,5.35,'tile')
    m.finish()

def bowl(passages=None,*,legacy_masts=True):
    m=register(17880215,'新校体育场 | 环形看台',SPORT,'看台',12.8,'轮廓拟合','OSM / P4-05 / P7-08','看台层数、座席色带及标高示意')
    p=G[17880215]
    if passages is not None:
        m.prism(p.difference(passages),.15,4.17,'wall')
        m.prism(p,4.17,4.8,'wall','plaza')
    else:
        m.prism(p,.15,4.8,'wall','plaza')
    inner=Polygon(max(p.interiors,key=lambda i:i.length))
    for n in range(9):
        d=1.6*n+1
        s=p.intersection(inner.buffer(d+2.85).difference(inner.buffer(d)))
        m.prism(s,4.8+n*.78,5.62+n*.78,'base','play' if n<3 else 'seat')
    for x,y,a,d in dirside(p.simplify(2.3)):
        for u in np.arange(0,d,5):
            if passages is not None and passages.intersects(Point(*rot(x,y,a,u,.35))):continue
            m.block(*rot(x,y,a,u,.35),.8,.85,.2,5.1,'plaster',a)
    for t in np.linspace(0,2*pi,40,endpoint=False):
        pt=( -673+58*cos(t),-81+92*sin(t),5.5)
        end=(-673+78*cos(t),-81+112*sin(t),13.5)
        m.beam(pt,end,1,'tile',.4)
    m.finish()
    m=register(1304083515,'新校体育场 | 西侧弧形雨篷',SPORT,'钢结构',30.8,'照片拟合','P4-05 / P7-08 / xx5-05','顶棚朝向依据地图的单侧覆盖轮廓，拱高暂估')
    def node(t,v):
        # Longitudinal arch of the cantilevered western stand.
        return -717+4*t*t-v*(45-29*t*t),-79+90*t,13.8+16*(1-t*t)+1.-v*(2.1+1.8*t*t)
    for t in np.linspace(-1,1,37):
        f=node(t,0);b=node(t,1)
        m.beam(f,b,.34,'light',.82)
        m.beam((b[0]+.7,b[1],4.2),b,.71,'metal')
        if t<.999:
            n=t+1/18
            m.face([f,node(n,0),node(n,1),b],'zinc')
            m.beam(f,node(n,0),1.18,'light')
            m.beam((f[0],f[1],f[2]-2),(*node(n,0)[:2],node(n,0)[2]-2),.45,'light')
            m.beam((f[0],f[1],f[2]-2),node(n,0),.25,'metal')
    # The combined campus model checks the plaza lighting separately.
    for x in ([-755,-586] if legacy_masts else []):
        for y in [-176,18]:
            m.block(x,y,.9,.9,0,30,'metal')
            m.block(x,y,6.3,.85,29,32,'tile')
    m.finish()

def football(m,x,y,a,sz=1):
    def at(u,v):return rot(x,y,a,u*sz,v*sz)
    def rect(l,w,z,c,u=0,v=0):m.block(*at(u,v),l*sz,w*sz,z-.05,z,c,a)
    def arc(r,cy,z,c):
        m.stripe([at(r*cos(t),cy+r*sin(t)) for t in np.linspace(0,2*pi,72)],.28,z,c)
    center=LineString([at(0,-41),at(0,41)])
    inner=center.buffer(36.4*sz,quad_segs=36)
    m.flat(center.buffer(47.5*sz,quad_segs=36),.17,'track')
    m.flat(inner,.19,'turf')
    for j in range(9):
        m.flat(ring(center.buffer((36.5+j*1.245)*sz,quad_segs=36),.155),.205,'white')
    for j in range(10):
        rect(68,10.5,.26,'field' if j%2==0 else 'turf',0,j*10.5-47.25)
    for u in [-34,34]:rect(.25,105,.31,'white',u)
    for v in [-52.5,0,52.5]:rect(68,.25,.31,'white',0,v)
    arc(9.15,0,.32,'white')
    for s in [-1,1]:
        for l,d in [(40.3,16.5),(18.3,5.5)]:
            rect(l,.25,.33,'white',0,(52.5-d)*s)
            for u in [-l/2,l/2]:rect(.25,d,.33,'white',u,(52.5-d/2)*s)
        for u in [-3.66,3.66]:m.block(*at(u,52.5*s),.2,.2,.2,2.72,'white')
        m.block(*at(0,52.5*s),7.4*sz,.23,2.55,2.76,'white',a)

def courts():
    m=Mesh(FIELDS,'两座田径场 | 跑道与足球场',refs='OSM / P3-02 / P4-05',basis='球场与跑道方向拟合，运动线按标准比例示意')
    m.flat(Polygon(G[17880215].exterior).buffer(6),.12,'paver')
    m.flat(G[1184149788],.12,'court')
    football(m,-672,-82,0,1)
    football(m,-793,316,radians(21.8),.972)
    m.finish()
    m=Mesh(FIELDS,'室外运动区 | 网球与篮球场',refs='OSM / xx5-05',basis='球场边界据地图，分格与划线示意')
    m.flat(G[382863552],.12,'court')
    m.flat(G[1029568860],.12,'court')
    for i,t in tags.items():
        if t.get('sport')!='tennis':continue
        c=G[i].centroid
        m.block(c.x,c.y,16.45,33.4,.02,.14,'court')
        m.block(c.x,c.y,11.48,24.55,.15,.22,'tennis')
        for d in [-5.45,-4.12,4.12,5.45]:m.block(c.x+d,c.y,.14,23.8,.21,.27,'white')
        for d in [-11.9,-6.4,6.4,11.9]:m.block(c.x,c.y+d,10.96,.13,.21,.27,'white')
        m.block(c.x,c.y,12.9,.1,.22,1.22,'tile')
    for j in range(3):
        for k in range(8 if not j else 7):
            x=-811+19.6*k;y=109+j*32.2
            m.block(x,y,15.2,28,.14,.22,'play')
            for d in [-7.55,7.55]:m.block(x+d,y,.17,28,.22,.27,'white')
            for d in [-14,0,14]:m.block(x,y+d,15.2,.18,.22,.27,'white')
            m.flat(ring(disk(x,y,2.26),.19),.27,'white')
            for s in [-1,1]:
                m.block(x,y+11*s,5.2,5.62,.22,.26,'court')
                m.block(x,y+s*14,.18,.18,.2,3.4,'metal')
                m.block(x,y+s*14,1.84,.18,2.95,4.02,'white')
    for k in range(12):
        x=-797+14.5*k
        for y in [59,80]:
            m.block(x,y,9,16,.14,.22,'tennis')
            for d in [-4.2,4.2]:m.block(x+d,y,.16,15,.22,.27,'white')
            for d in [-7.5,0,7.5]:m.block(x,y+d,8.5,.12,.22,.27,'white')
    m.finish()
