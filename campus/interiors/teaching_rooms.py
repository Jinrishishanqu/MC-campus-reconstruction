"""Regular teaching rooms, gallery edges and stairs of the three teaching bars."""
import json
from math import pi
import numpy as np
import shapely as sh
from shapely.geometry import box

from . import teaching_plan as tp, academic
from .core import (LIBRARY, room, shift, item, rail, turn_stair, stair_barrier,
                   ceiling_grid, passage, panel)
from craft import sash


def platform(l,k):
    """The origin is on the teaching wall; students look along +v."""
    narrow,k=divmod(k,3)
    wood=('lectern','walnut','oak')[k]
    # Offset the narrower stage away from the swing of the front door.
    centre,w=(.22,4.12) if narrow else (0,4.79)
    l.block(centre,-.815,w-.03,1.5,.0,.145,'base')
    l.block(centre,-.81,w,1.55,.141,.169,wood)
    l.block(0,-.041,5.44,.058,.86,2.62,'inox')
    for x in (-1.335,1.335):
        l.block(x,-.081,2.603,.04,.918,2.559,'chalkboard')
    for h in (.84,1.65,2.62):
        l.block(0,-.102,5.46,.063,h,h+.044,'windowbar')
    for x in (-2.713,0.,2.713):
        l.block(x,-.1,.047,.081,.86,2.62,'sash')
    l.block(0,-.15,5.47,.24,.87,.919,'inox')
    for x,mat in ((-1.8,'chalk'),(.71,'chalk'),(1.68,'chalk'),(2.12,'tomato')):
        l.block(x,-.216,.113,.025,.921,.948,mat)
    l.block(.25,-.234,.184,.106,.92,.974,'jacket')
    if k==2:
        academic.display(l,0,-.197,1.04,2.85,1.57,'indigo')
        for i in range(4):
            l.block(-.76+i*.43,-.274,.262,.014,1.21,1.45+i*.23,'cadet')
        for i in range(3):l.block(.99,-.274,.37,.013,2.34-.151*i,2.37-.151*i,'chalk')
    else:
        l.block(.27,-.146,3.14,.24,2.82,2.95,'pearl')
        if k==1:
            l.block(.27,-.26,2.98,.018,1.091,2.825,'milk')
            l.block(.27,-.267,3.09,.046,1.031,1.097,'console')
    for x in (-2.05,2.05):
        l.block(x,-.356,2.13,.176,2.803,2.902,'pearl')
        l.block(x,-.356,2.03,.137,2.79,2.81,'boardlight')
        for u in (-.85,.85):l.block(x+u,-.18,.052,.36,2.84,2.903,'sash')
    academic.lectern(l,1.55,-1.05,.17,wood)


LIBRARY['teachdais']=('多媒体讲台与双幅滑轨黑板',platform)


def room_axis(l,bay):
    # Local X crosses the room. Local +Y runs from the last row to the board.
    return shift(l,bay.x+bay.face*bay.width/2,bay.edge+bay.face*bay.depth/2,
                 bay.angle+pi/2)


def fit(l,bay,z,style):
    a=room_axis(l,bay)
    item(a,'teachdais',0,bay.width-.105,z,variant=style+(3 if bay.depth<8 else 0))
    for x in bay.desk_axes():
        for dist in bay.desk_rows():
            item(a,'deskbank',x,bay.width-dist,z,variant=(2,1,3)[style])
    # A noticeboard inside the rear wall and a split AC unit above it.
    a.block(0,.133,2.58,.061,z+.99,z+2.31,'galv')
    a.block(0,.168,2.47,.027,z+1.04,z+2.25,'blueband')
    for x in (-.81,-.42,-.03,.37,.76):
        a.block(x,.193,.29,.018,z+1.36,z+1.82,'chalk')
        a.block(x,.206,.231,.011,z+1.72,z+1.755,'cadet')
    a.block(0,.24,1.29,.31,z+2.56,z+2.94,'acwhite')
    a.block(0,.4,1.16,.029,z+2.619,z+2.667,'gasket')
    return len(bay.desk_axes())*len(bay.desk_rows())*2


