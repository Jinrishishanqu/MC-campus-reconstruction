"""The main arcades of teaching block D and its stepped lecture rooms."""
from math import pi, radians, degrees
import numpy as np
import shapely as sh
from shapely.geometry import Point,box

from fan import REFS,WINGS
from geometry import ring
from . import teaching_plan as tp, fan_plan as p, academic
from .core import (room,shift,item,LIBRARY,passage,turn_stair,stair_barrier,
                   flight,panel)
from .fan_plan import Z,UP,AXIS
from .teaching_rooms import direction, gallery_rail


def zone(l,n,name,ceiling=False):
    return room(l,n,name,refs=REFS,notes=p.NOTES,evidence='T46 交通与教室分区拟合',ceiling=ceiling)


def open_gate(l):
    passage(l,0,-.17,p.THRESHOLD,4.35,3.12,leaf='sash')


def glaze(l,w,plan,outer,h):
    """Perimeter, cut through for level entrances and radial bridges."""
    r0,r1=w.band(outer)
    skin=ring(plan.buffer(-.43,join_style=2),.134)
    holes=[]
    for up in (False,True):
        y=p.opening(w,outer,up)
        cuts=[box(w.end-1,y-1.76,w.end+1,y+1.76)]
        if up:
            r=r0+.49 if outer else r1-.49
            cuts.extend(Point(w.xy(t,r)).buffer(1.342) for t in w.crossovers())
            if not outer and w.sign>0:
                y=p.opening(w,False,True)
                cuts.append(box(91.,y-1.335,103.63,y+1.335))
        elif outer:
            cuts.append(Point(*p.outside(w)[:2]).buffer(2.23))
        holes.append(sh.union_all(cuts))
    screens=[skin.difference(cut) for cut in holes]
    layers=[(-.2,Z+.68,screens[0],'tile'),(Z+.68,UP-.36,screens[0],'sheetglass'),
            (UP-.36,UP,skin,'metal'),(UP,h-1.39,screens[1],'iceglass'),
            (h-1.39,h-.66,skin,'shadeglass')]
    for z,t,q,mat in layers:l.m.prism(q,z,t,mat)
    cuts=sh.union_all(holes)
    for edge in sh.get_parts(plan.buffer(-.49,join_style=2).boundary):
        for d in np.arange(0,edge.length,2.79):
            at=edge.interpolate(d)
            if cuts.distance(at)<.19:continue
            l.block(at.x,at.y,.118,.118,Z,h-.68,'metal')


def arcade_roof(l,j,y,d,h):
    # Stepped glazed clerestories join gallery canopies to the five taller bays.
    for i,x in enumerate(p.LANES):
        s=2*i-1
        bottom=min(h-2.32,8.77)
        side=AXIS+s*11.36
        l.block(x,y,6.85,d+.241,bottom,bottom+.287,'light')
        l.block(side,y,.157,d,bottom+.193,h-.59,'sheetglass')
        l.block(x+s*3.22,y,.18,d,min(7.41,bottom-.15),bottom+.12,'iceglass')
        for offset in np.arange(1.25-d/2,d/2,2.62):
            l.block(side,y+offset,.25,.118,bottom+.128,h-.5,'metal')
            l.block(x+s*3.22,y+offset,.274,.116,min(7.41,bottom-.15),bottom+.13,'metal')
        if j:
            edge=y+d/2
            prev,span,high=p.BAYS[j-1]
            gap=prev-span/2-edge
            if gap>.1:
                z=min(bottom,min(high-2.32,8.77))
                l.block(x,edge+gap/2,6.83,gap+.08,z-.095,z,'sheetglass')
                for dx in np.arange(-3.25,3.34,1.322):
                    l.block(x+dx,edge+gap/2,.137,gap+.03,z-.172,z+.048,'metal')
        for u in (-1,1):
            l.block(x,y+u*(d/2-.14),6.8,.23,bottom-.339,bottom+.078,'wall')
        if j==4:
            # Returns at the threshold of the south entrance.
            l.block(x+s*3.18,y,.316,d,Z,bottom+.046,'tile')
            for dy in np.arange(-d/2,d/2+.15,2.857):
                l.block(x,y+dy,.525,.571,Z-.28,bottom,'tile')
                l.block(x,y+dy,.705,.697,Z-.28,Z+.641,'base')
    if j==0:
        l.block(AXIS,y+d/2,22.41,.131,8.316,h-.567,'iceglass')
        for x in (43.44,80.36):
            l.block(x,-575.07,.527,.521,Z,8.83,'tile')
    if j==3:
        # The shorter galleries over the southern-most tier stop before the foyer.
        for s in (-1,1):
            l.block(AXIS+s*17.94,-651.83,.15,11.04,Z,6.919,'sheetglass')
            for dy in range(5):l.block(AXIS+s*17.94,-657+2.52*dy,.231,.16,Z,6.954,'metal')


