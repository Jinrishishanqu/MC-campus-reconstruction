"""Footprint walls, special roof sections and photographed details for LN and YL."""
from math import atan2, cos, pi, radians, sin
import json
import mapbox_earcut as earcut
import numpy as np
from shapely.geometry import Point,box

from layout import DATA, ENTRIES, ENTRANCES, NAMES, OIDS
from geometry import Mesh, PALETTE, dirside, disk, ring, rot
from architecture import facade
from axis import gate
from interiors import library_plan as ylib
from interiors import mining_plan as mine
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

    def sign(self,text,u,v,z,size,color='charcoal',*,turn=0,spacing=1.0,vertical=False,relief=0):
        # Baseline is u, obverse looks toward -v. Never paint a third-party texture.
        # Keep the plane of each architectural inscription. Its original
        # triangles stay in the mesh. Converters can separate those strokes
        # from a wall or an unrelated object using the same finish.
        if size>=.2 and not text.isdecimal():
            marks=json.loads(self.m.props.get('lettering','[]'))
            marks.append(dict(text=text,material=color,centre=self.xyz(u,v,z),angle=self.a+turn,
                              size=size,spacing=spacing,vertical=vertical,relief=relief))
            self.m.props['lettering']=json.dumps(marks,ensure_ascii=False,separators=(',',':'))
        a,b=cos(turn),sin(turn)
        for loops in SIGNS[text]:
            ends=np.cumsum(list(map(len,loops)),dtype=np.uint32)
            xy=np.concatenate(loops).astype(np.float64)/200
            index=earcut.triangulate_float64(xy,ends).reshape(-1,3)
            k=round(xy[:,0].mean()+(len(text)-1)*.5)-(len(text)-1)*.5
            xy[:,0]-=k
            xy[:,1 if vertical else 0]+=(-1 if vertical else 1)*k*spacing
            points=[self.xyz(u+a*x,v+b*x,z+y) for x,y in xy*size]
            faces=index.tolist()
            if relief:
                # Extend the actual glyph contours, including counters. A sign
                # intended to stand free should still have sides when orbited.
                edges=set()
                for t in faces:
                    for i,j in zip(t,t[1:]+t[:1]):
                        if (j,i) in edges:edges.remove((j,i))
                        else:edges.add((i,j))
                n=len(points)
                dx,dy=-sin(turn+self.a)*relief,cos(turn+self.a)*relief
                points+=[(px+dx,py+dy,pz) for px,py,pz in points]
                faces+=[tuple(i+n for i in reversed(t)) for t in faces]
                faces.extend((j,i,i+n,j+n) for i,j in sorted(edges))
            self.m.add(points,faces,color)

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
    from interiors import theatre
    theatre.build(m,e,l)


def canteen(m,e,l):
    from interiors import dining
    dining.build(m,e,l)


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
    from interiors.college_plan import PLANS
    for e in entries:
        g=e.shape
        group=('10 | 岳麓山建筑' if e.code=='YL' else '11 | 麓南建筑')
        label=NAMES[e.code]+' · '+e.name
        library=e.style in ('library','booktower')
        base=ylib.BASE if library else ground.base(g)
        if e.i==mine.OWNER:base=mine.BASE
        if e.i==382877671:
            from interiors import chemical
            base=chemical.BASE
        m=Mesh(group,label,campus=e.code,role='building',osm=OIDS[e.i],
               floors=str(e.floors) if e.floors else '在建',basis=e.basis,
               height_m=e.height,refs=e.refs,notes=e.notes,base_m=base,style=e.style)
        a={'first':4.7,'heritage':7.2,'office':7.2,'gate':5.4,
           'gym':9.6,'hall':6.3,'depot':7.43,'shenghua':6.9,'canteen':-132,'yunlu':7.1}.get(e.style)
        if e.i==382877670:a=8.1
        if e.i in PLANS:a=PLANS[e.i].angle
        if a is None:
            angle=max(dirside(g),key=lambda v:v[-1])[2]%pi
        else:angle=radians(a)
        local=Local(m,g.centroid.x,g.centroid.y,angle)
        if not library and e.style not in ('bridge','gate','site','tiered','depot','canteen','dorm','taohua','mining','chemical'):
            # The western wall of B faces the lower C terrace.
            m.prism(g,-5.3 if e.i==476828022 else -3.4,.015,'base')
        if library:
            from interiors import yuelu_library
            yuelu_library.build(m,e,Local(m,*ylib.ORIGIN,ylib.A))
        elif e.i==mine.OWNER:
            from interiors import mining
            mining.build(Local(m,*mine.ORIGIN,mine.A),ground)
        elif e.i==382877671:
            chemical.build(m)
        elif e.i in PLANS:
            from interiors import first,second,third
            {382786877:first,382863566:second,382796820:third}[e.i].build(m,e,local)
        elif e.style=='taohua':
            from interiors import taohua
            taohua.build(m)
        elif e.style=='dorm':
            from interiors import dormitories
            dormitories.build(m,e)
        elif e.style=='depot':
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
            func={'heritage':historic, 'gate':gate,
                  'southhall':residence.cluster,'foyer':residence.foyer,
                  'gym':gym,'site':marker,'canteen':canteen,'hall':auditorium,
                  'yunlu':yunlu}.get(e.style,other)
            func(m,e,local)
        obj=m.finish()
        obj.location.z=base
