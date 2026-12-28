"""Fitted garden walks on the Yuelu hillside and west-side cycle path at Lunan."""
from math import pi,cos,sin,hypot
from shapely.geometry import LineString,Point,Polygon,box
from layout import NORTH_ROADS

# Keep the inferred walks distinct from mapped street segments. X east, Y north.
PAV=(-1303,2042)
WALKS=[
    [(-1271,1936),(-1252,1958),(-1255,1973),(-1273,1985),(-1296,1994),
     (-1304,2007),(-1292,2018),(-1290,2037)],
    [(-1189,1974),(-1206,1973),(-1228,1986),(-1232,2000),(-1251,2009),
     (-1261,2025),(-1283,2038)],
    [(-1420,2031),(-1397,2034),(-1366,2039),(-1350,2038),(-1337,2023),
     (-1323,2032),(-1305,2041)],
    [(-1303,2045),(-1309,2060),(-1302,2077),(-1283,2091),(-1279,2107),
     (-1260,2117),(-1252,2142)],
    [(-1286,2044),(-1266,2064),(-1270,2083),(-1254,2103),(-1242,2119)],
    [(-1250,2120),(-1211,2129)],
]
TOP=box(-1310,2034,-1280,2049)
PLAZA=box(-1268,2111,-1230,2134)
STONE=(-1262,2134)
TRAIL=[LineString(pts).buffer(1.74) for pts in WALKS]
# QPLAZA describes the west wall route, 602551072 supplies the middle section.
LANE=list(next(g for c,i,g,p in NORTH_ROADS if i==602551072).coords)
RIDE=LineString([(-779,754),(-773,719),(-767,691),*LANE[:23],
                 (-650,440),(-632,422),(-616,407)])
BIKES=[(-688,479,.82),(-720,524,1.0),(-749,589,1.19),(-763,656,1.43)]


def draw(ground,flights):
    import trails
    from geometry import Mesh
    from buildings import Local
    group='14 | 水榭与地标'
    m=Mesh(group,'岳麓山 · 憩园与月云亭',campus='YL',role='detail',
        refs='GARDEN / QPROJECT / UPGRADE / QPLAZA / QPOEM / QNEW / TERRAIN',
        basis='校刊山头、六角亭与广场描述，地形与园路拟合',
        notes='保留山上小广场和东端露天舞台。北侧宿舍区广场按改造报道另设。亭位、路径与新旧设施并存情况待核。')
    treads=Mesh(group,'憩园 · 园路踏步',campus='YL',role='ground',
                basis='沿园路坡面布置',refs='GARDEN / QPROJECT / TERRAIN')
    trails.draw(treads,flights,True)
    treads.finish()
    x,y=PAV
    z=ground(x,y)
    def q(a,r,h):return (x+cos(a)*r,y+sin(a)*r,z+h)
    da=pi/3
    foot=Polygon([q(j*da,6,0)[:2] for j in range(6)])
    m.prism(foot,z-1,z+.13,'base','paver')
    for i in range(6):
        a=i*da
        m.beam(q(a,4.2,0),q(a,4.2,4.3),.44,'red')
        m.beam(q(a,4.2,3.72),q(a+da,4.2,3.72),.46,'red')
        if i in (0,2,3):
            m.beam(q(a,4.16,.66),q(a+da,4.16,.66),.64,'wood',.18)
            m.beam(q(a,4.26,1.22),q(a+da,4.26,1.22),.17,'wood')
        def p(t,u):
            r=6.1*(1-u)
            h=4.1+3.75*u**1.84+.86*(2*t-1)**4*(1-u)
            return tuple(v+(w-v)*t for v,w in zip(q(a,r,h),q(a+da,r,h)))
        for j in range(12):
            t=j/12
            for k in range(6):
                u=k/6
                f=[p(t,u),p(t+1/12,u),p(t+1/12,u+1/6)]
                if k<5:f.append(p(t,u+1/6))
                m.face(f,'slate')
            m.beam(p(t,0),p(t+1/12,0),.17,'brass')
        for k in range(6):m.beam(p(0,k/6),p(0,(k+1)/6),.18,'ridge')
    m.block(x,y,.58,.58,z+7.6,z+8.78,'brass')
    l=Local(m,x,y,0)
    l.block(0,-3.85,3.47,.21,z+2.88,z+3.96,'ink')
    l.sign('月云亭',0,-3.97,z+3.43,.82,'gold')
    # Modest east stage on the old ridge terrace. Keep the view to the plaza open.
    m.block(-1283,2042,5.3,11.24,z-1.52,z+.69,'base')
    for j in range(3):m.block(-1286.63+.42*j,2042,.45,6,z-1.2,z+.16+j*.19,'tile')
    x,y=STONE
    h=ground(x,y)
    m.prism(Point(x,y).buffer(1.13,quad_segs=2),h-.62,h+2.83,'stone')
    l=Local(m,x,y,pi)
    l.sign('憩园',0,-1.15,h+1.69,.81,'red',vertical=True,spacing=1.36)
    for x,y in [(-1266,2121),(-1231,2121),(-1335,2031),(-1264,2080),(-1285,1984),(-1244,2000)]:
        z=ground(x,y)
        m.block(x,y,.45,.45,z-.59,z+.82,'base')
        m.block(x,y,1.93,1.93,z+.82,z+.98,'tile')
        for i in range(4):
            a=i*pi/2
            b,c=x+cos(a)*1.58,y+sin(a)*1.58
            h=ground(b,c)
            m.block(b,c,.7,.7,h-.43,h+.47,'stone')
    for v in [2112,2132]:
        for x in [-1258,-1249,-1240]:
            h=ground(x,v)
            m.block(x,v,5.3,1.3,h-.5,h+.5,'wall')
            m.block(x,v,5.13,1.18,h+.5,h+.92,'hedge')
    m.finish()
    m=Mesh(group,'麓南 · 西围墙骑行道与停放区',campus='LN',role='detail',refs='QPLAZA / OSM',
           basis='改造报道与围墙内地图小路',notes='骑行道中段沿地图步行道，首尾衔接及停放区数量、位置为示意。')
    for segment,(a,b) in enumerate(zip(RIDE.coords,RIDE.coords[1:])):
        x,y=a
        u,v=b
        length=hypot(u-x,v-y)
        # Leave the shared west-road junction unmarked.
        for j in range(6 if segment==0 else 0,int(length)-2,6):
            def pt(d):
                e,n=x+(u-x)*d/length,y+(v-y)*d/length
                return e,n,ground(e,n)+(.012 if segment==0 else .076)
            m.beam(pt(j),pt(j+2.2),.11,'lane',.031 if segment==0 else .05)
    for x,y,a in BIKES:
        l=Local(m,x,y,pi-a)
        z=ground(x,y)
        l.block(0,0,10.8,3.38,z-.82,z+.15,'base')
        for j in range(-4,5):
            for t in [-.64,.64]:
                l.block(j,t,.11,.11,z+.15,z+.93,'metal')
            l.block(j,0,.12,1.39,z+.89,z+1.02,'metal')
    m.finish()
