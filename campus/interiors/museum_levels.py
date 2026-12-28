"""Floors below the serrated pavilion. z=0 at the higher entrance."""
from math import atan2,ceil,cos,hypot,pi,sin
import numpy as np
import shapely as sh
from shapely.geometry import box
from fixtures import lathe
from .core import flight,panel,passage,pipe,rail,room,shift,solid
from . import alumni_plan as p


def span(l,a,b):
    return shift(l,*a,atan2(b[1]-a[1],b[0]-a[0])),hypot(b[0]-a[0],b[1]-a[1])


def wall(l,a,b,z,t,doors=(),key='roomwall',depth=.156,leaf='bwood'):
    """Door centres measured along the segment, from a into the run."""
    u,w=span(l,a,b)
    holes=[(x,d,z-.012,z+h) for x,d,h in doors]
    panel(u,0,w,0,z,t,key,holes,depth)
    for x,d,h in doors:passage(u,x,0,z,d,h,depth,leaf)
    return u


def glass(l,a,b,z,t,doors=(),pitch=1.51,key='bpane'):
    u,w=span(l,a,b)
    ends=[0]+[v for x,d in sorted(doors) for v in (x-d/2,x+d/2)]+[w]
    for left,right in zip(ends[::2],ends[1::2]):
        width=right-left
        if width<.09:continue
        u.block((left+right)/2,0,width,.09,z,t,key)
        for x in np.linspace(left+.026,right-.026,max(1,round(width/pitch))+1):
            u.block(x,0,.058,.169,z,t,'bslate')
        for h in (z+.104,z+2.51,t-.07):
            if h<t:u.block((left+right)/2,0,width,.139,h-.05,h+.05,'charcoal')
    for x,d in doors:
        u.block(x,0,d,.096,z+2.535,t,key)
        u.block(x,0,d,.178,z+2.423,z+2.541,'bslate')
        for s in (-1,1):
            u.block(x+s*d/2,0,.096,.188,z,z+2.53,'bslate')
            b=shift(u,x+s*(d/2-.062),.088,-s*1.22)
            b.block(-s*d*.23,0,d*.458,.045,z+.06,z+2.38,'bglass')
            b.block(-s*d*.46,0,.04,.098,z,z+2.39,'inox')
            b.block(-s*d*.37,-.109,.032,.045,z+.58,z+1.57,'inox')


