"""Shenghua No. 2. Recessed terraces, three supports and crossing stair runs.

The 2010 completion and opening reports constrain size and use. The retained
OSM polygon is the locating feature, not the footprint of five solid storeys.
"""
from math import sin,cos,pi,hypot,atan2,ceil
import numpy as np
import shapely as sh
from shapely.geometry import Point,box,LineString

from buildings import Local
from fixtures import place
from . import furnish
from .core import (shift,panel,passage,item,room,solid,rail,flight,turn_stair,
                   stair_barrier,pipe,lathe,PALETTE)
from .dining_plan import (ORIGIN,ANGLE,LEVELS,TOP,HALF,DEPTH,WEST,EAST,NE,
    BODY,GROUND,BASE,STAIRS,LIFTS,SW,SD,STAIR_X,Y,COLUMNS,SERVE,tables,arc)

PALETTE.update(cafeteria='454347',cafeceiling='adafae',darktile='545154',
               servicecounter='e3d9c2',catering='89322b',menu='376469',
               escalator='363937',serving='c8ccca',steamtable='747d81',
               sandstone='ccad86',frost='8da4a0',hearth='a15c34',
               shelfedge='94794e',brownboard='633926')
NOTES='按后勤 2010 年启用记录分层。用地形与近照核对入口和外廊。内隔墙、桌位及后场为示意，不能反映所有后续调整。'
USES=['初加工区','美食广场与八档口','中式快餐厅','风味餐厅','西餐、自助与特色餐区']
SOURCES='DINE / DINE2 / DINE2-01 / DINE-02 / LN1-07 / NIGHT-09 / STU'


def level(k):
    return -1 if k==0 else k


def piece(l,p,q):
    u,v=p
    a,b=q
    return shift(l,(u+a)/2,(v+b)/2,atan2(b-v,a-u)),hypot(a-u,b-v)


