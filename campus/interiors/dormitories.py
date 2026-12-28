"""Lunan South 5 and 8. Room layouts follow S58CAD architectural drawings."""
from math import pi,radians
import shapely as sh
from shapely.geometry import box,Polygon
from buildings import Local
import craft
from . import academic,dorm_fittings  # Shared material and furniture registries.
from .core import (shift,room,solid,panel,passage,rail,pipe,turn_stair,flight,item)
from .dorm_plan import PLANS

REFS='S58 / S58CAD / S58DONE / MAP / PAFRESH-02 / CSEHOME-01 / CSEHOME-02'
BASIS='维修图开间及分层平面，照片辅助家具拟合'
NOTE='按 2025 年公开图纸建模。未核实竣工变更、门扇开向和实际家具。床位仅示意图中四人间。'


def geometry(p):
    if p.five:
        entry=Polygon([(-21.05,-7.9),(-21.05,-9.51),(-19.77,-11.81),
                       (-7.15,-11.81),(-5.85,-9.51),(-5.85,-7.9)])
        body=sh.union_all([box(-36.37,-7.95,36.37,7.95),entry,
                           box(-37.88,-3.18,-36.21,3.18)])
        lobby=box(-17.25,-12.05,-9.65,-3.15)
    else:
        body=sh.union_all([box(-34.47,-1.15,34.47,7.65),box(-12.56,-6.18,34.47,1.05),
                           box(-8.97,-7.65,34.47,-1.05),box(-8.97,-10.06,-5.13,-6.05),
                           box(19.83,-10.06,23.67,-6.05),box(30.63,-10.06,34.47,-6.05)])
        lobby=box(23.55,-9.28,30.75,-3.15)
    w,d=p.well
    wells=[box(x-w/2,min(2.68*p.side,(2.68+d)*p.side),
               x+w/2,max(2.68*p.side,(2.68+d)*p.side)) for x in p.stairs]
    return body,lobby,sh.union_all(wells)


def lowered(p):
    # At the two secondary entrances of Eight, the renovation plans show
    # -0.600 at the stair base. The main lobby remains at -0.470.
    if p.five:return sh.union_all([box(x-1.661,2.68,x-.018,7.836) for x in p.stairs])
    return sh.union_all([box(x-1.649,-10.27,x+1.649,-3.92) for x in p.stairs])


def slabs(l,p,n,z,t):
    body,lobby,wells=geometry(p)
    drop=.30 if p.five else .47
    plate=body.difference(wells) if n>1 else body.difference(lobby)
    if n==1:
        drop2=.70 if p.five else .60
        plate=plate.difference(lowered(p))
        solid(l,body.intersection(lowered(p)),z-drop2-.162,z-drop2,'base','paver')
    solid(l,plate,z-.156,z,'base','creamfloor')
    if n==1:
        solid(l,body.intersection(lobby),z-.17-drop,z-drop,'base','foyer')
    # The two end walls and the 300 mm separation between sections.
    for x in (-p.span/2,p.span/2):
        y0=-p.depth if p.five else (-1.05 if x<0 else -10.05)
        if p.five and x<0:continue
        l.block(x,(p.depth+y0)/2,.223,p.depth-y0,z,t,'light')
        l.block(x,(p.depth+y0)/2,.237,p.depth-y0,z-.156,z+.042,'pewter')
        for y in (y0+.225,p.depth-.225):
            l.block(x+(.12 if x>0 else -.12),y,.138,.29,z-.16,t,'creambrick')
    if p.five:
        for s in (-1,1):
            l.block(-36.25,5.565*s,.242,4.795,z,t,'ivory')
            l.block(-37.017,3.119*s,1.705,.156,z,t,'ivory')
        u=shift(l,-37.813,0,pi/2)
        panel(u,-3.19,3.19,0,z,t,'ivory',[(0,5.752,z+.599,t-.291)])
        craft.sash(u,0,0,z+.563,5.813,t-z-.824,5,2,pane='sheetglass')
    else:
        # There is no second row of rooms beyond the western stair on
        # the sheet. The north arrow points down: this is the eastern end.
        l.block(-23.55,-1.068,21.61,.223,z-.22,z+.132,'pewter')
        rail(l,(-34.31,-1.07,z+.13),(-12.58,-1.07,z+.13),1.,pitch=1.195,light=True)
        for x in (-32.55,-25.35,-18.15):
            l.block(x,-1.118,.38,.304,z-.168,t,'ivory')
    gap=p.end(p.joint)-.15
    l.block(gap,(p.depth+1.05)/2,.29,p.depth-1.05,z,t,'alcove')
    if p.five:
        l.block(gap,-(p.depth+1.05)/2,.29,p.depth-1.05,z,t,'alcove')
    l.block(gap,0,.15,2.09,z,z+.006,'pewter')
    # A pair of narrow stone borders identify the continuous corridor.
    for s in (-1,1):l.block(0,.807*s,p.span-.254,.054,z,z+.005,'linoleum')


