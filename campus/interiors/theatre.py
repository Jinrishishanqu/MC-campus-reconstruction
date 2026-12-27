"""Lunan auditorium. The row layout is a capacity fit, not a seating chart."""
from math import sin,cos,pi,tau
import numpy as np
from . import furnish
from .core import (shift,panel,passage,item,room,solid,from_world,pipe,
                   rail,flight,ceiling_grid,PALETTE)

PALETTE.update(stageled='71202c',acoustic='d8ceae',seatwood='b37954',
               houselight='17161d',foyerred='89292c')
SOURCE='HALL / HALLSPEC-03 / HCE-01 / HALLORC-02 / HFOR-01 / HPUB-04'
FLOOR=.31
RAKE=.076
LANDING=round(FLOOR+29*RAKE,3)
STAGE=1.435
FRONT=-29.6
DOORS=[-8.26,-5.01,-1.76,1.49,4.74,7.99]


def structure(l):
    # Four returns around the foyer join the hall volume. Do not fill
    # the footprint solid. Passages, projection apertures and wings stay open.
    for side in (-1,1):
        v=shift(l,12.17*side,0,pi/2)
        slots=[(y,1.99,h,h+2.51) for y,h in [(-15.97,2.46),(-5.36,1.754),(5.01,.983),(13.56,.31)]]
        panel(v,-18.87,31.94,0,-.18,11.57,'tile',slots,.34)
        for y,_,h,_ in slots:
            passage(v,y,0,h,1.99,2.51,.34,'walnut',False)
            # Low side plinth includes a separate access flight.
            v.block(y,-side*.83,2.59,1.45,h-.24,h,'pewter')
            if h>.55:
                # Steps run toward the stage so they clear the projecting lobby.
                s=shift(l,side*13.06,y+1.31+h*1.7,pi)
                flight(s,0,0,.023,1.44,h*1.7,h-.023,round(h/.159),'stone',sides=(),full=True)
        for j in range(9):
            y=-16.45+5.56*j
            v.block(y,-side*.27,.48,.25,0,11.16,'ivory')
            v.block(y+2.71,-side*.215,3.94,.139,6.32,9.82,'pewter')
            v.block(y+2.71,-side*.314,3.71,.083,6.46,9.72,'dayglass')
            for u in (1.83,2.71,3.59):
                v.block(y+u,-side*.38,.066,.109,6.44,9.73,'sash')
            v.block(y+2.71,-side*.368,3.77,.112,8.81,8.89,'sash')
        l.block(side*12.12,6.53,.88,51.07,10.83,11.36,'wall')
        l.block(side*17.04,-23.1,.34,8.35,-.12,10.77,'ivory')
        for y,b,t in [(-27.28,11.05,17.19),(-18.93,12.1,17.2)]:
            panel(l,b*side,t*side,y,-.11,10.78,'ivory',[],.33)
        l.block(11.08*side,-28.45,.32,2.51,0,10.83,'wall')
        for x in (12.9,15.42):
            for z in (3.38,7.34):
                l.block(side*x,-27.48,1.52,.152,z,z+1.79,'sky')
                l.block(side*x,-27.61,.09,.138,z,z+1.79,'ivory')
                l.block(side*x,-27.63,1.66,.24,z-.213,z+.048,'coping')
    panel(l,-12.34,12.34,32.03,-.1,11.34,'tile',depth=.35)
    l.block(0,6.53,24.94,51.68,11.31,11.88,'coping')
    l.block(0,6.53,23.98,51.62,11.87,12.12,'roof')
    for s in (-1,1):
        a=(s*12.23,-19.52,12.09)
        b=(s*12.23,32.51,12.09)
        l.face([a,b,(0,32.51,13.7),(0,-19.52,13.7)][::s],'zinc')
        for x in np.arange(.48,12.26,1.16):
            l.block(s*x,6.52,.089,52.15,13.674-.132*x,13.773-.132*x,'pewter')
    for y in (-19.5,32.49):
        l.face([(-12.24,y,12.08),(12.24,y,12.08),(0,y,13.7)],'light')
    l.block(0,6.52,.374,52.28,13.61,13.72,'coping')
    l.block(0,-23.15,34.78,8.97,10.45,10.94,'coping')
    l.block(0,-23.15,34.37,8.67,10.93,11.03,'roof')
    l.block(0,-28,22.64,3.79,10.46,10.97,'coping')


