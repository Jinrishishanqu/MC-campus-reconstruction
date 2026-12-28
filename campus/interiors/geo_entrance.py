"""Foyer and Earth exhibition. The grouping comes from photographs, not surveyed walls."""
import json
from pathlib import Path
import shapely as sh
from math import cos,sin,tau,pi
from random import Random
import numpy as np
from fixtures import LIBRARY,lathe
from .core import PALETTE,item,pipe,room,shift,solid,rail,panel
from .museum_levels import wall
from .geo_cases import pedestal,illustration,cabinet
from .earth_plan import GALLERY
from shapely.geometry import Polygon

Z,F=GALLERY
PALETTE.update(seamount='313339',creature='e4d2b2',fossilfern='b8a891',fossillight='82705f',
    planetblue='3d89dc',planetwood='9f6f4f',planetterra='bb684e',planetrock='947e6e',
    planetnight='101c30',starwhite='f7f0ea',planetband='ca8f72',planetice='9cb8ce',
    globeland='89a463',planetsea='2187b7',globeshore='d0b675',cloud='d3e2f5',
    ringglow='76a7ff',redscreen='ac1021')


def frond(l,k):
    """Fine branching fossil arms share three meshes in the long relief."""
    rng=Random(561+k)
    for j in range(12):
        a=tau*j/12
        r=rng.uniform(.627,1.)
        q=rng.uniform(-.716,.34)
        c=rng.choice(['creature','fossilfern'])
        pts=[(cos(a+t*q)*t*r,-.013,sin(a+t*q)*t*r) for t in np.linspace(0,1,6)]
        pipe(l,pts,[.067,.045,.038,.025,.014,.007],c,5)
        for m,(x,y,z) in enumerate(pts[1:-1],1):
            for s in (-1,1):
                b=a+m*q/4+s*.85
                w=.291-m*.027
                l.beam((x,y,z),(x+cos(b)*w,y,z+sin(b)*w),.029,c,.031)


LIBRARY['crinoid']=('海百合冠部 · 浮雕示意',frond)


def fossil_panel(l,w,b):
    rng=Random(347)
    h=w*.337
    l.block(0,-.048,w,.138,b,b+h,'seamount')
    for t,d,c in [(.086,-.126,'amberwood'),(.026,-.15,'fossillight')]:
        for s in (-1,1):
            l.block(0,d+s*.002,w,.061,b+h*.5+s*(h-t)/2-t*.5,b+h*.5+s*(h-t)/2+t*.5,c)
            l.block(s*(w-t)/2,d,t,.065,b,b+h,c)
    for j in range(37):
        x=(j/36-.5)*(w-.822)+rng.uniform(-.133,.142)
        z=rng.uniform(b+.422,b+h-.367)
        y=-.136-rng.uniform(.005,.013)
        x0=.84*sin(j*4.135)
        p=[(x0*(1-t)+x*(t**.862),y,b+.253+(z-b-.253)*t**2+sin(t*pi*2)*.082)
           for t in np.linspace(0,1,10)]
        pipe(l,p,rng.uniform(.008,.015),rng.choice(['fossilfern','fossillight','creature']),5)
        item(l,'crinoid',x,y-.026,z,variant=j%3,scale=rng.uniform(.142,.289))
    l.block(w*.215,-.054,.739,.056,b-.461,b-.078,'inox')
    l.sign('海百合',w*.215,-.092,b-.251,.139,'specdark',spacing=1.15)


def foyer(base):
    with room(base,1,'序厅 · 海百合化石墙与电子屏',
              refs='GMLIT / GFM-01 / GFM-03 / GMO3-01 / GEONEWS-17 / GSTART / GSAM / GRESULT',
              evidence='展品和墙面照片，位置拟合',
              notes='按窗墙、电子屏和化石墙的相对次序布置。底座用标称总高扣除净高。编号用于对照采购表。') as l:
        l.block(88.753,79.532,6.961,13.783,Z-.001,Z+.012,'darkfloor')
        rng=Random(491)
        for j in range(19):
            v=rng.uniform(72.826,85.031)
            pts=[(x,v+1.04*sin(x*.783+j)+rng.uniform(-.242,.242),Z+.0123) for x in np.linspace(85.4,92.1,9)]
            for a,c in zip(pts,pts[1:]):l.beam(a,c,.009,'casechalk',.0036)
        l.block(88.795,86.199,6.986,.231,Z,F-.291,'gallerywhite')
        fossil_panel(shift(l,88.82,86.073),5.976,Z+1.105)
        k=shift(l,85.424,0,pi/2)
        k.block(79.542,0,13.653,.208,Z,F-.287,'gallerywhite')
        k.block(76.127,-.152,5.729,.13,Z+.686,Z+3.586,'frameblack')
        k.block(76.127,-.224,5.584,.039,Z+.754,Z+3.517,'redscreen')
        k.sign('中南大学地质博物馆',76.127,-.254,Z+2.283,.433,'paleamber',spacing=1.158)
        k.block(76.127,-.25,3.667,.018,Z+1.752,Z+1.774,'paleamber')
        pedestal(k,1,83.962,-.823,Z+.012,timber=True)
        pedestal(k,2,81.597,-.843,Z+.012,timber=True)
        for s in (-1,1):
            k.block(79.417,-3.344+s*1.832,.052,.093,Z+.002,Z+.045,'granito')
    with room(base,1,'序厅 · 顶灯与洗墙槽',refs='GMO3-01 / GFM-03',ceiling=True) as r:
        r.block(88.824,79.52,6.816,13.74,F-.667,F-.484,'galleryceiling')
        for x in (86.354,89.228,91.351):
            r.block(x,79.181,.181,11.843,F-.715,F-.656,'grate')
            for y in np.arange(73.93,85.31,1.23):
                r.block(x,y,.125,.169,F-.739,F-.714,'striplight')
        for x in np.arange(86.14,92.107,1.15):
            lathe(r,x,85.637,[(F-.725,.063),(F-.66,.073)],'boardlight')


