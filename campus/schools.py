"""The central teaching precinct. Replaces the four early massing models."""
from math import cos,sin,pi,hypot,radians,atan2
import numpy as np
import shapely as sh
from shapely.geometry import box,Point

from architecture import register,CORE
from buildings import Local
from geometry import Mesh,PALETTE,dirside,ring,rot
from layout import GEOM
import craft as c
from fan import hall
from interiors import teaching_plan as tp, teaching_rooms
from interiors.core import passage

PALETTE.update(sheetglass='779fb2',iceglass='86aeb3',bridgeframe='192f3b',
               retainer='76848b',louvers='4a565a',spandrel='b3b4a9',windowbar='c7d1ce',
               lintel='dddacf',concrete='c7c2b3',flooring='b7aea3')
COMMON='T45–47 / T20–24 / T26–31 / T40–41 / P7-05 / OFFICIAL26-11'


def screen(l,x,v,z,w,h,n=3):
    """Open metalwork: interrupt the horizontal slats at each diamond."""
    t='pewter'
    w-=.12
    l.block(x,v,w,.114,z,z+.083,'iron')
    l.block(x,v,w,.114,z+h-.065,z+h,'iron')
    pitch=w/n
    for j in range(n):
        u=x-w*.5+pitch*(j+.5)
        width=pitch*.296
        mid=z+h*.432
        for i in (-1,1):
            l.block(u+i*width,v,.047,.076,z,z+h,t)
            l.block(u+i*pitch*.5,v,.074,.119,z,z+h,'iron')
            l.beam((u,v,mid-i*width),(u+i*width,v,mid),.052,t)
            l.beam((u,v,mid+i*width),(u+i*width,v,mid),.052,t)
        for y in np.linspace(z+.185,z+h-.137,13):
            d=max(0,width-abs(y-mid))
            if d==0:
                l.block(u,v,2*width,.05,y,y+.032,t)
                l.block(u,v,.033,.06,y,min(y+.195,z+h),t)
            else:
                for sign in (-1,1):
                    l.block(u+sign*(d+width)/2,v,width-d,.046,y,y+.033,t)
        l.block(u,v+.055,pitch,.064,z+.21,z+.267,'galv')
        l.block(u,v+.055,pitch,.064,mid,mid+.047,'galv')


def railing(l,x,v,z,w,n=None):
    n=n or max(1,round(w/1.35))
    for k in range(n+1):
        u=x-w/2+w*k/n
        l.block(u,v,.049,.078,z-.09,z+1.114,'iron')
        if k<n:l.block(u+w*.5/n,v,w/n-.078,.025,z+.125,z+1.01,'sheetglass')
    for a,b in ((.092,.15),(1.02,1.11)):l.block(x,v,w,.098,z+a,z+b,'iron')


def bridge(m,x,y,x2,y2,z,w,h,outrigger):
    """Enclosed bridge with open interior, joint plates, V supports and soffit ribs."""
    length=hypot(x2-x,y2-y)
    a=atan2(y2-y,x2-x)
    l=Local(m,x,y,a)
    l.block(length/2,0,length,w+.06,z-.293,z,'flooring')
    l.block(length/2,0,length,w+.27,z+h,z+h+.14,'metal')
    l.block(length/2,0,length,w+.21,z+h-.118,z+h,'bridgeframe')
    n=round(length/2.6)
    for i in range(n):
        u=i*length/n
        end=(i+1)*length/n
        l.block(u,0,.179,w+.24,z-.47,z-.17,'bridgeframe')
        l.block(u,0,.145,w+.16,z+h-.158,z+h-.04,'iron')
        if i%2==0:
            l.block((u+end)/2,0,1.62,.36,z+h-.178,z+h-.102,'galv')
            l.block((u+end)/2,0,1.58,.312,z+h-.207,z+h-.17,'striplight')
        for r in np.linspace(u,end,7,endpoint=False):
            l.block(r,0,.139,w-.03,z-.347,z-.252,'zinc')
        for s in (-1,1):
            v=s*w/2
            # Actual glazed bays outside the truss, rather than a solid prism.
            l.block((u+end)/2,v+s*.116,end-u-.026,.018,z+.035,z+h-.04,'sheetglass')
            l.block(u,v+s*.11,.045,.066,z-.146,z+h,'galv')
            l.block(u,v,.131,.174,z-.29,z+h,'bridgeframe')
            l.beam((u,v,z if i%2==0 else z+h),(end,v,z+h if i%2==0 else z),
                   .156,'bridgeframe',.132)
            for b in (.23,h-.24):
                l.block(u,v+s*.12,.209,.031,z+b-.18,z+b+.18,'retainer')
                for j in (-1,1):
                    l.block(u+.058*j,v+s*.152,.034,.035,z+b-.098,z+b-.064,'coping')
            l.block(u,v-s*.234,.051,.049,z,z+1.21,'iron')
    for s in (-1,1):
        v=s*w/2
        for b in [.31,.67,1.14]:
            l.block(length/2,v-s*.233,length,.06,z+b,z+b+.063,'dark')
        l.block(length/2,v,length,.254,z-.43,z+.104,'bridgeframe')
        l.block(length/2,v,length,.221,z+h-.163,z+h+.17,'bridgeframe')
    if outrigger:
        for u in (5.2,length-5.2):
            for s in (-1,1):
                v=s*(w*.5-.16)
                for du in (-.52,.52):
                    l.block(u+du,v,.733,.61,-.72,.266,'base')
                    l.block(u+du,v,.432,.408,.26,.34,'iron')
                    c.pipe(l,[(u+du,v,.31),(u+du,v,z-.26)],.133,'bridgeframe')
                    c.pipe(l,[(u+du,v,.33),(u+du*4.78,v,z-.33)],.128,'bridgeframe')
                l.block(u,v,2.03,.43,z-.54,z-.261,'charcoal')
            l.block(u,0,.391,w+.3,z-.65,z-.429,'bridgeframe')