def crossovers(l,w,guards):
    for theta in w.crossovers():
        a,b=w.middle-.69,w.outer+.69
        x,y=w.xy(theta,(a+b)/2)
        angle=radians(w.sign*theta)
        shift(l,x,y,angle).block(0,0,2.34,b-a,UP-.23,UP,'stone')
        at=shift(guards,x,y,angle)
        for s in (-1,1):
            gallery_rail(at,(s*1.09,(a-b)/2,UP),(s*1.09,(b-a)/2,UP),1.075,pitch=1.369)


def gallery_guards(l):
    for y in p.CROSSINGS:
        for d in (-1.6,1.6):
            gallery_rail(l,(50.55,y+d,UP),(73.25,y+d,UP))
    for x in p.LANES:
        gallery_rail(l,(x-3.10,-646.34,UP),(x+3.10,-646.34,UP))
    for a,b in [(50.55,73.25),(43.42,44.35),(79.45,80.49)]:
        gallery_rail(l,(a,-591.54,UP),(b,-591.54,UP))
    for a,b in p.gallery_edges():gallery_rail(l,a,b)
    for w in WINGS:
        x=p.reach(w)+w.sign*3.10
        for outer in (False,True):
            y=p.opening(w,outer,True)
            for d in (-1.827,1.827):
                gallery_rail(l,(x,y+d,UP),(w.end+.15*w.sign,y+d,UP))


def north_links(l):
    """C's level two crosses the garden on two separate enclosed walkways."""
    from schools import bridge
    for link in tp.links('CD'):
        bridge(l.m,link)
        x=link.x
        for y in (-562,-572):
            l.block(x,y,.67,.81,-.23,UP-.29,'wall')
            l.block(x,y,3.19,.941,UP-.57,UP-.26,'concrete')


def south_lobby(l):
    """Fit a continuous landing to the existing promenade and bridge."""
    x0,end,x1,a=p.FOYER.bounds
    b,z=p.RAMP_END,p.SOUTH_Z
    l.block(AXIS,(end+b)/2,x1-x0,b-end,Z-.27,z,'creamfloor')
    l.face([(x0,b,z),(x1,b,z),(x1,a,Z),(x0,a,Z)],'creamfloor')
    l.face([(x0,a,Z-.27),(x1,a,Z-.27),(x1,b,Z-.27),(x0,b,Z-.27)],'base')
    for x in (x0,x1):
        l.face([(x,a,Z-.27),(x,b,Z-.27),(x,b,z),(x,a,Z)],'base')
    # Continue the gallery paving lines to the top of the ramp. Keep
    # the central crossing clear of railings and the six pairs of leaves.
    for x in (50.93,72.87):
        l.beam((x,a,Z+.006),(x,b,z+.006),.129,'oak',.011)
        for y in np.linspace(a-.31,b+.24,6):
            h=p.slope(y)
            l.block(x,y,.061,.061,h,h+.951,'inox')
        for h in (.639,.934):
            l.beam((x,a-.31,p.slope(a-.31)+h),(x,b+.24,p.slope(b+.24)+h),.062,'inox')
    for x in p.SOUTH_BAYS:
        for y in (-661.91,-665.79,-669.67):
            l.block(x,y,2.76,.376,5.311,5.392,'pewter')
            l.block(x,y,2.68,.304,5.294,5.313,'striplight')


