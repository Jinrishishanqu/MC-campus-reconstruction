"""Half hips, gable vents and overlapping tile courses visible in ZMINH-06/07.

The intermediate height is a measured roof control. Eave offsets, return
lengths and tile spacing are fitted to the photographs.
"""
from math import cos, sin, pi

import numpy as np
from shapely.geometry import Polygon
from craft import wall, pipe, part
from .core import shift
from . import mining_plan as p


def roof(l,inner,end,half,eave,knee,ridge,hips):
    """Gable at the upper break. Clip every low tile course against the hips.
    The central roof has two such ends, the wings one each.
    """
    rise=ridge-eave
    frac=(knee-eave)/rise
    inset=half*frac
    width=half-inset
    lo=inner+inset if -1 in hips else inner
    hi=end-inset
    def course(t,side):
        dx=min(t*half,inset)
        left=inner+dx if -1 in hips else inner
        return [(x,side*half*(1-t),eave+t*rise) for x in (left,end-dx)]
    for side in (-1,1):
        for a,b in [(0,frac),(frac,1)]:
            s,t=course(a,side),course(b,side)
            vertices=[*s,*t[::-1]]
            l.face(vertices if side<0 else vertices[::-1],'minetile')
        l.block((end+inner)/2,side*(half-.07),end-inner,.177,eave-.143,eave+.032,'eavegrey')
        l.block((end+inner)/2,side*(half-.604),end-inner,1.102,eave-.158,eave-.08,'soffit')
        for t in np.arange(.276,half,.276)/half:
            a,b=course(t,side)
            l.beam(a,b,.034,'capred',.051)
        for x in np.arange(inner+.38,end-.13,1.427):
            maxrun=min(x-inner if -1 in hips else half,end-x)
            fracx=1 if maxrun>=inset else maxrun/half
            if fracx<.016:
                continue
            l.beam((x,side*half,eave),(x,side*half*(1-fracx),eave+fracx*rise),
                   .038,'ridgeclay',.047)
    for sign in hips:
        x=end if sign>0 else inner
        a=hi if sign>0 else lo
        L,B=(x,-half,eave),(x,half,eave)
        R,Q=(a,-width,knee),(a,width,knee)
        vertices=[L,B,Q,R]
        l.face(vertices if sign>0 else vertices[::-1],'minetile')
        for s,t in ((L,R),(B,Q)):
            l.beam(s,t,.153,'ridgeclay',.138)
        for d in np.arange(.28,inset-.1,.28):
            u,z=x-sign*d,eave+rise*d/half
            l.beam((u,d-half,z),(u,half-d,z),.04,'capred',.056)
        l.block(x-.072*sign,0,.157,half*2,eave-.146,eave+.033,'eavegrey')
        l.block(x-.578*sign,0,1.085,half*2,eave-.159,eave-.075,'soffit')
        # A triangular louvred screen behind the two projecting verge boards.
        g=shift(l,a,0,sign*pi/2)
        face=Polygon([(-width,knee),(width,knee),(0,ridge)])
        wall(g,face,-.062,.056,'minebrick')
        vent=face.buffer(-.165,join_style=2)
        wall(g,vent,-.086,-.064,'vents')
        for z in np.arange(knee+.226,ridge-.19,.117):
            span=width*(ridge-z)/(ridge-knee)-.233
            if span>.08:
                g.block(0,-.099,span*2,.052,z-.035,z,'galv')
        for y in np.arange(-width+.48,width-.34,.677):
            h=ridge-abs(y)*(ridge-knee)/width
            g.block(y,-.108,.039,.066,knee,h,'soffit')
        for s in (-1,1):
            g.beam((s*width,-.13,knee),(0,-.13,ridge),.181,'sash',.145)
            g.beam((s*width,-.145,knee+.082),(0,-.145,ridge+.082),.208,'ridgeclay',.085)
        g.block(0,-.124,width*2,.113,knee-.072,knee+.076,'sash')
    pipe(l,[(lo-.16,0,ridge+.032),(hi+.16,0,ridge+.032)],.132,'ridgeclay',10)
    for x in np.arange(lo+.27,hi,.54):
        pipe(l,[(x-.032,0,ridge+.032),(x+.032,0,ridge+.032)],.142,'capred',8)


def build(l):
    # Both gable ends of the upper volume point along the long building axis.
    with part(l,'双层歇山瓦顶与百叶山花') as k:
        roof(k,-10.14,10.14,9.89,p.HIGH,p.CORNER,p.TOP,(-1,1))
        for angle in (0,pi):
            side=shift(k,angle=angle)
            roof(side,8.67,47.53,8.38,p.EAVE,p.BREAK,p.RIDGE,(1,))
        for s in (-1,1):
            # The wing ridge abuts the red gable wall. A tilted flashing
            # seals the junction without burying the small attic window.
            for d in (-1,1):
                k.beam((s*8.836,d*8.38,p.EAVE+.068),(s*8.836,0,p.RIDGE+.069),
                       .163,'zinc',.074)
        for x in (-38.9,-20.38,20.38,38.9):
            k.block(x,0,.39,.4,p.RIDGE-.21,p.RIDGE+.31,'mineplinth')
            pipe(k,[(x,0,p.RIDGE+.3),(x,0,p.RIDGE+1.79)],.033,'graphite')