def walkways():
    m=Mesh(CORE,'A–B | 庭院跨廊',refs='T45–46 / T23 / T27',basis='图纸、影像拟合')
    for x,north,south in tp.AB:bridge(m,x,north+.18,x,south-.18,tp.BRIDGE,3.8,3.38,False)
    m.finish()
    for i,(x,north,south) in zip((1253896187,1253896188),tp.BC):
        m=register(i,'B–C | '+('西' if x<60 else '东')+'玻璃桁架连廊',
                   CORE,'架空走廊',12.52,'设计图与桥下照片','T32–39 / T46 / OFFICIAL25-45',
                   '双连廊。桁架、两侧玻璃分缝、支座、栏杆、底板肋分别建模，桥面高度和节距为估计。')
        bridge(m,x,north+.2,x,south-.2,tp.BRIDGE,3.97,3.54,True)
        m.finish()


def modern(m,p,h,kind):
    """Window reveals are perforations in a 32 cm skin. No solid core."""
    l=Local(m,0,0,0)
    levels=tp.FLOORS[kind]
    cuts=[tp.mouths(kind,n) for n in range(1,len(levels))]
    skin=ring(p,.32)
    roof=p.buffer(.28,join_style=2)
    m.prism(roof.difference(tp.WELL) if kind=='B' else roof,levels[-1]-.23,h,'coping','roof')
    m.prism(ring(p,.281),h,h+.447,'tile','coping')
    nwin=0
    voids=[[] for _ in cuts]
    with c.part(l,kind+' 座 · 窗格、竖肋与挑檐') as module:
        for x,y,a,d in dirside(p):
            if d<2.31:continue
            t=Local(module.m,x,y,a)
            # Explicitly modelled north gate or open side of a courtyard.
            if kind=='A' and abs(y+393.30)<.01 and d>47:continue
            count=max(1,round(d/4.25))
            span=(d-.22)/count
            t.block(d/2,-.076,d,.26,h+.417,h+.543,'zinc')
            t.block(d/2,-.158,d,.47,h-.496,h-.382,'lintel')
            if kind=='B' and min(abs(y+464),abs(y+480))<.01 and d>45:continue
            if kind=='C' and min(abs(y+543.63),abs(y+542.73))<.01 and d>60:continue
            for k in range(count):
                u=.11+(k+.5)*span
                at=.11+k*span+.19
                rib=Point(t.xyz(at,.05,0)[:2]).buffer(.44)
                if k%2==0:
                    if not cuts[0].intersects(rib):
                        t.block(at,.344,.51,.715,-1.41,levels[1]-.18,'tile')
                        t.block(at,.35,.685,.9,-.31,.31,'base')
                        t.block(at,.31,.72,.94,3.42,3.78,'concrete')
                    if not any(cut.intersects(rib) for cut in cuts[1:]):
                        t.block(at,-.16,.526,.721,levels[1]-.40,h+.46,'tile')
                        t.block(at,-.531,.054,.046,levels[1]-.35,h+.3,'spandrel')
                if d<4:continue
                w=span*.747
                opening=sh.Polygon([t.xyz(A,B,0)[:2] for A,B in [
                    (u-w/2,-.044),(u+w/2,-.044),(u+w/2,.395),(u-w/2,.395)]])
                for j,(z,top) in enumerate(zip(levels,levels[1:])):
                    if cuts[j].intersects(opening):continue
                    b=z+.721
                    e=top-.558
                    pane='sheetglass' if (k+3*j)%5 else 'iceglass'
                    t.block(u,.151,w,.053,b,e,pane)
                    for dx in (-.49,-.169,.169,.49):
                        t.block(u+dx*w,.101,.061,.135,b,e,'windowbar')
                    t.block(u,.092,w,.119,e-.644,e-.582,'windowbar')
                    t.block(u,-.064,w+.29,.54,b-.073,b+.053,'coping')
                    for h1 in (b+.117,b+.249):t.block(u,-.053,w,.084,h1,h1+.066,'galv')
                    voids[j].append(opening)
                    nwin+=1
            for z in levels[1:]:
                t.block(d/2,-.17,d,.492,z-.553,z-.359,'wall')
                if d>25:t.block(d/2,-.245,d,.62,z-.346,z-.261,'coping')
            if d>48 and not any(cut.contains(Point(t.xyz(d-.25,0,0)[:2])) for cut in cuts):
                c.downpipe(t,d-.25,0,h-.331)
    for j,(z,top) in enumerate(zip(levels,levels[1:])):
        wall=skin.difference(cuts[j])
        m.prism(wall,z if j else -.22,z+.721,'wall')
        m.prism(wall.difference(sh.union_all(voids[j])),z+.721,top-.558,'wall')
        m.prism(skin,top-.558,top-.237,'wall')
    m.props.update(sash_openings=nwin,sash_reveal_m=.32)


