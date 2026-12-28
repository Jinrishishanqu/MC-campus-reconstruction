"""Geological Museum. CAD defines the setbacks, photographs define the sections."""
from math import pi
import numpy as np
import shapely as sh
from shapely.geometry import box
from geometry import PALETTE,ring
from . import earth_plan as p
from .core import room,shift,solid,item,rail,pipe,panel,passage
from .earth_parts import line,curtain,guard,joints,stone,narrow
from .earth_furnish import rostrum
from .museum_levels import wall

Z,F=p.GALLERY
H=Z+p.P['east_height']
CASE='GEO-HALL / GEO-MUS / GMLIT'
FRONT='GEO-HALL / GEOVIS-01 / GEONEWS-01 / GMUSE1-01 / XDCAD'
ATRIUM='GEO-HALL / GMUSE1-02 / GSTE / GEONEWS-04 / GEONEWS-07 / GMO4-02'
PALETTE.update(gallerywhite='ece6d5',galblue='69a1b5',galleryedge='cac6b7',
    specimenwall='323d41',galgold='d3aa59',orehall='135648',museumled='f6ce95',
    darkfloor='59545a',gallerytile='ede7d9',fossilslate='504d49')


def east(l,n,b,t):
    """Front exterior in local +X. The glazed screen returns 2.18 m behind the stone."""
    k=shift(l,92.379,0,pi/2)
    for a,c in [(43.7,55.7),(72.9,86.7)]:
        if n==1:
            curtain(k,a,c,0,b,b+2.855,round((c-a)/1.41),1,color='reflect')
            start=b+2.855
        else:start=b
        stone(k,a,c,0,start,t)
    # Two dark reveals. Capping the outer portal would otherwise block the view up.
    for y,s in ((55.7,1),(72.9,-1)):
        stone(l,90.314,92.51,y,b,t,s)
    h=t if n==1 else t-1.183
    curtain(k,55.87,72.73,2.034,b,h,10,2,door=(64.3,3.363,2.764) if n==1 else None,
            color='earthclear',profile=.097)
    if n==2:
        k.block(64.3,1.033,17.18,1.988,h,h+.165,'lapjoint')
        k.block(64.3,2.029,16.93,.138,b-.273,b+.096,'lapjoint')
        stone(k,55.7,72.9,0,h,H)
        k.sign('地质博物馆',47.158,-.247,H-3.063,.967,'galgold',
               vertical=True,spacing=1.066,relief=.052)
        k.sign('中南大学',45.856,-.227,H-4.055,.319,'galgold',
               vertical=True,spacing=1.19,relief=.047)
    else:
        k.block(64.3,1.793,14.4,.565,b+2.711,b+2.856,'grate')
        # The three CAD projections are preserved as shallow edge features.
        # Do not infer three additional entrances from their outlines.
        for a,c,u,v in p.P['front_marks']:
            l.block((a+u)/2,(c+v)/2,u-a,v-c,b-.761,b-.352,'granito')
        l.block(91.497,64.3,2.767,16.816,b-.379,b,'limestonegrey')
        for j in range(3):
            x=93.036+.312*j
            h=b-.092*(j+1)
            l.block(x,64.3,.313,16.823,b-.548,h,'limestonegrey')
            l.block(x+.096,64.3,.057,16.709,h-.003,h+.004,'nonslip')
        for y in (56.116,72.49):
            l.block(92.3,y,3.81,.39,b-.595,b+.294,'granito')
            l.block(92.3,y,3.87,.45,b+.291,b+.34,'graphite')
    # Westward diagonal stone return joins the north entrance.
    k,w=line(l,(66.,86.7),(56.166,72.6))
    stone(k,0,w,0,b,t)
    if n==1:
        narrow(l,66.,92.4,86.518,b,t,10,'limestonegrey',1)
    else:stone(l,66.,92.4,86.52,b,t,side=1)
    # West of the atrium, the red wing is responsible for the common wall.
    k=shift(l,52.984,0,pi/2)
    narrow(k,43.7,53.436,0,b,t,4,'limestonegrey',1)
    narrow(l,52.94,82.52,43.89,b,t,11,'limestonegrey',-1)
    if n==2:
        stone(l,82.5,92.5,43.823,b,t)
    else:
        curtain(l,82.5,92.36,43.871,b,t,7,2,door=(87.21,3.085,2.873))
        for x,s in ((82.684,1),(92.313,-1)):
            k=shift(l,x,0,pi/2)
            narrow(k,20.832,43.77,0,b,t,8,'limestonegrey',s)
            k.block(32.219,0,22.8,.407,b-.33,b+.153,'granito')
        # The long return changes from the main gallery to the lower south datum.
        for j in range(4):
            l.block(89.437,21.023+j*.318,2.79,.328,0,(j+1)*.15,'gallerytile')
        l.block(89.437,22.794,2.79,1.471,.224,b,'gallerytile')
        for sign in (-1,1):
            rail(l,(89.437+sign*1.393,20.993,.104),(89.437+sign*1.393,22.15,.617))