def outside(l):
    # The lower hall is reached from the south. Keep all three transitions
    # separate: the turn at ground level, ramp against the wall and landing.
    pit=p.PIT
    top=p.OUTSIDE
    foot=p.FORECOURT
    drop=p.P['south_entry']
    building=box(-33.1,-25.1,1.1,25.1)
    main=box(-34.3,-26.1,34.5,26.1)
    bay=box(-25.4,-29.7,8.3,-25.1)
    strip=box(15.5,-26.1,34.5,-22.1)
    solid(l,main.difference(building.union(bay).union(strip)), -1.81,top,'bmarble','plaza')
    solid(l,bay,-2.05,drop,'base','plaza')
    solid(l,p.RISER,-1.76,pit-.01,'base','paver')
    # An angled break in the original plan joins two straight slope runs.
    curve=[(-7.68,-27.31,pit-.01),(-2.23,-27.31,-.838),(.37,-28.38,-.638),(7.88,-28.38,top)]
    for a,b in zip(curve,curve[1:]):
        ramp,w=span(l,a[:2],b[:2])
        ramp.face([(0,-.785,a[2]),(w,-.785,b[2]),(w,.785,b[2]),(0,.785,a[2])],'paver')
        for s in (-1,1):
            j=.761*s
            ramp.face([(0,j,drop-.07),(w,j,drop-.07),(w,j,b[2]),(0,j,a[2])],'bmarble')
            rail(ramp,(0,j,a[2]),(w,j,b[2]),.904,pitch=1.46,light=True)
        for i in np.arange(.20,w,.295):
            h=a[2]+(b[2]-a[2])*i/w
            ramp.block(i,0,.017,1.49,h-.01,h+.003,'metal')
    l.block(8.58,-27.83,1.5,3.76,-1.95,top,'bmarble')
    for x,w in [(-21.55,4.21),(-8.86,2.03)]:
        l.block(x,-25.29,w,.31,drop-.04,pit+.07,'bmarble')
    # Retain the higher ground on both sides, leaving a notch at the
    # bottom. No wall crosses the accessible route at its upper end.
    l.block(-25.38,-27.38,.183,4.65,-2.16,top,'bmarble')
    for j,(a,b) in enumerate([(-25.37,-19.1),(-6.12,7.88)]):
        x=np.linspace(a,b,27)
        for u,v in zip(x,x[1:]):
            q=(u+v)/2
            amount=(b-q)/(b-a) if j==0 else (q-a)/(b-a)
            h=drop+.18+1.22*amount
            l.block(q,-29.62,v-u+.005,.195,-2.36,h,'bmarble')
            l.block(q,-29.62,v-u+.005,.255,h-.023,h+.08,'btile')
        rail(l,(a,-29.62,top if j==0 else drop),
             (b,-29.62,drop if j==0 else top),.941,pitch=1.378,light=True)
    # East entrance. Five shallow risers, interrupted by the name wall and
    # low green strips. The x=33 structural columns remain behind its letters.
    l.block(36.46,.30,4.08,39.8,-1.66,foot,'base')
    for v,w in ((-17.85,3.48),(-8.9,8.42),(8.9,8.42),(18.15,4.08)):
        flight(shift(l,38.49,v,pi/2),0,0,foot,w,4.,top-foot,5,sides=(),material='bmarble',full=True)
    for v,w in ((-14.60,3.),(0,9.39),(14.60,3.)):
        for j in range(3):
            a=38.43-j*1.333
            h=foot+.275*(j+1)
            l.block(a-.666,v,1.353,w,foot-.18,h,'bmarble')
            if j>0 or v:
                l.block(a-.666,v,1.21,w-.26,h,h+.154,'hedgerow')
                for i in range(round(w*2)):
                    x=v-w/2+.20+i/2
                    l.block(a-.54,x,.851,.386,h+.08,h+.256+.057*sin(i*2),'leaf3')
    l.block(35.11,0,.79,8.82,.071,.314,'bslate')
    l.block(35.04,0,.075,7.732,.557,.625,'bslate')
    for i in range(-3,4):
        l.block(35.037,i*1.138,.096,.074,.297,.854,'bslate')
    l.sign('中南大学校史馆',35.281,0,.817,1.027,'bsign',turn=pi/2,spacing=1.108,relief=.204)
    # The south-east corner descends separately towards the access road.
    flight(l,25,-26.1,foot,19.,4,top-foot,5,sides=(),material='bmarble',full=True)
    l.block(25,-24.1,19,4,-1.62,foot,'base')
    for x,w in [(21.,7.2),(29.07,6.50)]:
        l.block(x,-21.02,w,1.96,top-.17,top+.346,'bmarble')
        l.block(x,-21.02,w-.17,1.78,top+.338,top+.587,'hedgerow')
    # Fold the western doorway over its actual 150 mm step.
    l.block(-33.66,2.45,1.33,4.98,top-.14,-.01,'btile')


