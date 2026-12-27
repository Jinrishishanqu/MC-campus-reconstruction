"""Democracy and Peace halls. Historic facade reconstruction, not a refurbishment plan."""
from math import atan2,cos,sin,pi,tau,radians
from contextlib import ExitStack
import numpy as np
import shapely as sh
from shapely.geometry import box
from shapely.affinity import rotate

from geometry import dirside,ring
import craft as c


def wings(l,shape,democracy):
    # Three strata per storey. In the middle stratum subtract every window
    # recess from the horizontal section before extruding. In particular,
    # the jamb returns are real surfaces, not strips drawn on the brick.
    m=l.m
    h=11.68
    openings=[]
    with ExitStack() as ctx:
        frames=ctx.enter_context(c.part(l,'侧翼 · 内退双扇窗'))
        services=ctx.enter_context(c.part(l,'侧翼 · 支架、空调外机与落水管'))
        line=ctx.enter_context(c.part(l,'侧翼 · 楼层腰线与檐槽'))
        for i,(x,y,a,d) in enumerate(dirside(shape)):
            if d<3.31:continue
            x0,y0=cos(l.a)*(x-l.x)+sin(l.a)*(y-l.y),-sin(l.a)*(x-l.x)+cos(l.a)*(y-l.y)
            front=cos(a-l.a)>.93 and -16.2<y0<-12 and abs(x0)<37
            t=type(l)(frames.m,x,y,a)
            v=type(l)(services.m,x,y,a)
            edge=type(l)(line.m,x,y,a)
            count=max(1,round((d-.48)/3.51))
            pitch=(d-.59)/count
            if front or d>19:
                c.downpipe(v,.34,0,h,.27,'copper' if democracy else 'dullbrass')
                if d>26:c.downpipe(v,d-.34,0,h,.27,'copper')
            edge.block(d/2,-.09,d+.12,.21,h-.29,h-.19,'soffit')
            edge.block(d/2,-.32,d+.1,.36,h-.165,h-.085,'wood')
            for j in range(3):
                top=1.28+3.61*j
                edge.block(d/2,-.036,d,.28,top-.139,top-.037,'limestone')
                edge.block(d/2,-.136,d,.129,top-.056,top,'sash')
            for k in range(count):
                center=.295+(k+.5)*pitch
                w=min(pitch*.253,.945)
                if front and w>.76:
                    edge.block(center,-.17,pitch*.89,.54,h-.19,h-.085,'limestone')
                for sign in (-1,1):
                    u=center+sign*(w/2+.166)
                    opening=sh.Polygon([t.xyz(U,V,0)[:2] for U,V in (
                        (u-w/2,-.032),(u+w/2,-.032),(u+w/2,.345),(u-w/2,.345))])
                    openings.append(opening)
                    for j in range(3):
                        z=1.28+3.61*j
                        code=(k*13+sign*3+j*19+i*7)%17
                        t.block(u,-.003,w+.14,.38,z-.072,z+.034,'sash')
                        t.block(u,.087,w+.119,.332,z+2.279,z+2.377,'soffit')
                        t.block(u,.27,w,.039,z+.02,z+2.26,'deep' if code<5 else 'smoke')
                        trim='sash' if democracy else 'limestone'
                        glass=['nightglass','shadeglass','tinted','dayglass','smoke'][code%5]
                        if front:
                            # Top light and two lower leaves, occasionally ajar.
                            c.sash(t,u,.112,z+1.87,w, .42,2,1,trim=trim,pane=glass)
                            swing=code in (1,7,14)
                            if swing:
                                for side in (-1,1):
                                    c.sash(t,u+side*w/4,.112,z+.038,w/2,1.842,1,3,
                                           trim=trim,pane=glass,side=side,
                                           angle=side*radians(53) if side==sign else 0)
                            else:c.sash(t,u,.112,z+.038,w,1.842,2,3,trim=trim,pane=glass)
                            if not j:
                                for a1 in np.arange(-.4*w,.41*w,w*.16):
                                    t.block(u+a1,-.011,.018,.022,z+.05,z+.87,'galv')
                                t.block(u,-.019,w,.031,z+.84,z+.89,'galv')
                        else:
                            c.sash(t,u,.106,z+.036,w,2.24,2,4,trim=trim,pane=glass)
                for j in range(3):
                    z=1.28+3.61*j
                    if ((k+2*j)%4==1 and front) or (not front and d>12 and (k*11+2*j)%9==0):
                        c.condenser(v,center-.58,0,z-.85,front)
                if front and k%3==1:
                    v.block(center,-.11,.04,.17,.43,h-.14,'metal')
                    for j in range(7):
                        v.block(center,-.206,.082,.071,.58+j*1.5,.62+j*1.5,'galv')
        reveal=shape.difference(sh.union_all(openings))
        assert reveal.is_valid and reveal.area<shape.area-17
        for j in range(3):
            z=1.28+j*3.61
            m.prism(shape,.44 if not j else z-1.34,z,'sandbrick')
            m.prism(reveal,z,z+2.27,'sandbrick')
        m.prism(shape,10.77,h,'sandbrick','soffit')
        m.prism(shape.buffer(.073,join_style=2),-.24,.44,'copper')
        m.props.update(sash_openings=len(openings)*3,sash_reveal_m=.345)