def gallery_wall(b,bay,z,t):
    """A window to the return gallery, not a through passage.

    The fourth storey has the outer pane several metres farther north.
    Let the room borrow light from the gallery without leaving that side
    open. The paired teaching banks use a higher sill over the inner hall.
    """
    y=bay.depth+.10
    w=bay.width
    low,high=z+(1.09 if bay.face>0 else 1.97),z+2.89
    pitch=(w-1.84)/4
    openings=[]
    for j in range(4):
        x=(j-1.5)*pitch
        openings.append((x,pitch-.19,low,high))
        sash(b,x,y,low,pitch-.19,high-low,2,1,trim='windowbar',pane='sheetglass')
    panel(b,-w/2,w/2,y,z,t-.19,holes=openings)
    b.block(0,y,w-1.54,.293,low-.059,low,'tile')
    for d in (-.103,.103):
        b.block(0,y+d,w-.15,.044,z+.022,z+.154,'nonslip')


def partitions(l,p,bays,z,t,storey):
    seen=set()
    for bay in bays:
        b=shift(l,bay.x,bay.edge,bay.angle)
        w=bay.width
        doors=[(u,1.58,z,z+2.39) for u in bay.doors]
        for u in bay.doors:
            passage(b,u,0,z,1.58,2.39,leaf='oak')
            b.block(u,0,1.81,.21,z+2.39,z+2.49,'walnut')
            b.block(u,-.112,.684,.041,z+2.52,z+2.74,'jade')
            b.sign('教室',u,-.14,z+2.63,.155,'milk',spacing=1.31)
        count=max(2,round((w-4.37)/2.15))
        span=(w-4.5)/count
        lights=[]
        for k in range(count):
            u=(k-(count-1)/2)*span
            lights.append((u,span-.12,z+2.02,z+2.84))
            sash(b,u,0,z+2.02,span-.12,.82,2,1,trim='windowbar',pane='sheetglass')
        panel(b,-w/2,w/2,0,z,t-.19,holes=doors+lights)
        b.block(0,-.097,w-4.18,.043,z+.02,z+.153,'nonslip')
        if bay.on_gallery(storey):gallery_wall(b,bay,z,t)
        # Stop interior returns at the side wall. Only external returns
        # should extend as far as the actual jogs in the outline.
        for x in (bay.left,bay.right):
            key=x,bay.edge,bay.face
            if key in seen:continue
            seen.add(key)
            line=sh.LineString([(x,bay.edge),(x,bay.edge+bay.face*(bay.depth+3.5))])
            end=next(seg for seg in sh.get_parts(p.intersection(line)) if
                     sh.distance(seg,sh.Point(x,bay.edge))<.01)
            length=bay.depth+.10 if bay.on_gallery(storey) else end.length
            l.block(x,bay.edge+bay.face*length/2,.18,length,z,t-.189,'roomwall')


def overhead(l,bay,z,t):
    a=room_axis(l,bay)
    cap=min(t-.47,z+3.61)
    ceiling_grid(a,0.,bay.width/2,cap,bay.depth-.19,bay.width-.19,size=1.016)
    academic.projector(a,0,bay.width-4.15,cap)
    for x in (-2.98,2.98):
        academic.speaker(a,x,bay.width-.275,z+2.36)


def gallery_rail(l,p,q,height=1.04,*,pitch=.91,glass=False):
    """Store both endpoints in the same east/north frame as our walkable decks."""
    rail(l,p,q,height,pitch=pitch,light=True)
    spans=json.loads(l.m.props.get('gallery_rails','[]'))
    spans.append([*l.xyz(*p),*l.xyz(*q),height,pitch,glass])
    l.m.props['gallery_rails']=json.dumps(spans,separators=(',',':'))


def court_edges(l,z):
    # The tree courts have an open perimeter. Terminate the handrails at
    # every landing instead of letting an invisible guard bar cross a bridge.
    for a,b in tp.COURTS:
        for y in (-463.892,-480.108):
            for x in np.arange(a+.2,b-.1,7.83):
                l.block(x,y,.367,.45,z,z+3.925,'tile')


