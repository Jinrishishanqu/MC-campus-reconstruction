"""Fourth floor based on the 2025 plan, finishes schedule and visualisations."""
from math import atan2,cos,pi,sin
from random import Random

import numpy as np
import shapely as sh
from shapely.affinity import rotate,translate
from shapely.geometry import box,Polygon

from fixtures import lathe,LIBRARY
from geometry import ring
from . import alumni_plan as p,alumni_roof as roof
from .assembly_hall import room_table
from .core import item,room,rail,solid,shift
from .museum_levels import edges,glass,shafts,span,wall

Z=p.FOURTH


def fence(l,k):
    w,step=p.P['rail_height'],p.P['rail_spacing']
    for x in np.arange(-1.045,1.052,step):
        l.block(x,0,.020,.020,.07,w-.036,'inox')
    l.block(-1.077,0,.045,.044,0,w,'inox')
    l.block(0,0,2.204,.043,.079,.117,'inox')
    l.block(0,0,2.204,.053,w-.067,w,'inox')


def bookcase(l,k):
    """A single bay, including a few tilted books and recessed lights."""
    rng=Random(16+k)
    l.block(0,0,1.832,.069,0,2.78,'bwalnut')
    for x in (-.901,0,.901):l.block(x,-.146,.051,.401,0,2.78,'bwood')
    l.block(0,-.165,1.805,.358,0,.496,'bwood')
    for j in range(7):
        t=.486+j*.367
        l.block(0,-.144,1.857,.429,t,t+.055,'bwood')
        if j==6:continue
        l.block(0,-.3,1.721,.065,t+.339,t+.362,'lampgold')
        for a in (-.862,.036):
            x=a
            n=0
            while x<a+.77:
                w=rng.uniform(.035,.082)
                h=rng.uniform(.17,.288)
                key=rng.choice(('bpanel','bsign','bslate','bdesk','bseat','bbronze','wallpanel'))
                l.block(x+w/2,-.173,w-.004,.218,t+.057,t+.057+h,key)
                if n%3==1:l.block(x+w/2,-.286,w-.009,.011,t+.117,t+.15,'bshine')
                x+=w
                n+=1
                if n>6 and rng.random()<.2:break


def station(l,k):
    l.block(0,0,1.485,.718,.704,.765,'bdesk')
    for x in (-.669,.669):
        l.block(x,0,.062,.655,0,.726,'bslate')
    l.block(-.439,0,.361,.619,.046,.685,'bpanel')
    for v in (.196,.393,.593):
        l.block(-.439,-.329,.122,.038,v,v+.034,'metal')
    l.block(.131,.106,.273,.167,.764,.793,'charcoal')
    l.block(.131,.137,.063,.068,.783,.969,'bslate')
    l.block(.131,.114,.611,.063,.877,1.232,'bchar')
    l.block(.131,.078,.572,.021,.902,1.205,'bboard')
    l.block(.131,-.152,.456,.157,.765,.796,'bslate')
    lathe(l,.132,-.773,[(0,.249),(.073,.236),(.085,.052),(.435,.054)],'bmetal')
    l.block(.132,-.773,.537,.479,.416,.485,'bchar')
    l.beam((.132,-.93,.455),(.132,-1.036,1.008),.514,'bslate',.092)


LIBRARY.update(alumnifence=('校友之家 · 拉丝钢栏段',fence),
               alumnicase=('校友之家 · 亮灯书架',bookcase),
               alumnistation=('校友之家 · 办公桌组',station))


