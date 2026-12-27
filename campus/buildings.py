"""Footprint walls, special roof sections and photographed details for LN and YL."""
from math import atan2, cos, pi, radians, sin
import json
import mapbox_earcut as earcut
import numpy as np
from shapely.geometry import Point,box

from layout import DATA, ENTRIES, ENTRANCES, NAMES, OIDS
from geometry import Mesh, PALETTE, dirside, disk, ring, rot
from architecture import facade
from axis import gate,library
from heritage import historic
import residence

PALETTE.update(clay='ad674d', slate='666262', ridge='8d7565', ochre='c79162',
               coral='dc8670', honey='d2a14c', ivory='f3e6cf', pool='6fbbcb',
               inkblue='305263', moss='69885c', red='ae4436', jade='33746a',
               pewter='9aa8ac', chalk='f2f0e6', brass='c99b55', cocoa='765349')
SIGNS=json.loads((DATA/'lettering.json').read_bytes())


class Local:
    def __init__(self,m,x,y,a):
        self.m,self.x,self.y,self.a=m,x,y,a

    def xyz(self,u,v,z):
        return (*rot(self.x,self.y,self.a,u,v),z)

    def block(self,u,v,l,w,z0,z1,key):
        self.m.block(*self.xyz(u,v,0)[:2],l,w,z0,z1,key,self.a)

    def face(self,pts,key):
        self.m.face([self.xyz(*p) for p in pts],key)

    def beam(self,p,q,w,key,h=None):
        self.m.beam(self.xyz(*p),self.xyz(*q),w,key,h)

    def sign(self,text,u,v,z,size,color='charcoal',*,turn=0,spacing=1.0,vertical=False):
        # Baseline is u, obverse looks toward -v. Never paint a third-party texture.
        a,b=cos(turn),sin(turn)
        for loops in SIGNS[text]:
            ends=np.cumsum(list(map(len,loops)),dtype=np.uint32)
            xy=np.concatenate(loops).astype(np.float64)/200
            index=earcut.triangulate_float64(xy,ends).reshape(-1,3)
            k=round(xy[:,0].mean()+(len(text)-1)*.5)-(len(text)-1)*.5
            xy[:,0]-=k
            xy[:,1 if vertical else 0]+=(-1 if vertical else 1)*k*spacing
            points=[self.xyz(u+a*x,v+b*x,z+y) for x,y in xy*size]
            self.m.add(points,index.tolist(),color)

    def hip(self,u,v,l,w,z,r,key='slate',vertical=False,dormers=0):
        """Four pitched planes with eaves and ridge caps, long axis along u."""
        def point(i,j,h):
            return (u-j,v+i,z+h) if vertical else (u+i,v+j,z+h)
        a,b=l/2,w/2
        p,q,d,e=[point(i,j,0) for i,j in [(-a,-b),(a,-b),(a,b),(-a,b)]]
        h=point(max(0,a-b*.82),0,r)
        g=point(min(0,-a+b*.82),0,r)
        for loop in [[p,q,h,g],[q,d,h],[d,e,g,h],[e,p,g]]:
            self.face(loop,key)
        self.block(u,v,w if vertical else l,l if vertical else w,z-.27,z,'ivory')
        for c,t in [(p,g),(q,h),(e,g),(d,h),(g,h)]:
            self.beam(c,t,.24,'ridge')
        for dx in np.linspace(-a+b+5,a-b-5,dormers):
            for s in (-1,1):
                self.block(u+dx,v+.64*b*s,2.7,2.7,z+.66,z+r*.75,'clay')
                self.block(u+dx,v+(.64*b+1.39)*s,1.64,.14,z+r*.38,z+r*.69,'shade')
                self.block(u+dx,v+.64*b*s,3.2,3.12,z+r*.75,z+r*.75+.26,'slate')


def punched(m,p,n,h,wall,*,step=3.6,flat=False,elevation=0):
    from envelope import exterior
    exterior(m,p,n,h,wall,step=step,flat=flat,elevation=elevation)


