"""Peach Blossom C. The three round bays sit above separate ground entrances."""
from math import pi,atan2,hypot,cos,sin
import shapely as sh
from shapely.geometry import box,Polygon
from shapely.affinity import rotate,translate

from buildings import Local
import craft
from . import academic,taohua_fittings as fit,taohua_plan as p
from .core import shift,solid,panel,passage,rail,pipe,turn_stair,flight,item,room


def part(l,n,name,ceiling=False):
    return room(l,n,name,refs=p.REFS,evidence=p.BASIS,notes=p.NOTE,ceiling=ceiling)


def label(l,name,x,y,z,w,size=.168,turn=0):
    q=shift(l,x,y,turn)
    q.block(0,0,w,.046,z-.145,z+.14,'inkblue')
    q.block(0,-.023,w,.016,z-.147,z-.123,'brass')
    q.sign(name,0,-.029,z,size,'milk')


def plates(l,n,z,t):
    footprint=p.shell(n)
    void=sh.union_all(p.stair_voids(n))
    main=footprint if n==1 else footprint.difference(void)
    baths=[]
    balconies=[]
    for b in p.rooms(n):
        sign=1 if b.side*b.door<0 else -1
        def rect(x1,y1,x2,y2):
            return translate(rotate(box(x1,y1,x2,y2),b.angle,origin=(0,0),use_radians=True),b.x,b.y)
        baths.append(rect(sign*.24,.09,sign*1.708,2.598))
        if b.balcony:balconies.append(rect(-1.726,b.depth,1.726,b.depth+b.balcony+.076))
    # Recess the slabs themselves. No extra sheet above an uncut floor.
    wet=sh.union_all(baths)
    outside=sh.union_all(balconies)
    solid(l,main.difference(wet.union(outside)),z-.156,z,'base','creamfloor')
    solid(l,wet,z-.156,z-p.P['shower_drop'],'base','pooldeck')
    solid(l,outside,z-.156,z-p.P['balcony_drop'],'base','paver')
    for y in (-1.643,-.164):
        l.block(0,y,50.2,.078,z,z+.004,'paver')
    for i in range(-21,22):
        l.block(i*1.20,-.903,.015,1.417,z,z+.003,'foyer')
    for u in (-1,1):
        for b in range(1,7):
            x=u*b*3.6
            l.block(x,-.913,.16,1.372,z,z+.004,'foyer')
    # A lowered ceiling is kept separate so the cutaway can hide it.
    with part(l,n,'过廊梁、寝室顶灯与吊顶',True) as c:
        ceiling=footprint.difference(void).difference(outside)
        solid(c,ceiling,t-.033,t,'ceiltile')
        for j in range(-7,8):
            x=j*3.6
            c.block(x,-.9,.201,2.02,t-.206,t-.027,'roomwall')
            if j!=7:
                c.block(x+1.8,-.9,.946,.307,t-.11,t-.039,'pewter')
                c.block(x+1.8,-.9,.885,.272,t-.125,t-.103,'striplight')
        for b in p.rooms(n):
            for v in ([4.31,7.31] if b.depth>8 else [5.041]):
                y=b.y+b.side*v
                c.block(b.x,y,.302,1.195,t-.09,t-.027,'galv')
                c.block(b.x,y,.223,1.136,t-.116,t-.082,'striplight')
        for x in (-2.1,2.1):
            for y in (-7.03,-4.16):
                c.block(x,y,.52,.52,t-.087,t-.034,'striplight')


