"""Elevations of the Yuelu Shan library before the advertised refurbishment.

Windows are cut in walls. The south curtain and the overhanging stone crown
are separate from the shorter rear stacks (original elevations 009.004/008).
"""
from math import pi,ceil
import numpy as np
from axis import shaft
from craft import sash
from geometry import PALETTE
from .core import shift,panel,rail
from . import library_plan as p

PALETTE.update(ylstone='e6e3d9',yljoint='aaa9a1',ylbase='bbb7a8',ylalu='acb9bb',
    ylindigo='2d4553',ylbronze='9c4937',ylteal='52737d',ylfloor='dfded3',
    libraryblue='2a5168',parchment='fcf5df',leather='966344',readgreen='315a55',
    libred='9e2432',warmoak='c69562',paperedge='eadcbf',booksteel='798886')


def window_wall(l,a,b,y,z,t,glazing=(),doors=(),key='ylstone',depth=.24):
    """Glazing schedule = centre, width, sill, height, number of lights."""
    holes=[(x,w,z+s,z+s+h) for x,w,s,h,n in glazing]
    holes.extend((x,w,z,z+h) for x,w,h in doors)
    panel(l,a,b,y,z,t,key,holes,depth)
    for x,w,s,h,n in glazing:
        sash(l,x,y,z+s,w,h,n,1,trim='ylalu',pane='sheetglass')
        if h>1.62:
            l.block(x,y,w,.076,z+s+h-.507,z+s+h-.46,'ylalu')
        if s>.06:
            l.block(x,y,w+.076,depth+.12,z+s-.051,z+s,'ylbase')


def curtain(l,a,b,y,z,t,n,m,trim='ylindigo',pane='iceglass'):
    """Glass field with recessed gaskets, vertical caps and transoms."""
    l.block((a+b)/2,y,b-a,.026,z,t,pane)
    for x in np.linspace(a,b,n+1):
        l.block(x,y,.071,.163,z,t,trim)
        l.block(x,y-.094,.059,.034,z,t,'ylalu')
    for f in np.linspace(z,t,m+1):
        l.block((a+b)/2,y,b-a,.111,f-.031,f+.031,trim)


def upper_rows(l,n,z,t):
    for s in p.SIDES:
        a,b=sorted((9.375*s,35.925*s))
        left,right=sorted((29.775*s,31.875*s))
        # C14321 is a 14.25 m ribbon. The short C2121 is recessed .847 m.
        windows=[(s*20.625,14.25,.829,2.1,16)]
        window_wall(l,a,b,-25.575,z,t,windows,[(30.825*s,2.1,t-z)])
        window_wall(l,left,right,-24.728,z,t,[(30.825*s,2.1,.829,2.1,2)])
        for x in (left,right):
            l.block(x,-25.153,.112,.895,z,t,'ylstone')
        for h in (.749,2.986):
            l.block((a+b)/2,-25.703,b-a,.024,z+h,z+h+.016,'yljoint')
        # The cladding grid continues between, but never over, the windows.
        for x in np.arange(10.125,35.6,1.5):
            if not 29.74<x<31.91:
                for lo,hi in ((.02,.74),(3.,t-z-.019)):
                    l.block(x*s,-25.698,.012,.012,z+lo,z+hi,'yljoint')
        if n<=5:
            l.block(9.443*s,-23.657,.163,4.07,z,t,'ylstone')