def archlights(l,u,v,b,t,demo):
    for i in (-1,0,1):
        x=u+1.35*i
        r=.511
        spring=t-.53
        # Segmented brick arch at the head, stone reveal and fanlight.
        for j in range(17):
            def pos(k,r):
                return (x+r*cos(k*pi/17),spring+r*sin(k*pi/17))
            ring=sh.Polygon([pos(j+.02,.555),pos(j+1-.02,.555),
                             pos(j+1-.02,.703),pos(j+.02,.703)])
            c.wall(l,ring,v-.051,v+.012,'copper' if j%3 else 'sandbrick')
        fan=c.arch(x,spring-.038,t,1.064)
        c.wall(l,fan,v+.12,v+.143,'shadeglass')
        points=[(x+r*cos(a),v+.069,spring+r*sin(a)) for a in np.linspace(0,pi,25)]
        c.pipe(l,points,.034,'sash' if demo else 'metal')
        for k in range(1,8):
            angle=k*pi/8
            l.beam((x,v+.076,spring),(x+r*cos(angle),v+.076,spring+r*sin(angle)),.025,'sash')
        l.block(x,v+.072,1.074,.078,spring-.042,spring+.012,'sash')
        l.block(x,v-.041,1.246,.402,b-.15,b,'stone')
        step=(spring-b)/4
        for j in range(4):
            z=b+j*step
            for sign in (-1,1):
                # Two genuinely rotated casements leave part of the aperture open.
                open_leaf=demo and ((i==0 and sign<0 and j==2) or (i==1 and j==1))
                pane=('glass','shadeglass','nightglass','dayglass')[(j+i+sign)%4]
                c.sash(l,x+sign*.263,v+.095,z,.526,step,1,3,
                    trim='pearl' if demo else 'pewter',pane=pane,side=sign,
                    angle=sign*radians(58 if i==0 else 78) if open_leaf else 0)
            l.block(x,v+.043,1.08,.093,z-.01,z+.045,'sash')
            if j==1:
                for k in range(9):l.block(x+.111*(k-4),v-.018,.017,.017,z+.042,z+.62,'pewter')
                l.block(x,v-.021,1.07,.029,z+.607,z+.65,'metal')


def portal(l,u,v,demo):
    # Only model the visible vestibule. The walls behind this first space
    # remain closed; there is no inferred interior circulation plan.
    for s in (-1,1):
        l.block(u+1.34*s,v+1.82,.36,3.7,.32,3.46,'limestone')
        l.block(u+s*1.267,v-.05,.185,.256,.32,3.22,'redwood')
        l.block(u+s*1.139,v+.19,.066,.107,.32,3.17,'charcoal')
        for j in range(3):
            l.block(u+s*1.146,v+1.95,.029,3.42,.52+.88*j,.547+.88*j,'bronze')
        # The boards on both sides are unlettered, as the small print is not verifiable.
        l.block(u+s*2.46,v-.034,2.011,.104,1.96,3.13,'plaque')
        for dx in (-.528,.528):
            l.block(u+s*2.46+dx,v-.106,.969,.071,2.04,3.051,'brass')
            for a in (.071,.781):
                for b in (-.407,.407):l.block(u+s*2.46+dx+b,v-.151,.042,.018,2.125+a,2.164+a,'bronze')
        l.block(u+s*1.665,v-.071,.39,.059,1.358,1.88,'inkblue')
        l.block(u+s*1.665,v-.105,.32,.025,1.394,1.736,'sash')
    l.block(u+2.776,v-.044,1.23,.084,1.02,1.81,'bronze')
    l.block(u,v-.048,2.72,.26,3.12,3.38,'redwood')
    l.block(u,v+1.96,2.79,4.19,.25,.352,'stone')
    l.block(u,v+1.76,2.69,3.27,3.17,3.29,'plaster')
    c.ceiling(l,u,v+1.52,2.29,2.76,3.17)
    for j in range(4):l.block(u,v+.75+j*.391,2.29,.405,.35,.43+.133*j,'stone')
    c.door(l,u,v+3.07,.82,2.26,2.32)
    if demo:
        for s in (-1,1):
            for a in (-.149,.149):
                l.block(u-2.66+s*.42,v-.36+a,.045,.045,.32,.96,'wood')
        l.block(u-2.66,v-.36,.987,.416,.96,1.015,'wood')