def stairs(l,p,n,z,t):
    s=p.side
    w,d=p.well
    for x in p.stairs:
        e=shift(l,x,0,0 if p.five else pi)
        end=7.95 if p.five else 10.05
        for side in (-1,1):
            u=side*(p.width/2-.069)
            e.block(u,(end+1.047)/2,.138,end-1.047,z,t,'roomwall')
        if not p.five and n==1:
            low=z-.60
            panel(e,-p.width/2,p.width/2,end,low,t,'ivory',[(0,2.663,low,low+2.62)],.242)
            passage(shift(e,0,end,pi),0,0,low,2.663,2.334,.24,leaf=None)
            craft.sash(e,0,end,low+2.29,2.664,.377,3,1,pane='sheetglass')
            for b in (-1,1):
                e.block(b*1.163,end-.358,.079,.741,low,low+2.19,'acwhite')
                e.block(b*1.163,end-.358,.08,.572,low+.525,low+2.075,'sheetglass')
                e.block(b*1.729,6.881,.161,6.366,low-.094,z,'base')
            e.block(0,end+.304,3.469,.668,-.493,low,'stone')
            flight(shift(e,0,end+1.364,pi),0,0,0,3.43,.741,low,2,'stone',sides=(),full=True)
            # Head toward the corridor under the returning run. Leave
            # the opposite side under the ascending run closed.
            flight(shift(e,w/4,5.202,pi),0,0,low,w/2-.16,1.282,.60,4,'stone',sides=(),full=True)
            e.block(-w/4,4.962,w/2-.03,2.164,low-.171,z+.321,'ivory')
            e.block(0,4.558,.109,1.316,low-.126,z+.171,'stone')
        else:
            panel(e,-p.width/2,p.width/2,end,z,t,'ivory',[(0,2.256,z+.532,t-.305)],.242)
            craft.sash(e,0,end,z+.493,2.304,t-z-.751,3,2,trim='acwhite',pane='sheetglass')
            e.block(0,end+.122,2.665,.416,z+.44,z+.532,'pewter')
            e.block(0,end+.11,p.width,.243,z-.154,z+.014,'ivory')
        if n<p.levels:turn_stair(e,0,2.68,z,p.rise,w,d,swap=p.five)
        if n==1 and p.five:
            # Four descending steps to the lower recess annotated -0.700.
            flight(shift(e,-w/4,4.042,pi),0,0,z-.70,w/2-.16,1.362,.70,4,'stone',sides=(),full=True)
            e.block(-.008,3.361,.098,1.362,z-.76,z+.035,'stone')
            rail(e,(.019,4.034,z-.69),(.019,6.343,z-.69),1.012,light=True)
        if n==p.levels:
            rail(e,(s*w/2,2.693,z),(s*.064,2.693,z),1.02,light=True)
        # Keep the stair window open to the half-landing across the
        # shallow reveal beyond the well. Guard the top-storey return.
        if n==p.levels:
            rail(e,(-w/2,2.68+d+.085,z),(w/2,2.68+d+.085,z),light=True)