def axial_floor(l,upper):
    z=UP if upper else Z
    if upper:
        areas=[box(43.29,-591.63,80.59,-574.9),
               *(box(x-3.16,-646.42,x+3.16,-591.6) for x in p.LANES)]
        for y in p.CROSSINGS:areas.append(box(48.91,y-1.63,74.88,y+1.63))
        voids=sh.union_all([tp.stair(x,y) for x,y in tp.STAIRS['D']])
        shape=sh.union_all(areas).difference(voids)
    else:
        shape=box(43.29,p.RAMP_START,80.59,-574.9)
        south_lobby(l)
    l.m.prism(shape,z-.269,z,'base','creamfloor')
    # The uninterrupted ground-level promenades are the primary routes.
    for x in p.LANES:
        end=-646.21 if upper else p.RAMP_START
        for offset in (-1.88,1.88):
            l.block(x+offset,(end-577.)/2,.129,-577.-end,z+.002,z+.011,'oak')
        for y in np.arange(-580.,end,-4.32):
            h=z+3.413 if not upper else min(7.242,6.639 if y<-640 else 8.18)
            l.block(x,y,.572,2.32,h-.113,h,'pewter')
            l.block(x,y,.501,2.24,h-.134,h-.11,'striplight')
    for x,north,south in tp.CD:
        if upper:direction(shift(l,x,south-.86),'C','D',2,z,8.56)


def axial_walls(l):
    for x in (50.58,73.22):
        for y in (-577.32,-590.82,-598.1,-613.95,-620.56,-635.64,-640.76,-657.15):
            l.block(x,y,.627,.647,Z,8.46,'tile')
            l.block(x,y,.726,.769,Z,Z+.513,'base')
    for s,w in zip((-1,1),WINGS[::-1]):
        # Transparent side wall with separate openings to both rings at both levels.
        x=AXIS+s*18.45
        side=shift(l,x,0,pi/2)
        for h,t,up in ((Z,UP,False),(UP,7.67,True)):
            ys=[p.opening(w,j,up) for j in (False,True)]
            holes=[(y,3.88,h,h+3.17) for y in ys]
            end=-646.41 if up else -661.17
            panel(side,end,-575,0,h,t-.31,'sheetglass',holes)
            side.block((end-575)/2,0,-575-end,.26,t-.31,t,'metal')
            for y in np.arange(-576.39,end,-3.04):
                if min(abs(u-y) for u in ys)>2.04:
                    side.block(y,0,.162,.315,h,t,'sash')
        for y in (-612.25,-600.12,-631.83,-646.8):
            for i in range(4):
                l.block(x-s*.52,y+(i-1.5)*.69,.76,.646,Z,Z+.426,'oak')
        l.block(x-s*3.57,-660.89,6.953,.287,Z,5.84,'tile')
    for x in (AXIS-12.61,AXIS+12.61):
        l.block(x,-579.22,.69,.69,Z,8.51,'tile')
    # North screen is behind the C-D bridge heads when seen from C.
    panel(l,43.4,80.5,-575.,Z,8.36,'iceglass',
          [(x,3.88,UP,UP+3.69) for x,_,_ in tp.CD])
    for x in np.arange(49,76.08,3.2):
        l.block(x,-574.91,.159,.23,Z,10.72,'inox')
    for x in (52.09,57.08,59.48,64.12,66.14,71.58):
        l.block(x,-671.98,1.117,.29,Z,3.57,'tile')
    l.block(AXIS,-672,20.49,.339,5.98,6.18,'metal')
    for x in p.SOUTH_BAYS:
        l.block(x,-671.711,2.78,.088,3.87,4.51,'inkblue')
        b=shift(l,x,-671.65,pi)
        b.sign('出口',0,0,4.17,.424,'chalk',spacing=1.27)

