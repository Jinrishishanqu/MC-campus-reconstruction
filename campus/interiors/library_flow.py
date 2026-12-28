"""Public circulation, open courts and common fabric of the library."""
from math import cos,pi
import numpy as np
import shapely as sh
from shapely.geometry import box
from axis import shaft
from craft import sash
from geometry import ring
from . import library_plan as p,library_skin as skin
from .core import (item,shift,solid,turn_stair,stair_barrier,rail,
                   panel,passage,flight)


def floor(l,n,z):
    slab=p.slab(n)
    solid(l,slab,z-.216,z,'ceiltile','ylfloor' if n>0 else 'base')
    if n>0:
        # A thin inset along the edge follows the cut geometry, not a plane
        # spanning the openings. Keep treads independent of this detail.
        edge=slab.buffer(-.166,join_style=2)
        solid(l,edge.difference(edge.buffer(-.077,join_style=2)),z,z+.003,'ylbase')
    clear=slab.buffer(-.331)
    for u in (-28.125,-20.625,-13.125,-5.625,5.625,13.125,20.625,28.125):
        for v in (-16.275,-8.425,-2.305,3.695,9.695,p.north_pier(u)):
            if not sh.contains_xy(clear,u,v):continue
            if abs(u)<6 and -8<v<10 and n>=3:continue
            if abs(u)>27 and -8.7<v<10:continue
            if n==2 and abs(u)<6 and v<-15:continue
            if n>=7 and v<-16 and abs(u)<14:continue
            if n==1 and abs(u)<6 and -9<v<10:continue
            h=p.TOP[n]
            shaft(l,u,v,.292,z,h,'ylstone',12)
            shaft(l,u,v,.319,z,z+.135,'ylbase',12)


def stairs(l,n,z,t):
    for s in p.STAIRS:
        if not s.low<=n<=s.high:continue
        k=shift(l,s.x,s.y,s.angle)
        if n<s.high:
            # B1 has a 6 m rise. Two pairs of flights fit the same footprint.
            pairs=2 if n==-1 else 1
            rise=(t-z)/pairs
            for j in range(pairs):
                turn_stair(k,0,0,z+rise*j,rise,s.w,s.d,swap=s.swap)
                if j:
                    k.block(0,-.826,s.w,1.66,z+rise-.183,z+rise,'creamfloor')
                    for sign in p.SIDES:
                        x=sign*(s.w/2-.043)
                        rail(k,(x,0,z+rise),(x,-1.63,z+rise))
                    rail(k,(-s.w/2,-1.621,z+rise),(s.w/2,-1.621,z+rise))
        if n>s.low:
            stair_barrier(k,0,0,z,s.w,s.d)
        if n in (s.low,s.high):
            side=1 if (n==s.low) != s.swap else -1
            rail(k,(0,0,z),(side*s.w/2,0,z),light=True)
    for s in p.SIDES:
        # A pair of lifts in the south core. Jambs, track, door, fascia,
        # landing indicators and reveals face the transverse public passage.
        u=s*11.74
        y=-14.531
        l.block(u,y+1.264,2.761,2.413,z,t,'sectionwall')
        l.block(u,y,1.59,.124,z,z+2.475,'ylindigo')
        for d in p.SIDES:
            l.block(u+d*.344,y-.076,.679,.047,z+.035,z+2.34,'inox')
            l.block(u+d*.757,y-.074,.114,.195,z,z+2.46,'ylalu')
        l.block(u,y-.093,1.571,.164,z+2.339,z+2.413,'inox')
        l.block(u,y-.088,.49,.058,z+2.561,z+2.695,'graphite')
        for j in range(3):
            l.block(u+.09*(j-1),y-.122,.042,.016,z+2.612,z+2.646,'lampgold')
        l.block(u-s*.948,y-.044,.12,.077,z+.88,z+1.278,'inox')
        for v in (1.011,1.17):l.block(u-s*.948,y-.092,.058,.024,z+v,z+v+.046,'ylindigo')
        a,b=sorted((s*8.02,s*13.12))
        panel(l,a,b,-11.975,z,t)
        l.block(13.125*s,-11.752,.24,5.674,z,t,'sectionwall')


def gallery(l,n,z,t):
    """The rear stacks are entered from a separate landing behind the well."""
    if n>=3:
        a,b,c,d=p.WELL.bounds
        rail(l,(a,b,z),(c,b,z),1.087)
        for x in (a,c):
            rail(l,(x,b,z),(x,d,z),1.087)
            side=-1 if x<0 else 1
            rail(l,(x,d,z),(.016+1.873*side,d,z),1.087)
            for v in (-5.91,-2.305,3.695,10.139):
                shaft(l,x,v,.229,z,t,'ylstone',14)
                shaft(l,x,v,.263,z,z+.233,'ylbase',14)
        if n==3:
            rail(l,(-9.33,-17.49,z),(9.33,-17.49,z),1.13)
        panel(l,-10.752,10.752,14.295,z,t,holes=[(0,3.1,z,z+2.389)])
        passage(l,0,14.295,z,3.1,2.389,leaf='ylalu')
        l.block(0,14.182,2.9,.097,z+2.571,z+3.106,'libraryblue')
        l.sign('书库',0,14.128,z+2.847,.311,'pearl',spacing=1.31)
    # The west service bay has two entrances. It is a solid band in the
    # previous model, so model the doors on the public side of the aisle.
    k=shift(l,-8.025,0,pi/2)
    panel(k,-8.435,10.215,0,z,t,holes=[(v,1.17,z,z+2.24) for v in (-6.63,1.03,8.31)])
    for v in (-6.63,1.03,8.31):passage(k,v,0,z,1.17,2.24,leaf='ylalu')
    for v in (-2.305,3.695):
        l.block(-9.37,v,2.61,.177,z,t,'sectionwall')
    side_halls(l,z,t)