def regular(l,p,n,z,t):
    ref=room(l,n,'四人寝室与阳台',refs=REFS,evidence=BASIS,notes=NOTE)
    with ref as f:
        bedrooms=list(p.bays(n))
        f.m.props.update(room_count=len(bedrooms),illustrated_beds=4*len(bedrooms))
        for k,side in bedrooms:
            a=0 if side==1 else pi
            door=p.axis(k)+side*(1 if k%2==0 else -1)*.238*p.width
            f.block(door,side*1.05,.984,.228,z,z+.006,'paver')
            item(f,'dormbay',p.axis(k),0,z,a,variant=(p.number,1 if k%2==0 else -1))
            item(f,'loftbeds',p.axis(k),0,z,a,variant=(p.number,(k+side+n)%3))
    with room(l,n,'顶棚、过廊梁及灯带',refs=REFS,ceiling=True,notes=NOTE) as c:
        solid(c,geometry(p)[0].difference(geometry(p)[2]),t-.054,t,'ceiltile')
        for k in range(19):
            x=p.axis(k)
            if k%2==0:
                c.block(x,0,1.16,.243,t-.134,t-.071,'pewter')
                c.block(x,0,1.072,.216,t-.15,t-.127,'striplight')
            if k%3==0:c.block(x,0,.217,2.096,t-.212,t-.047,'roomwall')
        for k,s in bedrooms:
            c.block(p.axis(k),s*5.18,.279,1.274,t-.158,t-.048,'pewter')
            c.block(p.axis(k),s*5.18,.246,1.223,t-.172,t-.153,'striplight')


def utility(l,p,n,z,t):
    # The public bathroom is in the same bay as the laundry in Five.
    x=p.axis(4 if p.five else 6)
    w=p.width
    q=shift(l,x,0,0 if p.five else pi)
    end=7.95 if p.five else 6.17
    for s in (-1,1):
        q.block(s*(w/2-.069),(end+1.05)/2,.13,end-1.05,z,t,'roomwall')
    panel(q,-w/2,w/2,1.05,z,t,'roomwall',[(.279,1.19,z,z+2.307)])
    passage(q,.279,1.05,z,1.19,2.307,leaf=None)
    panel(q,-w/2,w/2,end,z,t,'ivory',[(0,2.404,z+1.543,z+2.616)])
    craft.sash(q,0,end,z+1.529,2.455,1.117,3,1,pane='iceglass')
    q.block(0,(end+1.07)/2,w-.276,end-1.12,z,z+.017,'paver')
    if p.five:
        panel(q,-w/2,w/2,4.58,z,t,'roomwall',[(0,.977,z,z+2.197)])
        laundry(q,z)
    for j in range(3):
        y=end-1.121
        u=(j-1)*1.061
        q.block(u,y,.859,.836,z+.022,z+.071,'milk')
        q.block(u-.497,y,.047,1.54,z+.162,z+2.061,'aqua')
        pipe(q,[(u,end-.205,z+.854),(u,end-.205,z+2.274),(u,end-.593,z+2.274)],.026,'galv')
        q.block(u,end-.634,.16,.144,z+2.207,z+2.28,'acwhite')
    if not p.five and n==1:
        q=shift(l,p.axis(8),0,pi)
        panel(q,-1.8,1.8,1.05,z,t,'roomwall',[(.182,1.286,z,z+2.315)])
        q.block(0,7.59,3.58,.195,z,t,'creambrick')
        for s in (-1,1):q.block(s*1.742,4.31,.123,6.51,z,t,'roomwall')
        laundry(q,z)


def laundry(q,z):
    for j in range(3):
        y=1.827+j*.799
        q.block(-1.252,y,.714,.705,z+.018,z+.906,'acwhite')
        q.block(-.891,y,.038,.588,z+.692,z+.845,'fabricgrey')
        q.block(-.866,y-.145,.043,.176,z+.733,z+.798,'nightglass')
        for x,r,mat in ((-.853,.246,'pewter'),(-.808,.18,'nightglass')):
            pipe(q,[(x-.05,y,z+.398),(x,y,z+.398)],r,mat,16)
    q.block(1.346,2.643,.557,2.64,z+.018,z+.842,'paver')
    for y in (1.965,2.738,3.511):
        q.block(1.341,y,.39,.556,z+.842,z+.861,'milk')
        pipe(q,[(1.513,y,z+.82),(1.513,y,z+1.089),(1.348,y,z+1.089)],.019,'galv')


