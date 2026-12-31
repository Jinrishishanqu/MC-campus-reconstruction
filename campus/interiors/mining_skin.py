"""Punched masonry, paired jambs, metal lights and the two three-arch crowns."""
from math import cos,pi,sin

import numpy as np
from shapely.geometry import box
from craft import arch,part,pipe,wall
from .core import PALETTE,LIBRARY,item,panel,shift
from . import mining_plan as p

PALETTE.update(minebrick='ad553d',brickedge='a54933',mineplinth='8c8a84',
               minejoint='625f5b',minegranite='d2d1cc',minetile='af6047',
               ridgeclay='a34e36',capred='874736',eavegrey='55595a',
               windowrail='858786',steelframe='bbc0ba',oldbrass='b8864a',
               minedoors='413c35',minestone='ded9c9',spheremetal='e9b75e')


def sash(l,variant):
    """A thin glass pane set back from the sill. The lower guard has two
    leaves with separate fans and closely spaced round bars."""
    w,h,kind=variant
    frame='steelframe'
    l.block(0,0,w-.044,.023,.029,h-.032,'earthpane')
    l.block(0,-.101,w+.127,.423,-.076,.011,'minegranite')
    for z in (0,h-.066,h-.72):
        l.block(0,-.013,w,.083,z,z+.066,frame)
    for s in (-1,1):
        l.block(s*(w/2-.034),-.013,.067,.093,0,h,frame)
    n=3 if w>2.42 else 2
    for x in np.linspace(-w/2,w/2,n+1)[1:-1]:
        l.block(x,-.021,.059,.095,0,h,frame)
    if w>1.85:
        for s in (-1,1):
            l.block(s*w*.366,-.028,.031,.061,0,h-.694,'windowrail')
    if kind:
        for x in np.linspace(-w/2+.054,w/2-.054,max(8,round(w/.126))):
            l.block(x,-.14,.014,.02,.012,h-.49,'windowrail')
        for z in (.104,.32,1.33,h-.68,h-.484,h-.048):
            l.block(0,-.14,w-.012,.026,z,z+.026,'windowrail')
        for dx in (-w/4,w/4):
            for t in np.linspace(-.95,.95,7):
                l.beam((dx,-.14,h-.455),(dx+t*w*.25,-.14,h-.036),.018,'windowrail')


LIBRARY.update(mineframe=('采矿楼 · 钢窗、横亮与防护扇',sash))


def light(l,x,y,b,t,w,side=-1,guard=False):
    item(l,'mineframe',x,y+side*.029,b,0 if side<0 else pi,
         (w,round(t-b,3),int(guard)))


def levels(n,z,t):
    return (z+.818, t-(.522 if n==1 else .372)) if 0<n<5 else (z+.72,t-.43)


def wing(l,n,z,t):
    # A single coordinate system for front and rear. The unequal end
    # windows must not be mirrored along with the long walls.
    lo=29.015 if n<0 else p.CX
    b,h=levels(n,z,t)
    bays=p.wing(n)
    for sign in (-1,1):
        y=sign*7.2
        for s in ((1,) if n<0 else (-1,1)):
            x0,x1=sorted((s*lo,s*p.X))
            cuts=[(x,w,b,h) for x,w in bays if s*x>0]
            # Keep full headroom at the sunken east door.
            first_end=n==1 and s<0 and sign<0
            openings=cuts+([(-45.2,1.524,z,.304)] if first_end else [])
            panel(l,x0,x1,y,z,t,'minebrick',openings,.37)
            panel(l,x0,x1,sign*7.006,z,t,'roomwall',openings,.022)
            for x,w,_,_ in cuts:
                light(l,x,y,b,h,w,sign,n<=2)
                if n>=3:
                    l.block(x,sign*(p.Y+.014),w-.024,.057,z-.368,b-.061,'ivory')
                if n>1:
                    # Deep reveals and returning brick edges on the real
                    # columns cast short vertical shadows across the jambs.
                    for j in (-1,1):
                        l.block(x+j*(w/2+.084),sign*(p.Y+.042),.168,.11,
                                z+(.575 if n==2 else 0),t,'brickedge')
                if n in (2,3,4) and (int(round(x*10))+sign+n*5)%7 not in (0,3):
                    item(l,'outdoorunit',x,sign*(p.Y+.069),b-.741,
                         pi if sign>0 else 0,1,scale=.919)
            if n==1:
                u=x0+2.16 if first_end else x0
                l.block((u+x1)/2,sign*(p.Y+.018),x1-u,.052,z-.019,z+.52,'mineplinth')
                l.block((x0+x1)/2,sign*(p.Y+.049),x1-x0,.107,z+.48,z+.55,'minegranite')
            if n==2:
                l.block((x0+x1)/2,sign*(p.Y+.047),x1-x0,.117,z+.515,z+.627,'minegranite')
                l.block((x0+x1)/2,sign*(p.Y+.034),x1-x0,.099,z+.462,z+.52,'eavegrey')
    for s in ((1,) if n<0 else (-1,1)):
        end=shift(l,s*46.4,0,s*pi/2)
        if n<0:
            openings=[(0,1.5,z,z+2.346),(3.7,1.5,b,h)]
        else:
            name='east' if s>0 else 'west'
            openings=[(s*v,w,b,h) for v,w in p.D[f'{name}_{n}']]
        panel(end,-7.015,7.015,0,z,t,'minebrick',openings,.37)
        panel(end,-7.015,7.015,.194,z,t,'roomwall',openings,.022)
        for v,w,bot,top in openings:
            if bot==z:
                portal(end,v,-.031,z,w,top-z,outward=True)
            else:
                light(end,v,0,bot,top,w,-1,n<=1)
                if n>=3:
                    end.block(v,-.198,w,.04,z-.372,b-.063,'tile')
        if n in (1,2):
            end.block(0,-.221,14.77,.122,z+.496,z+.584,'mineplinth' if n==1 else 'minegranite')