def bedrooms(l,n,z):
    with part(l,n,'六人间、四人间与入户盥洗区') as q:
        bays=list(p.rooms(n))
        q.m.props.update(room_count=sum(not b.duty for b in bays),
                         illustrated_beds=sum(b.count for b in bays if not b.duty))
        for b in bays:
            a=b.side*b.door
            item(q,'tcroom',b.x,b.y,z,b.angle,variant=(a,b.depth,b.balcony,b.duty),bay=b.grid,
                 side=b.side,balcony=b.balcony,duty=b.duty)
            item(q,'tcbeds',b.x,b.y,z,b.angle,variant=(b.count,(b.grid+n)%3),
                 scale=(1.,1.,p.P['bed_size'][2]/2.094),beds=b.count,duty=b.duty)
            wall=shift(q,b.x,b.y,b.angle)
            if b.duty:label(wall,'值班室',a,-.194,z+2.65,.87,.162)
            else:
                number=(18+b.grid if b.grid<0 else 17+b.grid) if b.side==1 else (
                        4-b.grid if b.grid<0 else 6-b.grid)
                wall.block(a,-.166,.49,.041,z+2.501,z+2.736,'inkblue')
                for j,k in enumerate(str(100*n+number)):
                    wall.sign(k,a+.122*(j-1),-.19,z+2.618,.16,'milk')
            if b.balcony:
                side=1 if a>0 else -1
                pipe(wall,[(side*1.524,b.depth+b.balcony+.205,z-.163),
                           (side*1.524,b.depth+b.balcony+.205,z+3.14)],.048,'pewter',7)


def glass_curve(l,face,z,t):
    x,y,r,edge=face
    outline=p.arc(x,y,r,edge,12)
    # Mullions follow the changing tangent, with opaque spandrels at slabs.
    for (u,v),(a,b) in zip(outline,outline[1:]):
        w=hypot(a-u,b-v)
        g=shift(l,(u+a)/2,(v+b)/2,atan2(b-v,a-u))
        g.block(0,0,w+.014,.106,z-.17,z+.453,'inkblue')
        g.block(0,0,w+.012,.041,z+.427,t,'glass')
        g.block(-w*.5,0,.074,.19,z-.174,t,'frameblack')
        for h in (.095,.452,1.101,2.449):
            g.block(0,-.019,w+.026,.124,z+h-.03,z+h+.035,'pewter')
        g.block(0,.136,w+.039,.09,z+1.059,z+1.112,'inox')
    for u,v in (outline[0],outline[-1]):
        l.block(u,v,.216,.234,z-.156,t,'frameblack')


def curved_steps(l):
    l.m.props['peach_entry']=True
    for side,j,shape,edge in p.entrance_steps():
        h=p.LANDING*(6-j)/6
        solid(l,shape,-.255,h,'base','paver' if j else 'creamfloor')
        for (x,y),(u,v) in zip(edge,edge[1:]):
            l.beam((x,y,h-.023),(u,v,h-.023),.039,'nonslip',.041)
    # On the centre stair a rectangular landing connects the three lower
    # straight steps to the round fan. Side doors have a single six-step fan.
    for s in (-1,1):
        rail(l,(s*5.276,-14.173,.13),(s*5.276,-13.603,.425),1.10,light=True)
        rail(l,(s*5.276,-13.603,.425),(s*5.276,-11.291,.425),1.10,light=True)
        for centre in (-25.355,25.355):
            x=centre+s*2.915
            a=-4.095-(5.666**2-2.915**2)**.5
            b=-4.095-(4.166**2-2.915**2)**.5
            rail(l,(x,a+.06,.136),(x,b+.06,p.LANDING),1.10,light=True)
            rail(l,(x,b+.06,p.LANDING),(x,-4.883,p.LANDING),1.10,light=True)
        # West and east landings with a straight south-facing approach.
        q=shift(l,29.914*s,0)
        q.block(0,1.61,2.02,4.57,-.195,p.LANDING,'paver')
        flight(q,0,-2.466,0,1.981,1.80,p.LANDING,6,'paver',full=True)
        rail(q,(.936*s,-.655,p.LANDING),(.936*s,3.81,p.LANDING),1.10,light=True)
        rail(q,(-.911,3.82,p.LANDING),(.94,3.82,p.LANDING),1.10,light=True)


def vents(l,x,y,z,t,w):
    panel(l,x-w/2,x+w/2,y,z,t,'ivory',[(x,1.80,z+.858,z+2.662)],depth=.24)
    craft.sash(l,x,y,z+.853,1.818,1.829,3,2,trim='galv',pane='dayglass')
    l.block(x,y+.153,1.969,.20,z+.813,z+.872,'pewter')