def lobby(l):
    # HALLSPEC-03 shows an elevated portico, a row of glazed doors below a
    # ribbon fascia, white piers and a high horizontal transom band.
    holes=[(x,2.96,LANDING,5.49) for x in DOORS]
    for i,x in enumerate(DOORS):
        holes.extend([(x,3.04,6.67,8.71),(x,3.04,9.39,10.12)])
        for b,t in [(6.67,8.71),(9.39,10.12)]:
            l.block(x,FRONT+.104,3.11,.068,b,t,'iceglass')
            for dx in [-.81,0,.81]:
                l.block(x+dx,FRONT,.067,.19,b,t,'sash')
            l.block(x,FRONT-.025,3.05,.18,t-.39,t-.332,'pewter')
        passage(l,x,FRONT,LANDING,2.96,5.49-LANDING,.29,'galv',i in (2,3))
    panel(l,-11.18,11.18,FRONT,-.35,10.94,'tile',holes,.32)
    for x in np.arange(-9.88,9.88,3.25):
        l.block(x,FRONT-.124,.372,.583,LANDING,10.49,'ivory')
    l.block(0,FRONT-1.1,23.04,3.3,5.46,5.91,'tile')
    l.block(0,FRONT-1.12,23.28,3.39,5.83,6.18,'pewter')
    l.block(0,FRONT-2.84,19.75,.123,5.61,6.08,'foyerred')
    l.block(0,FRONT-2.95,4.07,.23,5.41,6.35,'redwood')
    l.sign('礼堂',0,FRONT-3.08,5.9,.753,'light',spacing=1.45)
    l.block(0,FRONT-1.21,21.88,2.79,-.24,LANDING,'paver')
    flight(l,0,-37.55,.108,21.67,5.36,LANDING-.108,15,'stone',sides=(-1,1),full=True)
    for x in [-5.85,5.85]:
        rail(l,(x,-37.41,.27),(x,-32.25,LANDING),.96,pitch=1.3)
    for s in [-1,1]:
        l.block(s*11.22,-34.89,.67,5.42,-.36,.81,'pewter')
        l.beam((s*11.22,-37.51,.29),(s*11.22,-32.21,2.71),.81,'coping',.37)
    with room(l,1,'门厅与两侧过厅',refs='HALL / HALLSPEC-03 / HCE-01',notes='入口朝向按楚怡路和校团委照片拟定。厅内分区、柱距与检票口示意。') as r:
        r.block(0,-23.075,33.78,8.04,-.1,LANDING,'foyer')
        r.block(0,-28.43,21.91,2.67,-.1,LANDING,'foyer')
        for k in [-1,1]:
            r.block(16.87*k,-23.1,.22,8.32,LANDING,6.4,'roomwall')
            r.block(14.01*k,-27.09,5.93,.218,LANDING,5.53,'roomwall')
            r.block(14.56*k,-19.11,4.73,.19,LANDING,5.6,'roomwall')
            r.block(11.36*k,-23.57,.33,3.36,LANDING,6.45,'roomwall')
            r.block(8.72*k,-25.78,.729,.677,LANDING,6.45,'pearl')
            for j in (-1,1):
                u=k*(13.81+j*.74)
                r.block(u,-23.9,.54,2.77,LANDING,LANDING+.434,'timber')
                r.block(u,-23.9,.45,2.56,LANDING+.43,LANDING+.53,'seatback')
            r.block(9.44*k,-20.23,3.13,.63,LANDING,LANDING+1.1,'walnut')
            r.block(9.44*k,-20.23,3.24,.72,LANDING+1.1,LANDING+1.19,'ceiltile')
            for i in range(8):
                r.block(k*(.34+1.37*i),-24.08,.016,9.96,LANDING,LANDING+.004,'alcove')
    with room(l,1,'门厅顶棚',ceiling=True) as r:
        ceiling_grid(r,0,-23.18,6.37,33.84,8.1)
        r.block(0,-28.43,21.98,2.74,6.37,6.63,'ceiltile')