def terrace(l):
    outer=p.FLOOR
    # The top of the screen is lower than the set-back walking level.
    slab=outer.difference(sh.union_all([*p.CORES,p.WELL,p.VOID]))
    solid(l,slab,17.114,p.DECK,'bshade','bdeck')
    floored=slab.intersection(p.OUTER.difference(p.COURT))
    solid(l,floored,p.DECK-.023,Z,'bpanel','btile')
    solid(l,ring(outer,.223),p.DECK-.034,p.P['coping'],'bceiling')
    # The two glass boxes near the western edge interrupt the new guard rail.
    runs=[((-32.1,-20.47),(-32.1,20.47)),((-25.75,24.1),(32.1,24.1)),
          ((-25.75,-24.1),(32.1,-24.1)),((32.1,-24.1),(32.1,24.1))]
    for a,b in runs:
        u,w=span(l,a,b)
        n=round(w/2.2)
        for i in range(n):item(u,'alumnifence',(i+.5)*w/n,0,p.DECK,scale=(w/n/2.2,1,1))
    for a,b in zip(list(p.WELL.exterior.coords),list(p.WELL.exterior.coords)[1:]):
        rail(l,(*a,p.DECK),(*b,p.DECK),1.226,finish='inox',light=True)
        u,w=span(l,a,b)
        u.block(w/2,0,w,.042,p.DECK+.151,p.DECK+1.169,'bclear')
    for hole in p.CORES:
        a,b,c,d=hole.bounds
        for y in (b,d):l.block((a+c)/2,y,c-a,.155,Z,Z+3.181,'bceiling')
        l.block(a,(b+d)/2,.167,d-b,Z,Z+3.222,'bceiling')
    edges(l,Z,4)
    shafts(l,4,Z,Z+3.229)


def divider(l,a,b,pos=None):
    # Keep the leaves inside the room along both cross corridors.
    if a[1]==b[1] and a[1] in (14.03,-15.92):
        a,b=b,a
        if pos is not None:pos=a[0]-b[0]-pos
    u,w=span(l,a,b)
    d=[] if pos is None else [(pos,1.176)]
    glass(l,a,b,Z,Z+2.934,d,1.064,key='bprivacy')
    # Slender, open Venetian blinds sit behind the reflective glass.
    for j in range(19):
        t=Z+.161+j*.119
        for x0,x1 in ([(0,pos-.59),(pos+.59,w)] if d else [(0,w)]):
            u.block((x0+x1)/2,.06,x1-x0,.045,t,t+.029,'bpanel')


def frames(l):
    for i,j,x,y in p.lights():
        # Groups of four supports around the glazed light boxes. Supports
        # buried in the stair or window jambs are represented by those walls.
        if i==1 and 0<j<4:continue
        for a,b in [(x+1.9,y),(x,y-1.9),(x-1.9,y),(x,y+1.9)]:
            q=sh.Point(a,b)
            if p.VOID.buffer(.15).contains(q) or p.COURT.buffer(.16).contains(q):continue
            if any(h.buffer(.19).contains(q) for h in p.CORES):continue
            if abs(abs(b)-15.9)<.15 and -6<a<21:continue
            lathe(l,a,b,[(Z,.175),(Z+.091,.175),(Z+.104,.15),(22.026,.15)],'bmetal',12)