def stairs(l,n,z,t):
    for x in p.STAIRS:
        centre=x==-1.8
        # The central stair stops at 6F. Both outer stairs continue up.
        if n<6 or not centre:
            rise=(p.FLOOR[n] if n<6 else p.ROOF)-z
            turn_stair(l,x,p.START,z,rise,*p.WELL,swap=x<0)
        else:
            rail(l,(x+.145,p.START,z),(x+1.647,p.START,z),1.10)
        vents(l,x,9.45,z,t,3.6)
        if centre:
            for u in (-3.6,0):l.block(u,5.786,.24,7.32,z,t,'roomwall')
            y=2.15
        else:
            y=.15
            l.block(x+(-1.8 if x>0 else 1.8),4.86,.24,9.39,z,t,'roomwall')
        if n>1 or not centre:
            panel(l,x-1.8,x+1.8,y,z,t,'roomwall',[(x,1.81,z,z+2.42)],depth=.24)
            passage(l,x,y,z,1.81,2.41,.24,leaf='greychair')
        l.block(x+.91,y-.145,.27,.044,z+2.483,z+2.822,'inkblue')
        l.sign(str(n),x+.91,y-.173,z+2.645,.22,'milk')
    # High windows on half landings, separate from the entry doors.
    for side in (-1,1):
        edge=shift(l,28.8*side,0,pi/2)
        holes=[(1.42,1.52,z,z+2.446)] if n==1 else [(1.42,.9,z+.895,z+2.507)]
        panel(edge,-4.71,9.568,0,z,t,'ivory',holes,depth=.24)
        if n==1:passage(edge,1.42,0,z,1.52,2.44,.24,leaf='inkblue')
        else:craft.sash(edge,1.42,0,z+.88,.929,1.645,2,2,trim='acwhite',pane='iceglass')
        for h,dy in [(-.158,.292),(2.874,.094)]:
            edge.block(2.52,-side*.114,14.271,.161,z+h,z+h+dy,'pewter' if h<0 else 'tile')
        x=26.1*side
        if n==1:
            panel(l,x-2.72,x+2.72,-4.65,z,t,'ivory',[(x,2.69,z,z+2.495)],depth=.24)
            passage(l,x,-4.65,z,2.69,2.46,.24,leaf='inkblue')
        else:glass_curve(l,p.FACES[1 if side<0 else 2],z,t)
        l.block(23.4*side,-3.90,.24,1.736,z,t,'ivory')
        x=22.5*side
        panel(l,x-.903,x+.903,-3.15,z,t,'ivory',[(x,.9,z+.942,z+2.413)],depth=.24)
        craft.sash(l,x,-3.15,z+.93,.922,1.499,2,2,trim='acwhite',pane='dayglass')
        l.block(21.6*side,-6.993,.24,8.106,z,t,'ivory')
        l.block(25.2*side,10.236,.237,1.666,z,t,'ivory')
        l.block(10.8*side,10.237,.236,1.663,z,t,'ivory')