def side_halls(l,z,t):
    for s in p.SIDES:
        u=29.931*s
        k=shift(l,u,0,pi/2)
        panel(k,-8.805,-1.62,0,z,t,holes=[(-6.52,1.,z,z+2.2),(-4.116,1.,z,z+2.2)])
        panel(k,3.699,10.117,0,z,t,holes=[(7.801,1.5,z,z+2.2)])
        l.block(31.2*s,-1.65,2.67,.149,z,t,'sectionwall')
        # Retain a through passage past the stair.
        k=shift(l,s*27.947,0,pi/2)
        for v in (-5.35,.695,6.695):
            k.block(v,0,6,.157,z-.06,z+.941,'ylstone')
            k.block(v,0,6,.231,z+.931,z+1.032,'ylbase')
            sash(k,v,0,z+1.031,5.59,2.152,6,1,trim='ylalu',pane='sheetglass')
            k.block(v,0,6,.198,z+3.167,t,'ylstone')


def garden(l):
    for s in p.SIDES:
        x0,x1=sorted((8.145*s,27.825*s))
        lawn=box(x0,-8.775,x1,10.095)
        solid(l,lawn,-.99,-.604,'ylbase','paver')
        l.block(s*27.921,.66,.232,19.07,-.71,0,'ylstone')
        for v in (-4.09,4.89):
            planter=box(x0+4.03,v-2.412,x1-3.06,v+2.412).buffer(.391)
            solid(l,planter,-.606,-.299,'ylbase','moss')
            solid(l,ring(planter,.142),-.577,-.224,'ylstone','coping')
            for j in range(6):
                x=.5*(x0+x1)+.42+(j-2.5)*1.753
                item(l,'libplant',x,v+.837*cos(j*2),-.299,j*1.3,1,.87+.31*(j%3))
            for j in (-1,1):
                k=shift(l,(x0+x1)/2+.4+j*2.85,v+3.156*(1 if v<0 else -1))
                for u in (-1.03,1.03):
                    k.block(u,0,.132,.449,-.604,-.256,'iron')
                for i in range(4):
                    k.block(0,(i-1.5)*.117,2.47,.101,-.263,-.174,'warmoak')
        k=shift(l,s*8.145,.849,-s*pi/2)
        flight(shift(k,0,1.244,pi),0,0,-.604,2.64,1.244,.604,4,sides=(),full=True)
        # Retain the garden floor at -0.60 around the outdoor steps.
        k.block(0,.595,2.66,1.298,-.814,-.602,'ylbase')


def terrace(l):
    """The roof of the six-level stack wing and the light well top."""
    rear=p.plan(6).difference(p.plan(7))
    h=25.80
    for stair in p.SIDE:rear=rear.difference(stair.hole)
    solid(l,rear.difference(p.WELL),h-.22,h,'ylstone','ylbase')
    l.block(0,25.535,71.85,.328,h,27.3,'ylstone')
    l.block(0,10.249,71.85,.256,h,h+1.21,'ylstone')
    for s in p.SIDES:
        l.block(s*35.811,17.918,.248,15.6,h,27.3,'ylstone')
        l.block(s*10.037,.659,.178,19.04,h,h+1.21,'ylstone')
        l.block(s*19.598,-8.819,18.06,.21,h,h+1.21,'ylstone')
        k=shift(l,s*31.118,1.26)
        for x in (-2.441,2.441):
            k.block(x,0,.188,10.16,h,29.22,'ylstone')
        panel(k,-2.524,2.524,-4.963,h,29.22,'ylstone')
        panel(k,-2.524,2.524,4.963,h,29.22,'ylstone',holes=[(0,1.44,h,h+2.3)])
        passage(k,0,4.963,h,1.44,2.3,leaf='ylalu')
    a,b,c,d=p.WELL.bounds
    frame=p.WELL.buffer(.263,join_style=2).difference(p.WELL)
    solid(l,frame,h,26.42,'ylstone')
    # Three shallow framed lights, as in the transverse section.
    for j in range(3):
        x=a+(j+.5)*(c-a)/3
        w=(c-a)/6
        for s in p.SIDES:
            l.face([(x,b,27.3),(x+s*w,b,26.42),(x+s*w,d,26.42),(x,d,27.3)],'sheetglass')
            for v in np.linspace(b,d,12):
                l.beam((x,v,27.31),(x+s*w,v,26.42),.091,'ylalu')
            for v in (b,d):
                l.face([(x,v,27.3),(x+s*w,v,26.42),(x,v,26.42)],'iceglass')
        for u,v in ((x,27.3),(x-w,26.42),(x+w,26.42)):
            l.beam((u,b,v),(u,d,v),.136,'ylalu')
