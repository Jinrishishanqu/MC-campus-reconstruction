"""Water plants, vines and bamboo. The leaf sets are replaceable instances."""
from math import pi,tau,cos,sin,sqrt
import random
import numpy as np
import shapely as sh
from shapely.geometry import Point,LineString,Polygon,box
from layout import GEOM,NORTH_ROADS,ENTRIES,TRACKS,WATER_Z
from geometry import PALETTE,rot
from fixtures import LIBRARY,lathe,place
from trees import plant
from craft import pipe

PALETTE.update(lily='5a8348',nelumbo='75944a',youngpad='9baa56',waterleaf='386f50',
               pinkbud='db6283',petal='f8d4d3',bloom='ec8ea0',pollen='eeb346',
               bamboolime='809638',bamboogreen='425b24',bamboostem='a7a26c',
               bamboo='5c7734',vinewood='664728',grape='47682d',fernleaf='618639',
               shore='897b6e',riverstone='746a56')


def lotus(l,seed):
    rng=random.Random(441+seed*371)
    def leaf(x,y,r,h,a,tilt,col):
        n=14
        def ring(j,f):
            c=a+tau*j/n
            return l.xyz(x+cos(c)*r*f,y+sin(c)*r*f,h+tilt*cos(c-a)*f+r*f*f*(.285+.217*sin(5*c)+.081*cos(9*c)))
        inner=[ring(j,.58) for j in range(n)]
        outer=[ring(j,1+.057*sin(2*j)) for j in range(n)]
        vertices=[l.xyz(x,y,h)]+inner+outer
        faces=[(0,j+1,(j+1)%n+1) for j in range(n)]
        faces+=[(1+j,j+1+n,(j+1)%n+n+1,(j+1)%n+1) for j in range(n)]
        l.m.add(vertices,faces,col)
        l.beam((x+.075*cos(a),y+.075*sin(a),-.126),(x,y,h+.014),r*.074,'bamboo')
    for i in range(21):
        t=i*2.39996
        x,y=cos(t)*sqrt(i)*.334,sin(t)*sqrt(i)*.334
        f=rng.uniform(.164,.381)
        h=rng.uniform(.015,.074) if i%3 else rng.uniform(.158,.571)
        leaf(x,y,f,h,t,rng.uniform(-.31,.31)*min(h,.212),rng.choice(('lily','nelumbo','youngpad','waterleaf')))
    for i in range(1 if seed==0 else 2 if seed%3==1 else 0):
        x,y=rng.uniform(-.76,.66),rng.uniform(-.66,.74)
        z=rng.uniform(.469,.872)
        l.beam((x-.045,y+.125,-.047),(x,y,z),.016,'fernleaf')
        if i==1:
            lathe(l,x,y,[(z,.022),(z+.073,.051),(z+.13,.041),(z+.195,.001)],'pinkbud',7)
            continue
        lathe(l,x,y,[(z,.02),(z+.079,.042),(z+.093,.039)],'pollen',7)
        for j in range(12):
            a=j*2.39996
            u=.134 if j<7 else .085
            h=.104 if j<7 else .151
            def p(d,s,t):
                return x+u*d*cos(a)+s*sin(a),y+u*d*sin(a)-s*cos(a),z+h*t
            l.face([p(0,0,0),p(.45,.043,.3),p(.75,.024,.74),p(.94,0,.78),
                   p(.75,-.024,.74),p(.45,-.043,.3)],'petal' if j%3 else 'bloom')
            l.face([p(.75,.024,.74),p(1.11,0,1),p(.75,-.024,.74),p(.94,0,.78)],'pinkbud')


def bamboo(l,k):
    rng=random.Random(k*14126+6160)
    for j in range(8):
        a=2.39996*j
        x,y=cos(a)*j*.058,sin(a)*j*.058
        bend=rng.uniform(.27,1.14)
        h=rng.uniform(2.54,4.07)
        def p(t):return x+t*t*bend*cos(a),y+t*t*bend*sin(a),h*t
        pipe(l,[p(t) for t in np.linspace(-.018,1,9)],np.linspace(.023,.009,9),'bamboo',5)
        for i in range(1,14):
            t=i/14
            l.beam(p(t-.002),p(t+.002),.052-.031*t,'bamboostem')
            if t<.38:continue
            x0,y0,z0=p(t)
            b=a+i*2.397
            pt=x0+.366*cos(b),y0+.366*sin(b),z0+.327
            l.beam(p(t),pt,.008,'bamboogreen')
            for r in range(7):
                c=b-.946+r*.304
                tx,ty=cos(c),sin(c)
                d=rng.uniform(.24,.56)
                u,v,z=pt
                tip=u+tx*d,v+ty*d,z+rng.uniform(-.25,.122)
                l.face([pt,(u+tx*d*.4+ty*.061,v+ty*d*.4-tx*.061,z+.096),
                        tip,(u+tx*d*.4-ty*.061,v+ty*d*.4+tx*.061,z+.096)],
                       rng.choice(('bamboogreen','bamboo','bamboolime')))


