"""Sculptural reconstructions from two sides of the central fossil display.
All generated surfaces are illustrative. Do not infer species or mount dimensions.
"""
from math import cos,pi,sin,tau
from random import Random

import numpy as np
from shapely.geometry import Point,Polygon,box
from craft import wall
from fixtures import LIBRARY,lathe
from .core import PALETTE,item,pipe,room,shift
from . import earth_plan as plan

PALETTE.update(bonecast='554234',bonehigh='725542',bonedark='362d2b',boneedge='906e55',
    mineralivory='e5c598',riverstone='9e836d',mudstone='745746',limecast='c7ad91',
    stratum='ae8361',fossilground='ad9883',basalt='42403e',collectionred='911823')


def shaft(l,a,b,r,key='bonecast'):
    """Two expanded articular ends joined by a tapering shaft."""
    a,b=np.asarray(a),np.asarray(b)
    m=(a+b)*.5
    m[0]*=.967
    pipe(l,[a,a+(b-a)*.07,a+(b-a)*.186,m,b-(b-a)*.186,b-(b-a)*.07,b],
         r*np.array([.88,1.24,.78,.55,.73,1.19,.93]),key,9)


def spine(l,profile,count,ratio=1.):
    """Each vertebra has a centrum, spinous process and transverse branches."""
    pts=np.array(profile)
    p=np.linspace(pts[0,1],pts[-1,1],count+1)
    a=np.stack([np.interp(p,pts[:,1],pts[:,i]) for i in range(4)],axis=1)
    for j,(v,w) in enumerate(zip(a,a[1:])):
        u=(v+w)/2
        x,y,z,r=u
        t=(w-v)*.52
        pipe(l,[(u-t)[:3],u[:3],(u+t)[:3]],[r,.78*r,r],
             'bonecast' if j%4 else 'bonehigh',7)
        pipe(l,[(x,y,z+r*.43),(x,y-r*.27,z+r*1.22),
                (x,y-r*.65,z+r*(1.28+ratio))],[r*.49,r*.316,r*.198],'bonecast',6)
        if j%2 and r<.05:continue
        for s in (-1,1):
            l.beam((x,y,z+.216*r),(x+s*1.68*r,y+r*.38,z+r*.692),r*.531,'bonehigh')
        if y<-.432:
            pipe(l,[(x,y,z-.52*r),(x,y-r*.39,z-1.334*r),(x,y-r*.71,z-1.72*r)],
                 [.31*r,.226*r,.057*r],'bonedark',5)


def ribs(l,y0,y1,z0,z1,num,depth,spread,thick):
    for j,k in enumerate(np.linspace(0,1,num)):
        a=np.sin(pi*(.196+.75*k))**.677
        y=y0+(y1-y0)*k
        z=z0+(z1-z0)*k
        for s in (-1,1):
            # Anterior ribs widen and curl toward the sternum.
            row=[(.038,.009,.017),(.23,-.06,-.016),(.74,-.18,-.174),
                 (.975,-.318,-.4),(.949,-.42,-.652),(.688,-.452,-.86),
                 (.394,-.42,-.957),(.103,-.404,-1)]
            path=[(s*x*spread*a,y+t*depth*(.53+k*.42),z+h*depth*a) for x,t,h in row]
            pipe(l,path,thick*np.array([1.46,1.22,.86,.751,.642,.564,.439,.184]),
                 'bonehigh' if j%3==1 else 'bonecast',7)