def wing_floor(l,w,outer,upper):
    plan=w.outline(outer)
    r0,r1=w.band(outer)
    z=UP if upper else Z
    if upper:
        a,b=(r0,r0+4.781) if outer else (r1-4.78,r1)
        portion=w.shape(a,b).union(w.box(-abs(w.end-w.x),.03,a,b))
        plan=plan.intersection(portion)
        if not outer and w.sign>0:
            # Preserve the light well in the east roof. Span it at gallery level.
            y=p.opening(w,False,True)
            plan=plan.union(box(91.3,y-1.34,103.61,y+1.34))
        # Handrail to the teaching side and clear passages to the crossovers.
        for k in sh.get_parts(plan):
            if not hasattr(k,'exterior'):continue
            if k.area<12:continue
            for line in sh.get_parts(k.exterior.difference(
                    w.outline(outer).boundary.buffer(.011))):
                if line.length<.45:continue
                pts=np.asarray(line.coords)
                for p0,p1 in zip(pts,pts[1:]):
                    if np.linalg.norm(p1-p0)<.01:continue
                    l.beam((*p0,z+1.047),(*p1,z+1.047),.064,'iron')
                    l.beam((*p0,z+.534),(*p1,z+.534),.027,'sheetglass',.941)
                for d in np.arange(0,line.length,1.523):
                    pt=line.interpolate(d)
                    l.block(pt.x,pt.y,.052,.052,z,z+1.046,'sash')
    l.m.prism(plan,z-.245,z,'concrete','creamfloor')
    # The end of each radial corridor has its own short bridge to the main spine.
    y=p.opening(w,outer,upper)
    x=p.reach(w)
    a,b=sorted((w.end+.15*w.sign,x+w.sign*2.795))
    l.block((a+b)/2,y,b-a,3.716,z-.261,z,'creamfloor')
    for s in (-1,1):
        v=y+s*1.827
        if not upper:
            for u in (a+1.967,b-1.967):
                l.block(u,v,.273,.273,z,UP-.224 if outer else 4.15,'tile')
        if upper or not outer:
            l.block((a+b)/2,y+s*1.82,b-a,.107,z+3.084,z+3.297,'galv')
            if s==1:l.block((a+b)/2,y,b-a,3.58,z+3.127,z+3.182,'sheetglass')
    for u in np.arange(a+.53,b,.874):
        if upper or not outer:l.block(u,y,.086,3.691,z+3.17,z+3.268,'sash')
    r=p.lane(w,outer,upper)
    for theta in np.arange(2.,89.,degrees(4.8/r)):
        x,y=w.xy(theta,r)
        if plan.contains(Point(x,y)):
            b=shift(l,x,y,radians(w.sign*theta))
            h=6.76 if upper else 3.48
            b.block(0,0,1.575,.386,h-.132,h,'metal')
            b.block(0,0,1.457,.318,h-.151,h-.129,'striplight')
            if not outer:
                for s in (-1,1):
                    b.block(.62*s,0,.027,.027,h,10.52,'pewter')
    if outer and not upper:
        b=shift(l,*p.outside(w))
        b.block(0,.401,4.37,1.71,Z-.13,p.THRESHOLD,'stone')
        flight(shift(b,0,1.256+p.GATE_RUN,pi),0,0,Z,4.32,p.GATE_RUN,p.THRESHOLD-Z,
               p.GATE_STEPS,full=True)


def patios(l,w):
    # Open courts in T46. Keep the two clear promenades underneath the bridges.
    from fixtures import place
    from trees import plant
    a,b=w.middle-.14,w.outer+.14
    l.m.prism(w.shape(a,b).union(w.box(-abs(w.end-w.x),.03,a,b)),-.156,Z-.046,'paver')
    centre=(a+b)/2
    marks=[0]+w.crossovers()+[90.]
    for j,(t,u) in enumerate(zip(marks,marks[1:])):
        if radians(u-t)*centre<7.2:continue
        mid=(t+u)/2
        span=(u-t)*.315
        bed=w.shape(a+2.78,b-2.78,mid-span,mid+span)
        l.m.prism(bed,Z-.059,Z+.322,'stone','coping')
        l.m.prism(bed.buffer(-.23),Z+.322,Z+.359,'soil')
        if j%2 or w.sign<0:plant('XX',*w.xy(mid,centre),tp.BASE+Z+.359,2.26)
        for i in range(7):
            at=mid+span*(i-3)/4
            x,y=w.xy(at,a+4.31)
            place('XX','bamboo',(x,y,tp.BASE+Z+.359),i*2.39,
                  (.73,.73,1.52+.24*np.cos(i*4.)),i%3,'planting',parent_osm=l.m.props['parent_osm'])
            b0=shift(l,*w.xy(at,b-2.63),radians(w.sign*at))
            b0.block(0,0,.651,.64,Z+.321,Z+.381,'oak')
            b0.block(0,.021,.577,.184,Z-.043,Z+.331,'stone')