def north_gate(l):
    # OFFICIAL25-46: ten bays, two wider at centre, white double frame,
    # triplet diamonds to either side of the shorter entrance canopy.
    cuts=[-24,-19.46,-14.92,-10.38,-5.84,0,5.84,10.38,14.92,19.46,24]
    levels=tp.FLOORS['A']
    for i,x in enumerate(cuts):
        l.block(x,.116,.53,.837,-.33,19.43,'tile')
        l.block(x,-.315,.079,.049,.38,19.27,'coping')
        l.block(x,.15,.614,.87,-.28,.31,'base')
        if i in (0,4,6,10):
            l.block(x,2.72,.48,5.5,18.53,19.36,'wall')
        for z in levels[1:]:
            l.block(x,2.58,.424,5.37,z-.384,z,'wall')
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        x=(a+b)/2
        w=b-a-.48
        for j,(z,t) in enumerate(zip(levels,levels[1:])):
            y=4.87 if j<3 else 1.06
            if j==0 and i in (4,5):continue
            if i in (4,5) and j!=3:
                y=1.143
            l.block(x,y,w+.487,.492,z-.07,z+.62,'tile')
            c.sash(l,x,y-.087,z+.61,w-.109,t-z-1.14,3,1,trim='windowbar',
                   pane='dayglass' if (i+j)%3 else 'tinted')
            l.block(x,y,w+.487,.51,t-.536,t,'concrete')
            l.block(x,y-.146,w,.147,t-1.194,t-1.113,'windowbar')
            l.block(x,2.81,w+.53,5.36,t-.278,t,'concrete')
            if not j:continue
            if j==2 and i not in (4,5):
                screen(l,x,.061,z+.07,w,3.21)
                railing(l,x,.77,z+.008,w)
            elif j==1 and i not in (4,5):railing(l,x,1.78,z,w)
        for v,h in [(16.31,.43),(17.28,.509),(18.29,.395),(19.04,.49)]:
            l.block(x,.19,w+.1,.69,v,v+h,'tile')
        if i not in (4,5):
            l.block(x,.382,1.98,.143,13.07,15.53,'sheetglass')
        for height in (13.28,15.97):
            l.block(x,.038,w+.049,.138,height,height+.108,'light')
        l.block(x,.06,.105,.181,13.17,16.05,'pewter')
        l.block(x,.14,w+.38,.376,12.541,12.83,'light')
        l.block(x,.16,w+.2,.32,3.776,4.079,'wall')
    # Intermediate frames and operable vents visible in the frontal view.
    for x in (-2.92,2.92):
        for z in (4.18,8.24):
            l.block(x,.663,.154,.28,z+.26,z+3.45,'sash')
            for j in (-1,1):
                u=x+j*1.68
                l.block(u,.642,.077,.214,z+.38,z+3.36,'windowbar')
                for h in (.66,2.76,3.404):
                    l.block(u,.536,1.59,.093,z+h,z+h+.071,'sash')
        for h in (4.11,8.16):
            l.block(x,.541,5.32,.34,h-.12,h+.545,'tile')
            l.block(x,.341,5.38,.229,h+.48,h+.6,'coping')
    for j in (-1,1):
        for i in range(4):
            x=(8.11+i*4.54)*j
            for u in (-1.14,1.14):
                l.block(x+u,1.621,.069,.116,4.29,7.86,'windowbar')
            for h in (1.18,2.81,3.34,6.11,7.51):
                l.block(x,2.298,4.21,.203,h,h+.098,'windowbar')
            for k in range(2):
                l.block(x,2.44,4.18,.115,1.66+k*.166,1.713+k*.166,'concrete')
            for u in (-1.11,1.11):
                l.block(x+u,2.37,.167,.23,.27,3.758,'sash')
    # Recessed vestibule under a bracketed canopy.
    for u in (-4.09,4.09):
        l.block(u,3.08,.56,4.72,.023,4.06,'wall')
    l.block(0,3.05,11.97,.55,3.21,4.29,'metal')
    l.block(0,1.71,11.54,6.42,3.59,3.83,'sheetglass')
    for x in np.linspace(-5.75,5.75,13):
        l.block(x,1.731,.068,6.52,3.53,3.86,'iron')
        if abs(x)>2:l.beam((x,-1.348,3.7),(x,.92,5.36),.035,'galv')
    for v in (-1.51,-1.,1.09,3.86):l.block(0,v,11.67,.19,3.52,3.84,'metal')
    for x in (-4.85,-1.75,1.75,4.85):
        width=1.83 if abs(x)>3 else 3.06
        passage(l,x,4.896,levels[0],width,2.96,leaf='sash')
        c.sash(l,x,4.896,levels[0]+2.96,width,.43,2,1,trim='sash',pane='sheetglass')
        l.block(x,4.646,1.02,.103,2.36,2.62,'jade')
    l.block(0,-1.633,2.421,.16,3.15,3.62,'lineblack')
    l.sign('综合教学楼',-.31,-1.727,3.39,.31,'milk',spacing=1.09)
    l.sign('A',.754,-1.727,3.39,.374,'lampgold')
    l.sign('座',1.012,-1.727,3.39,.28,'lampgold')
    for x in (-2.78,-1.12,1.14,2.78):
        l.block(x,2.057,.214,1.06,.28,1.245,'pewter')
        l.block(x,2.057,.218,1.065,1.24,1.317,'iron')
        l.block(x,1.632,.225,.13,1.31,1.341,'jade')
    for k in range(3):
        l.block(0,-1.84+.611*k,13.14,.656,-1.87,.102*(k+1),'paver')
    l.block(0,2.24,13.13,5.31,-.56,.293,'paver')
    for s in (-1,1):
        l.block(15*s,-1.27,16.25,2.74,-1.4,.313,'stone')
        l.block(15*s,-1.25,15.97,2.35,.308,.882,'hedge')
        for x in np.linspace(7.3,22.52,32):
            height=.853+.153*sin(x*2.75)
            l.block(s*x,-1.24,.53,2.19,.646,height,'shrub')
    for z in (16.56,18.28):
        l.block(0,4.61,47.7,1.78,z,z+.94,'plaster')
    l.block(0,3.28,48.28,5.968,18.98,19.439,'tile')


