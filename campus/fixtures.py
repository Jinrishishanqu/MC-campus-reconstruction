"""Reusable pieces at human scale. Shared geometry, independent transforms.

The asset origin is its footing, so later grade changes need not distort it.
The 'part' name is preserved through the GLB export for browsing or replacement.
"""
from collections import Counter
from math import sin,cos,tau,pi
import random

import bpy
from mathutils import Matrix
import numpy as np
from layout import NAMES
from geometry import Mesh,PALETTE,layer
from buildings import Local
from craft import pipe,condenser

GROUP='19 | 小品与园林 · 联动实例'
QUEUE=[]
PALETTE.update(rubber='252a2c',cobalt='399bbf',lemon='e0aa26',cycle='49656e',
               chrome='bcc4c6',velvet='33432a',hedgerow='6c8a37',flowering='94a547',
               coralbud='d88386',sunleaf='b4bd62',lit='ffeac5')


def place(code,kind,point,turn=0,scale=1,variant=0,role='amenity',**meta):
    QUEUE.append((code,kind,tuple(float(x) for x in point),float(turn),
                  tuple(float(x) for x in scale) if not np.isscalar(scale) else (float(scale),)*3,
                  variant,role,meta))


def emit():
    cache={}
    counts=Counter()
    for code,kind,loc,a,s,k,role,meta in QUEUE:
        label,create=LIBRARY[kind]
        pack=(kind,k)
        group=meta.get('group',GROUP)
        if pack in cache:
            obj=bpy.data.objects.new(label,cache[pack])
            layer(group).objects.link(obj)
        else:
            piece=Mesh(group,label+' '+str(k))
            create(Local(piece,0,0,0),k)
            obj=piece.finish()
            assert obj is not None,(label,k)
            obj.data.transform(Matrix.Translation(obj.location))
            cache[pack]=obj.data
        counts[kind]+=1
        obj.name=f'{NAMES[code]} · {label} {counts[kind]:04d}'
        obj.location=loc
        obj.rotation_euler.z=a
        assert min(s)>0
        obj.scale=s
        obj['role']=role
        obj['campus']=code
        obj['layer']=group
        obj['part']=label
        obj['family']=kind
        for key,v in meta.items():
            if key!='group':obj[key]=v
    QUEUE.clear()
    return dict(instances=sum(counts.values()),meshes=len(cache),counts=dict(counts))


def lathe(l,x,y,profile,key,segments=12):
    """Stack circular rings. Profile is (height,radius), ordered bottom to top."""
    n=segments
    pts=[l.xyz(x+r*cos(i*tau/n),y+r*sin(i*tau/n),h) for h,r in profile for i in range(n)]
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
           for j in range(len(profile)-1) for i in range(n)]
    faces.extend([tuple(range(n))[::-1],tuple(range(len(pts)-n,len(pts)))])
    l.m.add(pts,faces,key)


def cycle(l,k):
    """Parked, leaning bicycle. Two rims, hub, spokes, chain and handlebars."""
    col=('cobalt','lemon','cycle','red','pewter')[k%5]
    def p(x,z,y=0):return (x,y+.115*z,z)
    for x in (-.532,.532):
        def circle(a,r,y=0):return p(x+cos(a)*r,.331+sin(a)*r,y)
        for r,t,key in ((.312,.021,'rubber'),(.285,.009,col)):
            pipe(l,[circle(i*tau/22,r) for i in range(23)],t,key,6)
        l.beam(p(x,.331,-.054),p(x,.331,.054),.043,'metal')
        for j in range(12):
            l.beam(p(x,.331,.021*(-1)**j),circle(j*tau/12,.289),.005,'pewter')
        for j in range(9):
            a=pi*.18+j*pi*.08
            l.beam(circle(a,.363),circle(a+pi*.08,.363),.056,col,.016)
    for a,b,r,key in [
            ((-.532,.33),(-.052,.31),.024,col),((-.532,.33),(-.18,.72),.021,col),
            ((-.052,.31),(-.18,.78),.031,col),((-.18,.73),(-.205,.913),.023,'galv'),
            ((-.052,.31),(.36,.736),.047,col),((-.12,.494),(.36,.736),.026,col),
            ((.532,.33),(.34,.862),.03,col),((.34,.862),(.302,1.034),.025,'galv')]:
        l.beam(p(*a),p(*b),r,key)
    l.beam(p(-.33,.915),p(-.082,.92),.148,'rubber',.064)
    pipe(l,[p(.166,1.054,-.306),p(.29,1.035,-.13),p(.293,1.034,.13),p(.164,1.054,.306)],.017,'chrome',6)
    for sign in [-1,1]:
        l.beam(p(.254,1.047,.211*sign),p(.142,1.055,.32*sign),.034,'rubber')
        l.beam(p(-.052,.31,.082*sign),p(-.052+.138*sign,.286,.101*sign),.02,'pewter')
        l.beam(p(-.052+.138*sign,.286,.101*sign),p(-.052+.138*sign,.286,.191*sign),.042,'rubber')
        l.beam(p(.499,.68,.123*sign),p(.534,.943,.169*sign),.019,'metal')
    for i in (0,1):
        l.block(.503,.094,.295+i*.042,.253+i*.072,.682+.24*i,.702+.24*i,'metal')
    l.beam(p(-.07,.334),(-.186,.296,-.007),.018,'metal')