def facade(l,k,b,t):
    # Ribbons wrap both curved wings. Deep piers repeat independently of
    # the window grid. Exterior metal, jambs and interior surfaces are distinct.
    for side,wall in [(-1,WEST),(1,EAST)]:
        for j,(p,q) in enumerate(zip(wall,wall[1:])):
            r,w=piece(l,p,q)
            sill=1.22 if k==4 else .84
            roof=t-b-(1.469 if k==4 else 1.076)
            r.block(0,0,w+.092,.238,b,b+sill,'darktile')
            r.block(0,0,w+.092,.235,b+roof,t+.048,'cafeteria')
            r.block(0,.01,w+.034,.082,b+sill,b+roof,'iceglass')
            r.block(0,-.17,w+.118,.162,b+sill-.134,b+sill+.027,'galv')
            r.block(0,-.081,w+.087,.13,b+roof-.57,b+roof-.494,'graphite')
            for u in [-.48*w,-.238*w,0,.248*w,.48*w]:
                r.block(u,-.12,.081,.136,b+sill,b+roof,'frameblack')
            if j%2==0 and k<4:
                r.block(-w/2,-.24,.451,.88,b-.224,t+.021,'tile')
                r.block(-w/2,-.72,.501,.12,b-.189,t-.16,'ivory')
            else:r.block(-w/2,-.105,.146,.188,b+sill-.1,b+roof+.1,'iron')
            r.block(0,-.39,w+.24,.713,t-.19,t+.015,'coping')
    # Straight east and north wings. Their window rhythm is inferred.
    for p,q in [(EAST[-1],NE),(NE,WEST[0])]:
        r,w=piece(l,p,q)
        n=round(w/3.77)
        dx=w/n
        slots=[]
        for j in range(n):
            u=(j+.5)*dx-w/2
            if j%6==0:
                r.block(u,-.133,dx,.293,b,t,'charcoal')
                for a in range(11):r.block(u,-.291,dx*.67,.132,b+1.34+a*.157,b+1.416+a*.157,'galv')
                continue
            a,h=dx*.67,b+1.21
            slots.append((u,a,h,t-.931))
            r.block(u,.071,a,.062,h,t-.921,'iceglass')
            for off in (-a/4,0,a/4):r.block(u+off,-.094,.088,.151,h,t-.91,'graphite')
            r.block(u,-.091,a,.155,t-1.59,t-1.51,'graphite')
            r.block(u,-.179,a+.158,.33,h-.123,h+.03,'pewter')
        panel(r,-w/2,w/2,0,b,t,'darktile',slots,.328)
        r.block(0,-.217,w+.11,.318,t-.246,t+.036,'coping')
    for side in (-1,1):
        r=shift(l,HALF*side,0,pi/2)
        x0=arc(HALF*side)
        slots=[]
        for j in range(4):
            u=3.43+3.49*j
            slots.append((u,1.84,b+1.28,b+2.85))
            r.block(u,-.07*side,1.84,.066,b+1.28,b+2.85,'iceglass')
            for x in (-.446,.49):
                r.block(u+x,.102*side,.076,.147,b+1.28,b+2.85,'graphite')
            r.block(u,.147*side,1.96,.208,b+2.28,b+2.345,'graphite')
            r.block(u,.22*side,2.08,.45,b+2.89,b+2.984,'galv')
        panel(r,x0,DEPTH,0,b-.25,t,'cafeteria',slots,.36)
    # Recessed glass doors on the public balconies.
    doors={1,4,7}
    n=9
    w=2*HALF/n
    for i in range(n):
        x=-HALF+(i+.5)*w
        if i in doors:
            passage(l,x,DEPTH,b,2.46,2.81,.17,'graphite',i==4 or k==1)
            for s in (-1,1):
                l.block(x+s*(w/4+.609),DEPTH,w/2-1.21,.072,b,b+2.81,'iceglass')
        else:
            l.block(x,DEPTH,w,.1,b+.29,b+2.81,'iceglass')
            l.block(x,DEPTH,w,.226,b,b+.31,'pearl')
            for u in [-w/4,0,w/4]:l.block(x+u,DEPTH-.036,.084,.136,b+.31,b+2.83,'frameblack')
        l.block(x,DEPTH,w,.096,b+2.8,b+3.43,'iceglass')
        l.block(x,DEPTH-.086,w,.128,b+2.74,b+2.84,'frameblack')
        l.block(x+w/2,DEPTH,.161,.235,b,t,'frameblack')
    l.block(0,DEPTH,2*HALF,.44,b+3.43,t,'tile')
    for x in (-14.46,-7.22,7.22,14.46):
        l.block(x,DEPTH-.31,.66,.741,b,t,'ivory')