def rear(l,shape,low,demo):
    """The 03:46 oblique shows single storey side returns. The bright roof
    grid is only present on the north block of Democracy Hall."""
    m=l.m
    if low:
        m.prism(shape,0,4.11,'sandbrick')
        m.prism(shape.buffer(.238,join_style=2),4.11,4.36,'limestone','roof')
        m.prism(ring(shape,.22),4.35,4.78,'sandbrick','stone')
        m.prism(ring(shape.buffer(.063,join_style=2),.33),4.78,4.86,'stone')
    else:
        m.prism(shape,0,11.89,'copper')
        m.prism(shape.buffer(.44,join_style=2),11.89,12.27,'soffit','roof')
        m.prism(ring(shape,.19),12.27,12.71,'stone')
    for x,y,a,d in dirside(shape):
        if d<3:continue
        t=type(l)(m,x,y,a)
        if low:
            n=max(1,round(d/3.09))
            for j in range(n):
                u=d*(j+.5)/n
                if j==n//2 and 12<d<19:
                    c.door(t,u,-.122,.16,2.17,3.21)
                    t.block(u,-.66,2.87,1.39,3.36,3.52,'base')
                    t.block(u,-.55,2.76,1.16,-.47,.174,'paver')
                else:
                    c.sash(t,u,-.071,1,1.91,2.39,3,4,trim='sash')
                    t.block(u,-.16,2.12,.38,.84,.99,'tile')
        else:
            n=max(1,round(d/1.89))
            for k in range(n):
                p=(k+.5)*d/n
                t.block(p,-.118,1.21,.36,.36,11.8,'sandbrick')
                t.block(p,-.268,1.26,.154,11.64,11.83,'tile')
                for j in range(3):
                    z=1+j*3.63
                    t.block(p,-.323,.57,.147,z,z+2.76,'nightglass')
                    t.block(p,-.412,.62,.23,z-.08,z,'sash')
                    t.block(p,-.41,.59,.056,z+1.9,z+1.953,'sash')
                    t.block(p,-.416,.036,.056,z,z+2.73,'pewter')
    if low:return
    for i in range(8):
        u=-19.7+5.156*i
        for j in range(4):
            v=16.98+j*4.11
            l.block(u,v,.229,.294,12.12,13.95,'duct')
            if i<7:l.block(u+2.58,v,5.21,.215,13.71,13.96,'pewter')
            if j<3:l.block(u,v+2.07,.229,4.15,13.86,14.07,'galv')
            if i in (5,6) and j<3 and not (j==2 and i==6):
                for k in range(4):
                    x=u+.741+k*1.17
                    l.block(x,v+2.07,1.17,2.76,12.58,12.87,'sash')
                    l.block(x,v+2.07,1.025,2.64,12.87,12.91,'blue')
                    for n in (-1,1):l.block(x,v+2.07+.46*n,1.14,.034,12.92,12.94,'pewter')