def upper_foyer(l):
    # Signs use block letters, not invented room numbers.
    for x,y in tp.STAIRS['D']:
        b=shift(l,x,y+.58,pi)
        for s in (-1,1):b.block(1.064*s,0,.058,.044,UP+3.,11.123,'metal')
        b.block(0,0,2.77,.187,UP+2.46,UP+3.15,'inkblue')
        b.sign('D',-.924,-.103,UP+2.781,.535,'lampgold')
        b.sign('1',-.515,-.103,UP+2.781,.533,'chalk')
        b.sign('阶梯教室',.436,-.103,UP+2.781,.321,'chalk',spacing=1.078)
    # Wall facing the staircase, seen on entering the upper hall.
    b=shift(l,AXIS,-597.42,pi)
    b.block(0,0,11.63,.24,5.89,9.951,'walnut')
    for x in np.arange(-5.732,5.831,.208):b.block(x,-.147,.138,.142,5.94,9.943,'wallpanel')
    b.block(0,-.243,10.232,.116,6.53,9.256,'inkblue')
    b.sign('综合教学楼',-1.32,-.311,8.212,.979,'milk',spacing=1.212)
    b.sign('D',2.531,-.311,8.213,1.188,'lampgold')
    b.sign('座',3.634,-.311,8.213,.954,'milk')
    b.sign('CENTRAL SOUTH UNIVERSITY',0.,-.311,7.153,.526,'chalk')
    for x in (-4.76,4.76):b.block(x,-.341,.048,.128,6.722,9.148,'brass')
    for x in (-3.74,0.,3.74):
        for y in (10.17,15.18,19.71):
            b.block(x,-y,.044,.044,8.451,11.119,'graphite')
            b.block(x,-y,.91,.91,8.21,8.519,'brass')
            b.block(x,-y,.848,.848,8.131,8.212,'boardlight')


def tier_pair(l,k):
    """Writing ledge, bag rack and two tip-up seats from a shared prototype."""
    mat,wood=[('denim','cabinetoak'),('seatback','oak'),('chalkboard','plantfibre')][k]
    for x in (-.631,0,.631):
        l.block(x,0,.083,.841,0,.041,'frameblack')
        l.beam((x,-.147,.016),(x,-.293,.628),.062,'graphite',.081)
        l.beam((x,.227,.021),(x,.327,.764),.057,'graphite',.08)
        l.block(x,-.117,.068,.467,.607,.655,'oak')
    for x in (-.36,.36):
        l.block(x,-.113,.548,.456,.413,.498,mat)
        l.beam((x,-.347,.458),(x,-.45,.981),.543,mat,.12)
        l.block(x,-.489,.331,.026,.754,.884,wood)
        l.block(x,-.503,.086,.015,.839,.861,'brass')
    l.block(0,.333,1.468,.397,.743,.803,wood)
    l.block(0,.487,1.437,.053,.392,.753,'oak')
    l.block(0,.483,1.397,.086,.501,.691,wood)
    for i in range(5):l.block(0,.235+i*.052,1.394,.013,.594,.607,'galv')
    l.block(0,.166,1.422,.015,.758,.787,'walnut')


LIBRARY['tierpair']=('阶梯教室双人翻板座与书写台',tier_pair)