def portal(l,x,y,z,w,h,*,outward=False):
    """Open central entry with narrow glazed sidelights and a transom."""
    slot=min(1.81,w-.186)
    for s in (-1,1):
        u=x+s*slot/2
        l.block(u,y,.082,.119,z,z+h,'steelframe')
        if w-slot>.23:
            l.block(x+s*(w+slot)/4,y,(w-slot)/2,.021,z+.037,z+h,'earthpane')
            l.block(x+s*(w/2-.032),y,.062,.14,z,z+h,'inox')
        # The narrower west door swings onto its exterior landing, leaving
        # both sides of the end of the corridor clear of door leaves.
        turn=-1 if outward else 1
        k=shift(l,u,y+turn*.078,-s*turn*1.537)
        width=slot*.5-.057
        k.block(-s*width/2,0,width,.017,z+.101,z+2.124,'earthclear')
        for d in (.045,width-.028):
            k.block(-s*d,0,.046,.05,z+.015,z+2.125,'inox')
        for a in (.029,2.024):
            k.block(-s*width/2,0,width,.055,z+a,z+a+.106,'inox')
        k.block(-s*(width-.127),-.056,.033,.065,z+.786,z+1.277,'inox')
    l.block(x,y,w,.145,z+2.127,z+2.231,'inox')
    l.block(x,y,w,.024,z+2.23,z+h,'earthpane')
    l.block(x,y,w,.12,z+h-.053,z+h,'inox')


def roundel(l,x,b,t):
    width=1.91
    spring=t-width/2
    outside=arch(x,b-.043,t+.129,width+.26)
    inside=arch(x,b,t,width)
    wall(l,outside.difference(inside),-.314,-.169,'mineplinth')
    wall(l,inside,-.047,-.023,'earthpane')
    l.block(x,-.117,width+.1,.388,b-.078,b+.01,'minegranite')
    for u in (x-width/2+.02,x,x+width/2-.02):
        l.block(u,-.082,.05,.095,b,spring,'steelframe')
    l.block(x,-.083,width,.109,spring-.03,spring+.035,'steelframe')
    for angle in (pi*.214,pi*.5,pi*.786):
        l.beam((x,-.081,spring),(x+.955*cos(angle),-.081,spring+.955*sin(angle)),
               .042,'steelframe')
    pipe(l,[(x+.933*cos(a),-.073,spring+.933*sin(a)) for a in np.linspace(0,pi,21)],
         .032,'steelframe',6)