def court_glass(l,n,z):
    for a,b in tp.COURTS:
        for y in (-463.892,-480.108):
            first,last=(a+3.02,b-3.28) if n in tp.COURT_LEVELS else (a,b)
            gallery_rail(l,(first,y,z),(last,y,z),1.105,pitch=1.55,glass=True)
            panes=round((last-first)/1.52)
            pitch=(last-first)/panes
            for i in range(panes):
                l.block(first+(i+.5)*pitch,y,pitch-.03,.023,z+.167,z+.952,'sheetglass')
    corners=list(tp.WELL.exterior.coords)
    for (x,y),(u,v) in zip(corners,corners[1:]):
        gallery_rail(l,(x,y,z),(u,v,z),1.1,pitch=1.6,glass=True)
        l.block((x+u)/2,(y+v)/2,abs(u-x)+.032,abs(v-y)+.032,z+.1,z+.971,'sheetglass')


def atrium(l,n,z,top):
    # T29 shows light falling through the frame, with glass in the railings.
    x0,y0,x1,y1=tp.WELL.bounds
    for x in (x0-.29,x1+.29):
        for y in (y0-.29,y1+.29):
            l.block(x,y,.538,.538,z,top-.18,'tile')
            l.block(x,y,.62,.62,z,z+.331,'base')
    if n==1:
        for x in (x0+.65,x1-.65):
            l.block(x,-473.87,.57,5.21,z,z+.362,'stone')
            for j in range(9):
                l.block(x,-476.22+.581*j,.629,.55,z+.36,z+.42,'oak')


def skylight(l,top):
    x0,y0,x1,y1=tp.WELL.bounds
    for i in range(9):
        x=x0+(x1-x0)*i/8
        l.block(x,(y0+y1)/2,.135,y1-y0+.48,top-.32,top+.3,'bridgeframe')
        if i<8:
            l.block(x+(x1-x0)/16,(y0+y1)/2,(x1-x0)/8-.04,y1-y0,top+.14,top+.19,'sheetglass')
    for j in range(7):
        y=y0+(y1-y0)*j/6
        l.block((x0+x1)/2,y,x1-x0+.45,.094,top-.049,top+.21,'metal')


def direction(l,target,kind,n,z,t):
    """A hanging two-sided marker. Directions only use connected floors."""
    h=z+2.85
    accent={'A':'jade','B':'inkblue','C':'red','D':'oak'}[kind]
    for a in (-1.24,1.24):
        l.block(a,0,.031,.041,h+.231,t-.18,'dark')
    l.block(0,0,3.12,.132,h-.298,h+.295,'metal')
    for angle,dest in ((0,target),(pi,kind)):
        side=shift(l,angle=angle)
        side.block(0,-.073,3.05,.024,h-.268,h+.269,'inkblue')
        side.block(-1.095,-.089,.843,.021,h-.265,h+.268,accent)
        side.sign(kind,-1.239,-.11,h,.416,'milk')
        side.sign(str(n),-.94,-.11,h,.386,'milk')
        side.sign(dest,-.304,-.101,h,.41,'milk')
        side.sign('座',.019,-.101,h,.295,'milk')
        label='连廊' if dest!=kind else '教室'
        side.sign(label,.594,-.101,h,.272,'milk',spacing=1.095)
        side.block(1.19,-.105,.036,.02,h-.144,h+.127,'lampgold')
        for s in (-1,1):
            side.beam((1.19,-.105,h+.121),(1.19+s*.132,-.105,h-.009),.037,'lampgold')


