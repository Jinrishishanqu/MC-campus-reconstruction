"""Geological time section, landscape table and teaching cases."""
from math import cos,sin,pi
from random import Random
import numpy as np
from fixtures import lathe
from .core import item,pipe,room,shift
from .geo_cases import cabinet,pedestal,label
from .earth_plan import GALLERY

Z,F=GALLERY


def strata(l,w,b,seed):
    rng=Random(seed)
    # Model the fold in height and depth. Matching rings keep each lens closed.
    n=41
    last=[]
    for j,key in enumerate(['specslate','specbay','specdark','speccalcite','speclava',
                            'limecast','mudstone','specsilver','specdark','riverstone']):
        outer=[]
        for i in range(n):
            f=i/(n-1)
            z=b+j*.315+.232*sin(f*4.442+.063*j)+.121*cos(f*14.-.197*j)+rng.uniform(-.063,.063)
            z=b if j==0 else max(z,b+j*.192,last[i][2]+.057)
            x=(f-.5)*w
            d=-.582+.094*cos(i*.66-j)+rng.uniform(-.047,.047)
            outer.append((x,d,z))
        if j:
            for i,(p,q) in enumerate(zip(outer,outer[1:])):
                a,c=last[i:i+2]
                u=(np.array(p)+q+a+c)*.25-[0,rng.uniform(.02,.187),0]
                for t,v in [(a,c),(c,q),(q,p),(p,a)]:
                    l.face([t,v,u],key if rng.random()>.143 else 'fossillight')
                l.face([p,q,(q[0],0,q[2]),(p[0],0,p[2])],key)
            for i in (0,-1):
                a,c=last[i],outer[i]
                l.face([a,c,(c[0],0,c[2]),(a[0],0,a[2])],key)
        last=outer
    l.block(0,-.162,w,.382,b,b+2.47,'specdark')
    l.block(0,-.48,w+.125,.976,b-.157,b+.069,'granito')
    for i in range(6):
        x=(i-2.5)*w/6
        l.block(x,-.862,.265,.12,b+.103,b+.16,'specdark')
        l.block(x,-.904,.17,.072,b+.158,b+.166,'boardlight')


def landscape(l,b):
    """Urban landform demonstration. The identity of the scene is not established."""
    rng=Random(512)
    w,d=4.316,2.812
    l.block(0,0,w-.17,d-.14,b,b+.859,'conference')
    l.block(0,0,w,d,b+.771,b+.91,'casebronze')
    l.block(0,0,w-.137,d-.128,b+.886,b+.943,'hedgerow')
    z=b+.943
    for x in (-1,1):
        l.block(x*(w*.5-.036),0,.017,d,z-.04,z+.489,'displayglass')
        l.block(0,x*(d*.5-.024),w,.012,z-.042,z+.489,'displayglass')
    for j,v in enumerate([-1.095,.022,.911]):
        l.block(0,v,w-.155,.14,z-.008,z+.01,'limestonegrey')
        l.block(0,v,w-.149,.005,z+.009,z+.011,'casechalk')
        for u in [-1.654,.387,1.514]:
            l.block(u,v+.023,.058,.039,z+.011,z+.04,'specsilver' if j==1 else 'specdark')
    for u in (-.331,1.047,-1.511):
        l.block(u,0,.136,d-.133,z-.014,z+.009,'limestonegrey')
        l.block(u,0,.006,d-.133,z+.008,z+.0098,'gallerytile')
    for x,y,n,key in [(-1.023,-.544,5,'galleryedge'),(-1.793,-.6,3,'casebronze'),
          (1.719,-.65,3,'gallerywhite'),(-.81,.341,6,'gallerywhite'),(.685,.486,9,'earthred'),
          (1.511,.511,4,'galleryedge'),(-1.806,.431,4,'casewhite'),(.289,-.526,2,'casechalk')]:
        h=z+n*.068
        l.block(x,y,.363,.274,z-.014,h,key)
        l.block(x,y,.393,.301,h,h+.012,'framegrey')
        l.block(x-.075,y,.092,.117,h+.002,h+.041,'citygrey')
        for j in range(n):
            t=z+.014+j*.068
            l.block(x,y-.14,.316,.009,t,t+.033,'grate')
            l.block(x+.183,y,.01,.206,t,t+.032,'grate')
        for s in (-1,0,1):l.block(x+.086*s,y-.142,.013,.014,z,h,key)
    for j in range(98):
        x,y=rng.uniform(-1.98,1.988),rng.uniform(-1.196,1.191)
        if min(abs(x-u)for u in [-1.511,-.331,1.047])<.129:continue
        if min(abs(y-u)for u in [-1.095,.022,.911])<.132:continue
        h=rng.uniform(.079,.156)
        lathe(l,x,y,[(z,.014),(z+.032,.014),(z+.048,.055),(z+h,.01)],
              rng.choice(['hedgerow','sunleaf','willowbark']),6)


def antiquity(base):
    refs='GEO-HALL / GMO4-02 / GMO4-03 / GEONEWS-08 / GSAM / GRESULT'
    with room(base,1,'古生物地史厅 · 蓝色展墙与地层剖面',refs=refs,
              evidence='展柜、地层和沙盘照片与拟购尺寸',
              notes='古生代至新生代顺序、展位与厅位推定。城市沙盘为照片所见建筑、绿地和道路的示意。') as l:
        l.m.props.update(hall_name='古生物地史厅')
        l.block(75.577,44.325,13.846,.242,Z,F-.318,'cobaltcase')
        for j in range(3):
            cabinet(l,70.981+j*4.558,44.492,Z,pi,4.514,'fossil',j+2,feature=18 if j==1 else 0)
        l.block(70.761,53.141,4.58,.218,Z,F-.325,'cobaltcase')
        l.sign('古生物地史厅',70.786,53.009,Z+2.711,.481,'milk',spacing=1.161)
        pedestal(l,21,70.972,52.047,Z,h=.258)
        landscape(shift(l,79.334,49.158),Z)
        # The first long strip backs on to the western side of the low return.
        for u in (28.223,38.254):
            k=shift(l,83.077,u,pi/2)
            k.block(0,.04,9.883,.186,Z,F-.349,'specdark')
            strata(k,9.633,Z+.167,int(u))
        v=shift(l,91.907,0,-pi/2)
        v.block(-32.719,0,20.871,.161,Z,F-.311,'skycase')
        for j,era in enumerate(['古生代','中生代','新生代']):
            y=26.179+j*6.476
            cabinet(l,91.686,y+.487,Z,-pi/2,4.766,'fossil',j+4)
            v.sign(era,-y+2.51,-.116,Z+2.074,.47,'milk',vertical=True,spacing=1.237)
            for k in range(2):
                item(l,'mineraltray',87.494,y+.498+k*.473,Z+.956,0,variant=k+j,scale=(.4,.94,1.))
            l.block(87.494,y+.75,1.011,1.539,Z,Z+.936,'limestonegrey')
            l.block(87.494,y+.75,1.038,1.557,Z+.936,Z+.956,'casewhite')
        k=shift(l,72.535,57.981,pi/2)
        strata(k,5.454,Z+.222,44)
        k=shift(l,72.535,66.393,pi/2)
        strata(k,5.402,Z+.222,613)
        r=shift(l,91.863,48.891,-pi/2)
        cabinet(r,0,0,Z,0,7.376,'fossil',18)
        for y in (57.557,71.113):
            l.block(88.925,y,2.047,.643,Z,Z+.418,'walnut')
            for j in range(5):l.block(88.925,y+(j-2)*.122,2.059,.114,Z+.418,Z+.462,'oak')