def hall(l,p,n,z,t):
    mid=-13.45 if p.five else 27.15
    a=shift(l,mid,0)
    width=7.60 if p.five else 7.20
    front=-11.75 if p.five else -7.65
    w=width/2
    top=z-(.30 if p.five else .47)
    face='light' if p.five else 'ivory'
    if n==1:
        # Short internal flight up from the sunken foyer. The ground
        # slab stops at this opening, and resumes at the corridor level.
        a.block(0,-3.162,width,.08,top-.15,z-.021,'stone')
        flight(a,0,-4.132,top,width-.31,.994,z-top,2 if p.five else 3,'stone',sides=(),full=True)
        for side in (-1,1):
            if side<0 and not p.five:continue
            b=shift(a,side*w,-5.584,pi/2)
            panel(b,front+5.584,3.16,0,top,t,'roomwall',
                  [(.474,1.04,z,z+2.243),(-.844,1.344,z+1.053,z+2.206)])
            passage(b,.474,0,z,1.04,2.243,leaf='timber',opened=False)
            craft.sash(b,-.844,0,z+1.05,1.352,1.171,2,1,pane='sheetglass')
        if not p.five:a.block(-w,-4.313,.14,6.44,top,t,'roomwall')
        # Wide sliding glazed entrance with the centre open.
        opening=5.821 if p.five else 5.364
        panel(a,-w,w,front,top,t,face,[(0,opening,top,top+2.739)],depth=.241)
        craft.sash(a,0,front,top+2.264,opening+.023,.49,6,1,pane='sheetglass')
        for side in (-1,1):
            craft.sash(a,side*opening*.334,front,top,opening*.337,2.326,2,1,pane='sheetglass')
            a.block(side*opening/6,front,.102,.184,top,top+2.307,'inox')
            a.block(side*opening*.232,front+.318,.108,.074,top+.81,top+1.249,'inox')
            a.block(side*(w-.287),front+.302,.388,.392,top,t,'paver')
        apron=.898 if p.five else 2.248
        a.block(0,front-apron/2,width+.227,apron+.036,-.59,top,'paver')
        flight(a,0,front-apron-1.19,0,width+.262,1.19,top,3,'paver',sides=(),full=True)
        a.block(0,front-.894,width+1.692,2.153,top+2.83,top+3.035,'pewter')
        a.block(0,front-1.983,width+1.707,.144,top+2.875,top+3.084,'ivory')
        for x in (-2.54,2.54):
            a.block(x,front-.96,.246,.698,top+2.79,top+2.831,'striplight')
        # Duty window and a return counter. No occupants or personal items.
        a.block(w+1.19,-5.738,1.827,1.976,z,z+.826,'bookcase')
        a.block(w+1.19,-5.738,1.956,2.082,z+.801,z+.877,'paleoak')
        a.block(w+1.398,-5.54,.084,.865,z+.893,z+1.364,'graphite')
        a.block(w+1.131,-3.14,1.431,.764,z,z+1.2,'linen')
    else:
        # The activity rooms open to the interior corridor. Two small
        # seating groups fit beneath the alternating high windows.
        reach=2*w if p.five else 1.5*w
        left=-reach if p.five else -w
        right=reach
        panel(a,left,right,-1.09,z,t,'roomwall',[(0,2.495,z,z+2.418),
              (-2.161,1.196,z+.942,z+2.391),(2.161,1.196,z+.942,z+2.391)])
        passage(a,0,-1.09,z,2.495,2.418,leaf=None)
        for u in (-2.161,2.161):
            craft.sash(a,u,-1.09,z+.91,1.268,1.517,2,1,pane='sheetglass')
        sill=1.104 if not p.five and n==2 else .812
        panel(a,-w,w,front,z,t,face,[(0,4.687,z+sill,z+2.522)],depth=.218)
        craft.sash(a,0,front,z+sill-.018,4.706,2.566-sill,4,2,pane='sheetglass')
        if not p.five and n==2:a.block(0,front-.142,width,.093,z+.1,z+1.1,'terra')
        for j in (-1,1):
            x=j*2.39
            a.block(x,-4.616,1.292,2.101,z+.754,z+.825,'laminate')
            for u in (-.573,.573):
                a.block(x+u,-4.616,.093,1.946,z,z+.754,'timber')
            for y in (-5.157,-4.117):
                for u in (-1.072,1.072):
                    a.block(x+u,y,.468,.48,z,z+.434,'aqua')
                    a.block(x+u*1.225,y,.068,.48,z+.373,z+.852,'fabric')
        a.block(0,front+.667,3.66,.685,z,z+.455,'foyer')
        for i in range(4):a.block((i-1.5)*.862,front+.408,.834,.137,z+.456,z+.883,'linen')
    # Vertical strips flank the entry in both sets of elevations.
    for side in (-1,1):
        if side==-1 and not p.five:continue
        x=side*(w+p.width*.5)
        a.block(x,front+.112,p.width,.239,z-.153,z+.477,face)
        panel(a,x-p.width/2,x+p.width/2,front+.112,z+.477,t,face,[(x,1.017,z+.489,t-.139)],.239)
        craft.sash(a,x,front+.112,z+.462,1.078,t-z-.56,1,3,pane='iceglass')
        y=-1.101
        if n==1:
            panel(a,x-p.width/2,x+p.width/2,y,z,t,'roomwall',[(x,1.067,z,z+2.236)])
            passage(a,x,y,z,1.067,2.236,leaf='walnut',opened=False)
        a.block(x+side*(p.width/2-.096),(y+front)/2,.162,y-front,z,t,face)
    if not p.five:
        # Return beyond the end of the activity room, visible on the
        # northern elevation beside the eastern stair.
        a.block(-w,-4.363,.159,6.54,z,t,'roomwall')
        a.block(w+p.width*.5,-9.99,p.width,.212,z-.184,t,face)
        a.block(w,-8.76,.147,2.443,z,t,face)