def portico(l):
    for x,y,kind in p.columns():
        low=p.PIT if p.LOWER.buffer(.01).contains(sh.Point(x,y)) else p.OUTSIDE
        # The bottom of the southern columns is on the lower stair, not the landing.
        if x>=17 and y<-24:low=p.FORECOURT
        t=6.38 if x<1 else 9.61
        if kind=='square':
            l.block(x,y,.70,.70,low-.19,t,'bpanel')
        else:
            r=.30 if kind=='round' else .4
            lathe(l,x,y,[(low-.362,r+.07),(low+.191,r+.07),(low+.20,r),(t,r)],'bsteel',16)
            if x>=9 and abs(y)<=15:
                l.block(x,y,.903,.903,low+.033,3.24,'bpanel')
                l.block(x,y,.92,.92,3.215,7.421,'bred')
                for u in (-.4,.4):l.block(x+.465,y+u,.014,.034,3.22,7.426,'btime')
                if abs(y)==5 and x==33:
                    for j,text in enumerate(['典藏故事','最忆中南'] if y<0 else ['知行合一','经世致用']):
                        l.sign(text,x+.476,y,6.23-1.93*j,.373,'bsign',vertical=True,turn=pi/2,spacing=1.14)
                else:
                    for t0 in (0,pi/2,pi):
                        u=shift(l,x,y,t0)
                        u.block(0,-.463,.69,.026,1.145,1.781,'bboard' if x==17 else 'bslate')
                        for k in range(6):
                            u.block(-.04,-.467,.506+.084*sin(k),.014,2.73-k*.109,2.756-k*.109,'bslate')
    x,y=p.P['colonnade']['decoration']
    lathe(l,x,y,[(-.95,.273),(8.42,.25)],'bsteel',14)


def soffit(l):
    solid(l,box(1.08,-25.16,33.22,25.16),8.87,9.51,'bceiling')
    for x in np.linspace(1,33,9):
        l.block(x,0,.247,50.15,8.176,8.91,'ribs')
    for y in np.linspace(-25,25,11):
        l.block(17,y,32.37,.275,8.164,8.97,'ribs')
    for x in range(3,33,4):
        for y in (-22.5,-12.5,-2.5,7.5,17.5):
            l.block(x,y,.38,.55,8.79,8.9,'base')
            l.block(x,y,.28,.41,8.737,8.804,'boardlight')


def ground(base):
    with room(base,1,'架空柱廊、广场与低门厅坡道',evidence=p.BASIS,
              notes='首层原状标高与柱网按图。立字、柱套和室外台阶按活动照片拟合。') as l:
        l.m.props['museum_entry']=True
        outside(l)
        portico(l)
    with room(base,1,'架空层井字梁与灯',ceiling=True,evidence=p.BASIS) as l:
        soffit(l)
    with room(base,1,'首层门厅与西侧房间',evidence=p.BASIS) as l:
        upper=box(-33.1,-25.1,1.10,25.1).difference(p.LOWER)
        solid(l,upper,-1.665,0,'base','btile')
        solid(l,p.LOWER,-1.741,p.PIT,'bslate','bslate')
        glass(l,(-33,-25),(-33,25),0,6.51,[(27.45,3.58)])
        glass(l,(1,-15),(1,25),0,6.49,[(17.75,3.1)],key='bglass')
        glass(l,(-33,25),(1,25),0,6.51)
        glass(l,(-33,-25),(-25,-25),0,6.51)
        for s in (-1,1):
            wall(l,(-33,5*s),(-27,5*s),0,6.48,[(2,1.35,2.36)])
            wall(l,(-27,5 if s>0 else -20.26),(-27,20.26 if s>0 else -5),0,6.48,
                 [(2.92,1.29,2.36),(10,1.29,2.36)] if s>0 else [(5.26,1.29,2.36),(12.34,1.29,2.36)])
            wall(l,(-33,13*s),(-27,13*s),0,6.48)
        wall(l,(-25,25),(-25,5),0,6.48,[(7,1.42,2.36),(17.7,1.45,2.36)])
        wall(l,(-25,5),(1,5),0,6.48,[(5.5,1.41,2.36),(22,1.36,2.36)])
        for x in (-17,-12,-7):
            wall(l,(x,5),(x,15),0,6.48,[(5.3,1.22,2.35)])
        wall(l,(-25,15),(1,15),0,6.48,[(3,1.41,2.34),(10,1.34,2.34),(20,1.29,2.34)])
        wall(l,(-7,-15),(-7,5),0,6.45,[(17.84,2.42,2.65)])
        l.block(-6.84,-4.38,.29,9.64,0,5.68,'bmarble')
        l.block(-6.66,-4.38,.16,7.78,.99,4.48,'bscreen')
        l.sign('中南大学校史馆',-6.559,-4.38,2.94,.65,'bsign',turn=pi/2,spacing=1.23)
        l.sign('知行合一',-6.55,-5.52,2.03,.27,'bshine',turn=pi/2)
        l.sign('经世致用',-6.55,-3.26,2.03,.27,'bshine',turn=pi/2)
        for y in (-9.02,.27):
            lathe(l,-5.99,y,[(0,.615),(.21,.624),(.25,.54),(5.62,.54),(5.77,.65)],'bpanel',28)
        for x in (-20.2,-13.48):
            l.block(x,-1.75,3.27,.71,0,.53,'bmarble')
            l.block(x,-1.75,3.34,.755,.52,.62,'walnut')
        shafts(l,1,0,6.49)
        stairs(l,1)

