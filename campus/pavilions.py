"""The different waterside pavilions, measured visually on LN1-09 and YL2-04."""
from math import cos,sin,pi,tau,sqrt
import numpy as np
import shapely as sh
from geometry import PALETTE
from buildings import Local
from fixtures import lathe
from craft import pipe

PALETTE.update(vermillion='a73220',bracket='842c23',tealtile='12655e',tealcap='268f85',
               tealedge='3caaa0',oiltile='434146',oilcap='605e5d',finial='444947',
               roofwood='673225',terracotta='983225',tallow='ded4b6',teatable='bcaf9c')


def local(l,x,y,a):
    return Local(l.m,*l.xyz(x,y,0)[:2],l.a+a)


def roof(l,n,r,z,h,*,stop=.08,curl=.886,tiles=19):
    """Swept eaves with soffits, diagonal hip caps, individual convex tile runs.

    Each patch occupies one azimuthal sector. u is inward from the drip line,
    and t runs left to right. Roll caps follow the falling line of the roof,
    getting shorter near the mitres. No coincident panels at the crown.
    """
    jade=n==6
    body,cap,top=('tealtile','tealcap','tealedge') if jade else ('oiltile','oilcap','oilcap')
    wood='roofwood' if jade else 'tallow'
    a=pi/n
    c,b=cos(a),sin(a)
    step=2*r*b/tiles
    size=min(.063,step*.348)
    for j in range(n):
        v=local(l,0,0,tau*j/n)
        def pt(t,u,offset=0):
            d=r+(stop-r)*u
            f=curl*(1.-u)**1.84*abs(t)**4.27
            return (c*d,b*d*t,z+h*(.19*u+.81*max(0,u)**2.27)+f+offset)
        def run(t,u,offset=0):
            return pt(t*r/(r+(stop-r)*u),u,offset)
        def last(t):return min(1.,r*(1.-abs(t))/(r-stop))
        nt=34 if jade else 48
        # Tile bed, continuous underside and deep fascia at the drip line.
        loops=10
        pts=[v.xyz(*pt(2*i/nt-1,k/loops,o)) for o in (0,-.145)
             for k in range(loops+1) for i in range(nt+1)]
        span=(loops+1)*(nt+1)
        quads=[(p,p+1,p+nt+2,p+nt+1) for p in range(span-nt-1) if p%(nt+1)<nt]
        v.m.add(pts[:span],quads,body)
        v.m.add(pts[span:],[q[::-1] for q in quads],wood)
        for i in range(nt):
            t1,t2=2*i/nt-1,2*(i+1)/nt-1
            v.face([pt(t1,0),pt(t1,0,-.145),pt(t2,0,-.145),pt(t2,0)],wood)
            v.beam(pt(t1,0,-.097),pt(t2,0,-.097),.14,'vermillion' if jade else 'ivory',.128)
        # Overlapping transverse edges sit below the ridge tops.
        for k in range(1,loops):
            u=k/loops
            for t0 in np.linspace(-1,1,14,endpoint=False):
                q=t0+2/14
                v.face([pt(t0,u,.024),pt(q,u,.024),pt(q,u+.015,.004),pt(t0,u+.015,.004)],cap)
        for i in range(tiles):
            t=2*(i+.5)/tiles-1
            end=last(t)
            pts=[run(t,u,.019) for u in np.linspace(-.016,end,max(3,round(end*11)+1))]
            pipe(v,pts,size,cap,7)
            # Round ceramic eave ends, and rafters visible from under the eaves.
            x,y,z0=pts[0]
            pipe(v,[(x-.023,y,z0),(x+.037,y,z0)],.99*size,top,9)
            pipe(v,[(x+.037,y,z0),(x+.049,y,z0)],.47*size,body,7)
            if not i%2:
                us=np.linspace(0,min(.54,end),4)
                for u,w in zip(us,us[1:]):
                    v.beam(run(t,u,-.17),run(t,w,-.17),.089,wood,.142)
        # Hip ridge is shared by successive roof patches.
        rib=[pt(1,i/20,.108) for i in range(20,-1,-1)]
        x,y,z0=rib[-1]
        rib.extend([(x+.123*c,y+.123*b,z0+.15),(x+.19*c,y+.19*b,z0+.36)])
        pipe(v,rib,[.105]*21+[.071,.013],top,9)
        for k in range(12):
            v.beam(pt(1,k/12,-.114),pt(1,(k+1)/12,-.114),.202,wood,.191)
        if not jade:
            for k in range(6):
                x,y,z0=pt(1,(k+1)/24,.218)
                lathe(v,x,y,[(z0-.096,.084),(z0+.045,.041),(z0+.091,.061),(z0+.148,.014)],'oilcap',6)