def roof(l,p,body):
    z=p.elevation(p.levels+1)
    deck=z if p.five else z+.9
    cover=p.shell().union(body).buffer(.105,join_style=2)
    solid(l,cover,z-.166,deck+.054,'base','slate')
    kerb=cover.difference(cover.buffer(-.178,join_style=2))
    if p.five:
        solid(l,kerb,deck+.045,deck+.61,'light','pewter')
    else:
        band=cover.buffer(.037,join_style=2).difference(cover.buffer(-.091,join_style=2))
        solid(l,band,deck-.29,deck+.41,'terra','coping')
        solid(l,kerb,deck+.052,deck+.39,'terra')
    for side in (-1,1):
        if p.five:
            l.block(side*22.64,0,26.61,.189,deck+.052,deck+.122,'zinc')
        else:
            l.block(side*16.77,4.82,33.35,.182,deck+.05,deck+.192,'zinc')
    if p.five:
        # Flat roof and raised centre, with the small triangular crest.
        x=-13.45
        l.block(x,-8.248,14.741,6.818,z+.033,z+1.71,'creambrick')
        l.block(x,-8.248,15.078,7.124,z+1.661,z+1.746,'pewter')
        shape=Polygon([(-3.972,z+1.677),(0,z+3.6),(3.972,z+1.677)])
        craft.wall(shift(l,x,0),shape,-11.895,-9.337,'ivory')
        for s in (-1,1):
            l.beam((x,-11.89,z+3.595),(x+s*3.985,-11.89,z+1.681),.137,'pewter')
    else:
        for x,w in [(-7.05,3.89),(21.75,3.73),(32.55,3.715)]:
            l.block(x,-8.96,w,2.207,deck+.024,deck+1.411,'ivory')
    for x in p.stairs:
        l.block(x,p.side*5.637,1.243,1.365,deck+.024,deck+.314,'pewter')
        l.block(x,p.side*5.637,1.091,1.211,deck+.31,deck+.346,'iceglass')


def build(m,e):
    p=PLANS[e.i]
    l=Local(m,*p.origin,radians(p.angle))
    body,lobby,_=geometry(p)
    solid(l,body,-2.527,-.127,'base')
    plate=body.difference(lobby)
    plate=plate.difference(lowered(p))
    solid(l,plate,-.133,p.plinth-.151,'base')
    roof(l,p,body)
    for n in range(1,p.levels+1):
        z=p.elevation(n)
        t=p.elevation(n+1)-.156
        with room(l,n,'走廊、楼板与山墙',refs=REFS,evidence=BASIS,notes=NOTE) as a:
            slabs(a,p,n,z,t)
        with room(l,n,'双跑楼梯与休息平台',refs=REFS,evidence=BASIS,notes=NOTE) as a:
            stairs(a,p,n,z,t)
        with room(l,n,'门厅、值班室及入口踏步' if n==1 else '活动室',
                  refs=REFS,evidence=BASIS,notes=NOTE) as a:
            hall(a,p,n,z,t)
        with room(l,n,'公共浴室与洗衣房' if n==1 or p.five else '公共浴室',
                  refs=REFS,evidence=BASIS,notes=NOTE) as a:
            utility(a,p,n,z,t)
        regular(l,p,n,z,t)