def first(m,e,l):
    punched(m,e.shape,4,15.15,'pewter',step=3.8)
    l.hip(0,7.8,106,21.6,15.16,3.04,'ridge')
    l.hip(0,-26,34,19,15.17,2.65,'ridge')
    l.block(-.5,17,12.4,7.4,.45,16.45,'wall')
    l.hip(-.5,17.9,15,10.6,16.42,2.15,'ridge')
    for z in [1,5,8.69,12.42]:
        l.block(-.5,20.76,7.8,.27,z,z+2.4,'glass')
        for dx in range(-4,5):
            l.block(dx-.5,20.94,.13,.1,z,z+2.45,'tile')
    for x in np.arange(-46,46,7.6):
        if abs(x)>8:
            l.block(x,17.43,.46,.6,.44,15.18,'base')
    l.block(-.5,22,14,4.96,3.69,4.27,'dark')
    l.sign('第一教学楼',-.5,24.52,3.98,.51,'light',turn=pi,spacing=1.21)
    l.block(-.5,20.91,8.1,.58,.64,3.69,'shade')
    for u in (-5.4,-2.7,2.7,5.4):
        l.block(u-.5,23.1,.57,.57,.1,3.7,'light')
    for j in range(5):
        l.block(-.5,26.66-.6*j,14.1,.62,0,.16+j*.15,'paver')


def gym(m,e,l):
    punched(m,e.shape,1,6.9,'tile',step=5.3)
    for x in np.arange(-14,23,2.71):
        z=15.2-5.8*((x-4)/19)**2
        l.block(x,-30.94,2.72,.42,6.83,z,'glass')
        l.block(x-1.31,-31.24,.29,.42,5.28,z,'tile')
    for dx in range(38):
        x=dx-15
        l.block(x,0,1.02,63,6.82,15.6-5.9*((x-4)/19)**2,'tile')
    l.block(3,-31.2,39,3,3.8,4.21,'wall')
    l.block(3,-31.59,35,.49,4.14,6.97,'tile')
    l.sign('体育馆',3,-31.875,5.62,2.41,'brass',spacing=1.76)


def marker(m,e,l):
    m.prism(e.shape,-.1,.32,'soil')
    m.prism(ring(e.shape,.54),.32,.6,'stone')


def auditorium(m,e,l):
    # The street facade is a broad upper strip with entrance doors underneath.
    m.prism(e.shape,.03,10.8,'tile')
    l.block(4,0,51.5,23.8,10.8,13.27,'pewter')
    l.block(4,0,52.5,24.8,13.27,13.7,'roof')
    l.block(-25.5,0,11.1,25,.1,10.92,'ivory')
    l.block(-31.11,0,.47,20.9,.4,3.93,'red')
    for j in range(-9,10,3):
        l.block(-31.35,j,.17,2.4,.41,3.42,'shade')
        l.block(-31.47,j,.08,.1,.41,3.42,'cocoa')
    l.block(-32.1,0,4.9,24,4,4.49,'stone')
    l.block(-32.2,0,5.12,24.3,4.51,4.94,'red')
    for j in range(-10,11,4):
        l.block(-31.1,j,.33,3.42,5.53,9.24,'sky')
        for dy in [-.84,0,.84]:
            l.block(-31.32,j+dy,.11,.14,5.53,9.32,'tile')
        l.block(-31.35,j,.22,3.47,7.14,7.37,'tile')
    for j in range(-12,13,4):
        l.block(-31.39,j,.77,.62,4.94,10.75,'light')
    l.block(-31.22,.1,.93,25.8,10.49,11.01,'wall')
    l.block(-32.31,0,1,5.7,4.2,5.55,'red')
    l.sign('礼堂',-32.85,0,4.91,1.03,'ivory',turn=-pi/2,spacing=1.38)
    for s in (-1,1):
        for j in range(-15,29,5):
            l.block(j,12.5*s,1.38,.4,.5,8.6,'pewter')
            l.block(j,12.73*s,1.16,.15,2.7,8.14,'glass')
    for j in range(4):
        l.block(-35.48+j*.82,0,.84,21.1,-.26,.25+.13*j,'paver')