def rooftop(l):
    a=sh.union(p.EAST,box(90.3,55.64,92.5,72.97))
    solid(l,a.difference(p.WELL),H-.42,H-.31,'gallerywhite','roof')
    solid(l,ring(a,.247),H-.321,H,'lapjoint')
    solid(l,p.LOW,F-.14,F+.123,'limestonegrey','roof')
    solid(l,ring(p.LOW,.23),F+.119,F+.331,'framegrey')
    # Shallow hipped skylight. The glass in GMUSE1 has uninterrupted metal ribs.
    x,y,u,v=p.WELL.bounds
    solid(l,ring(p.WELL,.316),H-.692,H+.25,'gallerywhite')
    for i in range(9):
        a=x+.212+i*(u-x-.424)/8
        for c,d in ((y+.196,1),(v-.196,-1)):
            q=(a,c,H+.198)
            w=(a,(y+v)*.5,H+.766)
            l.beam(q,w,.114,'framegrey',.173)
            if i==8:continue
            step=(u-x-.424)/8
            l.face([q,w,(a+step,w[1],w[2]),(a+step,c,q[2])],'earthclear')
    for j in range(13):
        b=y+.207+(v-y-.414)*j/12
        z=H+.191+.572*(1-abs(1-j/6))
        l.block((x+u)/2,b,u-x-.29,.082,z-.08,z+.04,'lapjoint')


def stairs(l):
    x,y,w,run=p.ESCALIER
    for j in range(p.STEPS):
        v=p.BOTTOM-(j+.5)*p.RUN-(p.HALT if j>=7 else 0.)
        top=Z+(j+1)*p.RISE
        l.block(x,v,w,p.RUN+.009,top-.39,top,'gallerywhite')
        for off in (.109,.074):
            l.block(x,v+off,w-.079,.017,top-.003,top+.005,'framegrey')
    mid=Z+7*p.RISE
    l.block(x,(p.LOWER_Y+p.UPPER_Y)/2,w,p.HALT+.009,mid-.339,mid,'gallerywhite')
    # A pair of straight inclined cheek walls and their glass guards.
    for side in (-1,1):
        u=x+side*(w/2-.061)
        for a,b,z,t in [(p.BOTTOM,p.LOWER_Y,Z,mid),(p.LOWER_Y,p.UPPER_Y,mid,mid),
                        (p.UPPER_Y,p.ESCALIER[1],mid,F)]:
            l.beam((x,a,z-.226),(x,b,t-.226),w-.048,'gallerywhite',.391)
            l.beam((u,a,z+.043),(u,b,t+.043),.16,'galleryedge',.246)
            l.beam((u,a,z+.148),(u,b,t+.148),.076,'inox')
            l.face([(u,a,z+.15),(u,b,t+.15),(u,b,t+1.111),(u,a,z+1.111)],'bclear')
            m=max(1,round(abs(b-a)/1.3))
            for j in range(m):
                q=a+(b-a)*j/m
                h=z+(t-z)*j/m
                l.block(u,q,.046,.051,h+.11,h+1.099,'inox')
            pipe(l,[(u,a,z+1.119),(u,b,t+1.119)],.043,'inox',10)


def frame(l,n,b,t):
    first=n==1
    outline=(p.EAST.union(p.LOW) if first else p.CHEST)
    if first:
        # Leave the four-step passage at the south tip unobstructed.
        outline=outline.difference(box(88.052,20.8,90.822,22.195))
        solid(l,ring(sh.union(p.EAST,p.LOW),.23).difference(box(88.,20.1,90.9,21.7)),b-1.184,b-.147,'lapjoint')
    solid(l,outline,b-.254,b,'galleryedge','gallerytile' if first else 'darkfloor')
    if first:
        stairs(l)
    else:
        for a,v in [((74.2,57.19),(74.2,69.6)),((74.2,69.6),(82.8,69.6)),
                    ((82.8,69.6),(82.8,54.3)),((82.8,54.3),(77.3,54.3)),((77.3,54.3),(77.3,57.19))]:
            guard(l,a,v,b)
            r,w=line(l,a,v)
            r.block(w/2,0,w,.24,b-.853,b+.063,'gallerywhite')
            for u in np.arange(1.52,w-1.27,4.08):
                r.block(u,-.129,1.17,.039,b-.746,b-.534,'lapjoint')
                for k in range(3):r.block(u,-.149,1.146,.024,b-.738+k*.07,b-.716+k*.07,'inox')
    for x,y in [(72.594,54.596),(73.735,69.974),(83.147,53.952),(83.15,61.958),(83.15,69.967)]:
        l.block(x,y,.642,.639,b,t,'gallerywhite')
        l.block(x,y,.68,.678,b,b+.127,'galleryedge')
    for x,y in [(66.,51.606),(68.36,75.431),(76.972,76.59),(88.319,51.93)]:
        l.block(x,y,.358,.378,b,t,'gallerywhite')