def south(l,n,z,t):
    if n in (1,2):
        for s in p.SIDES:
            a,b=sorted((s*(5.625 if n==1 else 12.825),s*35.925))
            windows=[(s*x,6.7,.69 if n==1 else .824,2.6 if n==1 else 2.4,8)
                     for x in (16.875,24.375,31.875)]
            doors=[(s*8.3,2.32,2.6)] if n==1 else []
            window_wall(l,a,b,-21.335,z,t,windows,doors)
            for x in (13.125,20.625,28.125,35.625):
                l.block(s*x,-23.775,.64,.645,z-.24,t,'ylstone')
            if n==1:
                l.block(s*5.625,-21.89,.24,1.37,z,t,'ylbase')
                l.block(s*21.31,-22.67,28.99,2.589,-.652,-.036,'ylbase')
            else:
                l.block(s*22.857,-26.827,26.135,.254,z,z+1.021,'ylstone')
                l.block(s*22.857,-26.827,26.135,.365,z+.971,z+1.075,'ylbase')
                l.block(s*22.857,-26.827,26.135,.274,z-.67,z+.071,'ylstone')
        if n==1:
            window_wall(l,-5.625,5.625,-22.575,z,t,[(0,8.75,.94,2.15,10)])
        else:
            for s in p.SIDES:
                a,b=sorted((s*3.75,s*12.825))
                curtain(l,a,b,-21.335,z,12.32,6,4)
            curtain(l,-3.75,3.75,-21.335,z+2.48,12.32,5,3)
            # The central three bays remain open in both mesh and section.
            for x in np.linspace(-3.75,3.75,6):
                l.block(x,-21.37,.096,.203,z,z+2.5,'ylalu')
            for x in (-3,3):
                sash(l,x,-21.33,z,1.48,2.45,1,1,trim='ylalu',pane='iceglass')
            l.block(0,-21.52,7.85,.651,z+2.39,z+2.66,'ylalu')
            l.block(0,-21.52,6.86,.114,z+2.365,z+2.4,'striplight')
    elif n<8:
        upper_rows(l,n,z,t)
        if n==3:
            for s in p.SIDES:
                l.block(11.09*s,-21.335,3.35,.24,z,12.32,'ylindigo')
        if n==4:
            window_wall(l,-9.375,9.375,-21.63,z,t,key='ylstone')
            l.block(0,-23.53,18.76,4.32,z-.88,z-.668,'ylstone')
            l.block(0,-25.545,18.81,.3,z-.88,t,'ylstone')
            for j in range(4):
                l.block(0,-25.696,18.76,.012,z+.3+j*1.04,z+.305+j*1.04,'yljoint')
        if n==5:
            curtain(l,-9.375,9.375,-21.64,z,z+2.16,14,1)
            l.block(0,-21.64,18.75,.22,z+2.16,t,'ylstone')
            l.block(0,-23.48,18.75,4.42,z+2.11,t-.86,'ylstone')
        if n in (6,7):
            curtain(l,-9.375,9.375,-24.493,z,t,12,3)
    elif n==8:
        curtain(l,-10.62,10.62,-24.635,z,t,14,3)
        for s in p.SIDES:
            a,b=sorted((s*10.62,s*32.25))
            curtain(l,a,b,-23.29,z,z+2.652,14,2)
            l.block((a+b)/2,-23.31,b-a,.18,z+2.652,t,'ylteal')
            for x in (13.125,20.625,28.125):
                shaft(l,s*x,-24.57,.347,z,t,'ylstone',16)
            l.block(s*34.087,-24.436,3.676,2.519,z,t,'ylstone')
            l.block(s*25.21,-25.622,21.43,.147,z+2.374,t,'ylstone')
    else:
        for a,b in ((-16.93,-7.958),(-3.114,3.114),(7.958,16.93)):
            curtain(l,a,b,-24.629,z,38.42,ceil((b-a)/1.7),3)
        for x in (-5.625,5.625):
            for d in p.SIDES:
                q=shift(l,x,-23.1,-d*.581)
                curtain(q,*sorted((0,2.795*d)),0,z,38.42,2,3)
        l.block(0,-24.604,33.99,.184,38.42,t,'ylindigo')


def rear(l,n,z,t):
    """Short north stacks and their inner garden elevations."""
    if n>6:return
    for s in p.SIDES:
        a,b=sorted((10.01*s,35.925*s))
        lights=[(s*16.875,6.05,.91,2.1,7),(s*24.375,6.35,.91,2.1,7),
                (s*33.145,1.2,1.16,1.5,2)]
        door=[(s*29.09,1.2,2.24)]
        window_wall(l,a,b,10.215,z,t,lights,door)
        window_wall(l,a,b,-8.895,z,t,lights,door)
        k=shift(l,35.805*s,0,pi/2)
        window_wall(k,-21.455 if n<3 else -25.695,-8.895,0,z,t,[(-12.525,1.5,1.21,1.5,2)])
        north=[(13.895,1.5,1.21,1.5,2)]
        if n==6:north.extend((v,1.5,1.21,1.5,2) for v in (16.59,19.2,21.89))
        window_wall(k,10.215,25.695,0,z,t,north)
        if n>1:
            # Narrow service strip on the west, larger glazed east gallery.
            k=shift(l,-10.78 if s<0 else 9.98,0,pi/2)
            glazing=([(-3.98,2.8,1.,2.1,3),(5.37,2.8,1.,2.1,3)] if s<0 else
                     [(-5.317,5.475,.91,2.1,6),(.695,5.45,.91,2.1,6),(7.033,6.125,.91,2.1,7)])
            window_wall(k,-8.895,10.215,0,z,t,glazing)
    glazing=[(s*x,w,.935,2.1,ceil(w/.997)) for s in p.SIDES for x,w in
             ((8.325,2.1),(16.875,6.9),(24.375,6.9),(30.825,2.1))]
    window_wall(l,-35.925,35.925,25.575,z,t,glazing,[(0,2.7,2.6)] if n==1 else [])


