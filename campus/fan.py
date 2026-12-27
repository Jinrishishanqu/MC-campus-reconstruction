"""D block, two unequal quarter circles, stepped lecture halls and planted banks.

The centres are derived from T46 and its connection to the C-block stair
towers. P7-05 establishes the cuts in the roof and the open gaps between
the two radial bands. Angles here run outwards from south on both sides.
"""
from dataclasses import dataclass
from math import sin,cos,pi,radians,atan2,hypot,ceil

import numpy as np
import shapely as sh
from shapely.geometry import LineString,Point,box

from layout import GEOM,PADS


@dataclass(frozen=True)
class Wing:
    label:str
    x:float
    y:float
    sign:int
    r:float
    inner:float
    middle:float
    outer:float
    cuts:tuple
    entrance:tuple
    end:float

    def xy(self,t,r):
        a=radians(t)
        return (self.x+self.sign*r*sin(a),self.y-r*cos(a))

    def shape(self,r,d,a=0,b=90):
        tt=np.linspace(a,b,max(3,ceil((b-a)*.98)+1))
        return sh.Polygon([self.xy(t,s) for s,ts in [(r,tt),(d,tt[::-1])] for t in ts])

    def box(self,x0,x1,r,d):
        a,b=[self.x+u*self.sign for u in (x0,x1)]
        return box(min(a,b),self.y-d,max(a,b),self.y-r)

    def out(self,t):
        a,b=self.xy(t,self.r),self.xy(t,self.r+27)
        hit=sh.intersection(LineString([a,b]),GEOM[382816117])
        if hit.is_empty:return self.r+10.2
        return self.r+max(5.37,hit.distance(Point(a))-2.9)


WINGS=(
    Wing('东',101.4,-581.0,1,81.1,18.8,41.34,54.76,
         ((-1.82,6.81),(18.86,26.56),(39.65,48.09),(64.43,72.1)),(39.65,48.09),85.75),
    Wing('西',13.21,-606.74,-1,55.44,7.72,23.31,33.2,
         ((7.45,17.3),(43,54.28),(72.5,82.33)),(7.45,17.3),37.47),
)
BASE=PADS[381902395]
REFS='T02 / T11 / T17 / T45–47 / P7-05 / OFFICIAL26-11 / OFFICIAL26-35 / HILLS-03 / HILLS-12'
RISE=3.38


def bank_point(w,ground,t,f):
    inner=w.r+1.22
    outer=w.out(t)
    x,y=w.xy(t,inner+(outer-inner)*f)
    a,b=w.xy(t,outer)
    high=BASE+RISE
    low=ground(a,b)-.063
    # Slight easing at the crest and toe, individually tied to the road edge.
    u=f*.82+.18*f*f*(3-2*f)
    return x,y,high*(1-u)+low*u


