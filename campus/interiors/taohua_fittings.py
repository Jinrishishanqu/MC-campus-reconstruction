"""Reusable millwork for TCCAD. Each module faces outward from the hall."""
from math import pi
import craft
from .core import LIBRARY,panel,passage,pipe,shift
from .dorm_fittings import loft
from .taohua_plan import P

H=3.144


def beds(l,variant):
    """The 2 m bed symbol repeats at a 2.10 m pitch along each wall."""
    count,colour=variant
    for side in ([1] if count==2 else [-1,1]):
        for i in range(2 if count==2 else count//2):
            q=shift(l,side*1.216,3.82+i*2.1,0 if side<0 else pi)
            loft(q,(colour+2*i+int(side>0))%4)


def basin(l,x,y):
    l.block(x,y,.50,.83,.072,.786,'foyer')
    l.block(x,y,.554,.863,.766,.814,'ivory')
    l.block(x,y,.403,.60,.812,.846,'milk')
    l.block(x,y,.335,.524,.843,.849,'paver')
    for u in (-1,1):
        l.block(x+.215*u,y,.04,.858,.808,.865,'milk')
    pipe(l,[(x+.182,y,.849),(x+.182,y,1.003),(x+.031,y,1.003),
            (x+.031,y,.957)],.015,'inox',6)
    l.block(x+.254,y,.054,.78,1.073,1.947,'pewter')
    l.block(x+.221,y,.026,.694,1.111,1.913,'iceglass')
    l.block(x+.201,y,.116,.76,1.948,2.011,'acwhite')


def wet_room(l,hand):
    """WC, separate wash space and a high light onto the gallery."""
    h=-hand
    # Local Y runs from the corridor to the beds.
    l.block(h*.968,1.352,1.428,2.464,-.057,-.046,'paver')
    l.block(h*.969,2.70,1.434,.24,-.052,H,'roomwall')
    l.block(h*.96,1.26,1.445,.12,-.05,.372,'wall')
    l.block(h*1.486,1.26,.38,.12,.37,2.182,'iceglass')
    l.block(h*1.028,1.26,.558,.086,.37,2.18,'iceglass')
    l.block(h*.752,1.26,.036,.121,.37,2.226,'galv')
    l.block(h*1.101,1.26,1.16,.13,2.159,2.23,'galv')
    l.block(h*.951,.641,.54,.738,-.048,.016,'milk')
    l.block(h*.951,.64,.317,.557,.014,.024,'greychair')
    # Supply shelf, folded towel, shower bar and partition return.
    pipe(l,[(h*1.305,.208,.81),(h*1.305,.208,2.135),(h*1.305,.49,2.135)],.021,'inox',6)
    l.block(h*1.305,.488,.182,.216,2.096,2.14,'inox')
    for y in (.237,2.393):l.block(h*1.54,y,.241,.211,1.391,1.443,'inox')
    l.block(h*.902,2.524,.732,.056,1.693,1.742,'galv')
    l.block(h*.909,2.483,.382,.046,1.137,1.762,'linen')
    basin(shift(l,h*1.407,1.948,0 if h>0 else pi),0,0)
    # Openings to the two compartments. The high transom continues above.
    for y in (.182,1.25,2.47):
        l.block(h*.282,y,.081,.122,-.05,2.205,'pewter')
    for y in (.674,1.915):
        l.block(h*.277,y,.064,.888,2.128,2.179,'pewter')
        l.block(h*.287,y,.036,.872,2.17,2.653,'iceglass')
    l.block(h*.279,.669,.04,.862,.086,2.134,'iceglass')
    l.block(h*.224,1.004,.033,.04,.892,1.142,'inox')
    l.block(h*.256,1.215,.11,1.09,-.05,.06,'base')
    # Fitted storage opposite the basin.
    l.block(hand*1.399,1.357,.536,2.454,.051,2.279,'bookcase')
    for y in [.424,1.04,1.651,2.26]:
        l.block(hand*1.117,y,.038,.601,.117,2.202,'laminate')
        l.block(hand*1.083,y+.195,.043,.028,.88,1.172,'pewter')
    l.block(hand*1.39,1.35,.572,2.47,2.236,2.283,'oak')


def corridor_wall(l,door):
    h=1 if door>0 else -1
    x=-h*.967
    panel(l,-1.80,1.80,0,0,H,'roomwall',[(door,P['room_door'],0,2.433),
          (x,.9,1.713,2.614)],depth=P['thickness'])
    craft.sash(l,x,.014,1.708,.91,.911,2,1,trim='acwhite',pane='iceglass')
    passage(l,door,0,0,1.,2.145,.24,leaf=None)
    craft.sash(l,door,0,2.132,1,.312,2,1,trim='inkblue',pane='iceglass')
    for j in (-1,1):l.block(door+j*.47,-.151,.068,.031,0,2.168,'inkblue')
    l.block(door,-.151,.999,.033,2.118,2.173,'inkblue')
    # Hinge next to the locker, leave a full-height walkable opening.
    a=door+.401*h
    l.block(a,.555,.053,.824,.016,2.084,'inkblue')
    l.block(a+.028*h,.56,.012,.712,.167,1.51,'nightglass')
    l.block(a-.049*h,.865,.061,.166,.966,1.012,'brass')
    for j in (-1,1):
        l.block(door+j*1.12 if j==-h else 1.389*h,-.129,
                1.375 if j==-h else .565,.032,0,.13,'pewter')


def balcony(l,d,depth,hand):
    height=P['balcony_drop']
    if not depth:
        panel(l,-1.8,1.8,d,0,H,'ivory',[(0,1.8,.87,2.56)],depth=.24)
        craft.sash(l,0,d,.861,1.823,1.728,3,2,trim='galv',pane='dayglass')
        l.block(0,d+.139,1.97,.221,.821,.88,'pewter')
        return
    # Three-track sliding partition, with two leaves stacked at the sides.
    w=P['balcony_slider']
    panel(l,-1.68,1.68,d,0,H,'roomwall',[(0,w,0,2.575)],depth=.24)
    for x in (-1.16,1.16):l.block(x,d,.083,.146,-.029,2.407,'galv')
    craft.sash(l,0,d,2.201,w,.402,3,1,trim='acwhite',pane='iceglass')
    for s in (-1,1):
        craft.sash(l,s*.812,d-.051,.019,.771,2.192,1,1,trim='acwhite',pane='iceglass')
        l.block(s*.811,d-.05,.739,.092,.755,.806,'galv')
        l.block(s*.939,d-.204,.363,.192,.292,2.441,'linen')
        l.block(s*.429,d-.118,.034,.075,.982,1.231,'inox')
    l.block(0,d-.191,2.62,.05,2.455,2.504,'galv')
    l.block(0,d,w,.19,-.036,.014,'galv')
    far=d+depth
    # Short parapet, sill, four sliding panels, guard and drying rail.
    panel(l,-1.8,1.8,far,-.202,H,'ivory',
          [(0,P['balcony_window'],.862,2.678)],depth=.24)
    l.block(0,far+.113,2.894,.218,.798,.867,'pewter')
    l.block(0,far+.11,3.6,.113,-.187,.122,'tile')
    l.block(0,far+.123,3.6,.216,.099,.152,'pewter')
    craft.sash(l,0,far,2.23,2.718,.458,4,1,trim='acwhite',pane='iceglass')
    for j in range(4):
        x=(j-1.5)*.674
        craft.sash(l,x,far+.045*(1 if j%2 else -1),.845,.69,1.407,1,1,
                   trim='galv',pane='dayglass',profile=.038)
    for i in (-1,1):
        l.block(i*1.242,d+.665,.028,.032,2.169,H,'galv')
        l.block(i*1.003,far-.188,.04,.037,-height,1.125,'inox')
    l.block(0,d+.665,2.542,.033,2.137,2.175,'galv')
    for z in [.928,1.113]:l.block(0,far-.191,2.71,.041,z,z+.039,'inox')
    # Condenser shelf and grille in the indicated AC zone.
    x=hand*1.348
    l.block(x,far+.351,.892,.534,.03,.125,'base')
    l.block(x,far+.338,.805,.363,.146,.712,'acwhite')
    l.block(x,far+.533,.724,.044,.188,.665,'greychair')
    for i in range(7):l.block(x,far+.561,.742,.03,.204+i*.066,.227+i*.066,'acwhite')


def bay(l,variant):
    door,d,depth,duty=variant
    for s in (-1,1):
        if duty and s<0:
            panel(shift(l,-1.74,0,pi/2),0,d+depth,0,-.05,H,'roomwall',
                  [(5.633,2.047,.914,2.24)],depth=.12)
        else:l.block(1.74*s,(d+depth)/2,.12,d+depth,-.05,H,'roomwall')
        l.block(1.67*s,(d+2.7)/2,.033,d-2.7,0,.106,'alcove')
    # 600 mm tile joints behind the vestibule. All the repeated joins
    # share the same mesh even on the north-facing six-bed plan.
    for i in range(1,6):
        l.block(i*.60-1.80,(2.7+d)*.5,.006,d-2.70,0,.002,'foyer')
    for i in range(1,round((d-2.7)/.6)):
        l.block(0,2.7+i*.6,3.37,.006,0,.002,'foyer')
    corridor_wall(l,door)
    wet_room(l,1 if door>0 else -1)
    balcony(l,d,depth,1 if door>0 else -1)


def washer(l,variant):
    l.block(0,0,.602,.588,.013,.881,'acwhite')
    l.block(0,0,.617,.596,.853,.893,'milk')
    l.block(0,-.302,.548,.036,.694,.828,'fabricgrey')
    l.block(.102,-.327,.218,.02,.727,.794,'nightglass')
    for v,r,mat in [(-.312,.236,'pewter'),(-.344,.189,'nightglass'),(-.365,.138,'inkblue')]:
        pipe(l,[(0,v+.063,.391),(0,v,.391)],r,mat,20)
    for s in (-1,1):l.block(.187*s,0,.072,.393,0,.041,'graphite')


LIBRARY.update(tcroom=('桃花 C · 寝室、卫浴及窗墙',bay),
               tcbeds=('桃花 C · 上床下桌组合',beds),
               tcwasher=('洗衣房 · 滚筒机',washer))