def communal(l,n,z,t):
    # The common shower room is distinct from the smaller in-room cubicles.
    x=1.8
    vents(l,x,9.45,z,t,3.6)
    for u in (0,3.6):l.block(u,6.154,.24,6.637,z,t,'roomwall')
    panel(l,0,3.6,2.85,z,t,'roomwall',[(x,1.21,z,z+2.258)],depth=.24)
    passage(l,x,2.85,z,1.21,2.25,.24,leaf=None)
    label(l,'淋浴间',x,2.696,z+2.546,.922)
    l.block(x,6.167,3.346,6.33,z+.002,z+.017,'pooldeck')
    # Four stalls on one side, three on the other. TCCAD shows a basin
    # and a deep cleaning sink at the remaining position by the entrance.
    for s in (-1,1):
        for i in range(0 if s<0 else 1,4):
            v=3.772+i*1.57
            l.block(x+s*1.11,v-.773,1.147,.068,z+.02,z+2.09,'acwhite')
            l.block(x+s*.556,v-.506,.07,.468,z+.072,z+2.09,'aqua')
            l.block(x+s*.556,v+.286,.068,.901,z+.108,z+2.064,'iceglass')
            l.block(x+s*.535,v+.354,.055,.237,z+.892,z+.944,'inox')
            l.block(x+s*.556,v,.095,1.592,z+2.078,z+2.135,'pewter')
            u=x+s*1.58
            pipe(l,[(u,v,z+.829),(u,v,z+2.114),(u-.363*s,v,z+2.114)],.019,'inox',6)
            l.block(u-.365*s,v,.147,.181,z+2.06,z+2.117,'inox')
            l.block(u-.048*s,v+.378,.21,.201,z+1.066,z+1.113,'milk')
    for y,h in [(3.414,.413),(4.136,.81)]:
        l.block(3.09,y,.686,.636,z+.017,z+h,'milk')
        l.block(3.094,y,.505,.497,z+h,z+h+.008,'paver')
        pipe(l,[(3.335,y,z+h),(3.335,y,z+h+.208),(3.134,y,z+h+.208)],.017,'inox',6)
    l.block(3.43,4.134,.044,.67,z+1.131,z+1.93,'iceglass')
    l.block(3.023,1.496,1.109,2.709,z,t,'roomwall')
    l.block(2.443,1.623,.063,1.157,z+.08,z+2.1,'greychair')
    l.block(22.589,-2.386,1.519,.601,z,z+1.385,'pewter')
    l.block(22.589,-2.052,1.449,.049,z+.627,z+1.218,'nightglass')
    for u in (22.174,22.526,22.878):
        l.block(u,-1.981,.065,.107,z+1.067,z+1.145,'inox')
        l.block(u,-1.943,.142,.144,z+.634,z+.677,'acwhite')
    if n==2:
        panel(l,23.4,28.8,-3.15,z,t,'roomwall',[(26.1,1.67,z,z+2.42)],depth=.24)
        passage(l,26.1,-3.15,z,1.66,2.392,.24,leaf=None)
        label(l,'洗衣房',26.1,-2.988,z+2.641,1.057,.186,pi)
        # Recessed round bay. Six front loaders turn towards its centre.
        for s in (-1,1):
            for a in [0,.633,1.18]:
                r=2.229
                u,v=26.1+s*r*cos(a),-3.965-r*sin(a)
                item(l,'tcwasher',u,v,z,-s*(pi/2+a),position='弧窗内沿')
        l.block(26.10,-6.178,1.058,.466,z+.067,z+.817,'foyer')
        l.block(26.10,-6.178,1.118,.513,z+.817,z+.87,'milk')


