"""Interior assembly utilities. Local +X is right, +Y is away from a viewer
standing at the main entrance. Coordinates are in metres above site datum.
"""
from contextlib import contextmanager
from math import atan2,ceil,cos,sin,pi,hypot
import numpy as np
import shapely as sh
from shapely.geometry import box,LineString,Polygon
from shapely.affinity import rotate,translate

from buildings import Local
from geometry import Mesh,PALETTE
from craft import pipe,wall
from fixtures import place,LIBRARY,lathe
from . import studies

PALETTE.update(
    roomwall='eee9d9',ceiltile='e7e5da',sectionwall='ddd5c7',chalkboard='254440',
    vintagedesk='9f6847',padred='ab2737',crimson='721629',theatre='431421',
    timber='a66540',walnut='5b3727',seatback='842331',fabricgrey='565862',
    tungsten='f0c996',frameblack='302d31',milk='fff8eb',laminate='dcb589',
    striplight='fff6e5',boardlight='fff2d0',projector='ddd8c8',inox='aeb3b4',
    greychair='a5afb8',conference='513328',conferencechair='3f3534',
    orangechair='dc6036',rice='f8f5de',nonslip='55514b',graphite='3c4146',
    wallpanel='d4ad7d',creamfloor='e0dbcf',woodfloor='b57850',oak='87513a',
    bookcase='c7a974',paleoak='e4c59e',alcove='d0c5b6',aqua='459aa4',
    velvetred='ac2137',foyer='d6cbb5',interiorrug='6f4242',lampgold='fff1b3',
    linedark='5c5751',pendant='39434c',linoleum='b8beb3',console='232835')
GROUP='21 | 室内 · 分层可查'
DETAIL='22 | 室内 · 家具实例'


def shift(l,x=0,y=0,angle=0):
    return Local(l.m,*l.xyz(x,y,0)[:2],l.a+angle)


def from_world(l,p):
    return rotate(translate(p,-l.x,-l.y),-l.a,origin=(0,0),use_radians=True)


def solid(l,p,b,t,key,cap=None):
    g=translate(rotate(p,l.a,origin=(0,0),use_radians=True),l.x,l.y)
    l.m.prism(g,b,t,key,cap)


@contextmanager
def room(l,number,label,*,refs=None,evidence='平面拟合',notes=None,ceiling=False):
    p=l.m.props
    owner=p.get('osm') or p.get('parent_osm')
    name=p.get('parent_name',l.m.name)
    base=float(p.get('base_m',0))
    detached=number in studies.LABELS
    unit=number if detached else 'B'+str(abs(number)) if number<0 else str(number)+'F'
    m=Mesh(studies.group(number) if detached else GROUP,name+' · '+unit+' '+label,role='inside',campus=p.get('campus','XX'),
        parent_osm=owner,parent_name=name,base_m=base,storey=number,part=label,
        ceiling=ceiling,unit=unit,basis=evidence,refs=refs or p.get('refs',''),
        notes=notes or '功能与布置见资料索引。平面位置、尺寸和数量按照片及可用空间拟合，未经现场测量。')
    if detached:m.props['study']=number
    yield Local(m,l.x,l.y,l.a)
    ob=m.finish()
    if ob:ob.location.z=base


def item(l,key,x,y,z,angle=0,variant=0,scale=1,*,name=None,**fields):
    e=l.m.props
    unit=e['unit']
    p=l.xyz(x,y,z+e.get('base_m',0))
    meta=dict(parent_osm=e['parent_osm'],storey=e['storey'],unit=unit,group=DETAIL,
              ceiling=e.get('ceiling',False))
    if 'study' in e:meta.update(study=e['study'],group=studies.group(e['study']))
    if name:meta['assembly']=name
    if key=='audience':meta['positions']=variant[0]
    if key in ('meal','vrchairs','libdesk'):meta['positions']=4
    if key in ('tables','deskbank'):meta['positions']=2
    if key in ('council','seat403','seat407','bowchair'):meta['positions']=1
    place(e['campus'],key,p,l.a+angle,scale,variant,'inside',**meta,**fields)


def panel(l,x0,x1,y,b,t,key='roomwall',holes=(),depth=.17):
    """An actual room wall with openings cut in XZ, never a dark decal."""
    sections=box(x0,b,x1,t)
    if holes:
        cuts=[box(x-w/2,z,x+w/2,h) for x,w,z,h in holes]
        sections=sections.difference(sh.union_all(cuts))
    wall(l,sections,y-depth/2,y+depth/2,key)