def wayfinding(l,kind,n,z,t):
    for x,y in tp.STAIRS[kind]:
        b=shift(l,x,y+.19,pi)
        b.block(0,0,1.18,.119,z+2.45,z+3.04,'inkblue')
        b.sign(kind,-.318,-.073,z+2.75,.484,'milk')
        b.sign(str(n),.034,-.073,z+2.75,.419,'lampgold')
        b.sign('层',.356,-.073,z+2.75,.242,'milk')
        for u in (-.446,.446):
            b.block(u,0,.03,.04,z+3.04,t-.18,'inox')
    if n==3:
        for start,end,links in [('A','B',tp.AB),('B','C',tp.BC)]:
            for x,y1,y2 in links:
                if kind==start:direction(shift(l,x,y1+1.57,pi),end,kind,n,z,t)
                if kind==end:direction(shift(l,x,y2-1.41),start,kind,n,z,t)
    if n==2 and kind=='C':
        for x,y,_ in tp.CD:direction(shift(l,x,y+2.23,pi),'D',kind,n,z,t)
    if kind=='A':
        b=shift(l,57.24,-405.92,pi)
        b.block(0,.24,2.53,.61,z+.074,z+2.92,'oak')
        for i in range(21):
            b.block((i-10)*.12,-.1,.078,.062,z+.084,z+2.903,'walnut')
        b.block(0,-.145,2.23,.066,z+.72,z+2.71,'inkblue')
        b.sign(kind,-.484,-.186,z+1.744,1.443,'milk')
        b.sign(str(n),.289,-.186,z+1.641,1.012,'lampgold')
        b.sign('层',.773,-.186,z+1.495,.397,'milk')
        b.sign('综合教学楼',0,-.186,z+2.462,.252,'milk',spacing=1.21)
        b.block(0,-.192,1.914,.025,z+1.084,z+1.108,'paleoak')
        b.sign('CENTRAL SOUTH UNIVERSITY',0,-.196,z+.869,.131,'chalk')
        c=shift(l,65.02,-405.92,pi)
        c.block(0,.24,2.17,.614,z+.07,z+2.573,'oak')
        c.block(0,-.11,2.07,.07,z+.445,z+2.508,'pearl')
        c.block(0,-.146,2.07,.042,z+2.096,z+2.513,'jade')
        c.sign('楼层索引',0,-.175,z+2.307,.263,'milk',spacing=1.15)
        for j in range(4):
            h=z+.662+.376*j
            c.block(0,-.161,1.827,.022,h-.015,h+.019,'galv')
            for k,ch in enumerate('ABCD' if j<2 else 'ABC'):
                x=(k-1.5)*.481
                color='red' if k==0 and j==n-1 else 'inkblue'
                c.block(x,-.176,.387,.037,h-.124,h+.138,color)
                c.sign(ch,x-.069,-.202,h,.235,'milk')
                c.sign(str(j+1),x+.094,-.202,h,.192,'milk')
        if n==1:
            b=shift(l,61.25,-406.48,pi)
            b.block(0,0,2.43,.147,z+2.982,z+3.402,'jade')
            b.sign('出口',0,-.081,z+3.201,.301,'chalk',spacing=1.23)
            for s in (-1,1):
                b.block(.806*s,-.078,.337,.016,z+3.165,z+3.212,'chalk')


def hall(l,kind,n,z,t):
    wayfinding(l,kind,n,z,t)
    # North reception, gallery seat recesses and the glazed return to the south.
    if kind=='A':
        for x in (52.26,67.74):
            l.block(x,-398.13,.615,.615,z,t-.13,'tile')
            l.block(x,-398.13,.712,.712,z,z+.412,'base')
            for dx in (-.47,.47):
                l.block(x+dx,-398.13,.237,3.84,z,z+.12,'stone')
            l.block(x,-398.13,.76,3.84,z+.121,z+.421,'stone')
            for i in range(6):
                l.block(x,-399.724+i*.636,.826,.604,z+.421,z+.469,'oak')
        for x in (56.17,63.83):
            l.block(x,-399.13,.068,10.94,z+.002,z+.008,'wallpanel')
        if n==1:
            l.block(61.25,-406.96,4.61,.164,z+2.96,t-.165,'tile')
            passage(shift(l,61.25,-406.96,pi),0,0,z,3.46,2.96,leaf='metal')
            for x in (59.222,63.278):l.block(x,-406.96,.594,.164,z,z+2.96,'tile')
    elif kind=='B':
        court_edges(l,z)
        atrium(l,n,z,t)
        if n==1:
            for y,angle in [(-460.28,pi),(-488.9,0)]:
                passage(shift(l,61.,y,angle),0,0,z,3.89,2.89,leaf='metal')
                l.block(61.,y,4.13,.22,z+2.89,t-.24,'tile')
    else:
        if n==1:
            for y,angle in [(-540.07,pi),(-558.43,0)]:
                passage(shift(l,62.,y,angle),0,0,z,5.80,2.89,leaf='metal')
                l.block(62.,y,6.11,.22,z+2.89,t-.24,'tile')
        for x in (49.8,74.2):
            l.block(x,-546.44,.51,.63,z,t-.22,'tile')
            l.block(x,-546.44,.68,.737,z,z+.224,'base')