def lounge(l):
    # Cultural corridor on the west. Horizontal sample cases with recessed
    # bases sit outside the wide clear strip around the central opening.
    for y in (-11.6,-5.6,.4,6.4,12.35):
        l.block(-22.21,y,2.36,1.32,Z,Z+.888,'bpanel')
        l.block(-22.21,y,2.47,1.44,Z+.883,Z+.952,'bsign')
        l.block(-22.21,y,2.35,1.26,Z+.95,Z+1.543,'bclear')
        for k in range(4):
            x=-23.06+.555*k
            lathe(l,x,y,[(Z+.948,.119),(Z+1.06,.131),(Z+1.13,.056),(Z+1.28,.093)],
                  'bbronze' if k%2 else 'bblue')
    for k in range(6):
        y=10.33-k*3.53
        u=shift(l,-24.263,y,pi/2)
        u.block(0,0,3.28,.226,Z,Z+2.94,'bwood')
        u.block(0,-.126,2.973,.069,Z+.652,Z+2.531,'bceiling')
        for x in (-1,0,1):u.block(x,-.192,.814,.078,Z+1.067,Z+2.241,'bboard' if k%2==0 else 'bwalnut')
        u.block(0,-.302,3.051,.426,Z+2.571,Z+2.678,'striplight')
    l.block(-17.64,-1.23,.624,6.15,Z,Z+.583,'bceiling')
    l.block(-17.64,-1.23,.68,6.21,Z+.579,Z+.636,'bwood')
    l.block(-17.14,-1.23,.15,6.22,Z+.561,Z+2.74,'bceiling')
    l.sign('校友之家',-17.229,-1.23,Z+1.922,.691,'bblue',turn=-pi/2,spacing=1.15)
    # Two washrooms on the ends of the western gallery.
    for s in (-1,1):
        v=shift(l,-22.1,s*17.96,s*pi/4)
        v.block(0,0,4.49,3.436,Z-.007,Z+.015,'bmarble')
        wall(v,(-2.244,-1.73),(2.244,-1.73),Z,Z+2.94,[(3.41,1.19,2.23)])
        for x in (-2.21,2.21):v.block(x,0,.154,3.456,Z,Z+2.956,'roomwall')
        for j in range(3):
            v.block(-1.47+j*.98,.521,.60,.91,Z,Z+.427,'ribs')
            v.block(-1.96+j*.98,.482,.056,1.88,Z+.109,Z+1.96,'bpanel')


def reading(l):
    # 69.2 m² blue carpet and 45.3 m² timber stepped seating in the bill.
    cx,cy=23.14,14.18
    local=shift(l,cx,cy,pi/4)
    w=9.38
    d=p.TOP['open_carpet']/w
    rect=translate(rotate(box(-w/2,-d/2,w/2,d/2),45),cx,cy).intersection(p.OUTER.buffer(-.121))
    solid(l,rect,Z-.008,Z+.008,'bcarpet')
    l.m.props['discussion_floor']=round(rect.area,2)
    for j in range(3):
        t=Z+.196*(j+1)
        y=.573+j*.853
        local.block(.141,y,7.076,.858,Z+.006,t,'bwood')
        local.block(.141,y,7.121,.871,t-.042,t+.018,'bdesk')
        for x in ([-2.864,-.531,2.321] if j==1 else [-2.39,-.643,1.682]):
            local.block(x,y,1.124,.643,t+.014,t+.166,'bblue')
    local.block(-3.76,-.525,1.393,4.42,Z+.012,Z+.28,'bwood')
    local.block(-3.76,-.525,1.393,4.42,Z+.279,Z+.424,'bblue')
    for x in (-2.67,-.86,.95,2.76):
        item(local,'alumnicase',x,3.35,Z+.015,variant=int((x+3)*2)%3)
    local.block(-4.46,-.053,.37,3.78,Z+.41,Z+2.98,'bwalnut')
    local.block(-4.261,-.053,.13,3.11,Z+.786,Z+2.713,'bpanel')
    local.sign('中南大学',-4.186,-.054,Z+1.94,.401,'bblue',turn=pi/2)
    local.sign('校友之家',-4.185,-.054,Z+1.22,.228,'bblue',turn=pi/2)
    # Upholstered cushions are lathed rather than painted onto the carpet.
    for x,y in [(-2.03,-1.142),(.016,-1.883),(1.774,-.912),(2.611,-2.693)]:
        lathe(local,x,y,[(Z+.013,.361),(Z+.156,.55),(Z+.376,.47),(Z+.496,.12)],'foyer',10)
    local.block(3.482,-1.468,.684,.392,Z,Z+.092,'bslate')
    local.block(3.482,-1.468,.073,.086,Z,Z+1.763,'inox')
    local.block(3.482,-1.467,.093,1.938,Z+.976,Z+2.146,'bchar')