def decks(l):
    # A U-shaped outdoor circulation deck. Two independent flights face
    # in opposite directions. Rest platforms span both runs at each side.
    for k,b in enumerate(LEVELS[1:],1):
        p=box(-HALF,9.14,HALF,DEPTH)
        p=p.union(box(-HALF,2.92,-6.63,9.21)).union(box(6.63,2.92,HALF,9.21))
        if k==1:
            p=GROUND.difference(BODY)
        elif k==2:
            p=p.difference(box(8.16,2.59,16.26,8.94))
        solid(l,p,b-(.37 if k!=1 else 1.18),b,'pearl','stone')
        for a,d,y in [(-16.89,-6.59,2.93),(6.59,8.22 if k==2 else HALF,2.93),
                      (-6.64,6.64,9.14)]:
            l.block((a+d)/2,y,d-a,.224,b-.47,b+.03,'light')
            if k>1:
                rail(l,(a,y,b),(d,y,b),1.17,'pewter','metal',pitch=.84)
                l.block((a+d)/2,y,d-a,.043,b+.092,b+.867,'sheetglass')
        if k>1:
            for s in (-1,1):
                rail(l,(6.61*s,7.71,b),(6.61*s,9.17,b),1.14)
                rail(l,(6.61*s,2.92,b),(6.61*s,3.66,b),1.14)
        if k==2:
            for x in (8.22,16.23):rail(l,(x,3.01,b),(x,8.89,b),1.1)
        if k==4:
            l.block(0,9.12,33.71,.42,17.48,19.61,'ivory')
            l.block(0,9.1,33.72,.569,19.56,19.79,'coping')
            continue
        rise=LEVELS[k+1]-b
        for sign in (-1,1):
            y=4.64 if sign==-1 else 6.756
            # Surface runs between the balconies at x = +/- 6.63.
            # +v turns to +x for a negative quarter turn.
            r=shift(l,-6.635*sign,y,-sign*pi/2)
            flight(r,0,0,b,1.97,13.27,rise,28,'stone',sides=(-1,1))
            for s in [-1,1]:
                r.beam((s*.953,0,b-.13),(s*.953,13.27,b+rise-.13),.213,'light',.726)
                for n in range(9):
                    y0=13.27*n/9
                    y1=13.27*(n+1)/9
                    h0,h1=b+rise*n/9,b+rise*(n+1)/9
                    r.beam((s*.915,y0,h0+.509),(s*.915,y1,h1+.509),.058,'sheetglass',.754)
    # Two columns at the ends of the arch and one at midspan, confirmed by
    # DINE-02 and LN1-07. Stair faces pass behind all three.
    for u in (-6.67,0,6.67):
        l.block(u,2.65,.679,.6,-.81,19.85,'light')
        l.block(u,2.32,.744,.175,.47,19.412,'ivory')
        l.block(u,2.44,.869,.863,.17,.75,'pewter')
    for x in (-11.51,-5.22,1.43):
        r=shift(l,x,-.06)
        flight(r,0,0,.018,6.32,1.61,.452,3,'stone',sides=(),full=True)
    l.block(-4.99,.154,19.3,.46,-.277,.13,'paver')


def moving_stairs(l):
    # Forward end at the plaza. The covered pair and a separate flanking
    # stair end at the second-floor deck. Only the cover continues higher.
    y=-.47
    rise=LEVELS[2]-.04
    d=9.5
    for side in (-1,1):
        u=10.659+side*1.023
        for j in range(31):
            h=.04+rise*(j+1)/31
            l.block(u,y+d*(j+.5)/31,1.502,d/31+.012,h-.29,h,'escalator')
            for i in [-1,1]:
                l.block(u+.69*i,y+d*(j+.5)/31,.031,d/31,h,h+.006,'trim')
        for i in (-1,1):
            x=u+i*.857
            l.beam((x,y,-.256),(x,y+d,LEVELS[2]-.31),.269,'graphite',.84)
            l.beam((x,y, .48),(x,y+d,LEVELS[2]+.48),.118,'iceglass',1.13)
            l.beam((x,y,1.086),(x,y+d,LEVELS[2]+1.034),.128,'rubber',.113)
        for v,h in [(y-.131,.04),(y+d+.131,LEVELS[2])]:
            l.block(u,v,1.634,.262,h-.096,h,'inox')
    flight(l,14.543,-.45,.04,3.026,9.43,rise,31,'stone')
    # Flattened central upstand, shallow pitched shoulders and glass sides.
    def profile(v):
        h=3.017+rise*(v-y)/d
        return [(7.89,v,h-.43),(7.89,v,h),(8.91,v,h),(9.62,v,h+.652),
                (11.65,v,h+.652),(12.46,v,h),(13.19,v,h),(13.19,v,h-.43)]
    for a,b in zip(np.linspace(y-.79,y+d,13),np.linspace(y-.79,y+d,13)[1:]):
        p,q=profile(a),profile(b)
        for i in range(len(p)-1):
            l.beam(p[i],p[i+1],.082,'ivory')
            l.beam(p[i],q[i],.067,'metal')
            l.face([p[i],p[i+1],q[i+1],q[i]],'iceglass')
    for v in (y-.79,y+4.3,y+d):
        p=profile(v)
        for t in [p[0],p[-1]]:
            l.block(t[0],t[1],.172,.174,min(.02,t[2]-2.41),t[2]+.462,'tile')
        for a,b in zip(p,p[1:]):l.beam(a,b,.147,'tile')

