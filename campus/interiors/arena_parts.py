"""Assemblies repeated on both sides of the sports plaza."""
from math import cos,pi,sin,ceil
import numpy as np
from geometry import PALETTE
from fixtures import LIBRARY,place
from .core import DETAIL,shift,pipe

PALETTE.update(courtwood='e6be8f',bleacher='cd4854',amber='e79b40',teal='1f977b',
               upper='2175b9',waterseat='1c6090',midnight='3f4350',netyellow='edb229',
               flygreen='136852',markwhite='fffaf4',linesky='aac5d9',arenasteel='edf1f0',
               arenaedge='a9b5c2',busduct='c7d0d1',score='132239',poolshell='cee0e1',
               poolbottom='489abc',poolline='0e3063',pooldeck='c6b895',poolwater='1886a8',
               poolwall='82a4b1',arenafoil='bec9d2',sidemesh='d2dbe0',lanelight='fff8eb',
               netblue='265694',toplight='cedce2',gymapron='e2ded4')


def seat_profile(key,wide=False):
    # GYM-SEAT (2026), catalogue seat pan. Brackets/back rake estimated.
    if key in ('bleacher','upper'):return .38,.405,.5
    if wide:return .48,.44,.55
    return .425,.433,.5


def seats(l,variant):
    """A shared row, with the sitter looking toward local -Y."""
    n,key,wide=variant
    width,d,pitch=seat_profile(key,wide)
    l.block(0,.088,n*pitch-.18,.092,.288,.372,'midnight')
    for i in range(n):
        x=(i-(n-1)/2)*pitch
        l.block(x,.075,.129,.122,0,.318,'midnight')
        # Moulded trough and swept back share an eight-point profile.
        half=width/2
        ribs=[(-d/2,.406,.87),(-d*.385,.443,1),(d*.28,.404,1),
              (d*.421,.451,1),(d*.5,.705,.95),(d*.542,.798,.861)]
        pts=[l.xyz(x+a*half*k,y,z+t) for t in (0,-.047) for y,z,k in ribs for a in (-1,1)]
        f=[]
        for j in range(0,10,2):
            f.extend([(j,j+1,j+3,j+2),(j+14,j+15,j+13,j+12),
                      (j,j+2,j+14,j+12),(j+1,j+13,j+15,j+3)])
        f.extend([(0,12,13,1),(10,11,23,22)])
        l.m.add(pts,f,key)


def row(l,x,y,z,n,key,*,wide=False):
    e=l.m.props
    meta=dict(parent_osm=e['parent_osm'],storey=e['storey'],unit=e['unit'],group=DETAIL,
              positions=n,seat_colour=key,seat_type=e['seat_type'])
    if e.get('folds'):meta['folds']=True
    place('XX','tier',l.xyz(x,y,z),l.a,1,(n,key,wide),'inside',**meta)
    e['seat_count']=e.get('seat_count',0)+n


def net(l,half,h,*,volley=False):
    w=.084 if volley else .055
    for s in (-1,1):
        x=s*(half+(.41 if volley else .054))
        l.block(x,0,w,w,0,h+.044,'netblue' if volley else 'netyellow')
        l.block(x+s*.155,0,.432,.318,0,.16,'netblue' if volley else 'netyellow')
        for y in (-.104,.104):
            l.block(x+s*.389,y,.11,.042,.016,.127,'midnight')
        if volley:
            l.block(x,0,.18,.165,.12,1.67,'netblue')
            l.block(s*half,0,.025,.025,h-1,h+.72,'bleacher')
    lo=h-(1 if volley else .76)
    sag=.03 if volley else .025
    for s in (-1,1):
        for z in (lo,h):
            l.beam((s*half,0,z),(0,0,z-sag),.021,'markwhite',.048 if z==h else .023)
        for z in np.arange(lo+.09,h-.036,.09):
            l.beam((s*half,0,z),(0,0,z-sag),.0085,'midnight')
    for x in np.linspace(-half,half,ceil(half*19)+1):
        dz=sag*(1-abs(x)/half)
        l.block(x,0,.009,.009,lo-dz,h-dz,'midnight')


def shuttle(l,k):
    # Regulation doubles court. Floor area around the lines is inferred.
    l.block(0,0,7.2,15.39,-.018,0,'flygreen')
    for s in (-1,1):
        for x in (2.59,3.05):l.block(x*s,0,.04,13.44,0,.005,'markwhite')
        for y in (1.98,5.94,6.7):l.block(0,s*y,6.08,.04,0,.006,'markwhite')
        l.block(0,s*4.34,.04,4.72,0,.005,'markwhite')
    if k:net(l,3.05,1.55)


def window(l,x0,x1,y,b,t,*,panes=None,bars=(),sill=.18):
    if x1-x0<.1:return
    n=panes or max(1,round((x1-x0)/1.79))
    c=(x0+x1)*.5
    l.block(c,y,x1-x0,.047,b,t,'sheetglass')
    for x in np.linspace(x0,x1,n+1):
        l.block(x,y,.094,.21,b,t,'charcoal')
    for z in (b,*bars,t):
        l.block(c,y,x1-x0,.184,z-.061,z+.061,'charcoal')
    if sill:l.block(c,y,x1-x0,.37,b-sill,b,'light')


def lattice(l,x0,x1,y,b,t,segments,*,depth=.95,r=.175):
    # Paired top chords and a single lower chord. Add planar and transverse webs.
    nodes=np.linspace(x0,x1,segments+1)
    l.beam((x0,y,b),(x1,y,b),r*1.46,'arenasteel')
    for d in (-depth,depth):
        l.beam((x0,y+d,t),(x1,y+d,t),r,'arenasteel')
        for a,c in zip(nodes,nodes[1:]):
            for x in (a,c):
                l.beam((x,y+d,t),((a+c)*.5,y,b),.64*r,'arenasteel')
    for x in nodes:l.beam((x,y-depth,t),(x,y+depth,t),.64*r,'arenasteel')


LIBRARY.update(tier=('看台座椅排',seats),shuttle=('羽毛球场地与网柱',shuttle))