def court(m):
    from trees import plant
    from fixtures import place
    import understory
    l=Local(m,0,0,0)
    with c.part(l,'B 座 · 露天庭院与二层连桥') as p:
        for x0,x1 in tp.COURTS:
            center=(x0+x1)/2
            p.block(center,-472,x1-x0,16,-.24,.19,'paver')
            for x in np.arange(x0+4,x1-4,6.38):
                p.block(x,-472,.467,17.37,26.64,27.28,'tile')
                p.block(x,-472,.576,17.539,27.25,27.39,'soffit')
            for x in np.arange(x0+5.38,x1-4.2,9.87):
                for y in (-468.83,-475.17):
                    p.block(x,y,7.87,4.23,.143,.479,'stone')
                    p.block(x,y,7.68,4.02,.47,.503,'field')
                if x>x0+6:plant('XX',x,-468.94,tp.BASE+.502,2.16)
                for j in range(7):
                    y=-475+.69*sin(j)
                    u=x-3+j*.85
                    h=1.17+.29*sin(x+j*3.77)
                    place('XX','bamboo',(u,y,tp.BASE+.502),j*2.41,(.772,.772,h),j%3,'planting',
                           parent_osm=m.props['osm'],refs='T26–31')
            for x in (x0+1.67,x1-1.91):
                for level in tp.COURT_LEVELS:
                    z=tp.FLOORS['B'][level-1]
                    p.block(x,-472,2.61,16.1,z-.309,z,'stone')
                    for side in (-1,1):
                        railing(Local(p.m,x+side*1.28,-472,pi/2),0,0,z,16)


