"""GSAM nominal sizes, in metres. Orientations and morphology are provisional.

Fit the complete silhouette, including projecting individual crystals, before
instancing. A reported gross height includes the support, never the label.
"""
import csv
from math import cos,pi,sin,tau
from pathlib import Path
from random import Random

import numpy as np
from fixtures import LIBRARY
from .core import PALETTE,item,pipe

with (Path(__file__).parents[1]/'data'/'specimens.csv').open(encoding='utf8') as f:
    TABLE={int(r['序号']):r for r in csv.DictReader(f)}
PALETTE.update(specslate='495764',specdark='262a36',specgold='bb9852',specsalt='efeae1',
    specruby='891e23',specjasper='bb4036',speccopper='cb7738',specverdigris='487768',
    specamethyst='9778a6',speccalcite='dec094',specsulfur='e8bf26',specquartz='e3d6c5',
    specmauve='b88881',speccream='ecdebd',speclava='514a49',specsilver='aba8a1',
    speccarbon='55504b',speczinc='bbb6a1',specbay='998365',specmica='657267',
    specrose='bf9076',specpine='765138',specbronze='9f6336',specsage='b2c9ba')
MINERALS={
    1:('specpine','specbronze','specbay'),2:('specruby','specjasper','specsilver'),
    3:('specslate','specdark','specsilver'),4:('speclava','specgold','specsilver'),
    5:('specbay','specmica','specsalt'),6:('speccalcite','speccream','specsalt'),
    7:('specslate','specsilver','specdark'),8:('specquartz','specsalt','speccalcite'),
    9:('speczinc','specquartz','specsilver'),10:('speclava','specsalt','speczinc'),
    11:('specdark','specslate','speclava'),12:('specmauve','speccarbon','specquartz'),
    13:('specmica','speccream','speccarbon'),14:('speccalcite','speczinc','specsalt'),
    15:('specdark','speccarbon','specbronze'),16:('speccopper','specverdigris','specbronze'),
    17:('specquartz','specsalt','speccalcite'),18:('speccarbon','specquartz','specbay'),
    19:('specsulfur','specgold','speccream'),20:('specsalt','specsage','specquartz'),
    21:('specslate','speccalcite','specsilver'),22:('speccarbon','specsalt','specsilver'),
    23:('specbay','specbronze','speccream'),24:('specsilver','specsalt','specslate'),
    25:('specdark','specslate','specsilver'),26:('specslate','specsilver','speclava'),
    27:('specrose','specmauve','specquartz'),28:('specsage','specsalt','specmica'),
    29:('specsage','specsalt','speccalcite'),30:('specsalt','specquartz','speccream'),
    31:('specbronze','specgold','speclava'),32:('speccream','specquartz','specsalt')}


def dims(k):
    return np.array([float(TABLE[k]['模型'+axis+'cm'])/100 for axis in '宽深高'])


def mineral(l,o,radius,h,tip,lean,faces,key,phase=0,skew=0):
    """A capped oblique prism. A bevel and a sloping end distinguish the habits."""
    x,y,z=o
    a,b=lean
    loops=[(0,.673),(h*.181,1.),(h*(1-tip),.988),(h,.088 if tip>=.108 else .828)]
    n=faces
    pts=[]
    for d,r in loops:
        for i in range(n):
            angle=phase+i*tau/n
            u,v=r*radius*cos(angle),r*radius*sin(angle)
            pts.append(l.xyz(x+u+d*a,y+v+d*b,z+d+skew*u))
    sides=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(3) for i in range(n)]
    l.m.add(pts,sides+[tuple(range(n))[::-1],tuple(range(n*3,n*4))],key)