def lounge(l,n,z,t):
    if n==1:
        # Duty desk behind a real opening facing the entrance hall.
        desk=shift(l,-4.267,-7.62,-pi/2)
        desk.block(0,0,1.831,.663,z+.044,z+.761,'paleoak')
        desk.block(0,0,1.939,.679,z+.756,z+.816,'walnut')
        desk.block(.417,0,.047,.222,z+.824,z+1.121,'graphite')
        desk.block(.422,0,.493,.069,z+.955,z+1.248,'nightglass')
        l.block(0,-4.66,3.51,5.44,z,z+.009,'paver')
        for x in (-1.95,1.95):
            l.block(x,-4.67,.12,5.596,z,z+.011,'tile')
        # The east bay on 1F is a utility room, never an extra bedroom.
        l.block(5.408,-4.65,3.535,.24,z,t,'roomwall')
        panel(l,3.60,7.20,-1.95,z,t,'roomwall',[(5.96,1.,z,z+2.18)],depth=.24)
        passage(l,5.96,-1.95,z,1.,2.176,.24,leaf='greychair',opened=False)
        l.block(5.40,-9.45,3.57,.243,z,t,'ivory')
        l.block(5.40,-10.95,3.693,.238,z-.154,z+1.077,'ivory')
        for x in (3.6,7.2):l.block(x,-10.2,.218,1.51,z,z+1.108,'ivory')
        for s in (-1,1):
            q=shift(l,3.6*s,0,pi/2)
            holes=[(-7.583,2.047,z+.914,z+2.24)] if s<0 else []
            panel(q,-9.53,-1.968,0,z,t,'roomwall',holes,depth=.24)
            if s<0:craft.sash(q,-7.583,0,z+.918,2.044,1.31,3,1,trim='galv',pane='iceglass')
            access=shift(l,3.6*s,0,pi/2)
            panel(access,-1.943,.15,0,z,t,'roomwall',[(-.9,1.782,z,z+2.542)],depth=.129)
            passage(access,-.9,0,z,1.782,2.528,.133,leaf=None)
            l.block(2.273*s,-9.48,.511,.369,z,t,'tile')
            craft.sash(l,2.839*s,-9.464,z+.11,1.275,2.54,2,2,trim='inkblue',pane='iceglass')
        for x in (-1.12,1.12):
            passage(l,x,-9.45,z,2.19,2.53,.242,leaf='inkblue')
        craft.sash(l,0,-9.46,z+2.439,7.03,.607,7,1,trim='inkblue',pane='dayglass')
        l.block(0,-9.988,7.651,1.315,z+2.687,z+2.886,'base')
        l.block(0,-10.628,7.672,.161,z+2.692,z+3.122,'inkblue')
        l.sign('桃花公寓C栋',0,-10.717,z+2.901,.321,'milk',spacing=1.12)
        label(l,'值班室',-3.426,-7.548,z+2.512,.978,.178,pi/2)
        return

    holes=[(x,1.,z,z+2.286) for x in p.LOUNGE_DOORS]
    if n==2:holes.append((0,2.10,z+.933,z+2.359))
    panel(l,-3.61,3.61,p.LOUNGE_WALL,z,t,'roomwall',holes,depth=.24)
    for s,x in zip((-1,1),p.LOUNGE_DOORS):
        q=shift(l,x,p.LOUNGE_WALL,pi)
        passage(q,0,0,z,1.,2.281,.24,leaf='timber')
        l.block(s*3.106,-9.45,1.078,.24,z,t,'ivory')
    glass_curve(l,p.FACES[0],z,t)
    label(l,'工具间' if n==2 else '活动室',0,-1.81,z+2.624,1.019,.193,pi)
    if n==2:
        craft.sash(l,0,-1.952,z+.92,2.122,1.452,3,2,trim='acwhite',pane='iceglass')
        for s in (-1,1):
            for i in range(2):
                x,y=s*3.068,-4.47-i*2.37
                for a in (-.241,.241):
                    for b in (-1.01,1.01):
                        l.block(x+a,y+b,.037,.037,z,z+2.106,'pewter')
                for k in range(5):
                    h=z+.092+k*.481
                    l.block(x,y,.553,2.107,h,h+.05,'galv')
                    if k in (0,2,3):
                        l.block(x,y-.417,.428,.779,h+.052,h+.389,'oak')
                        l.block(x,y+.284,.362,.446,h+.052,h+.297,'fabricgrey')
    else:
        for s in (-1,1):
            for v in (-4.56,-6.804):
                for facing in (-1,1):
                    item(l,'deskbank',s*1.696,v-facing*.364,z,pi if facing<0 else 0,variant=2)
        l.block(-3.433,-6.196,.083,3.287,z+.899,z+2.291,'pewter')
        l.block(-3.377,-6.196,.04,3.128,z+.967,z+2.232,'chalkboard')
        l.block(-3.296,-6.196,.147,3.233,z+.854,z+.923,'galv')
        for j in (-1,1):
            l.block(2.796*j,-9.191,.875,.411,z+.014,z+1.112,'paleoak')
            for k in range(3):l.block(2.796*j,-8.99,.796,.047,z+.11+.32*k,z+.361+.32*k,'walnut')