def saurian_head(l):
    # Sagittal cranial fenestrae remain open all the way through the cast.
    def oval(y,z,w,h):
        return Polygon([(y+w*cos(a),z+h*sin(a)) for a in np.arange(15)*tau/15])
    outline=Polygon([(2.93,3.604),(3.031,3.92),(3.209,4.059),(3.486,4.139),
           (3.665,4.058),(3.899,4.006),(4.213,3.957),(4.591,3.848),(4.669,3.682),
           (4.627,3.592),(4.397,3.571),(4.049,3.57),(3.768,3.567),(3.551,3.514),
           (3.323,3.344),(3.004,3.326)])
    for q in [(3.201,3.78,.148,.176),(3.546,3.846,.12,.152),
              (3.931,3.783,.188,.104),(4.391,3.727,.123,.046)]:
        outline=outline.difference(oval(*q))
    mandible=Polygon([(3.014,3.417),(3.169,3.439),(3.472,3.326),(3.757,3.19),
               (4.089,3.131),(4.518,3.149),(4.573,3.017),(4.312,2.937),
               (3.963,2.927),(3.577,3.054),(3.303,3.176),(3.04,3.278)])
    mandible=mandible.difference(oval(3.554,3.189,.126,.038))
    for s in (-1,1):
        r=shift(l,0,0,pi/2)
        for poly,size in ((outline,.302),(mandible,.256)):
            start=len(l.m.v)
            wall(r,poly,s*size-.054,s*size+.054,'bonecast')
            # Taper the maxilla towards the premaxillary teeth.
            for i in range(start,len(l.m.v)):
                x,y,z=l.m.v[i]
                l.m.v[i]=x*np.interp(y,[3.015,3.476,4.126,4.669],[.92,1,.772,.433]),y,z
        pipe(l,[(s*.24,2.974,3.692),(s*.309,3.297,4.039),(s*.304,3.53,4.109),
                (s*.229,4.038,3.964),(s*.127,4.573,3.837)],[.081,.086,.076,.049,.051],'bonehigh',8)
        pipe(l,[(s*.25,3.256,3.569),(s*.294,3.577,3.55),(s*.243,4.041,3.578),
                (s*.138,4.591,3.61)],.044,'bonehigh')
        for j in range(14):
            f=j/13
            y=3.613+f*.996
            x=s*np.interp(y,[3.57,4.11,4.634],[.296,.226,.139])
            z=np.interp(y,[3.593,3.88,4.303,4.62],[3.55,3.568,3.571,3.599])
            h=.092+.128*sin(.17+f*2.86)+.014*sin(j*4.13)
            pipe(l,[(x,y,z+.032),(x*.996,y+.004,z-h*.4),(x*.951,y-.041,z-h)],
                 [.037,.029,.003],'boneedge',6)
            if j>11:continue
            y=3.481+f*1.143
            x=s*np.interp(y,[3.48,4.1,4.53],[.246,.174,.109])
            z=np.interp(y,[3.48,3.78,4.09,4.53],[3.303,3.189,3.116,3.133])
            pipe(l,[(x,y,z-.022),(x,y,z+.057),(x*.91,y-.023,z+.103+.019*sin(j*4.))],
                 [.033,.021,.002],'boneedge',6)
    for x,y,z,r in [(.27,3.135,3.582,.118),(.263,3.342,4.014,.075),
                    (.211,4.004,3.93,.061),(.146,4.57,3.745,.111),(.121,4.508,3.037,.066)]:
        pipe(l,[(-x,y,z),(0,y+.04,z+.014),(x,y,z)],r,'bonecast')