def continents(l):
    data=json.loads((Path(__file__).parents[1]/'data'/'coasts.json').read_bytes())
    land=sh.union_all([sh.make_valid(Polygon(np.array(q)*data['degrees_per_unit'])) for q in data['rings']])
    # Bounded spherical chords so the continents stay above the ocean.
    xs,ys=np.meshgrid(np.arange(-180,180,8),np.arange(-90,90,7.5))
    tiles=sh.box(xs,ys,xs+8,ys+7.5)
    pieces=sh.intersection(tiles[sh.intersects(tiles,land)],land)
    tris=sh.get_parts(sh.constrained_delaunay_triangles(pieces))
    pts=sh.get_coordinates(tris).reshape(-1,4,2)[:,:3,:]
    a,h=np.radians(pts-[123,0]).transpose(2,0,1)
    xyz=1.0061*np.stack((np.cos(a)*np.cos(h),np.sin(a)*np.cos(h),np.sin(h)),axis=2)
    norms=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    for q,o in zip(xyz,norms):
        if np.linalg.norm(o)<1.e-9:continue
        z=abs(q[:,2].mean())
        key='cloud' if z>.933 else 'globeshore' if .282<z<.489 else 'globeland'
        l.face(q if q[0]@o>0 else q[::-1],key)


def globe(l,k):
    """Relative sizes are illustrative. Natural Earth supplies the coastlines."""
    if k==2:continents(l)
    nx,ny=(64,32) if k==2 else (28,14)
    def pt(u,v):
        x=u*tau/nx
        y=pi*(v/ny-.5)
        return cos(y)*cos(x),cos(y)*sin(x),sin(y)
    for j in range(ny):
        for i in range(nx):
            t=i/nx
            h=j/ny
            key=['planetrock','paleamber','planetblue','planetterra','planetwood',
                 'planetband','planetice','planetsea'][k]
            if k==2:
                if abs(h-.5)>.459:key='cloud'
                elif h<.458 or h>.656:key='planetsea'
            elif k in (4,5):
                if j%4==2:key='paleamber'
                if j%5==4:key='planetband'
                if k==4 and j in (4,5) and abs(t-.25)<.072:key='planetterra'
            elif sin(11.23*t+21*h)*sin(24*t-17.2*h)>.63:key='planetrock' if k!=0 else 'specsilver'
            q=[pt(i,j),pt(i+1,j),pt(i+1,j+1),pt(i,j+1)]
            l.face(q[1:] if not j else q[:3] if j==ny-1 else q,key)
    if k==5:
        for r,key in [(1.152,'specquartz'),(1.348,'specbay'),(1.601,'speccalcite')]:
            for i in range(40):
                l.face([(d*cos(a),d*sin(a),d*cos(a)*.279) for d,a in
                    [(r,tau*i/40),(r+.139,tau*i/40),(r+.139,tau*(i+1)/40),(r,tau*(i+1)/40)]],key)


LIBRARY['orb']=('展陈球体',globe)