def gallery(l,w,n,kind):
    """Elevated open corridor above bicycle parking, as on T25–39."""
    levels=tp.FLOORS[kind][1:-1]
    step=w/n
    for k in range(n):
        x=-w/2+step*(k+.5)
        for z in levels:
            l.block(x,1.57,step,3.45,z-.338,z,'concrete')
            if z<levels[-1]:railing(l,x,.34,z,step)
            if 8<z<10:screen(l,x,-.064,z+.347,step-.19,3.039)
            for dx in (-.94,.94):
                l.block(x+dx,.64,.061,2.11,z-.554,z-.487,'iron')
        for k0 in range(3):
            u=x+(k0-1)*step/3
            l.block(u,.037,step/3-.283,.296,21.84,24.69,'nightglass')
            for i in range(4):
                l.block(u,-.137,step/3-.24,.155,21.97+i*.153,22.06+i*.153,'metal')
        l.block(x,.458,step,1.47,24.69,25.701,'tile')
        l.block(x,.48,step,1.29,21.012,21.86,'tile')
        for i in (-1,1):
            l.block(x+i*step/6,.43,.269,1.12,21.17,24.76,'tile')
        u=x-step*.5
        if k%2==0:
            l.block(u,-.236,.588,.797,-.21,25.08,'tile')
            l.block(u,-.659,.138,.067,.34,24.77,'coping')
            for z in levels:l.block(u,1.52,.466,4.23,z-.79,z-.281,'tile')
        else:l.block(u,.419,.42,.615,3.68,25.47,'wall')


def teaching(ground):
    for kind,h in (('A',19.4),('B',26.8),('C',25.7)):
        i=tp.OWNER[kind]
        n=len(tp.FLOORS[kind])-1
        p=tp.plate(GEOM[i].simplify(.16),kind)
        desc={'A':'照片定正立面十开间、门厅、雨棚及格栅，内退深度和侧面窗距估计。',
              'B':'据设计图保留两处庭院。庭院横梁、跨桥、树池与架空层按照片布置，方位局部存疑。',
              'C':'两侧长立面按校园航拍与连廊实景区分。格栅、走廊、中心门厅开间推测。'}
        refs=COMMON+(' / OFFICIAL25-46' if kind=='A' else ' / OFFICIAL25-45 / T36–39')
        m=register(i,'综合教学楼 '+kind+' 座',CORE,n,h,'平面图、剖面与实景拟合',refs,desc[kind],p)
        m.props.update(base_m=tp.BASE,notes=desc[kind]+tp.NOTE)
        l=Local(m,0,0,0)
        modern(m,p,17.53 if kind=='A' else h,kind)
        teaching_rooms.build(l,kind,p)
        if kind=='A':
            with c.part(l,'A 座 · 菱形遮阳屏、入口与门厅外框') as p0:
                north_gate(Local(p0.m,60,-388.41,pi))
        elif kind=='B':
            court(m)
            with c.part(l,'B 座 · 南廊与楼梯塔') as b:
                for x,w,num,dy in [(14.,51.72,12,-497.09),(118.5,70.99,16,-494.99)]:
                    gallery(Local(b.m,x,dy,0),w,num,kind)
                for x,_,_ in tp.BC:
                    for s in (-1,1):
                        b.block(x+s*2.54,-494,.42,4,0,h+1,'shade')
                    for j,(z,top) in enumerate(zip(tp.FLOORS[kind],tp.FLOORS[kind][1:])):
                        if j==2:
                            b.block(x,-494,5.5,4.48,z-.22,z,'flooring')
                        else:
                            c.sash(b,x,-496.085,z+.441,4.75,top-z-.52,4,2,trim='iron',pane='tinted')
                    b.block(x,-494,6,4.7,h+1,h+1.42,'light')
        else:
            with c.part(l,'C 座 · 北侧廊道、中央楼梯与双塔') as b:
                gallery(Local(b.m,5,-540.3,pi),65.93,16,kind)
                gallery(Local(b.m,121.5,-539.41,pi),72.93,18,kind)
                teaching_rooms.south_towers(b,h)
        m.finish()
    walkways()
    hall(ground)