def tyrant(l,k):
    spine(l,[(-.46,-5.08,1.535,.027),(-.25,-4.,1.768,.063),(.19,-2.36,2.24,.097),
             (0,-.59,2.925,.137),(0,0,3.137,.154),(0,.72,3.178,.138),
             (0,1.91,3.11,.124),(0,2.169,3.219,.112),(0,2.588,3.739,.108),
             (0,2.856,3.81,.126),(0,3.22,3.694,.134)],51,1.216)
    ribs(l,.389,2.128,3.07,3.064,12,1.253,.664,.062)
    for s in (-1,1):
        # Ilium and paired pelvic bones.
        pipe(l,[(s*.149,-.84,2.817),(s*.43,-.381,2.918),(s*.474,.18,2.976),
                (s*.294,.618,2.939)],[.069,.164,.181,.078],'bonecast')
        hip=(s*.454,.012,2.789)
        for v in (-1,1):
            pipe(l,[hip,(s*.319,.19+v*.178,2.451),(s*.088,.33+v*.489,1.857)],
                 [.148,.087,.069],'bonecast')
        pipe(l,[(s*.11,.716,1.898),(s*.09,.869,1.805),(0,.965,1.887)],[.095,.103,.056],'bonecast')
        knee=(s*.561,.657+s*.18,1.993)
        hock=(s*.512,-.118+s*.628,.844)
        heel=(s*.46,.025+s*.669,.201)
        for a,b,r in ((hip,knee,.216),(knee,hock,.163),(hock,heel,.123)):
            shaft(l,a,b,r)
        shaft(l,(s*.7,knee[1],knee[2]),(s*.569,hock[1],hock[2]),.052,'bonehigh')
        for digit in (-1,0,1):
            d=.648-abs(digit)*.128
            dx=digit*.251
            x,y,_=heel
            shaft(l,(hock[0]+.071*digit,hock[1],.791),(x+dx*.343,y,.156),.048)
            prev=(x+dx*.247,y,.168)
            for j in (1,2,3):
                pt=(x+dx*j*.327,y+d*j*.256,.132-j*.024)
                shaft(l,prev,pt,.074-(j-1)*.012)
                prev=pt
            pipe(l,[prev,(x+dx,y+d*.858,.059),(x+dx*1.072,y+d,.014)],
                 [.071,.054,.005],'bonedark',7)
        # Scapula, humerus, radius, ulna, two narrow claws.
        shoulder=(s*.53,2.064,2.618)
        shaft(l,(s*.61,1.243,2.885),shoulder,.11)
        arm=(s*.551,1.965,2.189)
        wrist=(s*.489,2.308,2.014)
        shaft(l,shoulder,arm,.073)
        for side in (-1,1):
            shaft(l,(arm[0]+side*.028,arm[1],arm[2]),wrist,.031)
            pipe(l,[wrist,(s*.461+side*.025,2.407,1.969),
                    (s*.436+side*.04,2.474,1.901),(s*.416+side*.04,2.455,1.827)],
                 [.029,.026,.017,.003],'bonedark',6)
    saurian_head(l)