def canteen(m,e,l):
    facade(m,e.shape,4,18.6,wall='dark',style='campus',pitch=4.3)
    # Steps and trussed shade on the entry side. Rise and axis are approximate.
    l=Local(m,*rot(l.x,l.y,l.a,-6,0),l.a)
    for k in range(4):
        v=4.5*k
        l.block(32.5,2,10.9,34,v+.1,v+.49,'wall')
        for u in (-13,13):
            l.block(37.1,u,.7,.68,v,v+4.68,'light')
        s=(-1)**k
        for j in range(16):
            l.block(36,s*(-11.25+1.5*j),3,1.6,v+j*.278,v+.43+j*.278,'light')
    for j in range(14):
        v=-16+j*2.7
        z=20.1-.008*v*v
        l.block(36,v,18,2.72,z-.25,z,'chalk')
        l.beam((28,v,17.4),(43,v,z-.28),.24,'coping')
        l.beam((28,v,z),(43,v,17.3),.19,'light')
        if j%4==1:
            l.block(42,v,.44,.44,0,z,'light')
    l.block(37.8,-14.71,1.12,3.28,.13,18.6,'charcoal')
    l.sign('二食堂',38.45,-14.71,10.8,1.67,'brass',turn=pi/2,vertical=True,spacing=1.91)
    for j in range(19):
        l.block(38+j*.44,16.5,.46,5,-.08,4.52-.227*j,'tile')
    for v in (13.94,19.1):
        l.beam((38,v,5.3),(46.35,v,1.02),.24,'tile')


def other(m,e,l):
    style=e.style
    if style in ['red','office']:
        z=e.height-3.2
        punched(m,e.shape,e.floors,z,'clay',step=4.3)
        if style=='office':
            l.hip(0,-4.6,87,18.3,z,3,'ridge')
            l.hip(-1,-5,25,20,z+.33,3.51,'ridge',vertical=True)
            l.hip(0,16.3,28,17,z,3,'ridge')
            l.block(-.6,-15.5,18,3.2,0,z+.41,'ivory')
            for dx in range(-6,7,3):
                for j in range(4):
                    h=j*3.85
                    l.block(dx-.6,-17.17,1.94,.21,h+.53,h+3,'glass')
                    l.block(dx-.6,-17.3,.114,.11,h+.54,h+3,'tile')
                    if j==3:
                        for step in range(9):
                            x=step/4.-1
                            l.block(dx-.6+x*.91,-17.17,.238,.21,h+2.92,
                                    h+3.05+.89*(1-x*x)**.5,'glass')
            l.block(-.5,-17.7,7.1,3,3.08,3.58,'tile')
            for dx in [-3,2]:
                l.block(dx,-18.61,.52,.45,.04,3.1,'brick')
        elif e.i==382877670:
            l.hip(0,0,85,21.2,z,3.2,'ridge')
            for u in (-49,49):
                l.hip(u,0,18,15,z,2.39,'ridge')
            l.block(0,-10.6,30,2.29,.04,4.02,'shade')
            l.block(0,-11.26,32,4,3.94,4.41,'stone')
            for u in [-13,-7,7,13]:
                l.block(u,-12,.65,.65,.03,4.05,'base')
            l.block(0,-10.69,3.08,1.7,4.49,z,'red')
            l.sign('冶金馆',0,-11.59,z-4.1,1.37,'ivory',vertical=True,spacing=1.56)
            for j in range(16):
                h=(j+1)*.147
                l.block(0,-23.2+j*.66,21.2,.68,-.72,h,'stone')
                for u in (-10.45,10.45):
                    l.block(u,-23.2+j*.66,.47,.67,h,h+.64,'tile')
            for u in (-10.45,10.45):
                l.beam((u,-23.4,.99),(u,-12.78,3.2),.28,'ivory')
            l.beam((0,-23.4,.2),(0,-12.78,2.46),1.96,'paver',.14)
        elif e.i==218454589:
            l.hip(-1,0,97,18.35,z,2.52,'ridge')
            l.block(-2,-2.6,21,20,.06,z+1.6,'clay')
            l.hip(-2,-2.6,22,22,z+1.6,1.62,'ridge',vertical=True)
            for dx in np.arange(-8,6,3.15):
                l.block(dx,-12.83,2.33,.48,.87,z+1.21,'glass')
                for t in np.arange(1.5,z+1,3.42):
                    l.block(dx,-13.11,2.46,.29,t,t+.52,'tile')
            l.block(-2,-14.5,19,5,3.81,4.39,'pewter')
            l.block(-2,-13,13,.99,.31,3.79,'dark')
            for dx in (-10,-6,2,6):
                l.block(dx,-16.2,.66,.55,.02,3.91,'tile')
            l.sign('采矿楼',-2,-17.08,4.11,.5,'ivory',spacing=1.21)
        else:
            # Eaves follow each footprint. Nested bands handle irregular wings.
            for j in range(12):
                q=e.shape.buffer(.64-.75*j,join_style=2,mitre_limit=2)
                if q.is_empty:break
                m.prism(q,z+j*.267,z+(j+1)*.267,'clay','ridge')
    elif style=='bridge':
        m.prism(e.shape,4.1,e.height,'tile','zinc')
    else:
        flat=style in ('flat','shenghua-flat')
        color='wall' if flat else 'tile' if e.i%3 else 'brick'
        if style=='shenghua-flat':
            color='ivory' if e.i%2 else 'tile'
        punched(m,e.shape,e.floors,e.height,color,flat=True,step=3.46 if flat else 4.21)
        attic=residence.roofwork(m,e,l) if style=='shenghua-flat' else False
        if not attic and e.shape.area>550 and e.floors>2:
            v=e.shape.buffer(-5.3)
            if not v.is_empty:
                d=v.representative_point()
                m.block(d.x,d.y,7,4.9,e.height,e.height+2.4,'wall',l.a)
                m.block(d.x,d.y,7.55,5.2,e.height+2.4,e.height+2.63,'coping',l.a)
        if style=='sanyi':
            m.prism(disk(-1420,1865,15,16),e.height-.36,e.height+.64,'coping','zinc')
            for dy in (-12.2,12.2):
                m.block(-1408,1865+dy,6.3,6.2,0,e.height,'zinc')
            for z in np.arange(3.8,e.height,4.2):
                m.block(-1404,1865,1.6,19.2,z,z+.68,'coping')
            m.block(-1403,1865,.41,18.8,e.height-4.2,e.height-.46,'inkblue')
            Local(m,-1402.75,1865,pi/2).sign('三一大楼',0,0,e.height-2.33,1.9,'light',spacing=1.35)
        if e.i in (382796820,382863566):
            x,y,a,d=max(dirside(e.shape),key=lambda v:v[-1])
            panel=Local(m,*rot(x,y,a,d/2,-.46),a)
            panel.block(0,0,9,1.25,3.47,4.61,'inkblue')
            panel.sign('第三教学楼' if e.i==382796820 else '第二教学楼',0,-.66,4.05,.94,'light')
        if style=='shenghua':
            for u in (-21,21):
                m.prism(disk(*l.xyz(u,-7,0)[:2],11.6,12),.25,e.height+.63,'light','zinc')
            l.block(0,-11,21,2,0,e.height-1.5,'glass')
            for u in np.linspace(-10,10,11):
                l.block(u,-12,.14,.28,0,e.height-1.42,'metal')
            l.sign('升华楼',21,-18.69,e.height-4,1.42,'inkblue',vertical=True,spacing=1.16)