def roof(l,h,demo):

    l.hip(1.25,-4.5,99.39,21.37,h+.21,3.26,'slate')
    # Intersecting ridges of the main bar and the shorter rear connector.
    for s in (-1,1):
        l.face([(.44,-4.45,h+3.48),(.44,20.76,h+3.48),(.44+s*10.57,20.76,h+.31),
                (.44+s*10.57,6.18,h+.31)] if s<0 else
               [(.44,-4.45,h+3.48),(.44+s*10.57,6.18,h+.31),
                (.44+s*10.57,20.76,h+.31),(.44,20.76,h+3.48)],'slate')
        l.block(.44+s*10.48,13.49,.288,14.88,h-.041,h+.323,'limestone')
    l.beam((.44,-4.43,h+3.48),(.44,20.78,h+3.48),.206,'ridge')
    if demo:
        for i in range(2):
            l.face([(.44,20.76,h+3.48),(.44-10.57,20.76,h+.31),
                (.44+10.57,20.76,h+.31)][::(-1 if i else 1)],'sandbrick')
    else:
        l.hip(.1,22.54,54.21,23.06,h+.36,3.06,'slate')
    for a,b in [(-38.9,-3.04),(5,40.21)]:
        n=round((b-a)/.246)
        # Round tile end caps. The sloping corrugations run all the way up
        # to the ridge on the long front eaves.
        for u in np.linspace(a,b,n):
            v=-15.171
            l.beam((u,v,h+.252),(u,-4.54,h+3.49),.081,'ridge',.062)
            c.pipe(l,[(u,v-.08,h+.23),(u,v+.1,h+.28)],.071,'slate',7)
        c.pipe(l,[(a,-15.28,h+.145),(b,-15.28,h+.145)],.069,'flute')
        for u in np.arange(a+.21,b,.65):
            l.block(u,-14.74,.084,1.09,h-.114,h+.008,'soffit')


def portico(l,u,v,demo):
    if demo:
        l.block(u,v-1.39,8.65,3.92,4.12,4.78,'pearl')
        c.ceiling(l,u,v-1.68,8.62,3.32,4.12)
        for i in range(-4,5):l.block(u+i*.99,v-3.355,.015,.017,4.12,4.78,'galv')
        for side in (-1,1):
            x=u+3.27*side
            c.pipe(l,[(x,v-2.55,z) for z in (.3,.38,.48,.56,3.99,4.09,4.14)],
                   [.493,.493,.445,.361,.359,.416,.439],'limestone',28)
            for z,r in [(.34,.507),(.432,.484),(.49,.452),(3.96,.411),(4.045,.454)]:
                c.pipe(l,[(x,v-2.55,z),(x,v-2.55,z+.066)],r,'stone',24)
        for i in range(8):
            z=4.815+i*.139
            c.pipe(l,[(u-4.19,v-3.302,z),(u+4.19,v-3.302,z)],.025 if i==7 else .017,'metal')
        for i in range(-4,5):l.block(u+i*1.04,v-3.306,.053,.078,4.78,5.81,'metal')
        l.sign('自动化学院',u,v-3.408,5.35,.827,'signblue',spacing=1.27)
        for side in (-1,1):
            x=u+side*9.23
            # Light barrel vaults and several closely spaced steel frames.
            def end(k):
                return v-1.6+1.42*cos(k*pi/12),2.34+.71*sin(k*pi/12)
            for k in range(12):
                y,z=end(k)
                b,h=end(k+1)
                l.face([(x-3.76,y,z),(x-3.76,b,h),(x+3.76,b,h),(x+3.76,y,z)],'fabric')
                if not k%3:l.block(x,y,7.63,.045,z-.043,z+.021,'metal')
            for dx in np.linspace(-3.69,3.69,4):
                c.pipe(l,[(x+dx,*end(k)) for k in range(13)],.038,'iron')
                for y in (v-.26,v-2.95):
                    l.block(x+dx,y,.066,.068,-.18,2.4,'galv')
                    l.block(x+dx,y,.183,.185,0,.135,'base')
    else:
        l.block(u,v-1,6.92,2.46,3.63,3.82,'charcoal')
        c.ceiling(l,u,v-1.12,6.87,2.16,3.63)
        for side in (-1,1):
            l.block(u+side*1.64,v-.26,.62,.61,.21,3.7,'base')
            c.planter(l,u+4.59*side,v-1.88,.04)
    l.block(u,v-1.91,8.19,3.8,-.72,.34,'paver')
    for j in range(3):
        z=.10+j*.102
        l.block(u,v-4.94+.48*j,8.13,.52,-.47,z,'stone')
        l.block(u,v-5.18+.48*j,8.14,.064,z-.056,z+.012,'coping')
        for s in (-.16,-.095):l.block(u,v-4.94+.48*j+s,8.05,.016,z-.01,z+.007,'metal')
    if demo:
        for side in (-1,1):
            x=u+3.917*side
            for i in range(12):
                b=v-7.79+i*.434
                z=.015+max(0,b-v+5.35)*.164
                c.pipe(l,[(x,b,z-.14),(x,b,z+.56)],.022,'galv')
            for z in (.13,.54):
                c.pipe(l,[(x,v-7.82,z),(x,v-5.29,z),(x,v-3.46,z+.34),
                          (x,v-2.84,z+.34)],.034,'galv')