def ceilings(l,n,b,t):
    first=n==1
    v=(p.CHEST.union(p.LOW) if first else p.EAST.difference(p.WELL))
    if first:v=v.difference(box(73.81,54.3,77.3,p.BOTTOM+.1))
    solid(l,v,t-.437,t-.29,'specimenwall')
    # Double-ring cove, leaving the roof opening unobstructed.
    if not first:
        for delta,h in ((0.,.457),(-.427,.584)):
            panel=p.WELL.buffer(delta,join_style=2)
            solid(l,ring(panel,.41),t-h,t-.302,'gallerywhite')
            solid(l,ring(panel,.031),t-h-.014,t-h+.006,'striplight')
    for x0,y0,x1,y1 in ((56.6,45.,90.7,52.),(67.7,74.,90.,85.25),(83.88,55.3,90.31,71.4)):
        for x in np.arange(x0,x1,2.774):
            l.block(x,(y0+y1)*.5,.126,y1-y0,t-.506,t-.419,'grate')
            for y in np.arange(y0+.646,y1,1.613):
                l.block(x,y,.103,.113,t-.554,t-.495,'striplight')
    if first:
        for y in np.arange(23.11,42.58,2.01):
            l.block(87.51,y,9.26,.193,t-.511,t-.399,'frameblack')
            for x in (84.27,86.87,88.25,90.661):
                l.block(x,y,.126,.137,t-.553,t-.503,'boardlight')
    else:
        for x in (72.88,82.25):
            for y in np.arange(55.,69.24,1.174):
                l.block(x,y,.144,.116,t-.692,t-.595,'striplight')


def theatre(l):
    with room(l,1,'科普报告厅',refs=CASE,evidence='厅名＋位置与座席推定',
              notes='馆介明确有科普报告厅。暂按一层西伸段排布，和学院 127 报告厅分开。') as r:
        wall(r,(68.442,43.78),(68.442,53.34),Z,F-.225,[(4.74,2.034,2.433)],'walnut')
        r.block(54.201,48.57,2.354,8.342,Z,Z+.265,'oak')
        r.block(53.223,48.57,.217,6.682,Z+.258,F-.34,'grate')
        r.block(53.379,48.57,.113,5.358,Z+.985,Z+3.628,'milk')
        rostrum(r,54.59,51.744,Z+.265,pi/2)
        for j in range(9):
            for y in (46.327,50.75):
                item(r,'audience',57.354+j*1.028,y,Z,pi/2,(6,.526))
        r.m.props.update(seat_count=108,hall_name='科普报告厅')
        r.sign('科普报告厅',68.599,48.476,Z+2.979,.358,'milk',turn=pi/2,spacing=1.226)


def draw(l):
    rooftop(l)
    for n,b,t in ((1,Z,F),(2,F,H)):
        with room(l,n,'石材退台与东侧门廊',refs=FRONT,evidence='总图与入口照片') as r:
            east(r,n,b,t)
        with room(l,n,'中庭与折段楼梯' if n==1 else '挑空回廊与玻璃护栏',refs=ATRIUM,
                  evidence='中庭照片与总图假设',notes='1483 轮廓用作天窗暂定边界。竖向位置、结构柱、踏步数和栏板间距均未测。') as r:
            frame(r,n,b,t)
        with room(l,n,'灯带与天窗边框',ceiling=True,refs=ATRIUM,evidence='天花与轨道灯拟合') as r:
            ceilings(r,n,b,t)
    theatre(l)
    from . import geo_fossils,geo_entrance,geo_history,geo_upper
    geo_fossils.centre(l)
    geo_entrance.foyer(l)
    geo_entrance.cosmos(l)
    geo_history.antiquity(l)
    geo_upper.rocks(l)
    geo_upper.ore(l)
    geo_upper.heritage(l)
    geo_upper.gems(l)