def wing(m,w):
    from geometry import ring
    from buildings import Local
    import craft as c
    l=Local(m,0,0,0)

    def pt(t,r,h):
        return (*w.xy(t,r),h)

    def outline(r0,r1,inner=False):
        reach=abs(w.end-w.x)
        plan=w.shape(r0,r1).union(w.box(-reach,.03,r0,r1))
        if not inner:
            for a,b in w.cuts:
                notch=w.shape(w.r-13.04,w.r+3,a,b)
                plan=plan.difference(notch)
        else:
            if w.sign>0:
                plan=plan.difference(w.box(-8.67,.39,r1-10,r1+1))
                plan=plan.difference(w.shape(r1-11,r1+2,74.6,84.13))
        return plan.buffer(0)

    with c.part(l,w.label+'扇 · 分段屋面与金属板缝') as roof:
        for j,(r0,r1,h) in enumerate(((w.inner,w.middle,11.26),(w.outer,w.r,8.08))):
            p=outline(r0,r1,not j)
            roof.m.prism(p,h-.52,h,'metal','zinc')
            roof.m.prism(ring(p,.17),h,h+.083,'coping')
            core=p.buffer(-.81,join_style=2,mitre_limit=1.5)
            m.prism(core,-.14,h-.68,'shadeglass')
            m.prism(p.buffer(-.2,join_style=2),h-.76,h-.53,'pewter')
            # Cut-outs are open. The radial seams stop at their actual edges.
            for t in np.linspace(.16,89.84,ceil(r1*1.49)):
                r=r1
                if j and any(a<t<b for a,b in w.cuts):r=w.r-13.18
                if not j and w.sign>0 and 74.6<t<84.13:r=r1-11
                roof.beam(pt(t,r0+.05,h+.025),pt(t,r-.02,h+.026),.079,'ribs',.056)
            for x in np.arange(min(w.x,w.end)+.5,max(w.x,w.end),.842):
                line=sh.LineString([(x,w.y-r0),(x,w.y-r1)]).intersection(p)
                for seg in sh.get_parts(line):
                    if seg.length>.1:roof.beam((*seg.coords[0],h+.027),(*seg.coords[-1],h+.027),.073,'ribs',.055)
            for t in np.linspace(0,90,ceil(r1/2.21)+1):
                first=r1
                if j and any(a+.62<t<b-.82 for a,b in w.cuts):first=w.r-13.11
                if not j and w.sign>0 and 75.1<t<83.56:first=r1-11
                a=radians(t*w.sign)
                x,y=w.xy(t,first-.64)
                m.block(x,y,.148,.29,.03,h-.59,'pewter',a)
                if j and first==r1:
                    m.block(x,y,.17,.5,3.65,h-.54,'ribs',a)
            for s in (r0+.68,r1-.59):
                for a,b in zip(np.arange(0,90,2.),np.arange(2,92,2.)):
                    mid=.5*(a+b)
                    if j and s>r0+2 and any(x-1.1<mid<y+1 for x,y in w.cuts):continue
                    if not j and s>r0+2 and w.sign>0 and 74<=mid<=85:continue
                    for z in (h-1.32,h-3.42):m.beam(pt(a,s,z),pt(b,s,z),.119,'galv')
    with c.part(l,w.label+'扇 · 放射梁、连桥与雨棚') as frame:
        count=26 if w.sign>0 else 16
        for i,t in enumerate(np.linspace(0,90,count+1)):
            high=10.86
            if w.sign>0 and 74<t<85:continue
            frame.beam(pt(t,w.middle-.27,high),pt(t,w.outer+.27,7.67),.33,'pewter',.48)
            if i%5==0:
                a=pt(t,w.middle-.42,3.98)
                b=pt(t,w.outer+.35,3.98)
                frame.beam(a,b,2.34,'stone',.23)
                for side in (-1,1):
                    offset=radians(t*w.sign)
                    def point(q,z):
                        return q[0]+side*1.09*cos(offset),q[1]+side*1.09*sin(offset),z
                    frame.beam(point(a,5.04),point(b,5.04),.066,'metal')
                    for r in np.linspace(w.middle,w.outer,10):
                        u=pt(t,r,3.97)
                        frame.beam(point(u,3.97),point(u,5.04),.048,'metal')
        for x in np.arange(min(w.x,w.end)+.18,max(w.x,w.end),2.91):
            if w.sign>0 and x>w.x-8.8:continue
            frame.beam((x,w.y-w.middle+.3,10.84),(x,w.y-w.outer-.1,7.68),.292,'pewter',.41)
        for a,b in w.cuts:
            # Concrete side walls and deeply recessed entrance screens.
            for t in (a,b):
                u,v=pt(t,w.r-6.43,5.5)[:2]
                frame.m.block(
                     u,v,.37,13.94,.07,7.96,'tile',radians(w.sign*t))
                for i in range(1,8):
                    u,v=w.xy(t,w.r-1.67*i)
                    frame.m.block(u,v,.48,.134,2.4,7.92,'coping',radians(w.sign*t))
            t=.5*(a+b)
            x,y=w.xy(t,w.r-13.65)
            at=Local(frame.m,x,y,radians(t*w.sign))
            width=radians(b-a)*(w.r-13.1)
            c.sash(at,0,-.068,4.35 if (a,b)==w.entrance else 2.32,width-.24,2.85 if (a,b)==w.entrance else 4.88,6,2,trim='metal',pane='tinted')
            at.block(0,-2.79,width-.37,5.58,6.98,7.16,'sheetglass')
            for i in range(8):at.block(0,-.41-i*.726,width-.42,.074,7.16,7.26,'metal')
            for i in (-1,0,1):at.block(i*width*.27,-2.79,.073,5.64,7.17,7.28,'metal')
            if (a,b)==w.entrance:
                c.door(at,0,-.17,1.248,min(width-1.4,4.35),3.12)
            else:
                at.block(0,-5.38,width-.58,10.29,.02,.74,'soil')
                at.block(0,-5.42,width-.79,10.23,.7,1.54,'hedge')
    # Open galleries at the outer edge. Compare T02 and P7-05.
    for a in np.linspace(.09,89.95,36 if w.sign>0 else 27):
        if any(x-1<a<y+1 for x,y in w.cuts):continue
        p,q=pt(a,w.r-.67,7.61),pt(a,w.r+1.067,3.95)
        m.beam(p,q,.254,'tile')