def horned(l,k):
    spine(l,[(0,-1.841,.526,.018),(0,-1.28,.826,.036),(0,-.638,1.132,.062),
             (0,0,1.196,.089),(0,.69,1.101,.078),(0,.891,.931,.064)],24)
    ribs(l,-.313,.71,1.149,1.055,10,.729,.427,.039)
    for s in (-1,1):
        for front in (True,False):
            d=.591 if front else -.537
            u=.329 if front else .261
            a=(s*u,d, .896 if front else .979)
            knee=(s*(u+.092),d+(-.16 if front else .187),.576)
            ankle=(s*(u+.055),d+.061,.122)
            shaft(l,(0,d-.12,1.062),a,.128)
            shaft(l,a,knee,.096)
            shaft(l,knee,ankle,.066)
            for t in (-1,0,1):
                tip=(s*(u+.055)+t*.081,d+.233,.042)
                shaft(l,ankle,tip,.044)
        shaft(l,(s*.39,.522,.851),(s*.188,.184,1.151),.084)
    # Lobed neck shield, swept and tilted back from the two brow horns.
    n=34
    v=[]
    for f in (.107,.405,.721,1.):
        for j in range(n):
            a=j*tau/n
            r=f*(1+.047*sin(a*14))
            v.append(l.xyz(.606*cos(a)*r,.872-.303*sin(a)*r-.181*f*f,
                           1.051+.531*sin(a)*r))
    l.m.add(v,[tuple(range(n))]+[(j,j//n*n+(j+1)%n,j//n*n+(j+1)%n+n,j+n)
                               for j in range(3*n)],'bonehigh')
    pipe(l,[(*v[i],) for i in [*range(3*n,4*n),3*n]],.029,'bonecast',6)
    for s in (-1,1):
        pipe(l,[(s*.25,.789,.844),(s*.239,1.164,.914),(s*.108,1.539,.672)],
             [.103,.113,.068],'bonecast')
        pipe(l,[(s*.237,.819,.843),(s*.216,1.169,.583),(s*.061,1.563,.56)],
             [.067,.082,.052],'bonehigh')
        pipe(l,[(s*.25,1.159,.872),(s*.248,1.291,1.214),(s*.295,1.66,1.536)],
             [.114,.054,.006],'boneedge')
        pipe(l,[(s*.257,.836,.964),(s*.202,1.038,1.087),(s*.183,1.313,.918)],
             [.057,.073,.036],'bonecast')
    pipe(l,[(0,1.522,.529),(0,1.657,.599),(0,1.544,.716),(0,1.373,.862)],
         [.071,.031,.154,.158],'bonecast')
    pipe(l,[(0,1.419,.802),(0,1.552,1.088)],[.087,.003],'boneedge',8)


LIBRARY.update(theropod=('中庭 · 大型双足骨架',tyrant),ceratopsian=('中庭 · 角龙类骨架',horned))


def shale(l,seed):
    rng=Random(seed)
    # Irregular stone ledges, not a rectangular display cabinet.
    outline=box(-1.695,-6.024,1.695,6.024).buffer(.549,quad_segs=4)
    xy=np.array(outline.segmentize(.334).exterior.coords[:-1])
    n=len(xy)
    h=0.
    for t,key in zip([.096,.193,.238,.383,.447,.499],('mudstone','riverstone','stratum','riverstone','limecast','fossilground')):
        rings=[]
        for r,z in [(1.01,h-.013),(1.022,(t+h)*.5),(1,t)]:
            for j,(x,y) in enumerate(xy):
                a=r+rng.uniform(-.014,.014)
                rings.append(l.xyz(x*a,y*a,z+rng.uniform(-.018,.018) if z!=.499 else z))
        l.m.add(rings,[(i,i//n*n+(i+1)%n,i//n*n+(i+1)%n+n,i+n) for i in range(n*2)]
                +[tuple(range(n*2,3*n)),tuple(range(n))[::-1]],key)
        h=t
    for j in range(127):
        x=rng.uniform(-2.,2.)
        y=rng.uniform(-5.93,5.93)
        size=rng.uniform(.057,.217)
        lathe(l,x,y,[(.462,size),(.532,size*.983),(.55+size*.23,size*.402)],
              rng.choice(['limecast','stratum','fossilground']),rng.randint(4,7))


def centre(base):
    b=plan.NORTH
    with room(base,1,'古生物地史厅 · 恐龙骨架与岩台',refs='GEO-HALL / GEONEWS-07 / GMO4-02 / GMUSE1-02',
              evidence='现场多角度照片＋骨架比例示意',
              notes='照片可见两具大小不同的展架、地层状台面和红色围绳。骨骼和物种特征按可见轮廓示意，非标本扫描件。') as r:
        x,y=79.733,61.683
        k=shift(r,x,y)
        # The carving function uses a local display origin in all three axes.
        start=len(r.m.v)
        shale(k,462)
        for j in range(start,len(r.m.v)):
            a,c,z=r.m.v[j]
            r.m.v[j]=(a,c,z+b)
        item(r,'theropod',79.682,60.508,b+.499,-.063,scale=.984)
        item(r,'ceratopsian',79.671,66.241,b+.499,pi+.185,scale=.923)
        # Two discreet steel mounting rods support the spine off the plinth.
        for u,v,h in [(-.121,-3.473,2.713),(.052,-.788,3.052),(.182,1.325,3.542)]:
            k.block(u,v,.043,.042,b+.493,b+h,'bonedark')
        for sx,sy in [(1.713,-1.461),(1.647,4.43)]:
            k.block(sx,sy,.481,.713,b+.486,b+.63,'walnut')
            k.block(sx,sy,.392,.643,b+.631,b+.643,'geobark')
            for j in range(4):k.block(sx-.091+.06*j,sy,.019,.43,b+.641,b+.649,'brass')
        xy=box(-2.492,-6.835,2.492,6.835).segmentize(2.45).exterior.coords
        for (u,v),(a,c) in zip(xy,xy[1:]):
            lathe(k,u,v,[(b,.159),(b+.032,.164),(b+.07,.032),(b+.835,.029),(b+.907,.053)],'inox',10)
            pipe(k,[(u,v,b+.81),((u+a)/2,(v+c)/2,b+.696),(a,c,b+.81)],.029,'collectionred')