def boulder(l,k,rng,height):
    a,b,c=MINERALS[k]
    band=k in (7,9,10,13,22,23,26)
    m=18 if band else (32 if k==1 else 10)
    n=18 if k==1 else 13
    last=[]
    scale=[rng.uniform(.828,1.112) for j in range(n)]
    off=rng.uniform(-.331,.31)
    for j in range(m+1):
        t=j/m
        loop=[]
        for i in range(n):
            f=i*tau/n+.211*t
            size=scale[i]*rng.uniform(.938,1.064)
            if k!=1:size*=.719+.286*sin(.438+t*pi*.926)-.214*t**6
            if k==14:size*=1-.909*t
            u=size*cos(f)+off*t
            v=size*sin(f)*.675
            w=.27*sin(4*f+.77) if k==23 else .174*u+.037*sin(6*u+1.3)
            z=height*(t+(w+rng.uniform(-.017,.018))*min(t*7,1)*.447)
            loop.append((u,v,z))
        if j:
            key=(a,b,a,c,a,a)[j%6] if band else a
            for i in range(n):
                u=i-1
                color=key
                if k==1:color=(a,b,a,c,a)[i%5]
                elif not band and rng.random()<.22:color=rng.choice((a,b,c))
                l.face([last[u],last[i],loop[i],loop[u]],color)
        else:l.face(loop[::-1],a)
        last=loop
    l.face(last,c if k==1 else a)
    if k==1:
        # Cracks in the bark and a branch stump.
        for j in range(7):
            f=j*tau/7
            mineral(l,(.736*cos(f),.472*sin(f),.19),.151,.676,.206,(.486*cos(f),.342*sin(f)),6,b)
        mineral(l,(.448,.193,.85),.273,.333,.066,(1.11,.7),9,a)
    if k in (3,4,5,6,8,11,12,14,24,25,27):
        for j in range(25):
            x=rng.uniform(-.619,.619)
            z=rng.uniform(.12,.79)*height
            r=rng.uniform(.054,.148)
            mineral(l,(x,-.31,z),r,.292,.148,(.437,-1),4 if k in (3,4) else 6,rng.choice((b,a,c)),j)
    if k in (18,21):
        for j in range(11 if k==18 else 18):
            x=rng.uniform(-.563,.51)
            h=rng.uniform(.162,.339)
            z=rng.uniform(.07,.76)*height
            if k==18:
                pipe(l,[(x,-.62,z),(x+.15,-.63,z+h*.773),(x+.199,-.62,z+h)],
                     [.073,.052,.006],rng.choice([b,c]),7)
            else:
                for d in np.linspace(-1.09,1.09,9):
                    pipe(l,[(x,-.52,z),(x+sin(d)*.117,-.633,z+.058*cos(d)),
                            (x+sin(d)*.212,-.615,z+.118*cos(d))],[.011,.023,.012],b,5)


def crystals(l,k,rng):
    a,b,c=MINERALS[k]
    boulder(l,k,rng,.252)
    if k==30:
        for j in range(17):
            x=rng.uniform(-.63,.635)
            y=rng.uniform(-.343,.345)
            f=j*tau/17
            r=rng.uniform(.121,.363)
            path=[(x+cos(f)*r*(1-cos(t)),y+sin(f)*r*(1-cos(t)),.189+r*(t*.384+sin(t)))
                  for t in np.linspace(0,rng.uniform(2.831,5.602),16)]
            pipe(l,path,np.linspace(.061,.012,16),rng.choice((a,b,c)),6)
    elif k==16:
        for j in range(9):
            x=rng.uniform(-.462,.449)
            y=rng.uniform(-.303,.321)
            f=j*tau/9
            p=(x,y,.193)
            for i in range(6):
                q=(p[0]+cos(f)*.082+rng.uniform(-.13,.125),p[1]+sin(f)*.046,p[2]+.141)
                pipe(l,[p,q],[.132-.015*i,.102-.011*i],rng.choice((a,a,b)),6)
                pipe(l,[p,(q[0]+.151*(-1)**i,q[1]-.128,q[2]+.026)],[.074,.032],c,6)
                p=q
    else:
        needle=k in (15,20)
        for j in range(71 if needle else 29):
            f=j*2.4
            radius=rng.uniform(.047,.667)
            h=rng.uniform(.392,1.222)-.37*radius
            r=rng.uniform(.028,.073) if needle else rng.uniform(.097,.263)
            cubic=k in (17,29,31) or (k==32 and j%3==1)
            leaning=.47+radius*.762 if needle else .716*radius
            mineral(l,(radius*cos(f),radius*sin(f)*.661,.162),r,h,.056 if cubic else .271,
                    (leaning*cos(f),leaning*sin(f)),4 if cubic else 6,
                    rng.choice((a,a,b,c if k!=19 else a)),j*.317,.315 if cubic else 0)


def generate(l,k):
    rng=Random(5349+k)
    if k in (15,16,17,19,20,29,30,31,32):crystals(l,k,rng)
    else:boulder(l,k,rng,1.)
    pts=np.asarray(l.m.v,dtype=float)
    q=(pts-np.min(pts,axis=0))/np.ptp(pts,axis=0)
    l.m.v=((q-[.5,.5,0])*dims(k)).tolist()


LIBRARY['specimen']=('馆藏标本尺寸示意',generate)


def display(l,k,x,y,z,angle=0):
    r=TABLE[k]
    item(l,'specimen',x,y,z,angle,variant=k,name=r['标本'],specimen_no=k,
         bid_lot=int(r['采购包']),orientation=r['图上顺序'],refs='GSAM / GRESULT',
         basis='拟采购尺寸，外形与展位推定',nominal_cm=' × '.join(r['模型'+a+'cm'] for a in '宽深高'))