def yunlu(m,e,l):
    # CIVH-02 shows a single straight facade, with a low projecting canopy.
    # Use the spur in the footprint for the entrance, not a five-storey bay.
    z=e.height
    w=z/5
    l.block(0,1,52.75,39.6,0,z-.44,'plaster')
    l.block(0,1,53.3,40,z-.44,z,'ivory')
    l.block(0,1,52.75,39.5,z,z+.08,'roof')
    l.block(0,1,53,39.8,0,.67,'base')
    l.block(0,-18.86,52.6,.26,z-1.84,z-.47,'terra')
    pitch=4.04
    for j in range(14):
        u=(j-6.5)*pitch
        l.block(u,-19.1,.64 if 4<=j<=9 else .45,.65,.12,z-.35,'tile')
    for j in range(-6,7):
        u=j*pitch
        for k in range(5):
            if not k and abs(j)<2:continue
            h=k*w+1.35
            if k==4:
                poly=[(u+1.48*a,-19.025,h+1.6+1.05*(1-a*a)) for a in np.linspace(1,-1,11)]
                for p,q in zip(poly,poly[1:]):
                    l.face([p,q,(u,-19.025,h+1.59)],'plaster')
                    l.beam(p,q,.108,'tile')
            l.block(u,-19.026,2.96,.15,h-.16,h+1.89,'tile')
            l.block(u,-19.13,2.78,.1,h,h+1.74,'glass')
            l.block(u,-19.2,2.78,.05,h+1.42,h+1.48,'ivory')
            for a in [-1,0,1]:l.block(u+a*.682,-19.21,.066,.09,h,h+1.46,'ivory')
            if k and not (k==1 and abs(j)<3):
                l.block(u+(1 if j%2 else -1),-19.34,.95,.51,h-.92,h-.29,'pewter')
                l.block(u+(1 if j%2 else -1),-19.61,.64,.05,h-.86,h-.37,'zinc')
    for k in range(5):
        level=k*w+1.26
        for j in range(-6,7):
            l.block(j*pitch,20.84,2.6,.15,level,level+1.83,'glass')
        for side in (-1,1):
            for j in range(-4,5):
                l.block(side*26.42,1+j*4.29,.18,2.7,level,level+1.88,'glass')
    l.block(-.7,-21.4,12.5,5.24,.05,4.23,'wall')
    l.block(-.7,-24.03,9.26,.29,.12,3.12,'shade')
    for j in range(-2,3):l.block(j*2.21-.7,-24.16,.17,.22,.16,3.12,'brass')
    l.block(-.7,-24.06,11,.19,3.51,4.11,'ink')
    for j in [-1,1]:
        l.block(-.7+j*6.52,-25,.98,1.29,-1.05,4.54,'cream')
    l.block(-.7,-23.17,15.12,7.96,4.44,5.86,'pewter')
    l.block(-.7,-27.18,12.74,.08,4.52,5.78,'wall')
    for j in range(-3,4):l.block(-.7+j*1.74,-26.76,.055,.06,5.79,6.72,'pewter')
    l.sign('云麓学术交流中心',-.7,-26.9,6.77,1.16,'red',spacing=1.21)
    for j in [-1,1]:
        l.block(j*17,-22.24,12.7,1.7,-1.47,1.33,'terra')
        l.block(j*17,-22.24,12.44,1.64,1.33,2.42,'hedge')