def vine(l,k):
    rng=random.Random(k*588+164)
    for j in range(12):
        a=2.4*j
        radius=rng.uniform(.76,1.28)
        p=(.07,.137,.036)
        for r in range(9):
            f=(r+1)/9
            b=a+.35*sin(f*10)
            u,v=radius*f*cos(b),radius*f*sin(b)
            h=.058+sin(f*pi)*.168-(.414 if j%3==0 else .066)*f**3
            l.beam(p,(u,v,h),.018,'vinewood')
            p=(u,v,h)
            for d in (-1,1):
                c=a+d*rng.uniform(.68,1.55)
                tx,ty=cos(c),sin(c)
                z=h+rng.uniform(-.062,.094)
                l.face([p,(u+.09*tx+.1*ty,v+.09*ty-.1*tx,z),
                        (u+tx*.25,v+ty*.25,z-.039),
                        (u+.09*tx-.1*ty,v+.09*ty+.1*tx,z)],
                       rng.choice(('grape','fernleaf','bamboogreen')))


def rock(l,k):
    rng=random.Random(k*71+219)
    n=7
    pts=[]
    for j in range(4):
        for i in range(n):
            a=tau*i/n+j*.17
            radius=(.87,1.05,.91,.68)[j]*rng.uniform(.83,1.12)
            h=(-.66,.09,.74,.91)[j]+rng.uniform(-.082,.096)
            pts.append((radius*cos(a),radius*sin(a),h))
    l.m.add(pts,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
                  for j in range(3) for i in range(n)]+[tuple(range(3*n,4*n)),tuple(range(n))[::-1]],
            ('shore','riverstone','stone','base')[k%4])


LIBRARY.update(lotus=('荷叶与花',lotus),bamboo=('丛竹',bamboo),vine=('廊架藤蔓',vine),rock=('驳岸石',rock))


def patches(code,area,z,spacing,refs):
    rng=random.Random(1+len(area.wkt))
    x0,y0,x1,y1=area.bounds
    for y in np.arange(y0,y1,spacing):
        for x in np.arange(x0,x1,spacing):
            px,py=x+rng.uniform(-.9,.9),y+rng.uniform(-.9,.9)
            if not area.contains(Point(px,py)):continue
            if rng.random()<.247+.21*sin(px*.92)+.133*cos(py):continue
            s=rng.uniform(.73,1.29)
            place(code,'lotus',(px,py,z),rng.uniform(0,tau),
                  (s,s,s*rng.uniform(.84,1.13)),rng.randrange(6),
                  'planting',waterside=True,refs=refs)


def banks(ground,c,shape,pond,z):
    rng=random.Random(18429 if c=='LN' else 8881)
    u=rng.uniform
    rim=sh.LineString(sh.segmentize(pond.exterior,2).coords)
    if c=='LN':
        region=Polygon([(-363,832),(-351,834),(-349,848),(-344,856),
                        (-334,866),(-347,878),(-367,871),(-372,847)])
        patches(c,region.intersection(pond.buffer(-1.58)).difference(shape.buffer(1.62)),
                z,2.31,'LN2-02 / LN2-03')
        # Local boulder revetment by the moon gate.
        for i in range(56):
            px=-340+i*.818
            edge=rim.intersection(LineString([(px,880),(px,855)]))
            if edge.geom_type!='Point':continue
            x,y=edge.x,edge.y
            if shape.distance(edge)<.39:continue
            place(c,'rock',(x,y,z+.12),u(-.15,.66),(u(.44,.842),.43,u(.36,.687)),i%4,waterside=True)
    else:
        # One rectangular floating leaf patch east of the opposite bank.
        region=box(-1129.76,1972.85,-1119.63,1985.37)
        patches(c,region.intersection(pond.buffer(-1.85)),z,2.32,'YL2-03')

    paths=[g for _,_,g,_ in NORTH_ROADS if g.distance(pond)<14]
    block=sh.union_all([g.buffer(3.32) for g in paths]+[shape.buffer(2.51),
          *[e.shape.buffer(3.4) for e in ENTRIES if e.shape.distance(pond)<20]])
    if c=='LN':
        block=block.union(box(-321,866,-301,875)).union(LineString(
            [(-337,872),(-341,879),(-332,892),(-311,896)]).buffer(2.69))
    else:block=block.union(box(-1104,2004,-1088,2012))
    band=pond.buffer(4.51 if c=='LN' else 3.19).exterior
    for i,d in enumerate(np.arange(1,band.length,5.46)):
        q=band.interpolate(d+u(-.93,.93))
        if block.contains(q):continue
        x,y=q.x,q.y
        plant(c,x,y,ground(x,y),u(3.87,5.41),'park' if i%5 else 'street')
        for j in range(2):
            r=band.interpolate(d+j*1.469)
            if block.contains(r):continue
            place(c,'shrub',(r.x,r.y,ground(r.x,r.y)),d,
                  (u(.9,1.322),u(1.04,1.725),u(1.034,1.94)),i%4,'planting',waterside=True)
    if c=='LN':
        for x,y in ((-321.61,870.24),(-320.39,872.43),(-322.29,873.9),(-300.543,880.72),
                    (-304.27,875.94),(-317.84,875.38),(-305.79,877.87),(-298.14,885.3)):
            plant(c,x,y,ground(x,y),rng.uniform(3.96,5.23))
        for i in range(12):
            x,y=-319.87-i*.61,868.92+u(-.46,.97)
            place(c,'bamboo',(x,y,ground(x,y)),i*2.37,u(.71,1.22),i%3,'planting',waterside=True)


def riverside():
    g=GEOM[382863603]
    portion=g.intersection(box(117,-733,221,-653))
    segment=portion.intersection(g.boundary.buffer(5.69).difference(g.boundary.buffer(1.58)))
    patches('XX',segment,WATER_Z,2.51,'OFFICIAL26-35')