def tower(l,s):
    """One map object per outer screen. The shared floors are in the parent."""
    k=shift(l,s*34.278,0,pi/2)
    l.block(s*31.15,.66,6.57,18.96,-1.18,-.185,'ylbase')
    for n in range(1,7):
        z,t=p.LEVELS[n],p.TOP[n]
        for v in (-8.4,-2.305,3.695,9.695):
            l.block(s*34.077,v,.635,.583,z-.218,t,'ylstone')
            l.block(s*28.125,v,.574,.55,z-.19,t,'ylstone')
        for y in (-5.35,.695,6.695):
            if n==1:
                window_wall(k,y-2.767,y+2.767,0,z,t,[(y,3.7,.981,2.1,4)] if y!=.695 else [],
                            [(y,1.6,2.35)] if y==.695 else [])
            else:
                k.block(y,0,6,.24,z-.208,z+.816,'ylstone')
                rail(k,(y-2.75,0,z+.812),(y+2.75,0,z+.812),.281,light=True)
                k.block(y,0,6,.24,t-.45,t,'ylstone')
    l.block(s*34.135,.65,.506,19.1,25.8,27.3,'ylstone')
    l.block(s*28.074,.65,.463,19.1,25.8,27.3,'ylstone')
    l.block(s*31.118,1.26,5.07,10.16,29.19,29.45,'ylbase')


def entrance(l):
    """The hall is upstairs. The two full runs are from paper plan 010.007."""
    for i,(a,b,bottom,top,count) in enumerate(p.ENTRANCE):
        w=22.04 if not i else 19.25
        d=(b-a)/count
        for j in range(count):
            z=bottom+(j+1)*(top-bottom)/count
            y=a+(j+.5)*d
            l.block(0,y,w,d+.002,-1.32,z,'stone')
            l.block(0,y-d/2+.043,w-.02,.046,z-.009,z+.002,'ylbase')
            for x in np.arange(-8.4,8.5,1.4):
                l.block(x,y,.009,d,z-.003,z+.001,'yljoint')
        if i<2:
            end=p.ENTRANCE[i+1][0]
            l.block(0,(b+end)/2,w,end-b,-1.31,top,'ylbase')
        if not i:continue
        for s in p.SIDES:
            x=s*9.898
            l.block(x,(a+b)/2,.546,b-a,-1.36,bottom+.09,'ylstone')
            for j in range(count):
                z=bottom+(j+1)*(top-bottom)/count
                l.block(x,a+(j+.5)*d,.546,d+.001,bottom,z+.474,'ylstone')
            l.beam((x,a,bottom+.57),(x,b,top+.57),.583,'ylbase',.232)
            if i==1:
                l.block(x,(b+end)/2,.546,end-b,-1.3,top+.545,'ylstone')
                l.block(x,(b+end)/2,.595,end-b,top+.54,top+.681,'ylbase')
    for x in (-5.625,5.625):
        shaft(l,x,-23.775,.428,4.5,12.35,'ylbronze',24)
        for z in (4.53,4.69,12.14):
            shaft(l,x,-23.775,.457,z,z+.079,'brass',24)
    l.sign('图书馆',0,-21.644,9.32,1.628,'limestone',spacing=1.83)
    # Behind the raised sill, a slender channel supports the three characters.
    for z in (8.89,9.88):
        l.block(0,-21.536,8.03,.053,z,z+.036,'ylalu')


def crown(l):
    """The crown over the ninth floor is open at the sides below +39.70."""
    for s in p.SIDES:
        for u in (-20.625,-13.125,-5.625,5.625,13.125,20.625):
            shaft(l,u,-17.22+s*7.13,.345,34.19,39.81,'ylstone',14)
        l.block(s*22.85,-25.53,26.15,.347,34.16,35.60,'ylstone')
        l.block(s*31.78,-25.543,8.29,.369,35.6,36.6,'ylstone')
        l.block(s*35.78,-17.255,.29,16.88,34.16,36.6,'ylstone')
        l.block(s*26.42,-8.934,19.01,.36,34.16,35.6,'ylstone')
    for s in p.SIDES:
        z=39.7
        l.block(s*17.795,-17.125,8.79,17.68,z,41.9,'ylstone')
        for v in (-25.86,-8.39):
            a,b=13.39*s,22.18*s
            l.face([(a,v,41.88),(b,v,41.88),(a,v,45.29)],'ylstone')
        l.face([(13.4*s,-25.924,45.3),(22.19*s,-25.924,41.9),
                (22.19*s,-8.31,41.9),(13.4*s,-8.31,45.3)],'zinc')
        l.block(13.36*s,-17.121,3.08,17.78,39.69,46.30,'ylstone')
        l.block(13.36*s,-17.121,3.16,17.89,46.225,46.3,'coping')
    l.block(0,-17.125,27.1,17.65,39.7,42.11,'ylstone')
    l.block(0,-16.918,25.15,16.17,42.11,46.289,'ylbase')
    l.block(0,-16.918,25.27,16.27,46.20,46.3,'zinc')
    for v in (-25.954,-8.291):
        l.block(0,v,44.4,.157,39.715,39.924,'ylbase')
        l.block(0,v,44.4,.18,41.805,41.967,'coping')
