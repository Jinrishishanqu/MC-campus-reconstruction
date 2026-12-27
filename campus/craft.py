"""Building parts in local (right, inward, up) coordinates, all in metres."""
from contextlib import contextmanager
from math import cos,sin,pi,tau
import numpy as np
import shapely as sh
from shapely.geometry import box
from geometry import Mesh,PALETTE

PALETTE.update(sash='e7e4d5',dayglass='5c7e8e',nightglass='19313e',shadeglass='375461',
               gasket='353e41',galv='939d99',vents='4b5153',flute='665245',
               duct='c5bfb1',lamp='fff3d5',louvre='a9b2af',soffit='dbd9ca',
               plaque='6c4930',fabric='437079',lineblack='303637',shrub='587333',
               trachy='496639',fern='729149',dullbrass='af8848')


@contextmanager
def part(l,name):
    """Make editable assemblies without counting them as additional buildings."""
    parent=l.m
    p=parent.props
    m=Mesh(parent.group,parent.name+' · '+name,role='fitting',
           campus=p.get('campus','XX'),parent_osm=p.get('osm',''),parent_name=parent.name,
           basis=p.get('basis','影像拟合'),refs=p.get('refs',''),part=name,
           notes='立面构件与细节均为按比例拟合，未实测。')
    local=type(l)(m,l.x,l.y,l.a)
    yield local
    ob=m.finish()
    if ob:ob.location.z=float(p.get('base_m',0.))


def wall(l,outline,y0,y1,key):
    """Extrude a perforated section in the XZ plane, retaining through holes."""
    a=len(l.m.v)
    b=len(l.m.f)
    l.m.prism(outline,y0,y1,key)
    for j in range(a,len(l.m.v)):
        x,z,y=l.m.v[j]
        l.m.v[j]=l.xyz(x,y,z)
    for j in range(b,len(l.m.f)):
        l.m.f[j]=l.m.f[j][::-1]


def arch(x,b,t,width):
    r=width/2
    return sh.Polygon([(x-r,b),(x+r,b)]+[
         (x+r*cos(a),t-r+r*sin(a)) for a in np.linspace(0,pi,25)])


def pipe(l,path,r,key,n=8):
    # Parallel-transported rings. These cast rounded shadows even in clay.
    points=np.asarray(path,float)
    last=None
    pts=[]
    for j,p in enumerate(points):
        axis=points[min(j+1,len(points)-1)]-points[max(j-1,0)]
        axis=axis/np.linalg.norm(axis)
        if last is None:last=np.eye(3)[np.argmin(abs(axis))]
        u=last-np.dot(last,axis)*axis
        if np.linalg.norm(u)<.0001:u=np.cross(axis,np.eye(3)[np.argmin(abs(axis))])
        last=u/np.linalg.norm(u)
        v=np.cross(axis,last)
        rad=r if np.isscalar(r) else r[j]
        pts.extend(l.xyz(*(p+rad*(last*cos(k*tau/n)+v*sin(k*tau/n)))) for k in range(n))
    fs=[(a,a-j+(j+1)%n,a-j+(j+1)%n+n,a+n)
        for a in range(len(pts)-n) for j in (a%n,)]
    fs.extend([tuple(range(n))[::-1],tuple(range(len(pts)-n,len(pts)))])
    l.m.add(pts,fs,key)


def fan(l,x,y,z,r):
    """Axial fan, blades, guard and hub facing the street."""
    def p(a,d,v=0):
        return (x+d*cos(a),y+v,z+d*sin(a))
    outline=[p(a,r) for a in np.linspace(0,tau,25)[:-1]]
    l.face(outline,'vents')
    for a in np.arange(5)*tau/5:
        l.face([p(a-.18,.017,-.009),p(a+.03,r*.81,-.009),
                p(a+.64,r*.94,-.017),p(a+.81,r*.68,-.017),p(a+.23,.022,-.011)],'louvre')
    for i in range(4):
        d=r*(.34+.211*i)
        pts=[p(j*tau/16,d,-.024) for j in range(16)]
        for a,b in zip(pts,pts[1:]+pts[:1]):l.beam(a,b,.009,'galv')
    for j in range(3):l.beam(p(j*pi/3,r,-.024),p(j*pi/3,-r,-.024),.012,'galv')
    pipe(l,[(x,y,z),(x,y-.029,z)],r*.21,'galv',12)


def condenser(l,x,y,z,rich=True):
    """Wall brackets, split unit and insulated line set."""
    for dx in (-.346,.343):
        l.block(x+dx,y-.272,.049,.54,z-.074,z,'iron')
        l.block(x+dx,y-.04,.054,.078,z-.094,z+.49,'iron')
        l.beam((x+dx,y-.081,z+.28),(x+dx,y-.45,z-.036),.039,'galv')
    l.block(x,y-.29,.94,.398,z,z+.574,'duct')
    l.block(x,y-.287,.976,.423,z+.558,z+.59,'sash')
    l.block(x+.29,y-.497,.286,.022,z+.047,z+.53,'sash')
    l.block(x+.295,y-.516,.167,.014,z+.423,z+.463,'dark')
    if rich:
        fan(l,x-.139,y-.493,z+.286,.241)
        for h in (.11,.16,.21,.26):
            l.block(x+.298,y-.514,.16,.018,z+h,z+h+.013,'galv')
        for i in range(6):l.block(x-.471,y-.391+i*.052,.019,.026,z+.06,z+.49,'louvre')
        pipe(l,[(x+.45,y-.281,z+.214),(x+.58,y-.23,z+.136),(x+.68,y-.129,z+.27),
                (x+.73,y-.09,z+.7),(x+.78,y+.05,z+.86)],.03,'duct')
    else:
        l.block(x-.14,y-.491,.528,.02,z+.061,z+.516,'vents')
        for j in range(6):l.block(x-.14,y-.51,.53,.021,z+.098+j*.071,z+.114+j*.071,'galv')