def shafts(l,level,z,t):
    for j,hole in enumerate(p.CABINS):
        if level==4 and j==0:continue
        x,y=hole.centroid.coords[0]
        a,b,c,d=hole.bounds
        r=(d-b)/2
        n=1 if j==2 else 2
        z0=p.PIT if level==1 and j==2 else z
        u=shift(l,x,y,pi if j==0 or j==2 else 0)
        w=(c-a)/n
        u.block(0,0,c-a,d-b,z0,t,'bpanel')
        for k in range(n):
            x=(k+.5-n/2)*w
            u.block(x,-r,w*.85,.142,z0,z0+2.44,'bslate')
            for side in (-1,1):
                u.block(x+.311*side,-r-.096,.602,.066,z0,z0+2.29,'inox')
            u.block(x,-r-.084,.617,.084,z0+2.35,z0+2.57,'bchar')
            u.sign(str(level),x,-r-.131,z0+2.472,.152,'lampgold')
            u.block(x+w*.406,-r-.108,.117,.042,z0+.86,z0+1.38,'charcoal')
            for h in (.97,1.09):u.block(x+w*.406,-r-.136,.046,.016,z0+h,z0+h+.043,'lampgold')


def stairs(l,floor):
    for hole,z0,z1,count in p.returns(floor):
        a,b,c,d=hole.bounds
        steps=list(p.folded_runs(hole,z0,z1,count))
        for i,(x,y,z,t,w,run,sign,n) in enumerate(steps):
            flight(shift(l,x,y,-sign*pi/2),0,0,z,w,run,t-z,n,material='bmarble')
            u=x+sign*(run+.726)
            l.block(u,(b+d)/2,1.46,d-b,t-.214,t,'btile')
            if i+1<count:
                rail(l,(u+sign*.681,b,t),(u+sign*.681,d,t),pitch=1.08,light=True)
        l.block(c-.727,(b+d)/2,1.462,d-b,z0-.222,z0,'btile')
    if floor==1:return
    for x,y,z,angle,w,d,h,n in p.promenade(floor):
        flight(shift(l,x,y,angle),0,0,z,w,d,h,n,material='btile')
    if floor==2:
        l.block(-8.75,-.31,2.354,1.936,8.03,8.25,'btile')
        l.block(-8.51,9.18,3.04,4.627,9.668,9.90,'btile')
        for x in (-9.907,-7.61):
            rail(l,(x,-1.27,8.25),(x,.65,8.25),light=True)
        rail(l,(-10,6.90,9.9),(-10,11.5,9.9),light=True)
        return
    l.block(-8.51,-9.58,3.04,3.87,9.68,9.9,'btile')
    for v,t in [(-3.60,11.87),(2.15,13.85)]:
        l.block(-8.76,v+.85,2.31,1.72,t-.217,t,'btile')
        for x in (-9.873,-7.644):
            rail(l,(x,v,t),(x,v+1.70,t),light=True)
    l.block(-8.64,9.63,2.854,3.48,15.61,15.83,'btile')
    l.block(-15.35,9.62,2.72,3.29,17.096,17.315,'btile')
    rail(l,(-7.322,7.92,15.83),(-7.322,11.33,15.83))
    rail(l,(-7.322,11.33,15.83),(-10.05,11.33,15.83))
    rail(l,(-16.66,8.1,17.315),(-16.66,11.23,17.315))
    l.block(-15.47,3.49,3.08,2.47,p.FOURTH-.228,p.FOURTH,'btile')
    rail(l,(-14.01,2.31,p.FOURTH),(-14.01,4.68,p.FOURTH))
    rail(l,(-16.98,2.31,p.FOURTH),(-14.01,2.31,p.FOURTH))