def canopy(l):
    # A double-layer space frame with inverted square pyramids. The roof
    # edge curves in plan. The glass panels meet the upper chords.
    nx,ny=16,8
    def point(i,j,top):
        x=2*HALF*(i/nx-.5)
        y=-3.26+4.786*(x/HALF)**2
        v=y+(16.33-y)*j/ny
        z=19.6+.36*(1-j/ny)+1.16*top
        return (x,v,z)
    for i in range(nx):
        for j in range(ny):
            q=[point(i+u,j+v,1) for u,v in ((0,0),(1,0),(1,1),(0,1))]
            p=point(i+.5,j+.5,0)
            # One face per laminated pane and its actual grid members.
            l.face(q,'sheetglass')
            for v in q:l.beam(p,v,.058,'light')
            l.beam(q[0],q[1],.096,'tile')
            l.beam(q[0],q[3],.093,'tile')
            if j==ny-1:l.beam(q[2],q[3],.088,'ivory')
            if i==nx-1:l.beam(q[1],q[2],.091,'ivory')
            if j==0:l.beam(q[0],q[1],.214,'ivory',.226)
            for dx,dy in [(1,0),(0,1)]:
                if i+dx<nx and j+dy<ny:
                    l.beam(p,point(i+.5+dx,j+.5+dy,0),.089,'light')
            l.block(*p[:2],.202,.202,p[2]-.089,p[2]+.089,'ivory')
    for sign in (-1,1):
        l.block(17.78*sign,1.88,1.92,1.12,-.45,20.91,'darktile')
        l.block(17.78*sign,1.221,2.126,.27,.49,20.99,'cafeteria')
        l.block(17.78*sign,1.91,2.26,1.87,20.83,21.12,'coping')
        l.beam((16.93*sign,1.33,19.71),(14.81*sign,.48,21.05),.157,'pearl')
    l.sign('中南大学二食堂',-17.77,1.024,11.72,1.45,'brass',spacing=1.616,vertical=True)
    for x in [-6.68,0,6.68]:
        for dx in [-1.04,1.04]:
            l.beam((x,2.61,19.41),(x+dx,1.22,20.943),.167,'tile')


def services(r,k,b,t,p):
    # Only two shafts are mentioned in DINE2. The glass landing recesses,
    # support pillars and the switchback staircase positions are estimates.
    for h in LIFTS:
        u,v=h.centroid.coords[0]
        x,y,a,c=h.bounds
        r.block(u,v,a-x,c-y,b,t,'alcove')
        r.block(u,y-.081,2.049,.189,b,b+2.66,'graphite')
        for s in (-1,1):r.block(u+s*.427,y-.187,.839,.077,b,b+2.398,'serving')
        r.block(u,y-.233,1.06,.066,b+2.472,b+2.608,'console')
        r.block(u+1.149,y-.071,.148,.126,b+.916,b+1.42,'graphite')
    for x in STAIR_X:
        if k<4:turn_stair(r,x,Y,b,LEVELS[k+1]-b,SW,SD)
        if k:stair_barrier(r,x,Y,b,SW,SD,top=k==4)
    for x,y in COLUMNS:
        if p.contains(Point(x,y)) and not (k==2 and abs(y-37.3)<.1 and abs(x)<16.9):
            r.block(x,y,.604,.625,b,t,'milk')
            r.block(x,y,.63,.648,b,b+.338,'pewter')
            r.block(x,y,.636,.653,b+1.223,b+1.288,'catering')
            r.block(x,y,.78,.862,t-.87,t,'ceiltile')


