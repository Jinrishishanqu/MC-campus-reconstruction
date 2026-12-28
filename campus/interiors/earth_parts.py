"""Recesses, cladding, curtain walls and guard glass shared by the three parts."""
from math import atan2,ceil,cos,hypot,pi,sin

import numpy as np
from geometry import PALETTE
from .core import panel,pipe,shift

PALETTE.update(earthclear='65828f',earthred='903837',earthshade='72342f',earthen='a84634',earthgap='5b312c',
    grate='26303a',reflect='244454',limestonegrey='7e838a',lapjoint='51565d',
    framegrey='656d72',granito='353839',citygrey='adb2b3',earthpane='406279',
    cherryred='ac3b2e',parkfloor='858988',parking='dde1df',plumgrey='43434a',
    notecream='ffe8c7',walkbrick='876149',walldark='333835',whiteseat='e4dfd4',
    exhibit='312e36',earthbeige='e2d9c9',tactics='e3eadc',silt='a36a43')


def line(l,p,q):
    x,y=p
    u,v=q
    return shift(l,x,y,atan2(v-y,u-x)),hypot(u-x,v-y)


def curtain(l,x0,x1,y,z,top,nx,ny,*,door=None,color='bprivacy',bar='grate',profile=.076):
    """Air gap where the two sliding leaves meet. No glass across the opening."""
    d=profile*1.46
    if door:
        x,w,h=door
        lower=z+h
        for a,b in ((x0,x-w/2),(x+w/2,x1)):
            if b<=a:continue
            l.block((a+b)/2,y,b-a,.024,z,lower,color)
            for t in (z+.07,z+.16,lower-.073):
                l.block((a+b)/2,y,b-a,d,t-.037,t+.037,bar)
        for side in (-1,1):
            i=x+side*(w/2+.038)
            l.block(i,y,.086,d,z,lower,bar)
            l.block(i+side*.124,y-.048,.033,d+.087,z+.71,z+1.58,'inox')
        l.block(x,y,w+.22,d+.035,lower-.085,lower+.074,bar)
    else:lower=z
    l.block((x0+x1)/2,y,x1-x0,.024,lower,top,color)
    for i,x in enumerate(np.linspace(x0,x1,nx+1)):
        b=lower if door and abs(x-door[0])<door[1]/2 else z
        l.block(x,y,profile*(1.48 if i in (0,nx) else 1),d,b,top,bar)
    for h in np.linspace(lower,top,ny+1):
        l.block((x0+x1)/2,y,x1-x0,d+.008,h-.034,h+.034,bar)


def guard(l,p,q,z,h=1.084):
    row,w=line(l,p,q)
    n=ceil(w/1.38)
    for i in range(n):
        row.block((i+.5)*w/n,0,w/n-.014,.027,z+.056,z+h-.044,'bclear')
    for x in np.linspace(0,w,n+1):
        row.block(x,0,.051,.052,z,z+h-.025,'inox')
    row.block(w/2,0,w,.078,z+.04,z+.084,'pewter')
    pipe(row,[(0,0,z+h),(w,0,z+h)],.046,'inox',9)


def joints(l,x0,x1,y,z,top,step=1.17,dh=.84,key='lapjoint',seam=.016):
    # Dark-open-joint stone cassettes. Cut the joint pattern at every portal.
    for x in np.linspace(x0,x1,max(2,round((x1-x0)/step)+1))[1:-1]:
        l.block(x,y,seam,.018,z,top,key)
    for t in np.linspace(z,top,max(2,round((top-z)/dh)+1))[1:-1]:
        l.block((x0+x1)/2,y,x1-x0,.019,t-seam*.49,t+seam*.49,key)


def stone(l,x0,x1,y,b,t,side=-1,depth=.27):
    l.block((x0+x1)/2,y,x1-x0,depth,b,t,'limestonegrey')
    joints(l,x0,x1,y+side*(depth*.5+.003),b,t)


def twin(l,x0,x1,y,z,t,n,side=1,*,key='earthred',low=False,court=False):
    """Red piers wrap a tall casement and a wider pane over a louvred sill."""
    d=(x1-x0)/n
    sill=z+(.91 if low else .497)
    head=t-(.62 if low else .36)
    # A continuous lintel and sill plus individual jambs model true reveals.
    for a,b in [(z,sill),(head,t)]:
        l.block((x0+x1)/2,y,x1-x0,.448,a,b,key)
    for j in range(n):
        x=x0+(j+.5)*d
        w=d*.775
        for s in (-1,1):
            l.block(x+s*(w+d)/4,y,(d-w)*.5,.448,sill,head,key)
        frame=y-.183*side
        if low:
            curtain(l,x-w*.46,x+w*.46,frame,sill,head,2,1,bar='framegrey')
            for u in (-.39,-.21,-.05,.11,.27,.40):
                l.block(x+w*u,y+.039*side,.018,.029,sill,head,'framegrey')
            for b in np.arange(sill+.25,head,.26):
                l.block(x,y+.04*side,w,.026,b,b+.02,'framegrey')
            continue
        # One narrow operable sash and one large fixed light, separated
        # by a deep fin. The opaque louvre has real blades in the recess.
        for sign,a,f in ((-1,-.307,.354),(1,.204,.556)):
            u=x+side*a*w
            width=w*f
            b=sill+(.805 if sign>0 else .107)
            l.block(u,frame,width,.03,b,head,'bprivacy' if court else 'earthpane')
            for k in (-1,1):l.block(u+k*(width/2-.026),frame,.053,.092,sill,head,'grate')
            for e in [b,head-.053]:
                l.block(u,frame,width,.082,e,e+.053,'grate')
            if sign>0:
                l.block(u,frame,width,.055,sill,b,'grate')
                for i in range(7):
                    h=sill+.068+i*.104
                    l.block(u,frame+side*.049,width-.075,.069,h,h+.031,'framegrey')
            else:
                l.block(u,frame,width,.07,head-.53,head-.491,'grate')
        l.block(x-.105*w*side,y-.052*side,w*.066,.35,sill,head,key)
        l.block(x,y+side*.076,w+.03,.42,sill-.04,sill+.046,'earthshade')
        if court:
            for k in range(10):
                l.block(x+w*(k-4.5)/10,y+side*.077,.022,.035,sill+.05,sill+.79,'grate')
            l.block(x,y+side*.077,w,.053,sill+.734,sill+.79,'grate')


def narrow(l,a,b,y,z,t,n,key,side):
    """The two service windows beside the tall glass and the granite wing."""
    d=(b-a)/n
    h=t-.81
    holes=[(a+(i+.5)*d,min(1.12,d*.57),z+.835,h) for i in range(n)]
    panel(l,a,b,y,z,t,key,holes,.38)
    for x,w,v,f in holes:
        curtain(l,x-w/2,x+w/2,y-side*.105,v,f,1,2,profile=.046)
        l.block(x,y+side*.071,w+.021,.18,z+.296,v,'lapjoint' if key=='limestonegrey' else 'earthshade')
        for j in range(5):
            l.block(x,y+side*.176,w,.045,z+.363+j*.093,z+.392+j*.093,'framegrey')