def edges(l,z,n):
    for x in (-17.04,-6.96):
        gaps=[-11.5,11.5] if x<-12 else [-11.5,-10.32,-7.95,7.33,10.49,11.5]
        if n==4:
            gaps=[-11.5,2.38,4.64,11.5] if x<-12 else [-11.5,11.5]
        for a,b in zip(gaps[::2],gaps[1::2]):rail(l,(x,a,z),(x,b,z),light=True)
    for y in (-11.55,11.55):rail(l,(-17,y,z),(-7,y,z),light=True)


def benches(l,x,y,z,n=2):
    for i in range(n):
        b=shift(l,x+i*2.34,y)
        for u in (-.88,.88):b.block(u,0,.105,.524,z,z+.44,'bslate')
        for j in range(5):b.block(0,j*.117-.23,2.116,.105,z+.43,z+.516,'bwood')


def west(l,n,z,h):
    # On the original 3F plan, the research bays and the guest room sit
    # behind the lift lobby, on opposite sides of its cross passage.
    wall(l,(-25,5),(-25,24.62),z,z+h,[(2.57,1.22,2.2),(7.43,1.22,2.2),
         (12.46,1.22,2.2),(17.60,1.55,2.35)])
    wall(l,(-25,-2.24),(-25,-24.68),z,z+h,[(3.57,1.70,2.42),(17.2,1.27,2.24),
         (20.44,1.44,2.4)])
    for v in (5,10,15,20.36,-2.24,-17.3,-20.34):
        wall(l,(-32.98,v),(-25.01,v),z,z+h)
    if n==3:
        l.sign('贵宾室',-24.895,-7.40,z+1.64,.206,'bwalnut',turn=pi/2)
        for side in (-1,1):
            x=-29.06+side*2.15
            for i in range(5):
                y=-15.31+2.22*i
                l.block(x,y,.86,1.40,z+.048,z+.395,'bwalnut')
                l.block(x,y,.874,1.42,z+.386,z+.523,'foyer')
                for v in (-.685,.685):
                    l.block(x,y+v,.92,.12,z+.402,z+.682,'bwood')
                l.block(x+.417*side,y,.20,1.4,z+.45,z+1.067,'bpanel')
                l.block(x-side*.894,y+.75,.59,.67,z,z+.46,'walnut')
        l.block(-29.04,-3.02,3.50,.205,z+.92,z+2.96,'bchar')
    for y in (7.59,12.57,17.6):
        for x in (-31.19,-28.62):
            l.block(x,y,1.86,.82,z+.66,z+.756,'paleoak')
            for s in (-1,1):l.block(x+.78*s,y,.075,.71,z,z+.69,'bmetal')
            l.block(x,y+.12,.52,.072,z+.79,z+1.27,'bslate')
            l.block(x,y-1,.497,.518,z+.04,z+.438,'bslate')
    for s in (-1,1):
        y=s*20.
        wall(l,(-25,y),(-17,y),z,z+h,[(1.64,1.32,2.27),(6.59,1.22,2.27)])
        wall(l,(-21,y),(-21,s*24.81),z,z+h)
        for x in (-24.,-22.64,-19.86,-18.56):
            l.block(x,23.34*s,1.18,.76,z+.77,z+.92,'ribs')
            l.block(x,23.71*s,1.11,.073,z+1.02,z+1.91,'bpane')
    for hole in [*p.WEST,*p.CORES]:
        a,b,c,d=hole.bounds
        for y in (b-.081,d+.081):l.block((a+c)/2,y,c-a,.138,z,z+h,'roomwall')
        l.block(a-.045,(b+d)/2,.137,d-b,z,z+h,'roomwall')