def prep(r,b):
    # Opening report confirms a basic processing area. Keep the room
    # generic. Do not invent a detailed basement service layout.
    for u in np.linspace(-13.74,13.74,6):
        for v in [22.22,26.72,31.23,35.75]:
            if not BASE.contains(box(u-1.72,v-1.1,u+1.72,v+1.1)):continue
            r.block(u,v,3.3,1.28,b+.813,b+.891,'inox')
            r.block(u,v,3.28,1.25,b+.16,b+.201,'steamtable')
            for s in (-1,1):
                r.block(u+1.46*s,v,.062,1.04,b,b+.824,'inox')
                r.block(u+1.46*s,v,.44,.73,b+.89,b+.936,'milk')


def stalls(r,k,b,t):
    v=37.85 if k==2 else 33.81
    # A deeper rear area and passage to the side stairs are kept free of
    # public seating. The eight openings are real holes through the wall.
    line=LineString([(-60,v),(60,v)]).intersection(BODY)
    x0,_,x1,_=line.bounds
    slots=[(u,3.751,b+1.008,b+2.34) for u in SERVE]
    for x in [-17.65,17.65]:
        slots.append((x,1.66,b,b+2.279))
        passage(r,x,v,b,1.66,2.279,.203,'walnut',True)
    panel(r,x0,x1,v,b,t,'servicecounter',slots,.203)
    for j,u in enumerate(SERVE):
        r.block(u,v-.381,4.041,1.142,b,b+1.019,'tile')
        r.block(u,v-.398,4.049,1.248,b+.982,b+1.102,'graphite')
        for i in (-1,0,1):
            r.block(u+i*1.185,v-.42,1.131,.779,b+1.108,b+1.221,'inox')
            r.block(u+i*1.185,v-.42,1.047,.718,b+1.211,b+1.232,'steamtable')
        for s in (-1,1):
            r.block(u+1.781*s,v-.641,.073,.081,b+1.11,b+2.295,'inox')
        r.block(u,v-.659,3.58,.055,b+1.437,b+1.942,'sheetglass')
        r.block(u,v-.469,3.97,1.63,b+2.245,b+2.49,'ceiltile')
        r.block(u,v-1.204,3.96,.192,b+2.439,b+3.301,
                ['menu','hearth','catering','chalkboard'][(k+j)%4])
        for i in range(6):
            r.block(u+1.45-.571*i,v-1.307,.39,.027,b+2.625,b+3.006,'tungsten')
        r.block(u,v-.839,2.17,.114,b+2.208,b+2.247,'striplight')
        r.block(u+1.11,v-1.03,.37,.119,b+1.096,b+1.462,'console')
        r.block(u+1.11,v-1.095,.308,.022,b+1.231,b+1.419,'aqua')
    # A secondary band of work counters. Do not assign unverified room uses.
    for u in np.arange(-16.2,17.01,5.4):
        for y in np.arange(v+3.82,58,4.34):
            if not BODY.contains(box(u-2.1,y-.83,u+2.1,y+.83)):continue
            r.block(u,y,3.78,1.28,b,b+.916,'serving')
            r.block(u,y,3.83,1.351,b+.916,b+.98,'inox')
            r.block(u,y,3.741,.131,b+.968,b+1.573,'steamtable')
    if k==4:
        # Low screens and a self-service island distinguish the upper floor.
        for x in (-13.83,.018,13.83):
            for a in (19.89,24.22,28.41):
                r.block(x,a,.186,2.44,b,b+1.237,'oak')
                for i in np.arange(-1.13,1.14,.212):
                    r.block(x,a+i,.118,.092,b+1.226,b+2.31,'timber')
                r.block(x,a,.191,2.46,b+2.29,b+2.43,'walnut')
        r.block(8.3,23.62,2.17,4.186,b,b+1.04,'oak')
        r.block(8.3,23.62,2.31,4.32,b+1.04,b+1.155,'creamfloor')
        for i in (-1,1):
            for j in range(-2,3):r.block(8.3+i*.55,23.64+j*.776,.809,.667,b+1.12,b+1.29,'inox')
        r.block(8.3,23.62,.15,4.21,b+1.11,b+1.74,'sheetglass')