def light(l,k):
    """Pedestrian path light or high lantern, measured in nominal metres."""
    if k==1:
        lathe(l,0,0,[(-.2,.107),(.04,.095),(.17,.086),(.21,.061),
                      (2.45,.047),(2.49,.12),(2.55,.11)],'iron')
        lathe(l,0,0,[(2.52,.096),(2.63,.163),(2.77,.176)],'lit')
        lathe(l,0,0,[(2.77,.23),(2.811,.187),(2.89,.05),(2.957,.029)],'iron')
        for i in range(4):
            a=i*pi/2
            l.beam((.094*cos(a),.094*sin(a),2.52),(.17*cos(a),.17*sin(a),2.77),.014,'metal')
        return
    lathe(l,0,0,[(-.27,.11),(.065,.11),(.08,.084),(.68,.078),(.72,.061),(4.57,.043)],'tile',10)
    pipe(l,[(0,0,4.286),(0,-.06,4.41),(0,-.25,4.55),(0,-.749,4.598)],.041,'pewter',8)
    l.block(0,-.671,.228,.467,4.542,4.615,'tile')
    l.block(0,-.687,.167,.391,4.51,4.543,'lit')
    l.block(0,0,.178,.182,.24,.539,'pewter')


def bench(l,k):
    for x in (-.721,.721):
        l.block(x,0,.204,.592,-.121,.412,'tile')
        l.block(x,0,.28,.631,.359,.419,'stone')
    for j in range(5):
        l.block(0,-.24+.12*j,2.29,.108,.415,.481,'wood')
        for x in (-.719,.718):
            l.block(x,-.24+.12*j,.024,.024,.48,.486,'metal')
    if k:
        for x in (-.721,.721):l.beam((x,.17,.387),(x,.342,.885),.081,'iron')
        for j in range(3):
            l.block(0,.205+j*.04,2.29,.072,.585+j*.109,.68+j*.109,'wood')


def shrub(l,k):
    rng=random.Random(8547+k)
    col=('thicket','hedgerow','velvet','flowering')[k%4]
    for i in range(7):
        a=i*2.4
        end=(.67*cos(a),.67*sin(a),rng.uniform(.33,.71))
        l.beam((0,0,-.1),end,.058,'bark')
    n=13
    pts=[]
    for j in range(6):
        b=-1.21+j*.54
        for i in range(n):
            a=i*tau/n+j*.126
            r=cos(b)*rng.uniform(.91,1.07)
            pts.append(l.xyz(cos(a)*r,sin(a)*r,.586+.513*sin(b)+rng.uniform(-.066,.065)))
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(5) for i in range(n)]
    faces.append(tuple(range(5*n,6*n)))
    l.m.add(pts,faces,col)
    for i in range(92):
        a=tau*rng.random()
        b=rng.uniform(-.37,1.52)
        r=cos(b)
        x,y,z=cos(a)*r,sin(a)*r,.587+.56*sin(b)
        c=a+rng.uniform(-.76,.76)
        l.face([(x-.073*sin(c),y+.073*cos(c),z),
                (x-.142*cos(a),y-.14*sin(a),z-.024),
                (x+.069*sin(c),y-.069*cos(c),z),
                (x+.181*cos(c),y+.18*sin(c),z+.115)],
               rng.choice([col,col,'hedgerow','flowering']))


def split(l,k):
    condenser(l,0,0,0,rich=bool(k))


LIBRARY={'outdoorunit':('壁挂式空调外机',split),
         'bike':('自行车',cycle),'light':('庭院路灯',light),'bench':('长椅',bench),'shrub':('灌木',shrub)}