def sash(l,x,y,z,w,h,nx,ny,*,side=0,angle=0,trim='sash',pane='glass',profile=.049):
    """Window open about its true vertical hinge, with separate rails and muntins."""
    if angle and side:
        a=l.a+angle
        X,Y,_=l.xyz(x+side*w/2,y,0)
        return sash(type(l)(l.m,X,Y,a),-side*w/2,0,z,w,h,nx,ny,
                    trim=trim,pane=pane,profile=profile)
    f=profile
    l.block(x,y+.008,w-f,.033,z+.52*f,z+h-.52*f,pane)
    for dx in (-w*.5+f*.5,w*.5-f*.5):
        l.block(x+dx,y,f,.084,z,z+h,trim)
    for k in range(1,nx):
        l.block(x-w/2+k*w/nx,y,.031,.067,z+f,z+h-f,trim)
    for k in range(ny+1):
        b=z+k*(h-f)/ny
        l.block(x,y,w-f*1.91,.081,b,b+(f if k in (0,ny) else .034),trim)


def door(l,x,y,z,w=2.24,h=2.82,side=1):
    for dx in (-.5,.5):
        l.block(x+dx*w,y,.11,.248,z,z+h,'iron')
    l.block(x,y,w,.166,z+h-.57,z+h,'tinted')
    for b in (z+h-.596,z+h-.057):
        l.block(x,y,w,.208,b,b+.061,'pewter')
    for sign in (-1,1):
        hinge=type(l)(l.m,*l.xyz(x+sign*(w/2-.08),y,0)[:2],l.a+side*sign*.021)
        mid=-sign*(w/2-.087)*.5
        sash(hinge,mid,0,z+.03,w/2-.09,h-.62,1,1,trim='galv',pane='nightglass',profile=.068)
        hinge.block(mid,0,w/2-.09,.094,z+.064,z+.192,'iron')
        u=2*mid+.13*sign
        pipe(hinge,[(u,-.015,z+.72),(u,-.165,z+.72),(u,-.165,z+1.39),
                    (u,-.015,z+1.39)],.021,'brass',8)


def downpipe(l,x,y,h,b=.12,key='duct'):
    pipe(l,[(x,y-.47,b),(x,y-.33,b+.03),(x,y-.17,b+.22),(x,y-.17,h-.46),
            (x,y-.41,h-.21),(x,y-.41,h)],.074,key,10)
    for z in np.arange(b+.43,h-.55,1.78):
        l.block(x,y-.071,.07,.215,z-.028,z+.03,'iron')
        pipe(l,[(x,y-.17,z),(x,y-.17,z+.054)],.089,'galv')


def ceiling(l,x,y,w,d,z,lamp=True):
    # Panel seams and recessed low-profile lights, seen from below the porch.
    cols=max(1,round(w/1.22))
    rows=max(1,round(d/1.08))
    for i in range(cols+1):l.block(x-w/2+i*w/cols,y,.011,d,z-.017,z,'galv')
    for j in range(rows+1):l.block(x,y-d/2+j*d/rows,w,.01,z-.017,z,'galv')
    if lamp:
        for i in range(1,cols,2):
            for j in range(0,rows,2):
                u=x-w/2+(i+.5)*w/cols
                v=y-d/2+(j+.5)*d/rows
                pipe(l,[(u,v,z-.021),(u,v,z)],.086,'iron',12)
                pipe(l,[(u,v,z-.025),(u,v,z-.02)],.069,'lamp',12)


def planter(l,x,y,z):
    """Tapered pot, palm crown and individual pinnate leaves."""
    pipe(l,[(x,y,z),(x,y,z+.059),(x,y,z+.48),(x,y,z+.55)],
         [.24,.242,.351,.37],'ochre',18)
    for t in (.11,.19,.49):
        pipe(l,[(x,y,z+t),(x,y,z+t+.02)],.257+t*.234,'bronze',18)
    pipe(l,[(x,y,z+.537),(x,y,z+.565)],.344,'flute',18)
    pipe(l,[(x,y,z+.51),(x+.05,y,z+1.25)],[.156,.097],'wood')
    for j in range(19):
        angle=j*2.3999
        length=.9-j*.018
        def f(t,off=0):
            return (x+cos(angle)*length*t-sin(angle)*off,y+sin(angle)*length*t+cos(angle)*off,
                    z+.87+.024*j+.23*sin(t*pi)+t*(.09+j*.026))
        for k in range(8):
            a,b=k/8,(k+1)/8
            l.beam(f(a),f(b),.016,'fern')
            for d in [-.075,.075]:
                l.face([f(a),f(a+.049),f(b+.05,d),f(b,d)],'fern' if j%4==0 else 'trachy')