def historic(m,e,l):
    demo=e.i==382877674
    u,v,w,h=(1.17,-16.12,7.72,13.03) if demo else (3.41,-16.4,7.88,12.97)
    # Match the front bay to photos. Keep the mapped exterior side wings
    # except for the projecting bay, whose merged footprint includes steps.
    cut=sh.Polygon([l.xyz(x,y,0)[:2] for x,y in (
       (u-6,-20),(u+6,-20),(u+6,v+2.41),(u+w/2-.18,v+2.41),
       (u+w/2-.18,v+4.84),(u-w/2+.18,v+4.84),(u-w/2+.18,v+2.41),(u-6,v+2.41))])
    shape=e.shape.difference(cut)
    def area(x,y,a,b):
        return sh.Polygon([l.xyz(u1,v1,0)[:2] for u1,v1 in ((x,y),(a,y),(a,b),(x,b))])
    low=area(-53,-39,-28.7,-13.55 if demo else -14.54).union(
        area(29.1,-39,53,-13.52 if demo else -14.62))
    with c.part(l,'两侧低翼 · 平屋顶与女儿墙') as p:rear(p,shape.intersection(low),True,demo)
    shape=shape.difference(low)
    if demo:
        limit=area(-52,15.28,52,40)
        with c.part(l,'北楼 · 窄窗带、屋面格架与顶窗') as p:rear(p,shape.intersection(limit),False,demo)
        shape=shape.difference(limit)
    wings(l,shape,demo)
    b=4.93 if demo else 4.46
    outline=box(u-w/2,.125,u+w/2,h-.17).difference(
              box(u-1.22,-.1,u+1.22,3.26))
    for i in (-1,0,1):
        outline=outline.difference(c.arch(u+i*1.35,b,h-.46,1.106))
    c.wall(l,outline,v,v+.375,'softbrick')
    for sign in (-1,1):
        l.block(u+sign*(w/2-.136),v+2.54,.272,5.08,.148,h-.17,'softbrick')
        l.block(u+sign*(w/2-.092),v+2.54,.189,5.08,.115,.455,'copper')
    for z in (3.53,7.21,10.66,12.67):
        l.block(u,v+2.87,w-.4,4.96,z,z+.193,'base')
    with c.part(l,'门楼 · 拱券、百叶与开启扇') as p:
        archlights(p,u,v,b,h-.46,demo)
        p.sign('民主楼' if demo else '和平楼',u+(-2.79 if demo else 2.84),
           v-.103,9.55,.85,'gold',vertical=True,spacing=1.63)
    with c.part(l,'首层 · 入口、门洞与过厅') as p:portal(p,u,v,demo)
    with c.part(l,'门廊 · 柱础、雨棚与台阶') as p:portico(p,u,v,demo)
    with c.part(l,'屋面 · 屋脊、檐瓦与天沟') as p:
        roof(p,11.68,demo)
        p.block(u,v+1.46,w+2.49,6.7,h-.21,h,'limestone')
        p.hip(u,v+1.85,w+2.7,7.7,h+.12,1.93,'slate')
        for x in (-3.51,3.51):
            p.block(u+x,v-1.17,.79,.71,h-.244,h-.209,'vents')
            for d in np.arange(-.32,.36,.09):
                p.block(u+x+d,v-1.17,.019,.714,h-.258,h-.243,'galv')
        for x in np.arange(u-w/2-1.16,u+w/2+1.2,.217):
            c.pipe(p,[(x,v-2.076,h+.097),(x,v-1.77,h+.24)],.072,'slate',8)
    m.props.update(arch_openings=3,portal_depth_m=3.07)