def generate(ground,entries=ENTRIES):
    for e in entries:
        g=e.shape
        group=('10 | 岳麓山建筑' if e.code=='YL' else '11 | 麓南建筑')
        label=NAMES[e.code]+' · '+e.name
        base=ground.base(g)
        m=Mesh(group,label,campus=e.code,role='building',osm=OIDS[e.i],
               floors=str(e.floors) if e.floors else '在建',basis=e.basis,
               height_m=e.height,refs=e.refs,notes=e.notes,base_m=base,style=e.style)
        a={'first':4.7,'heritage':7.2,'office':7.2,'library':8.2,'gate':5.4,
           'gym':9.6,'hall':6.3,'depot':7.43,'shenghua':6.9,'canteen':-132,'yunlu':7.1}.get(e.style)
        if e.i in (218454589,382877670):a=8.1
        if a is None:
            angle=max(dirside(g),key=lambda v:v[-1])[2]%pi
        else:angle=radians(a)
        local=Local(m,g.centroid.x,g.centroid.y,angle)
        if e.style not in ('bridge','gate','site','tiered','depot'):
            m.prism(g,-3.4,.015,'base')
        if e.style=='depot':
            import approach
            approach.depot(m,e,local,ground)
        elif e.style=='tiered':
            x,y,u,v=g.bounds
            cuts=np.linspace(y-1,v+1,8)
            for j,(a,b) in enumerate(zip(cuts,cuts[1:])):
                part=g.intersection(box(x-1,a,u+1,b))
                start=len(m.v)
                m.prism(part,-4,.02,'base')
                delta=round(ground.base(part)*2)*.5-base
                punched(m,part,e.floors,e.height,'tile' if j%2 else 'plaster',step=3.6,flat=True,elevation=delta)
                for k in range(start,len(m.v)):
                    a,b,h=m.v[k]
                    m.v[k]=a,b,h+delta
        elif e.style=='pool':
            m.prism(g,0,.24,'paver')
            m.prism(g.buffer(-2),.24,.4,'pool')
            m.prism(ring(g,.45),.3,2.1,'tile')
        else:
            func={'heritage':historic, 'first':first,'gate':gate,'library':library,
                  'southhall':residence.cluster,'foyer':residence.foyer,
                  'gym':gym,'site':marker,'canteen':canteen,'hall':auditorium,
                  'yunlu':yunlu}.get(e.style,other)
            func(m,e,local)
        obj=m.finish()
        obj.location.z=base