def build(l,kind,p):
    levels=tp.FLOORS[kind]
    bays=tp.bays(kind)
    if kind=='B':skylight(l,26.8)
    for n,(z,t) in enumerate(zip(levels,levels[1:]),1):
        voids=[tp.stair(x,y) for x,y in tp.STAIRS[kind]]
        if kind=='B':voids.append(tp.WELL)
        with room(l,n,'楼板、过厅与走廊',refs=tp.REFS,evidence='T46 分区平面比例拟合',notes=tp.NOTE) as floor:
            footprint=p if n==1 else p.difference(sh.union_all(voids))
            floor.m.prism(footprint,z-.245,z,'concrete','creamfloor')
            hall(floor,kind,n,z,t)
        if kind=='B' and n>1:
            with room(l,n,'庭院与天井护栏',refs=tp.REFS,notes=tp.NOTE) as edges:
                court_glass(edges,n,z)
        with room(l,n,'折返梯与半层平台',refs=tp.REFS,notes=tp.NOTE) as stairs:
            for x,y in tp.STAIRS[kind]:
                if n<len(levels)-1:
                    turn_stair(stairs,x,y,z,t-z,tp.STAIR_W,tp.DEPTH,pi)
                if n>1:
                    stair_barrier(shift(stairs,x,y,pi),0,0,z,tp.STAIR_W,tp.DEPTH,top=n==len(levels)-1)
        with room(l,n,'教室隔墙、双门与走廊高窗',refs=tp.REFS,notes=tp.NOTE) as walls:
            partitions(walls,p,bays,z,t,n)
            walls.m.props['gallery_rooms']=sum(b.on_gallery(n) for b in bays)
            walls.m.props.update(teaching_bays=len(bays),corridor_doors=2*len(bays))
        with room(l,n,'黑板、讲台、连排桌椅与后墙',refs=tp.REFS,notes=tp.NOTE) as furniture:
            count=sum(fit(furniture,bay,z,(j+n)%3) for j,bay in enumerate(bays))
            furniture.m.props['seat_count']=count
        with room(l,n,'吊顶、投影和灯具',refs=tp.REFS,ceiling=True,notes=tp.NOTE) as soffit:
            for bay in bays:overhead(soffit,bay,z,t)
            if kind=='A':
                for x in np.arange(99.32,154.,4.2):
                    soffit.block(x,-417.62,1.24,.462,t-.403,t-.309,'striplight')
                if n==4:
                    for x in np.arange(38.2,83.8,4.2):
                        soffit.block(x,-391.33,1.24,.462,t-.403,t-.309,'striplight')
            for x in np.arange(p.bounds[0]+3,p.bounds[2]-1,4.2):
                for y in {'A':(-403.52,), 'B':(-462.11,-481.81), 'C':(-545.04,)}[kind]:
                    if sh.contains_xy(p,x,y):soffit.block(x,y,1.24,.462,t-.403,t-.309,'striplight')


def south_towers(b,h):
    # Cut the bridge heads through the east and west towers. Keep the cheeks
    # and overhangs of the original C elevation, with a real lobby between.
    for x,_,_ in tp.CD:
        for sign in (-1,1):
            b.block(x+sign*2.29,-556.32,.243,3.49,.0,27.53,'metal')
        for n,(z,t) in enumerate(zip(tp.FLOORS['C'],tp.FLOORS['C'][1:]),1):
            if n!=2:sash(b,x,-558.079,z+.57,4.34,t-z-.6,3,3,trim='metal')
        b.block(x,-548.39,5.119,19.76,27.52,27.83,'light')
    b.block(62,-547,25,22,h+.5,h+1.3,'coping')
    for z in tp.FLOORS['C'][1:-1]:
        b.block(62,-558.11,16.77,1.444,z-.239,z,'tile')
        rail(b,(53.61,-558.9,z),(70.39,-558.9,z),light=True)