def fret(l,span,y,z,fine=False):
    """Open red ornament between the columns and in the hexagonal lantern."""
    h=.652 if fine else .353
    t=.044 if fine else .037
    for s in (0,h):
        l.block(0,y,span,.089,z+s-t*.5,z+s+t*.5,'bracket')
    count=max(2,round(span/(.34 if fine else .64)))
    dx=span/count
    def strip(p,q):
        l.beam((p[0],y,z+p[1]),(q[0],y,z+q[1]),t,'bracket',t)
    for i in range(count):
        a=-span*.5+i*dx
        b=a+dx
        if fine:
            strip((a,0),(a,h))
            strip((a,h*.5),(b,h*.5))
            for k in range(2):
                z0=h*.5*k
                x1,x2=a+dx*.25,a+dx*.74
                if (i+k)%2:x1,x2=x2,x1
                path=[(x1,z0),(x1,z0+.245*h),(x2,z0+.245*h),(x2,z0+.486*h)]
                for p,q in zip(path,path[1:]):strip(p,q)
        else:
            strip((a+.12*dx,0),(a+.12*dx,.68*h))
            strip((a+.12*dx,.68*h),(b,.68*h))
            strip((a+.33*dx,.33*h),(b+.12*dx,.33*h))
            strip((a+.84*dx,.33*h),(a+.84*dx,h))
            strip((a,h),(a,h*.68))


def structure(l,z,n):
    red='vermillion'
    double=n==6
    r=2.27 if double else 1.96
    c,b=cos(pi/n),sin(pi/n)
    eave=3.46 if double else 3.7
    # Stone seat, stools and the raised plinth.
    if double:
        terrace=sh.Polygon([l.xyz(2.848*cos(i*pi/3+pi/6),2.848*sin(i*pi/3+pi/6),0)[:2] for i in range(6)])
        l.m.prism(terrace.buffer(.096,join_style=2),z-.12,z+.157,'stone','teatable')
        l.m.prism(terrace,z+.157,z+.247,'base','paver')
        z+=.247
        lathe(l,0,0,[(z,.274),(z+.076,.255),(z+.17,.146),(z+.52,.118),(z+.67,.252),
                      (z+.695,.448),(z+.759,.454),(z+.782,.428)],'teatable',20)
        for i in range(4):
            x,y=cos(.49+i*pi/2)*.9,sin(.49+i*pi/2)*.9
            lathe(l,x,y,[(z,.178),(z+.071,.188),(z+.224,.132),(z+.413,.175),(z+.457,.18)],'stone',12)
    for i in range(n):
        a=tau*i/n
        x,y=r*cos(a+pi/n),r*sin(a+pi/n)
        lathe(l,x,y,[(z,.203),(z+.049,.223),(z+.094,.216),(z+.151,.16),(z+.197,.151)],'stone')
        lathe(l,x,y,[(z+.151,.144),(z+.241,.164),(z+.316,.148),
                     (z+eave+.33,.131)],red,16)
        lathe(l,x,y,[(z+eave-.69,.161),(z+eave-.587,.193),
                     (z+eave-.537,.172)],'bracket')
        v=local(l,0,0,a+pi/2)
        width=2*r*b
        for u in (-1,1):
            for k in range(3):
                v.block(u*r*b,-r*c,.382+k*.286,.369+k*.154,
                        z+eave-.325+k*.134,z+eave-.174+k*.134,red if k==1 else 'bracket')
            v.beam((u*(r*b-.05),-r*c,z+eave-.674),
                   (u*(r*b-.58),-r*c,z+eave-.29),.111,red,.152)
        for h,t in [(-.32,.22),(.042,.159)]:
            v.block(0,-r*c,width+.68,.171,z+eave+h,z+eave+h+t,red)
        if double:
            fret(v,width-.2,-r*c,z+eave-.81)
            if i in (0,1,4,5):
                v.block(0,-r*c,width,.336,z+.402,z+.503,red)
                v.block(0,-r*c,width-.02,.37,z+.498,z+.53,'teatable')
                for u in (-1,1):
                    v.block(.766*u,-r*c,.149,.25,z,z+.42,red)
        else:
            for k in (-1,1):
                v.beam((0,-r*c,z+eave-.48),(k*(r*b-.04),-r*c,z+eave-.705),.096,'bracket')
        v.block(0,-.774,r*2*c,.154,z+eave+.107,z+eave+.332,'bracket')
    if double:
        for i in range(n):
            a=i*pi/3
            v=local(l,0,0,a+pi/2)
            q=1.387
            v.block(q*b,-q*c,.194,.212,z+4.466,z+6.19,red)
            for h in (4.74,5.55):
                v.block(0,-q*c,2*q*b+.063,.189,z+h,z+h+.192,red)
            fret(v,2*q*b-.17,-q*c,z+4.924,True)
        return z
    return z


def tiles(l,z,n):
    if n==6:
        roof(l,6,3.495,z+3.46,1.327,stop=1.413,curl=1.014,tiles=18)
        roof(l,6,2.616,z+5.78,2.041,curl=.883,tiles=14)
        top=z+7.821
    else:
        roof(l,4,4.48,z+3.69,2.149,curl=.73,tiles=32)
        top=z+5.839
    m=1. if n==6 else 1.44
    lathe(l,0,0,[(top+m*h,m*d) for h,d in
           [(-.181,.233),(-.081,.2),(.012,.168),(.05,.191),(.215,.111),(.254,.147),
            (.279,.143),(.31,.092),(.37,.061),(.428,.101),(.49,.11),(.552,.076),(.607,.015)]],'finial',14)