def storey(l,k):
    b=LEVELS[k]
    t=LEVELS[k+1] if k<4 else TOP
    hull=BODY if k else BASE
    refs=SOURCES+(' / DINE4 / CUPPER' if k==4 else '')
    with room(l,level(k),USES[k],refs=refs,evidence='启用记录＋空间拟合',
              notes=('仅初加工用途见报道。按建筑总面积反推粗略范围，通行、设施和细部位置均为示意。' if not k else NOTES)) as r:
        slab=hull.difference(sh.union_all(STAIRS)) if k else hull
        solid(r,slab,b-.261,b,'sectionwall','stone' if k<4 else 'creamfloor')
        if not k:
            solid(r,BASE.difference(BASE.buffer(-.23)),b,t-.21,'roomwall')
        else:
            # Low cut perimeter remains visible in floor-isolation mode.
            rim=hull.difference(hull.buffer(-.227))
            rim=rim.difference(box(-HALF,-2,HALF,16.45))
            solid(r,rim,b,b+.295,'pewter')
        services(r,k,b,t,hull)
        if k:
            stalls(r,k,b,t)
            places=tables(k)
            r.m.props.update(seat_count=len(places)*4,table_count=len(places))
            for i,(x,y) in enumerate(places):
                color=(0 if i%6 else 2) if k==1 else ((0 if i%4 else 1) if k==2 else
                       ((1+int(x>2)*2) if k==3 else 4+int(x>0)))
                item(r,'meal',x,y,b,variant=color)
        else:prep(r,b)
    with room(l,level(k),'吊顶与格栅灯',refs=refs,ceiling=True,notes=NOTES) as r:
        solid(r,hull.difference(sh.union_all(STAIRS)),t-.494,t-.36,'cafeceiling')
        cap=hull.buffer(-.45).difference(sh.union_all(STAIRS+LIFTS))
        cap=cap.difference(sh.union_all([box(x-.59,y-.59,x+.59,y+.59) for x,y in COLUMNS]))
        for v in np.arange(2,62,3.16):
            for u in np.arange(-46.8,46.81,3.6):
                if not cap.contains(box(u-.34,v-.67,u+.34,v+.67)):continue
                r.block(u,v,.71,1.284,t-.551,t-.49,'galv')
                r.block(u,v,.618,1.198,t-.57,t-.54,'striplight')
            for delta in (0,1.58):
                for q in sh.get_parts(cap.intersection(LineString([(-57,v+delta),(49,v+delta)]))):
                    a,_,c,_=q.bounds
                    if c-a>.03:r.block((a+c)*.5,v+delta,c-a,.021,t-.518,t-.493,'pewter')


def build(m,e,unused):
    l=Local(m,*ORIGIN,ANGLE)
    for k in range(5):
        storey(l,k)
        if k:facade(l,k,LEVELS[k],LEVELS[k+1] if k<4 else TOP)
    solid(l,BODY.buffer(.151,join_style=2),TOP-.127,TOP+.413,'pewter','roof')
    solid(l,BODY.difference(BODY.buffer(-.24)),TOP+.409,TOP+1.005,'galv','coping')
    solid(l,BODY.difference(BODY.buffer(-.28)), -1.14,.47,'charcoal')
    decks(l)
    canopy(l)
    moving_stairs(l)
    # Bicycle rows and a tree in the forecourt, visible in LN1-07.
    base=m.props['base_m']
    for j in range(21):
        if j in (5,16):continue
        u=-7.13+j*.741
        place('LN','bike',l.xyz(u,-1.34+.124*sin(j),base+.026),
              l.a+.5*pi+.163*sin(j),.97,(j+3)%5,refs='LN1-07',parent_osm=m.props['osm'])
    for s in (-1,1):
        u=s*18.33
        l.block(u,.414,2.64,1.58,-1.11,.76,'pewter')
        l.block(u,.414,2.47,1.39,.76,.784,'gardensoil')
        place('LN','shrub',l.xyz(u,.414,base+.77),l.a,(1.43,.83,1.09),1,refs='LN1-07',
              parent_osm=m.props['osm'])