def centre(l,n,z,t):
    b,h=levels(n,z,t)
    for side in (-1,1):
        k=shift(l,0,side*8.4,0 if side<0 else pi)
        for s in (-1,1):
            key='minegranite' if n==1 else 'minebrick'
            x0,x1=sorted((s*4.785,s*p.CX))
            panel(k,x0,x1,0,z,t,key,[(s*6.4,1.5,b,h)],.37)
            light(k,s*6.4,0,b,h,1.5,-1,n==1)
            if n in (3,4,5):
                for x in ((5.842,7.718) if n==5 else (6.82,)):
                    item(k,'outdoorunit',s*x,-.203,b-.754,0,1)
            if n==2:
                k.block((x0+x1)/2,-.232,x1-x0,.148,z+.426,z+.583,'mineplinth')
        if n==5:
            face=box(-4.785,z,4.785,t)
            for x in (-2.78,0,2.78):
                face=face.difference(arch(x,z+.631,z+3.48,1.91))
                roundel(k,x,z+.631,z+3.48)
            wall(k,face,-.185,.185,'minebrick')
            continue
        if n==1:
            if side<0:
                portal(k,0,.021,z,3.,3.146)
                for x in (-3.125,3.125):
                    light(k,x,0,.043,3.146,1.25)
                k.block(0,0,9.57,.371,3.146,t,'minegranite')
                plaques(k)
            else:
                # The inner return of the retained stair starts here.
                for x,w in ((-3.125,1.25),(0.,3.),(3.125,1.25)):
                    light(k,x,0,.681,3.146,w)
                    k.block(x,0,w,.37,0,.681,'mineplinth')
                k.block(0,0,9.57,.371,3.146,t,'mineplinth')
        else:
            for x,w in ((-3.125,1.25),(0.,3.),(3.125,1.25)):
                light(k,x,0,b,h,w)
                k.block(x,0,w,.37,z,b,'mineplinth')
                k.block(x,0,w,.37,h,t,'mineplinth')
        for x,w in ((-4.2675,1.035),(-2.,1.),(2.,1.),(4.2675,1.035)):
            k.block(x,-.071,w,.51,z,t,'minegranite' if n==1 else 'mineplinth')
            if n>=2:
                for u in np.arange(z+.45,t,.613):
                    k.block(x,-.332,w,.015,u,u+.016,'minejoint')
        if n==4:
            for q,y,d,w,finish in ((-.073,-.157,.697,9.857,'mineplinth'),
                    (.339,-.244,.884,10.026,'minejoint'),(.432,-.26,.956,10.2,'mineplinth')):
                k.block(0,y,w,d,t+q,t+q+(.409 if q<0 else .104),finish)
    if n==5:
        for s in (-1,1):
            # Clerestory lights sit over the sloping verge, on either side.
            end=shift(l,s*8.6,0,s*pi/2)
            holes=[(d*6.57,.895,z+1.954,z+3.393) for d in (-1,1)]
            panel(end,-8.215,8.215,0,z,t,'minebrick',holes,.37)
            for v,w,bb,hh in holes:
                light(end,v,0,bb,hh,w)


def plaques(l):
    for x in (-4.263,-2.237,-1.889,1.706,2.023,2.335,4.267):
        w=.318 if abs(x)<3 else .689
        l.block(x,-.36,w,.078,.744,2.786,'minestone')
        l.block(x,-.414,w*.84,.029,2.663,2.714,'oldbrass')
        for j in range(9):
            l.block(x,-.41,w*.433,.023,2.453-j*.181,2.517-j*.181,'minejoint')


def outside(l):
    with part(l,'窗间排水管、抱箍和下弯口') as k:
        for s in (-1,1):
            for u in (12.2,19.,25.8,32.6,39.4):
                x=s*(u+.017)
                for side in (-1,1):
                    bottom= -.097 if u<25 else (-2.868 if s>0 else -1.749)
                    pts=[(x,side*y,z) for y,z in ((8.342,p.EAVE),(8.12,p.EAVE-.23),
                         (7.59,p.EAVE-.56),(7.58,bottom+.27),(7.764,bottom+.054))]
                    pipe(k,pts,.066,'sash')
                    for z in (2.,5.,8.5,12.3):
                        k.block(x,side*7.503,.162,.241,z,z+.037,'galv')
        for s in (-1,1):
            x=4.975*s
            pipe(k,[(x,-9.83,p.HIGH-.06),(x,-8.718,p.HIGH-.95),(x,-8.712,7.075)],
                 .064,'sash')
            k.block(x,-8.693,.17,.167,7.029,7.187,'galv')
    with part(l,'采矿楼 · 竖字与楼铭') as k:
        k.sign('采矿楼',-7.981,-8.65,11.879,.687,'frameblack',vertical=True,
               spacing=1.36,relief=.059)
        # Rotate the complete English baseline down the wall, not each letter.
        for text,z,size in [('MINING BUILDING',12.023,.224),('1956',10.224,.255)]:
            start=len(k.m.v)
            k.sign(text,0,-8.638,0,size,'frameblack',relief=.04)
            for i in range(start,len(k.m.v)):
                x,y,h=k.m.v[i]
                u,v=p.local(x,y)
                k.m.v[i]=k.xyz(-7.389+h,v,z-u*1.177)
        for y in (9.832,10.618):
            k.block(-7.389,-8.621,.351,.037,y,y+.026,'frameblack')
        for x in (-7.565,-7.213):
            k.block(x,-8.621,.024,.037,9.837,10.623,'frameblack')