def planted_skirt(l,w,ground):
    """Continuous triangular mesh, no unconnected shelves at the grade break."""
    from buildings import Local
    import craft as c
    m=l.m
    a,b=w.entrance
    def profile(t,f):
        x,y,z=bank_point(w,ground,t,f)
        return np.array([x,y,z-BASE])
    def below(q,z):return (q[0],q[1],z)
    for begin,end in [(0,a),(b,86 if w.sign<0 else 89.81)]:
        theta=np.linspace(begin,end,ceil((end-begin)*1.1)+1)
        # Face normals point up for the eastern wing and are reversed on the west.
        for i,(a0,a1) in enumerate(zip(theta,theta[1:])):
            r,s=profile(a0,0),profile(a1,0)
            last=(r,s)
            for u in np.linspace(.125,1,8):
                t,v=profile(a0,u),profile(a1,u)
                m.face([last[0],t,v,last[1]][::w.sign],'field')
                if not i:m.face([last[0],t,below(t,-2.5),below(last[0],-2.5)],'base')
                if i==len(theta)-2:m.face([last[1],v,below(v,-2.5),below(last[1],-2.5)],'base')
                last=(t,v)
            m.face([last[0],last[1],below(last[1],-2.6),below(last[0],-2.6)],'soil')
            m.face([below(r,-.12),below(s,-.12),s,r],'wall')
            z=RISE
            m.beam(below(r,z+.13),below(s,z+.13),.33,'wall',.44)
            m.beam(below(r,z+.38),below(s,z+.38),.41,'coping',.093)
            if not i%4:
                m.block(*r[:2],.373,.35,z-.65,z+.46,'tile',radians(w.sign*a0))
    # Radial stair and its pair of sloping walls.
    angle=(a+b)*.5
    r0=w.r-13.45
    r1=w.out(angle)+.87
    z0=ground(*w.xy(angle,r1))-BASE
    # The threshold is set relative to the teaching platform. The two
    # approaches are at different elevations. In P7-05 the flight starts
    # in the open, then a level terrace continues under the canopy.
    from fixtures import place
    from trees import plant
    z1=1.248
    span=radians(b-a)*(w.r-7)-.7
    x,y=w.xy(angle,w.r)
    at=Local(m,x,y,radians(w.sign*angle))
    z0+=.082
    m.prism(w.shape(r0,r1,a+.05,b-.05),min(z0-.29,-.3),z0,'base','paver')
    count=max(4,ceil((z1-z0)/.16))
    rise=(z1-z0)/count
    tread=.365 if w.sign>0 else .328
    start=w.r+.65 if w.sign>0 else w.r-2.2
    landing=start-(count-1)*tread
    # Avoid burying a flight beneath the existing 4 m terrain. The west
    # side meets the sloping track with a graded runout.
    if w.sign<0:
        start=w.r+4.4
        z0=ground(*w.xy(angle,start))-BASE+.241
        count=max(4,ceil((z1-z0)/.16))
        rise=(z1-z0)/count
        landing=start-(count-1)*tread
        for k in range(6):
            r=start+(r1-start)*k/6
            d=start+(r1-start)*(k+1)/6
            def end(t):
                u,v=w.xy(angle,t)
                return ground(u,v)-BASE+.09+.151*(1-(t-start)/(r1-start))
            for edge0,edge1 in zip([a+.06,angle],[angle,b-.06]):
                m.face([(*w.xy(edge0,r),end(r)),(*w.xy(edge0,d),end(d)),
                        (*w.xy(edge1,d),end(d)),(*w.xy(edge1,r),end(r))][::w.sign],'paver')
    m.prism(w.shape(r0-.42,landing+.036,a+.12,b-.12),-1.85,z1,'base','paver')
    for k in range(count-1):
        d=landing+tread*(k+.5)
        top=z1-(k+1)*rise
        width=radians(b-a)*d-.632
        at.block(0,w.r-d,width,tread+.015,z0-.12,top,'stone')
        at.block(0,w.r-d-.5*tread+.01,width,.044,top-.049,top+.005,'tile')
    for side,t in enumerate((a,b)):
        path=[]
        for f in np.linspace(0,1,9):
            q=profile(t,f)
            path.append(q+np.array([0,0,.603]))
        for q,p in zip(path,path[1:]):
            m.face([below(q,z0-.35),below(p,z0-.35),p,q],'wall')
            m.beam(q,p,.391,'tile',.193)
        for i in np.arange(r0,r1,2.2):
            x,y=w.xy(t,i)
            m.block(x,y,.37,.261,z0-.22,z0+.57,'tile')
        q=w.xy(t,w.r+1.22)
        r=w.xy(t,w.r-12.7)
        m.beam((*q,z1+.42),(*r,z1+.42),.325,'tile',.16)
        m.face([(*q,z0-.3),(*q,z1+.4),(*r,z1+.4),(*r,z0-.3)],'wall')
        # Sloped curbs, gooseneck rail and shrubs flanking the entrance.
        def edge(d,h,offset):
            u,v=w.xy(t,d)
            sign=(1-2*side)*w.sign
            return u+offset*sign*cos(radians(t)),v+offset*sign*sin(radians(t*w.sign)),h
        m.beam(edge(start,z0+.133,.43),edge(landing,z1+.133,.43),.453,'tile',.33)
        if w.sign<0:
            for j in (0,.5,1):
                d=start+j*(landing-start)
                z=z0+j*(z1-z0)
                m.beam(edge(d,z,.41),edge(d,z+.97,.41),.047,'metal')
            m.beam(edge(start,z0+.947,.41),edge(landing,z1+.947,.41),.052,'metal')
        else:
            u,v,z=edge(landing+.48,z1-.45,1.014)
            m.block(u,v,1.278,2.38,z0-.12,z1+.41,'stone',radians(t))
            m.block(u,v,1.173,2.26,z1+.406,z1+.44,'soil',radians(t))
            for j in range(3):
                place('XX','shrub',(*edge(landing+.48+(j-1)*.73,z,1.015)[:2],BASE+z1+.445),
                      scale=(.61,.58,.67),variant=j+1,role='planting')
            for k in range(6):
                if (k+side)%5==2:continue
                u,v,z=edge(start+1.81+k*1.356,z0,1.71+.17*sin(4.1*k))
                place('XX','bike',(u,v,BASE+z),radians(angle-8)+.185*sin(k*2.8+side)+pi*side,
                      scale=.97+.047*cos(k),variant=(k+side*4)%5,refs='P7-05')
            u,v,_=edge(r1-.42,0,-.678)
            place('XX','light',(u,v,ground(u,v)-.035),radians(angle)+pi,refs='P7-05')
    u,v=w.xy(angle+1.84,w.r-4.74)
    m.prism(Point(u,v).buffer(1.03),z1-.12,z1+.145,'base','soil')
    from geometry import ring
    m.prism(ring(Point(u,v).buffer(1.178),.163),z1-.04,z1+.283,'tile','coping')
    plant('XX',u,v,z1+BASE+.138,2.58)
    for a0,b0 in w.cuts:
        if (a0,b0)==w.entrance:continue
        u,v=w.xy(.5*(a0+b0),w.r-4.34)
        plant('XX',u,v,BASE+.72,2.6 if w.sign>0 else 2.23)
    if w.sign>0:
        for theta in (32.58,51.42):
            u,v,h=bank_point(w,ground,theta,.448)
            plant('XX',u,v,h-.059,4.58 if theta<35 else 3.44)
    for theta in np.arange(3,89,7.44):
        if a-3<theta<b+3:continue
        u,v=w.xy(theta,w.out(theta)+.37)
        place('XX','light',(u,v,ground(u,v)-.01),radians(w.sign*theta),refs='P7-05')
    # The bright green planting is tucked between successive diagonal ribs.
    for theta in np.arange(1.72,88.72,1.08 if w.sign>0 else 1.68):
        if any(a0-.24<theta<b0+.31 for a0,b0 in w.cuts):continue
        u,v=w.xy(theta,w.r+.32)
        place('XX','shrub',(u,v,BASE+3.44),radians(w.sign*theta),
              (.89,.73,1.09+.18*sin(theta*2.4)),variant=3 if theta>46 else 1,role='planting')
    # Straight sloping strips on the south face up to the access cut.
    start,end=sorted((w.x,w.end))
    ys=w.y-w.r-1.22
    for x,u in zip(np.linspace(start,end,15),np.linspace(start,end,15)[1:]):
        ye=-673.58-(.36 if w.sign>0 else -.91)
        high=RISE
        b0,b1=ground(x,ye)-BASE-.047,ground(u,ye)-BASE-.047
        m.face([(x,ys,high),(x,ye,b0),(u,ye,b1),(u,ys,high)],'field')
        m.face([(x,ys,high),(u,ys,high),(u,ys,-.73),(x,ys,-.73)],'wall')
        if x==start:m.face([(x,ys,high),(x,ye,b0),(x,ye,-1),(x,ys,-1)],'wall')
        if u==end:m.face([(u,ys,high),(u,ye,b1),(u,ye,-1),(u,ys,-1)],'wall')
    m.block((start+end)/2,ys,end-start,.33,-.69,RISE+.21,'tile')
    m.block((start+end)/2,ys,end-start,.397,RISE+.34,RISE+.46,'coping')
    # Concrete cap and thin return fascia at the foot of the glazed wall.
    m.block((start+end)/2,ys,end-start,.34,RISE+.2,RISE+.36,'wall')