def galleries(base):
    for n,z,t in [(2,p.SECOND,p.THIRD),(3,p.THIRD,p.FOURTH)]:
        label='二层过厅与楼梯 · 平面推定' if n==2 else '陈列厅、研究室与贵宾室'
        with room(base,n,label,evidence='上下层楼梯平台与柱网推定' if n==2 else p.BASIS,
                  notes='二层边界未获完整图纸。三层大空间层高与展陈隔断由室内照片推定。') as l:
            plate=box(-33.11,-25.08,1.11,25.08) if n==2 else box(-35.79,-27.81,35.79,27.81)
            gaps=p.WEST if n==2 else [*p.WEST,*p.CORES,p.VOID,p.WELL]
            solid(l,plate.difference(sh.union_all(gaps)),z-.272,z,'bpanel','btile')
            for x,y,kind in p.columns(False):
                if n==2 and x>1:continue
                if kind=='large':
                    lathe(l,x,y,[(z-.062,.371),(t-.199,.371)],'bpanel',16)
                else:l.block(x,y,.70,.70,z-.045,t-.247,'bpanel')
            for y in (-25.07,25.07):
                wall(l,(-33.03,y),(1.04,y),z,t-.18,key='bpanel')
            wall(l,(-33.01,-25.07),(-33.01,25.07),z,t-.18,key='bpanel')
            wall(l,(1.01,-25),(1.01,25),z,t-.18,
                 [(14.88,2.66,3.06),(35.21,2.66,3.06)] if n==3 else (),key='bpanel')
            west(l,n,z,3.06 if n==2 else 4.45)
            stairs(l,n)
            shafts(l,n,z,t-.18)
            if n==3:
                edges(l,z,n)
                for a,b in [((2.45,-4.05),(15.55,-4.05)),((2.45,4.05),(15.55,4.05)),
                             ((2.45,-4.05),(2.45,4.05)),((15.55,-4.05),(15.55,4.05))]:
                    glass(l,a,b,z,t-.23,pitch=1.25)
                benches(l,-21,-12.3,z)
                benches(l,-4,1.88,z)
            else:
                benches(l,-5,6,z)
                benches(l,-21,-7,z,1)
                benches(l,-15.48,7,z,3)
                # Fitted public landing. Keep the centre open between flights.
                for x,y in [(-21,6.98),(-4.71,-9.42),(-14.5,-8.55)]:
                    lathe(l,x,y,[(z,.516),(z+.082,.533),(z+.636,.701),(z+.724,.715)],'bmarble',16)
                    for j in range(7):
                        u=x+.421*sin(2*pi*j/7)
                        v=y+.421*cos(2*pi*j/7)
                        lathe(l,u,v,[(z+.686,.18),(z+1.004,.296),(z+1.25+.371*sin(j),.064)],'leaf3',7)
                for y in (-17.32,17.31):
                    l.block(-5.61,y,1.267,.713,z,z+.858,'bwood')
                    l.block(-5.61,y,1.287,.733,z+.833,z+.891,'btile')
        with room(base,n,'过厅灯槽与吊顶',ceiling=True,evidence='楼层关系及室内实景拟合') as l:
            cap=box(-33,-25,1,25).difference(sh.union_all([*p.WEST,*p.CORES,p.VOID]))
            h=z+(2.904 if n==2 else 4.39)
            solid(l,cap,h,h+.081,'bceiling')
            for y in (-17,-12,-7,-2,3,8,13,18):
                for x in (-30,-22,-4):
                    l.block(x,y,2.37,.287,h-.073,h,'striplight')