def house(l):
    seats='参考校团委千人以上容量及 2026 年土木学院现场。按 30 排、每排 8＋18＋8 席试排，共 1,020 席，未核定座位表。'
    with room(l,1,'阶梯观众席、座椅与横通道',refs='HALL / HCE-01 / HALLSPEC-03',
              evidence='容量约束＋席位拟合',notes=seats) as r:
        r.m.props.update(seat_count=1020,seat_rows=30)
        rows=[12.19-.888*k-1.121*(k//10) for k in range(30)]
        bounds=[13.32]+[(a+b)/2 for a,b in zip(rows,rows[1:])]
        for k,(y,front) in enumerate(zip(rows,bounds)):
            rear=bounds[k+1] if k+1<len(rows) else -19.02
            h=FLOOR+RAKE*k
            r.block(.02,(rear+front)/2,23.99,front-rear+.001,-.086,h,'fabricgrey')
            for u,n in [(-8.18,8),(0,18),(8.18,8)]:
                item(r,'audience',u,y,h,variant=(n,.54))
            for u in [-11.12,-5.45,5.45,11.12]:
                w=1 if abs(u)<10 else 1.16
                r.block(u,(rear+front)*.5,w,front-rear,h,h+.009,'linoleum')
                if k:
                    r.block(u,front-.046,w,.042,h+.008,h+.015,'striplight' if k%5==0 else 'nonslip')
        r.block(0,14.48,23.93,2.34,-.18,FLOOR,'linoleum')
        for j in range(-2,3):
            u=1.73*j
            r.block(u,12.828,1.65,.59,FLOOR+.727,FLOOR+.779,'timber')
            r.block(u,13.09,1.621,.058,FLOOR+.246,FLOOR+.741,'walnut')
            for d in [-.714,.714]:r.block(u+d,12.837,.067,.479,FLOOR,FLOOR+.724,'frameblack')
        # The rear observation windows line up above the doors in HCE-01.
        panel(r,-11.98,11.98,-18.91,LANDING,5.6,'walnut',
              [(-5.51,2.81,LANDING,5.02),(5.51,2.81,LANDING,5.02)],.28)
        for x in (-5.51,5.51):
            passage(r,x,-18.91,LANDING,2.81,5.02-LANDING,.28,'walnut',True)
        for s in (-1,1):
            wall=shift(r,11.95*s,0,pi/2)
            slots=[(y,2.01,h,h+2.51) for y,h in [(-15.97,2.46),(-5.36,1.754),(5.01,.983),(13.56,.31)]]
            panel(wall,-18.72,15.96,.02*s,.02,4.72,'conference',slots,.133)
            for y,w,h,_ in slots:
                passage(wall,y,.021*s,h,w,2.51,.133,None)
                wall.block(y,s*.113,.66,.074,h+2.54,h+2.814,'chalkboard')
            for y in np.arange(-18.38,15.86,.484):
                if min(abs(y-k[0]) for k in slots)<1.03:continue
                wall.block(y,.086*s,.017,.032,.33,4.73,'walnut')
            wall.block(-1.4,s*.079,34.61,.117,4.68,4.797,'timber')
    with room(l,1,'后墙观察窗与吸声板',ceiling=True,refs='HCE-01 / HFOR-03') as r:
        holes=[(u,w,7.21,8.84) for u,w in [(-3.27,1.43),(0,4.11),(3.27,1.43)]]
        panel(r,-12,12,-18.91,5.6,10.69,'acoustic',holes,.34)
        for x,w,b,t in holes:
            r.block(x,-19.11,w,.095,b,t,'smoke')
            for s in [-1,1]:
                r.block(x+s*w/2,-18.91,.147,.52,b,t,'ceiltile')
            for h in [b,t]:r.block(x,-18.93,w+.24,.54,h-.081,h+.082,'ceiltile')
        for s in (-1,1):
            wall=shift(r,11.93*s,0,pi/2)
            wall.block(-1.48,s*.042,34.82,.131,4.79,10.94,'acoustic')
            for j in range(124):
                wall.block(-18.76+.278*j,s*.129,.015,.051,4.79,10.52,'wallpanel')
            for j,y in enumerate([-15.52,-9.37,-3.22,2.93,9.08]):
                # Paired facets of each shallow timber diffuser.
                for sign in [-1,1]:
                    x=y+.93*sign
                    q=shift(wall,x,.388*s,-sign*s*.208)
                    q.block(0,0,1.94,.131,5.87-.175*j,9.27,'wallpanel')
                    for k in np.arange(-.88,.88,.178):
                        q.block(k,.073*s,.015,.016,5.87-.175*j,9.27,'timber')
                wall.block(y+2.41,.374*s,.492,.542,5.65-j*.156,6.46-j*.156,'frameblack')
    with room(l,1,'折板吊顶与连续灯槽',ceiling=True,refs='HCE-01') as r:
        for j in range(6):
            y=-16.14+j*5.47
            z=10.14-.065*j
            r.block(0,y,24.36,5.48,z,z+.44,'ceiltile')
            r.block(0,y-2.56,24.11,.372,z-.163,z+.08,'alcove')
            r.block(0,y-2.33,22.92,.23,z-.063,z+.02,'striplight')
            for u in np.arange(-10,10.1,2.):
                r.block(u,y,.31,.31,z-.067,z,'boardlight')


def curtain(r,x,y,w,b,t,scale=1,key='crimson'):
    # Pleated fabric as a continuous folded sheet with a curved hem.
    n=round(w/.056)
    def p(j,h):
        u=j/n
        phase=u*tau*round(w/.395)
        d=.19*scale*(.83+.17*h)*sin(phase)
        return (x+w*(u-.5),y+d,b+h*(t-b)+(.027*cos(phase)+.04*cos(3*phase))*(1-h))
    for j in range(n):r.face([p(j,0),p(j+1,0),p(j+1,1),p(j,1)],key)


def stage(l):
    with room(l,1,'舞台、侧台与讲台',refs='HCE-04 / HALLORC-01 / HALLORC-02 / HALL-ME',
              notes='前台高度、两侧通道和讲台按活动照估计，临时道具不固定在模型。') as r:
        r.block(0,23.79,24.05,16.38,-.08,STAGE,'walnut')
        r.block(0,23.72,24.04,16.35,STAGE-.086,STAGE+.01,'woodfloor')
        r.block(0,15.53,23.92,.171,STAGE-.176,STAGE+.044,'redwood')
        for x in [-10.36,10.36]:
            flight(r,x,13.34,FLOOR,1.89,2.23,STAGE-FLOOR+.013,7,'woodfloor',sides=(),full=True)
        for x in (-7.18,-4.86,4.86,7.18):
            r.block(x,15.148,1.63,.628,FLOOR,FLOOR+.671,'frameblack')
            r.block(x,14.823,1.56,.058,FLOOR+.052,FLOOR+.616,'console')
            r.block(x,16.25,.82,.59,STAGE+.012,STAGE+.42,'console')
        for sign in (-1,1):
            r.block(11.17*sign,17.83,1.39,1.25,STAGE,7.53,'walnut')
            r.block(11.87*sign,24.39,.26,14.8,STAGE,5.84,'walnut')
            for y in [19.52,22.45,25.38]:
                curtain(r,sign*9.11,y,3.25,STAGE+.04,8.78,.87,'theatre')
            r.block(8.32*sign,26.57,2.61,.25,STAGE+.49,8.13,'houselight')
            r.block(8.32*sign,26.402,2.36,.105,STAGE+.68,7.89,'stageled')
            curtain(r,sign*9.89,17.37,2.35,STAGE+.02,9.55,1.29)
        r.block(0,31.88,24,.167,STAGE,8.86,'fabricgrey')
        r.block(0,26.91,13.82,.364,STAGE+.39,8.29,'console')
        r.block(0,26.68,13.39,.23,STAGE+.55,8.12,'stageled')
        for i in range(7):
            r.block((i-3)*1.91,26.561,.009,.018,2.08,8.019,'crimson')
        for s in (-1,1):
            r.block(s*6.15,26.54,.059,.037,2.35,7.82,'lampgold')
        for h in [2.37,7.82]:r.block(0,26.54,12.34,.026,h,h+.043,'tungsten')
        r.sign('中南大学',0,26.521,5.74,1.063,'boardlight',spacing=1.37)
        r.sign('CENTRAL SOUTH UNIVERSITY',0,26.513,4.48,.306,'tungsten')
        q=shift(r,-6.52,17.01)
        b=STAGE+.012
        q.block(0,0,.97,.65,b,b+.083,'conference')
        q.block(0,0,.842,.516,b+.082,b+1.02,'walnut')
        q.block(0,0,1.11,.648,b+.89,b+1.243,'conference')
        q.sign('中南大学',0,-.333,b+1.102,.134,'brass',spacing=1.42)
        for x in (-.312,.312):
            pipe(q,[(x,0,b+1.21),(x,-.07,b+1.512),(x,.07,b+1.547)],.012,'frameblack')
            q.block(x,.087,.071,.074,b+1.514,b+1.585,'console')
    with room(l,1,'幕头、桁架与舞台灯',ceiling=True,refs='HFOR-01 / HPUB-04 / HALLORC-01') as r:
        curtain(r,0,17.169,21.51,8.93,10.88,1.22)
        for y in (15.82,19.37,22.96,25.08):
            for h in [9.52,9.99]:
                r.block(0,y,22.38,.084,h,h+.074,'houselight')
            for i,x in enumerate(np.arange(-10.87,11,.67)):
                r.beam((x,y,9.55+(i%2)*.46),(x+.67,y,9.55+((i+1)%2)*.46),.048,'houselight')
            for u in np.arange(-9.5,9.51,1.35):
                r.block(u,y,.164,.163,9.29,9.55,'console')
                r.block(u,y,.356,.431,8.91,9.34,'houselight')
                r.block(u,y-.166,.271,.244,8.87,8.937,'lampgold')
        r.block(0,23.48,24,17.86,10.72,10.98,'console')


def build(m,e,l):
    l=shift(l,angle=-pi/2)
    structure(l)
    lobby(l)
    house(l)
    stage(l)