def teaching_end(l,hall,style):
    front=shift(l,*hall.pose(0,.192))
    screen=min(5.62,hall.width-4.99)
    backing=screen+1.05
    front.block(0,-.039,backing,.219,Z+.12,5.458,'oak')
    for i in np.arange(-backing/2+.074,backing/2,.171):
        front.block(i,-.16,.126,.068,Z+.28,5.48,'wallpanel')
    front.block(0,-.182,backing,.089,5.284,5.412,'brass')
    front.block(0,-1.268,backing-.21,1.96,Z,Z+.146,'base')
    front.block(0,-1.238,backing-.15,2.11,Z+.144,Z+.19,'woodfloor')
    academic.lectern(front,1.45,-1.537,Z+.19)
    front.block(0,-.21,screen+.093,.156,1.051,3.43,'inox')
    for side in (-1,1):
        front.block(side*screen*.25,-.31,screen*.49,.069,1.119,3.364,'chalkboard')
        front.block(side*(screen*.5+.24),-.23,.118,.21,.994,4.68,'graphite')
        academic.speaker(front,side*(backing*.5-.241),-.372,4.026)
    for z in (1.032,2.176,3.391):front.block(0,-.39,screen+.099,.101,z,z+.042,'windowbar')
    front.block(0,-.41,screen+.15,.218,.994,1.045,'inox')
    front.block(0,-.49,screen*.93,.218,4.63,4.82,'metal')
    if style!=2:
        front.block(0,-.517,screen*.847,.041,2.134,4.629,'milk')
        front.block(0,-.518,screen*.88,.062,2.064,2.136,'graphite')
        front.sign('中南大学',0,-.554,3.616,.594,'inkblue',spacing=1.22)
        front.sign('CENTRAL SOUTH UNIVERSITY',0,-.554,2.972,.208,'inkblue')
        front.block(0,-.554,2.61,.013,3.16,3.183,'brass')
    else:
        for i in (-2,-1,0,1,2):
            front.block(i*.57,-.408,.347,.068,1.051,1.074,'milk')
    for x,y,a in hall.doors():
        b=shift(l,x,y,a+pi)
        passage(b,0,0,Z,1.86,2.63,leaf='oak')
        b.block(0,-.179,1.319,.126,2.972,3.329,'inkblue')
        b.sign('阶梯教室',0,-.256,3.148,.254,'milk',spacing=1.103)

def enclosure(l,hall):
    h=hall.height
    base=hall.shape(-.097,.097)
    openings=sh.union_all([Point(x,y).buffer(.946) for x,y,a in hall.doors()])
    bottom=base.difference(openings)
    # The inward curved teaching wall wraps the two entrances. Above eye
    # level, transoms face the upper gallery of the outer fan.
    l.m.prism(bottom,Z,Z+2.63,'roomwall')
    l.m.prism(base,Z+2.63,UP+.588,'roomwall')
    l.m.prism(base,UP+.588,min(h-.72,UP+1.93),'iceglass')
    l.m.prism(base,min(h-.72,UP+1.93),h,'roomwall')
    l.m.prism(hall.shape(hall.depth-.08,hall.depth+.08),Z,2.521,'wallpanel')
    rear=UP-.243 if hall.name[1]=='内' else h
    l.m.prism(hall.shape(hall.depth-.08,hall.depth+.08),2.521,rear-.32,'sheetglass')
    l.m.prism(hall.shape(hall.depth-.08,hall.depth+.08),rear-.32,rear,'wall')
    # Side walls follow the exact rays. Short acoustic fins and a change
    # of material above the tiered dado keep the large wall legible.
    limit=hall.depth-4.103 if hall.name[1]=='内' else hall.depth
    for s in (-1,1):
        a=hall.xyz(s*hall.half(0),0,(h+Z)/2)
        b=hall.xyz(s*hall.half(limit),limit,(h+Z)/2)
        l.beam(a,b,.128,'roomwall',h-Z)
        if limit<hall.depth:
            bottom=(UP-.24+Z)/2
            l.beam(hall.xyz(s*hall.half(limit),limit,bottom),
                   hall.xyz(s*hall.half(hall.depth),hall.depth,bottom),.128,'roomwall',UP-.24-Z)
        q=shift(l,*hall.pose(s*hall.half(0),0))
        for y in np.arange(1.1,limit-.495,1.19):
            q.block(-s*.084,-y,.123,1.136,3.02,5.482,'wallpanel')
            q.block(-s*.161,-y+.55,.043,.052,3.03,5.49,'oak')
        q.block(-s*.074,-hall.depth/2,.116,hall.depth,2.856,2.941,'walnut')
    for u in np.linspace(-hall.half(hall.depth),hall.half(hall.depth),
                         round(hall.half(hall.depth)*.94)+1):
        b=shift(l,*hall.pose(u,hall.depth))
        b.block(0,0,.129,.238,2.346,rear,'metal')