def hall(ground):
    from architecture import register,CORE
    from buildings import Local
    import craft as c
    m=register(381902395,'综合教学楼 D 座 | 扇形阶梯教室群',CORE,'阶梯教室群',13.6,
               '平面图、航拍与地图拟合',REFS,
               '东、西两翼半径和凹口取图纸与航拍联合拟合。弧带、廊桥、坡脚台阶、金属接缝独立成形，纵向高程推定。')
    l=Local(m,0,0,0)
    for w in WINGS:
        wing(m,w)
        with c.part(l,w.label+'扇 · 临路草坡、挡墙和阶梯') as p:
            planted_skirt(p,w,ground)
    with c.part(l,'中轴 · 锯齿状门厅屋盖与横梁') as p:
        for j,(y,d,h) in enumerate([(-583.27,16.72,11.7),(-606,17.1,13.6),
                                   (-628,16.7,11.54),(-649.06,17.6,9.28),(-665.81,12.33,6.8)]):
            p.block(61.9,y,22.4,d,-.19,h-.72,'shadeglass')
            p.block(61.9,y,23.7,d+.28,h-.7,h,'zinc')
            for u in np.arange(50.36,73.8,.76):
                p.block(u,y,.065,d+.31,h,h+.074,'coping')
            if j>0:
                p.block(62,y+d/2+2,22.75,6.47,.11,h-.64,'glass')
                for k in range(11):p.block(51.1+2.16*k,y+d/2+2,.081,6.51,h-.66,h-.519,'metal')
            for s in (-1,1):
                x=62+15.17*s
                p.block(x,y,3.9,d,.04,h-2.49,'tile')
                p.block(x,y,4.21,d+.24,h-2.49,h-2.18,'light')
                for dy in np.arange(1.25-d/2,d/2,2.62):
                    p.block(x+s*2.032,y+dy,.212,2.4,1.23,max(3,h-3.22),'glass')
                    p.block(x+s*2.132,y+dy,.143,.085,1.23,max(3,h-3.22),'metal')
        for x in (45.43,78.89):
            p.block(x,-566.5,3.98,24.6,4.54,4.93,'wall')
            p.block(x,-566.5,3.94,24.5,4.94,8.08,'glass')
            p.block(x,-566.5,4.32,24.98,8.08,8.45,'zinc')
            for v in np.arange(-578,-554,2.95):
                for s in (-1,1):p.block(x+1.99*s,v,.127,.127,4.92,8.14,'metal')
            for y in (-562,-572):p.block(x,y,.67,.81,.02,4.76,'wall')
        for x in (51.1,72.7):
            p.block(x,-668,.63,12.17,-.14,8.03,'tile')
            p.block(x,-668,.701,12.29,8.03,8.17,'coping')
            for y in np.arange(-673,-662,1.5):p.block(x,y,.71,.056,.21,8.04,'pewter')
        for x in (55.12,61.8,68.49):
            c.door(p,x,-672.025,.15,4.43,3.26)
            c.sash(p,x,-672.03,3.55,6.55,2.45,4,2,trim='metal')
    m.props.update(fan_radius_east_m=WINGS[0].r,fan_radius_west_m=WINGS[1].r)
    m.finish()