def offices(l):
    # Straight inner lines along both corridors meet the saw-toothed skin.
    for s in (-1,1):
        for a,b in [(-5.36,1.33),(1.33,8.42),(8.42,15.46),(15.46,18.89 if s>0 else 21.14)]:
            divider(l,(a,15.92*s),(b,15.92*s),1.11)
        for x in (-5.36,1.33,8.42,15.46):
            l.block(x,17.42*s,.135,3.082,Z,Z+3.121,'bceiling')
    # A twelve-person conference room, another twelve-person salon and a tea room.
    room_table(l,18.48,-17.81,Z,4.635,p.TOP['conference'][1])
    l.block(18.52,-20.36,3.659,.194,Z,Z+3.12,'bblue')
    l.block(18.52,-20.203,3.071,.117,Z+.31,Z+2.816,'bdesk')
    l.block(18.52,-20.113,2.474,.109,Z+.89,Z+2.481,'bchar')
    l.sign('会议室',16.913,-15.832,Z+2.645,.199,'bblue',turn=pi)
    for s in (-1,1):
        divider(l,(-5.49,8.22*s),(-5.49,14.03*s),3.776)
        divider(l,(-5.49,14.03*s),(1.36,14.03*s),2.267)
    room_table(l,-2.12,11.86,Z,4.48,p.TOP['salon'][1])
    room_table(l,11.912,17.72,Z,2.677,p.TOP['tea'][1])
    divider(l,(16.97,-13.94),(20.84,-13.94),1.045)
    divider(l,(20.84,-13.94),(23.77,-11))
    # The northern partition turns at the corner of the reading wall.
    divider(l,(16.48,13.94),(20.85,9.57),1.075)
    for x,y,n,a in [(-3.06,18.065,2,0),(3.73,18.092,3,0),(-3,-17.94,2,pi),
                    (3.82,-18.03,3,pi),(11.05,-17.976,2,pi),(-3.06,-11.32,2,pi),
                    (17.89,-11.37,2,pi),(17.835,10.412,2,0)]:
        for j in range(n):item(l,'alumnistation',x+(j-(n-1)/2)*1.557,y,Z,a)
    for x,y in ((26.98,-16.05),(25.26,-13.08),(27.06,-9.47)):
        b=shift(l,x,y,-pi/4)
        item(b,'alumnistation',0,0,Z,pi/2)
        b.block(-.986,1.38,3.894,.165,Z,Z+3.017,'bwood')
    # East tea break zone, adjacent to the narrow courtyard windows.
    for y in (-4.77,-1.51,1.75,4.96):
        lathe(l,25.41,y,[(Z,.354),(Z+.046,.368),(Z+.089,.057),(Z+.719,.059),
                         (Z+.722,.691),(Z+.781,.691)],'bdesk',20)
        for s in (-1,1):
            item(l,'alumnichair',25.41,y+s*1.069,Z,0 if s>0 else pi,'meeting')
    l.block(27.37,0,.694,6.721,Z,Z+.86,'bwalnut')
    l.block(27.37,0,.722,6.74,Z+.854,Z+.944,'bsign')


def draw(base):
    with room(base,4,'校友之家、文创长廊、露台与环梯',evidence=p.BASIS,
              notes='按校友之家装修设计分区，部分隔断、展示柜及家具依据效果图推定。') as l:
        terrace(l)
        frames(l)
        lounge(l)
    with room(base,4,'阶梯讨论区、茶歇区与会议办公',evidence='四层平面、清单及材料手册') as l:
        reading(l)
        offices(l)
    with room(base,4,'灯槽与照明',ceiling=True,evidence='材料手册及灯具平面拟合') as l:
        for i,j,x,y in p.lights():
            if i==1 and 0<j<4:continue
            b=shift(l,x,y,pi/4)
            b.block(0,0,2.794,2.794,Z+3.172,Z+3.259,'bpanel')
            b.block(0,0,2.621,2.621,Z+3.153,Z+3.178,'striplight')
            # Suspended light box below the clerestory. The heights vary
            # with the roof rather than ending at the nominal ceiling.
            for u,v in ((1.88,0),(-1.88,0),(0,1.88),(0,-1.88)):
                t=roof.height(x+u,y+v)
                l.block(x+u,y+v,.166,.166,Z+3.16,t+.044,'bmetal')
    roof.draw(base)