def tiers(l,hall,k):
    count=0
    for i in range(hall.count):
        d,z=hall.row(i)
        a=d-p.PITCH/2
        b=hall.depth if i==hall.count-1 else a+p.PITCH
        l.m.prism(hall.shape(a,b,.052),Z-.071,z,'stone','linoleum')
        l.m.prism(hall.shape(a+.015,a+.057,.196),z-.001,z+.005,'nonslip')
        for x,y,h,turn in hall.pairs(i):
            item(l,'tierpair',x,y,h,turn,k,positions=2,row=i+1,theatre=hall.name)
            count+=2
        for side in (-1,1):
            sidewall=shift(l,*hall.pose(side*(hall.half(d)-.157),d))
            sidewall.block(0,.06,.087,.978,z,z+.169,'oak')
            sidewall.block(-side*.045,.06,.028,.304,z+.045,z+.126,'boardlight')
    for side in (-1,1):
        a=hall.xyz(side*(hall.half(p.FRONT)-.146),p.FRONT,Z)
        last=hall.row(hall.count-1)
        b=hall.xyz(side*(hall.half(last[0])-.146),*last)
        l.beam((*a[:2],Z+.93),(*b[:2],b[2]+.93),.071,'walnut')
        for i in range(0,hall.count,3):
            d,z=hall.row(i)
            at=shift(l,*hall.pose(side*hall.half(d),d))
            at.block(-.109*side,0,.219,.039,z+.817,z+.87,'metal')
    l.m.props.update(seat_count=count,tier_rows=hall.count,theatre=hall.name)


def soffit(l,hall):
    h=min(6.94,hall.height-.172)
    # The rear edge of the inner rooms is underneath the access gallery.
    if hall.name[1]=='内':
        foot=hall.depth-4.01
        h=7.468
    else:foot=hall.depth-.116
    l.m.prism(hall.shape(.096,foot,.08),h,h+.106,'ceiltile')
    for d in np.linspace(1.05,foot-.69,max(3,round(foot/1.78))):
        width=hall.half(d)*2
        a,b=(hall.xyz(s*(width/2-.113),d,h-.083) for s in (-1,1))
        l.beam(a,b,.086,'metal',.187)
        n=max(3,round(width/3.29))
        for u in np.linspace(-width/2+1.56,width/2-1.56,n):
            r=shift(l,*hall.pose(u,d))
            r.block(0,0,1.753,.465,h-.331,h-.21,'pewter')
            r.block(0,0,1.681,.412,h-.351,h-.319,'striplight')
            for s in (-1,1):r.block(.614*s,0,.037,.046,h-.21,h,'inox')
    unit=shift(l,*hall.pose(0,min(5.74,foot-.32)))
    unit.block(0,0,.059,.059,4.448,h,'inox')
    academic.projector(unit,0,0,4.452)


def build(l):
    with zone(l,1,'首层双廊、正厅与楼梯') as ground:
        axial_floor(ground,False)
    with zone(l,2,'C 座连桥、上层回廊与栏杆') as gallery:
        axial_floor(gallery,True)
        upper_foyer(gallery)
        north_links(gallery)
        with zone(l,2,'纵廊、横廊与放射桥护栏') as guards:
            gallery_guards(guards)
            for w in WINGS:crossovers(gallery,w,guards)
    for n,z in enumerate((Z,UP),1):
        with zone(l,n,'折返梯与半层平台') as stairs:
            for x,y in tp.STAIRS['D']:
                if n==2:
                    stair_barrier(shift(stairs,x,y,pi),0,0,z,tp.STAIR_W,tp.DEPTH,top=True)
                else:
                    turn_stair(stairs,x,y,z,UP-z,tp.STAIR_W,tp.DEPTH,pi)
    with zone(l,1,'通高厅柱与玻璃幕墙') as walls:
        axial_walls(walls)
    for w in WINGS:
        with zone(l,1,w.label+'翼 · 内院与树池') as patio:
            patios(patio,w)
        for upper in (False,True):
            label='二层弧廊' if upper else '首层环道与入口内梯'
            with zone(l,1+int(upper),w.label+'翼 · '+label) as floor:
                for outer in (False,True):wing_floor(floor,w,outer,upper)
    for i,hall in enumerate(p.HALLS):
        style=(i//2)%3
        with zone(l,1,hall.name+' · 阶梯教室、讲台与弧排座席') as theatre:
            enclosure(theatre,hall)
            teaching_end(theatre,hall,style)
            tiers(theatre,hall,style)
        with zone(l,1,hall.name+' · 吸声顶与灯列',True) as roof:
            soffit(roof,hall)
