"""Xiaoxiang history museum and alumni centre, public plans and photographs."""
from math import pi
import numpy as np
from shapely.geometry import box

from architecture import CAMP,register
from buildings import Local
from fixtures import LIBRARY,place
from geometry import PALETTE,ring
from interiors import alumni_plan as p
from interiors.core import solid,shift
from interiors import museum_levels,history_gallery,alumni,assembly_hall

PALETTE.update(bfold='e9edf2',breveal='91a1ae',bslot='344753',bshade='d6dde2',
    bsteel='743e34',bred='972238',bscreen='911934',bwood='ae8263',
    bslate='505e68',bpanel='d5d1c5',bblue='324e77',bsign='fffef2',
    bmetal='858f9b',bglass='407483',bpane='94bdc5',bmarble='c1bfb5',
    bceiling='e9eaeb',bseat='344f70',bdesk='d6b28d',bcarpet='62748c',
    bbronze='aa7846',brelief='d8b57c',bshine='f4d99e',bwalnut='7e513e',
    bchar='222632',btime='951919',bredvelvet='be2f35',bcoal='252733',
    bdeck='adaeaa',btile='c9c8c4',bboard='587889',bgrain='a87649',bclear='91b9c1',bprivacy='adccdc')

BOTTOM=8.27
EDGE=17.40


def cassette(l,kind):
    """A four-metre strip. The offset seam continues onto the next instance."""
    n=8
    pitch=4/n
    depth=.092
    z0,z1=BOTTOM+.144,EDGE-.152
    # xxp2-01. Each opening has an angled sill, an upper lip and two cheeks.
    # The dark, recessed backing panel is shared between adjacent cells.
    l.block(0,.127,3.996,.049,z0-.01,z1+.01,'bslot')
    r=22
    h=(z1-z0)/r
    for i in range(r):
        z=z0+i*h
        for j in range(n):
            x=(j+.5-n*.5)*pitch
            if kind=='windows' and 4<=i%10<=8 and 1<=j<=6 and i<19:
                l.block(x,.081,.488,.028,z+.007,z+h-.007,'bglass')
                continue
            stagger=(j+i)%2
            b=z+.005
            t=z+h-.005
            a=x-pitch/2+.004
            c=x+pitch/2-.004
            u=b+(.128 if stagger else .012)
            v=t-(.012 if stagger else .128)
            l.face([(a,0,b),(c,0,b),(c,-depth,u+.04),(a,-depth,u+.04)],'bshade')
            l.face([(a,-depth,u+.04),(c,-depth,u+.04),(c,0,v),(a,0,v)],'bfold')
            l.face([(a,0,v),(c,0,v),(c,.097,v+.014),(a,.097,v+.014)],'breveal')
            for q in (a,c):
                face=[(q,0,b),(q,-depth,u+.04),(q,0,v)]
                l.face(face if q==c else face[::-1],'breveal')
    for x in (-1.991,1.991):
        l.block(x,.022,.016,.09,z0,z1,'bshade')


LIBRARY['historyfold']=('校史馆 · 错缝折片幕墙',cassette)


def envelope(l):
    z=BOTTOM
    # A wide double-height soffit shields the arcade. The inner 2F gallery
    # occupies the western bay only. The east underside belongs to 3F.
    solid(l,ring(box(-36,-28,36,28),3.04),z,z+.256,'bslate','bmetal')
    solid(l,ring(box(-35.86,-27.86,35.86,27.86),2.72),z+.24,EDGE-.21,'bslot')
    solid(l,ring(box(-36,-28,36,28),3.2),EDGE-.095,EDGE,'ribs')
    for x,y,a,w in [(0,-28,0,72),(36,0,pi/2,56),(0,28,pi,72),(-36,0,-pi/2,56)]:
        side=shift(l,x,y,a)
        for i in range(w//4):
            u=2-w/2+i*4
            cut=(y==-28 and i in (1,2,3)) or (x==-36 and i in (2,3,4,10,11))
            place('XX','historyfold',side.xyz(u,0,p.BASE),side.a,
                  variant='windows' if cut else 'plain',role='fitting',parent_osm='way/'+str(p.OWNER))
        side.block(0,.032,w,.22,z-.012,z+.153,'bshade')
        side.block(0,.039,w,.215,EDGE-.159,EDGE+.019,'bfold')
        side.block(-w/2+.06,.058,.166,.168,z,EDGE,'zinc')
        for u in np.arange(-w/2+1,w/2,1):
            side.block(u,1.45,.016,2.87,z-.013,z+.015,'metal')
        for v in (.94,1.93,2.88):side.block(0,v,w-.01,.013,z-.016,z+.01,'metal')
    # The western glazed box rises above the set-back terrace at the stair.
    for s in (-1,1):
        a=shift(l,-29.35,s*22.72)
        h=23.49 if s<0 else 21.975
        for v in (-2.07,2.07):
            a.block(0,v,6.8,.153,18.72,h,'bglass')
            for u in np.linspace(-3.32,3.32,7):
                a.block(u,v,.082,.271,18.72,h,'charcoal')
        for u in (-3.32,3.32):
            a.block(u,0,.17,4.04,18.72,h,'glass')
            for v in (-1.03,0,1.03):a.block(u,v,.244,.067,18.72,h,'charcoal')
        a.block(0,0,6.95,4.46,h,h+.14,'bslate')


def build():
    mesh=register(p.OWNER,'学生素质教育中心 B 栋 | 校史馆与校友之家',CAMP,
                  p.P['levels'],p.P['height'],p.BASIS,p.REFS,p.NOTE,geom=p.boundary())
    mesh.props.update(campus='XX',base_m=p.BASE,role='building')
    l=Local(mesh,*p.ORIGIN,p.A)
    envelope(l)
    mesh.finish()
    museum_levels.ground(l)
    assembly_hall.draw(l)
    museum_levels.galleries(l)
    history_gallery.draw(l)
    alumni.draw(l)