def roof(l):
    # Only the end stairs emerge above the main parapet. The cap height
    # above their doors is inferred. A raised rectangle lies above mid-stair.
    z=p.ROOF
    outer=p.shell()
    stairs=sh.union_all(p.stair_voids(7))
    solid(l,outer.difference(stairs),z-.156,z,'base','roof')
    edge=outer.difference(outer.buffer(-.194,join_style=2))
    huts=sh.union_all([box(25.08*s,-.04,29.25*s,10.30).union(
        box(21.48*s,-7.9,29.25*s,.26)) for s in (-1,1)])
    curb=edge.difference(huts)
    solid(l,curb,z,p.TOP-.075,'ivory')
    solid(l,curb.buffer(.047,join_style=2),p.TOP-.075,p.TOP,'pewter')
    for sign in (-1,1):
        q=shift(l,27*sign,0)
        t=z+2.72
        vents(q,0,9.45,z,t,3.6)
        glass_curve(l,p.FACES[1 if sign<0 else 2],z,t)
        q.block(sign*1.8,2.43,.24,14.18,z,t,'ivory')
        q.block(-sign*1.8,4.85,.24,9.43,z,t,'ivory')
        q.block(-sign*3.60,-.99,3.696,.24,z+2.25,t,'ivory')
        w=shift(l,sign*21.6,-1.476,pi/2)
        panel(w,-1.78,1.76,0,z,t,'ivory',[(.31,1.347,z,z+2.28)],depth=.24)
        passage(w,.31,0,z,1.347,2.28,.24,leaf='greychair')
        x=-sign*4.5
        panel(q,x-.94,x+.94,-3.15,z,t,'ivory',[(x,.9,z+1.05,z+2.345)],depth=.24)
        q.block(-sign*3.598,-3.91,.24,1.65,z,t,'ivory')
        panel(q,-1.8 if sign<0 else -5.4,5.4 if sign<0 else 1.8,.15,z,t,'ivory',
              [(-sign*.008,1.84,z,z+2.366),(-sign*3.6,1.41,z,z+2.391)],depth=.24)
        passage(q,-sign*3.6,.15,z,1.409,2.39,.24,leaf=None)
        passage(q,0,.15,z,1.838,2.366,.24,leaf=None)
        craft.sash(q,-sign*4.5,-3.147,z+1.031,.925,1.33,2,2,trim='acwhite',pane='iceglass')
    solid(l,outer.intersection(huts).buffer(.096,join_style=2),z+2.71,z+2.923,'base','roof')
    l.block(0,6.15,7.42,6.83,z,z+1.211,'tile')
    l.block(0,6.15,7.56,6.921,z+1.208,z+1.303,'pewter')
    for s in (-1,1):
        for i in range(1,7):
            if i<=5:
                x=s*(3.6*i+1.8)
                l.block(x,-2.263,.427,.443,z,z+.578,'tile')
                l.block(x,-2.263,.526,.521,z+.585,z+.661,'pewter')
            x=s*(3.6*i+1.8)
            l.block(x,.483,.433,.477,z,z+.57,'tile')
            l.block(x,.483,.517,.548,z+.571,z+.663,'pewter')


def build(m):
    local=Local(m,*p.ORIGIN,p.A)
    solid(local,p.shell(1),-2.013,p.FLOOR[0]-.155,'base')
    roof(local)
    for n,z in enumerate(p.FLOOR,1):
        t=z+fit.H
        with part(local,n,'楼板、内走廊与降板') as l:plates(l,n,z,t)
        bedrooms(local,n,z)
        with part(local,n,'双跑楼梯和两端弧形窗廊') as l:stairs(l,n,z,t)
        with part(local,n,'公共淋浴间及洗衣房' if n==2 else '公共淋浴间') as l:communal(l,n,z,t)
        with part(local,n,{1:'门厅、值班台及弧形外梯',2:'夹层工具间'}.get(n,'活动室与弧窗')) as l:
            lounge(l,n,z,t)
            if n==1:curved_steps(l)
    # Keep the thickness above the 3.3 m top floor, with openings to the
    # continuing stair flights. The drawing gives the finished roof level.
    solid(local,p.shell().difference(sh.union_all(p.stair_voids(7))),
          p.FLOOR[-1]+fit.H,p.ROOF-.156,'ivory')