def passage(l,x,y,z,w=1.33,h=2.29,depth=.18,leaf='timber',opened=True):
    for sign in (-1,1):
        l.block(x+sign*(w/2-.039),y,.078,depth+.072,z,z+h,'walnut')
    l.block(x,y,w,depth+.072,z+h-.083,z+h,'walnut')
    if leaf is None:return
    # Both leaf edges are hinged to a jamb. Wide entrances fold in pairs.
    n=2 if w>=1.5 else 1
    width=(w-.17)/n
    for i in range(n):
        sign=1 if i==0 else -1
        hinge=x-sign*(w/2-.086)
        a=sign*(1.38 if opened else 0)
        j=shift(l,hinge,y+depth/2 if opened else y,a)
        s=width*sign
        for off in [.054,width-.054]:
            j.block(sign*off,0,.108,.046,z+.012,z+h-.088,leaf)
        j.block(s/2,0,width-.169,.046,z+.014,z+.945,leaf)
        j.block(s/2,0,width-.169,.046,z+h-.216,z+h-.087,leaf)
        j.block(s/2,0,width-.178,.017,z+.942,z+h-.207,'iceglass')
        j.block(s/2,0,width,.045,z+1.47,z+1.512,leaf)
        for k in (-1,1):
            j.block(s-sign*.089,k*.067,.039,.034,z+.81,z+1.12,'brass')


def rail(l,p,q,h=1.04,finish='galv',key='pewter',pitch=.91,light=False):
    p,q=map(lambda a:np.asarray(a,float),(p,q))
    d=q-p
    n=max(1,ceil(np.linalg.norm(d[:2])/pitch))
    for j in range(n+1):
        a=p+d*j/n
        l.beam(a-[0,0,.042],a+[0,0,h],.055,finish)
    pipe(l,[p+[0,0,h],q+[0,0,h]],.041,key,8)
    for k in ([.24,.51,.77] if light else [.18,.37,.56,.75,.89]):
        l.beam(p+[0,0,h*k],q+[0,0,h*k],.021,finish)


def flight(l,x,y,z,w,d,rise,count,material='creamfloor',*,sides=(-1,1),trim='nonslip',full=False):
    step=d/count
    h=rise/count
    for i in range(count):
        top=z+(i+1)*h
        bottom=z-.12 if full else top-.245-h
        l.block(x,y+(i+.5)*step,w,step+.008,bottom,top,material)
        l.block(x,y+step*i+.057,w-.12,.025,top-.003,top+.004,trim)
    if not full:
        for u in [-w*.44,w*.44]:
            l.beam((x+u,y,z-.124),(x+u,y+d,z+rise-.124),.18,'base',.264)
    for side in sides:
        u=x+side*(w/2-.065)
        rail(l,(u,y+.075,z+h),(u,y+d-.062,z+rise),.949,pitch=.88,light=True)


def turn_stair(l,x,y,z,rise,w=3.32,d=5.66,angle=0,*,swap=False):
    """Two adjacent flights with a rear landing. Slab cut = w by d."""
    k=shift(l,x,y,angle)
    run=d-1.57
    n=ceil(rise/.349)
    step=(w-.16)*.5
    mid=z+rise/2
    start=w/4 if swap else -w/4
    flight(k,start,0,z,step,run,rise/2,n)
    k.block(0,d-.78,w,1.594,mid-.22,mid,'creamfloor')
    rail(k,(-w/2+.05,d-.073,mid),(w/2-.05,d-.073,mid))
    for s in (-1,1):
        rail(k,(s*(w/2-.05),run,mid),(s*(w/2-.05),d-.07,mid),.96)
    flight(shift(k,0,run,pi),start,0,mid,step,run,rise/2,n)
    return box(x-w/2,y,x+w/2,y+d)


def stair_barrier(l,x,y,z,w=3.32,d=5.66,entry=False,top=False):
    for s in (-1,1):
        rail(l,(x+s*(w/2+.02),y,z),(x+s*(w/2+.02),y+d,z),light=True)
    rail(l,(x-w/2,y+d,z),(x+w/2,y+d,z))
    if entry or top:
        sign=-1 if top else 1
        rail(l,(x,y,z),(x+sign*w/2,y,z))


def ceiling_grid(l,x,y,z,w,d,*,size=1.2,bright=1.):
    l.block(x,y,w,d,z,z+.075,'ceiltile')
    for j in np.arange(-w/2+size,w/2,size):
        l.block(x+j,y,.014,d,z-.017,z,'galv')
    for j in np.arange(-d/2+size,d/2,size):
        l.block(x,y+j,w,.014,z-.017,z,'galv')
    for u in np.arange(-w/2+size*1.5,w/2-.5,size*3):
        for v in np.arange(-d/2+size*1.5,d/2-.65,size*3):
            l.block(x+u,y+v,.538,1.18,z-.063,z-.01,'pewter')
            l.block(x+u,y+v,.49,1.13,z-.073,z-.061,'striplight')
            for i in [-1,0,1]:
                l.block(x+u+.12*i,y+v,.011,1.1,z-.089,z-.073,'milk')