def solar(l):
    x=83.961
    l.block(84.755,79.492,1.058,13.576,Z,Z+.633,'specdark')
    l.block(85.189,79.543,.266,13.733,Z,F-.278,'planetnight')
    l.block(84.268,79.532,1.841,13.581,Z,Z+.302,'specslate')
    l.block(84.194,79.531,1.735,13.635,Z+.292,Z+.383,'specbay')
    rng=Random(276)
    for j in range(162):
        y=rng.uniform(72.957,86.11)
        z=rng.uniform(Z+.661,F-.583)
        w=rng.uniform(.009,.029)
        l.block(85.043,y,.018,w,z,z+w,'starwhite')
    for j in range(63):
        y=rng.uniform(73.267,85.658)
        lathe(l,rng.uniform(83.738,84.61),y,[(Z+.352,rng.uniform(.172,.389)),(Z+rng.uniform(.412,.7),.104)],
              rng.choice(['speccalcite','specbay','specbronze']),5)
    rail(l,(83.181,72.95,Z),(83.181,86.003,Z),light=True,pitch=1.94,finish='inox')
    for j,(y,r) in enumerate([(73.462,.212),(74.6,.313),(75.662,.366),(76.92,.314),
            (78.63,.807),(81.21,.63),(83.398,.45),(84.928,.42)]):
        z=Z+1.968+.15*cos(j*1.561)
        item(l,'orb',x,y,z,pi,variant=j,scale=r,name='沿墙行星')
        l.block(x,y,.014,.014,z+r*.95,F-.408,'frameblack')


def lightwell(l,x,y):
    # Raised annular table, radial support legs, circular luminous soffit.
    lathe(l,x,y,[(Z,1.562),(Z+.168,1.57),(Z+.221,1.04),(Z+.649,1.056),(Z+.693,1.841),
                  (Z+.856,1.91),(Z+.906,1.828)],'specdark',36)
    for j in range(10):
        a=j*pi/5
        v=shift(l,x,y,a)
        v.block(1.488,0,.146,.156,Z,Z+.683,'specslate')
    for h,r in [(.19,1.213),(.432,1.41),(.926,1.031),(.914,1.781)]:
        pipe(l,[(x+r*cos(a),y+r*sin(a),Z+h) for a in np.linspace(0,tau,45)],.029,'lilac',7)
    lathe(l,x,y,[(Z+.91,.483),(Z+.938,.48),(Z+.977,.354)],'boardlight',26)
    item(l,'orb',x,y,Z+1.803,variant=2,scale=.855,name='中央地球仪')


def cosmos(base):
    refs='GEO-HALL / GLOBE / GEONEWS-05 / GEONEWS-06 / GEOROOM-01 / GMUSE1-03 / GMO3-02'
    x,y=70.916,79.338
    with room(base,1,'地球奥秘厅',refs=refs,evidence='地球仪、行星实景，厅位推定',
              notes='以轻型隔墙模拟暗场。球面色块、行星序列和模型间距用于展陈示意。') as l:
        l.m.props.update(hall_name='地球奥秘厅')
        wall(l,(56.5,72.707),(85.4,72.707),Z,F-.313,[(14.296,2.962,3.021),(22.233,3.234,3.025)],'cobaltcase',leaf=None)
        l.sign('地球奥秘厅',78.743,72.592,Z+3.371,.39,'milk',spacing=1.163)
        l.block(75.622,86.212,19.347,.251,Z,F-.226,'skycase')
        solar(l)
        lightwell(l,x,y)
        # Curved projection screen joins the faceted wall at the splayed corner.
        u=np.linspace(pi*.39,pi*1.365,28)
        for a,c in zip(u,u[1:]):
            p,q=[(x+5.184*cos(t),y+5.184*sin(t)) for t in (a,c)]
            l.beam((*p,Z+1.96),(*q,Z+1.96),.176,'mineralblue',3.923)
            for h in (.25,3.486):l.beam((*p,Z+h),(*q,Z+h),.199,'lilac',.034)
        for k in range(3):
            cabinet(l,74.281+k*3.421,86.059,Z,0,3.415,'blue',k+7)
        for j in range(2):
            cabinet(l,62.42+j*4.231,72.886,Z,pi,4.196,'blue',j+15)
        for j in range(3):
            v=shift(l,x,y,pi*(.638+.221*j))
            v.block(4.664,0,.184,2.75,Z+.638,Z+2.944,'planetnight')
            illustration(shift(v,4.545,0,-pi/2),0,0,Z+.694,2.592,2.203,'displayscreen',j+61)
        # Narrow angular window at the west end is outside this projected screen.
    with room(base,1,'地球奥秘厅 · 吊顶',refs=refs,ceiling=True) as l:
        lathe(l,x,y,[(F-.789,2.866),(F-.606,2.86),(F-.397,2.972)],'planetnight',42)
        for r in (2.423,2.816):
            pipe(l,[(x+r*cos(a),y+r*sin(a),F-.792) for a in np.linspace(0,tau,47)],.031,'lilac',7)
        for a in np.linspace(0,tau,13)[:-1]:
            lathe(l,x+3.442*cos(a),y+3.442*sin(a),[(F-.642,.071),(F-.436,.087)],'striplight',9)
