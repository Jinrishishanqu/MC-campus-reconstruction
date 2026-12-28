"""Photographed southeast cluster and entrance types in the Shenghua quarter.

Numbering is from OSM and the housing list. Construction-phase IDs are not
assumed to correspond to those numbers. Dimensions are estimates in metres.
"""
from math import pi,sin,cos,atan2
import numpy as np
import shapely as sh
from shapely.geometry import box,Point
from layout import GEOM,ENTRANCES
from geometry import rot,dirside,PALETTE,ring
import craft as c

PALETTE.update(seam='899097',aluminium='9da9ac',entrysun='da9d40',umber='664637',
               opaque='e2e0d8',cool='d5e0df',amethyst='534d55',resglass='284055',
               depthglass='273747',balcony='a9a69d',tileline='e9e8db',roofgrey='65666a')


def portico(l,number):
    """DORM. Distinct grilles and returns. Position taken from the long side."""
    k=int(number[:2])
    key={14:'umber',16:'amethyst',28:'honey',29:'entrysun',32:'slate'}[k]
    overhead='opaque' if k==32 else 'amethyst'
    w={14:9.82,16:10.67,28:10.43,29:8.76,32:9.83}[k]
    base=.574
    eave=3.393
    for i in range(4):
        z=base*(i+1)/4
        l.block(0,-4.06+.375*i,w-.26,.39,-1.93,z,'base' if i%2 else 'stone')
        l.block(0,-4.22+.375*i,w-.26,.065,z-.038,z+.004,'coping')
    l.block(0,-1.395,w,2.793,-1.22,base,'stone')
    l.block(0,-1.54,w,3.855,eave,eave+.24,overhead)
    l.block(0,-3.458,w+.045,.132,eave-.19,eave+.26,overhead)
    c.ceiling(l,0,-1.255,w-.21,3.87,eave)
    for s in (-1,1):
        x=s*(w/2-.414)
        if k==28:
            l.beam((x,-3.216,base),(x-.962*s,-3.216,eave),.19,'iron')
            for j in range(12):
                l.beam((x-.094*s*j,-3.014,base),(x-s*(1.073+j*.089),-3.014,eave),.052,key)
            l.block(x,-1.52,.443,3.16,base,eave,key)
        else:
            l.block(x,-1.441,.452,3.244,base,eave,key)
            for j in range(6):
                l.block(x+(j-2.5)*.149,-1.51,.069,3.345,base,eave+.039,key)
            if k in (14,16,32):
                l.block(x,-3.164,.296,.347,base,eave+.06,'iron')
        l.block(2.91*s,-.128,2.25,.236,base,eave,key)
    c.door(l,0,-.152,base,3.82,2.74)
    # Projecting vertical sun screen and enamel number panel.
    if k==16:
        l.block(0,-1.647,2.617,3.49,.584,6.997,'amethyst')
        for dx in (-1.376,1.376):
            l.block(dx,-1.57,.092,3.851,.58,7.095,'galv')
        for x in (-2.34,2.34):c.door(l,x,-.43,base,1.78,2.64)
    head=7.13 if k==16 else 6.33 if k in (14,32) else 4.935
    d=2.69 if k==16 else 3.97 if k in (14,32) else 5.96
    face=-3.33 if k==16 else -1.624
    l.block(0,(face+.23)*.5,d,-face+.23,3.625,head-.091,key if k==14 else 'base')
    for x in np.linspace(-d*.491,d*.491,round(d/.117)):
        l.block(x,face-.087,.058,.183,3.63,head,'wall' if k==32 else key if k==14 else 'amethyst')
    x=.938 if k==14 else 0
    l.block(x,face-.184,1.286,.106,head-1.13,head-.053,'inkblue')
    digits(l,str(k),x,face-.249,head-.572,.662,'lemon')


def digits(l,text,x,y,z,height,color):
    # Straight bevel-free strokes on enamel plates.
    for i,digit in enumerate(text):
        u=x+(i-.5*(len(text)-1))*height*.742
        for j,(a,b,d,e) in enumerate([(-.26,.5,.26,.5),(.26,.5,.26,0),(.26,0,.26,-.5),
                                      (-.26,-.5,.26,-.5),(-.26,0,-.26,-.5),(-.26,.5,-.26,0),(-.26,0,.26,0)]):
            if str(j) in ['012345','12','01643','01623','5612','05623','056234','012','0123456','012356'][int(digit)]:
                l.beam((u+a*height,y,z+b*height),(u+d*height,y,z+e*height),height*.104,color)


def parapet(l,w,d,h):
    """Shallow gray-tiled slopes around a flat occupied plant roof."""
    e=w/2+.221
    f=d/2+.202
    for side in (-1,1):
        for dim,perp,long in [(e,f,True),(f,e,False)]:
            def p(x,t):
                point=(x,side*(perp-2.061*t),h+.987*t)
                return point if long else (-point[1],point[0],point[2])
            a,b,c0,d0=p(-dim,0),p(dim,0),p(dim-2.061,1),p(-dim+2.061,1)
            l.face([a,b,c0,d0][::side],'roofgrey')
            l.beam(a,b,.137,'pewter')
            l.beam(c0,d0,.113,'metal')
            l.beam(a,d0,.145,'pewter')
            l.face([d0,c0,(*c0[:2],h-.45),(*d0[:2],h-.45)],'base')
            for x in np.arange(.1-dim,dim-.06,.244):
                t=min(1,(dim-abs(x))/2.061)
                u,v,r=p(x,0)
                b,y,z=p(x,t)
                l.beam((u,v,r+.039),(b,y,z+.039),.057,'slate',.061)
            for k in range(5):
                t=.153+k*.182
                l.beam(p(-dim+2.061*t,t),p(dim-2.061*t,t),.065,'slate',.082)


def cluster(m,e,l):
    from buildings import Local
    mid=e.shape.centroid
    a=max(dirside(e.shape),key=lambda q:q[-1])[2]
    a=(a+pi/2)%pi-pi/2
    l=Local(m,mid.x,mid.y,a)
    xy=[rot(0,0,-a,x-mid.x,y-mid.y) for x,y in e.shape.exterior.coords]
    length,depth=np.ptp(np.array(xy),axis=0)
    half=length/2
    wide=depth/2
    n=6 if e.i!=1536430951 else 7
    dz=3.168
    room=wide-1.276
    h=15.998
    l.block(0,0,length-.34,2*room-.358,-.34,h-.127,'resglass')
    for j in range(6):
        z=.207+dz*j
        l.block(0,0,length+.017,depth,z-.219,z+.014,'concrete')
        l.block(0,0,length+.145,depth+.134,z-.148,z-.011,'tile')
    # Narrow stair towers at the ends, each with a pair of slit windows.
    for s in (-1,1):
        p=Local(m,*l.xyz(s*half,0,0)[:2],a+pi*s*.5)
        p.block(0,.125,depth,.293,-.061,h,'tile')
        for z in np.arange(1.54,14.58,dz):
            for d in (-.477,.477):
                c.sash(p,d,-.026,z,.384,1.52,1,1,trim='metal',pane='nightglass')
        p.block(0,-.212,2.64,1.076,3.302,3.55,'stone')
        c.door(p,0,-.158,.216,1.874,2.967)
    with c.part(l,'通廊 · 四扇窗组与栏杆') as bays:
        for side in (-1,1):
            p=Local(bays.m,*l.xyz(0,side*wide,0)[:2],a+(pi if side>0 else 0))
            width=(length-.245)/n
            for k in range(n+1):
                u=(k-n/2)*width
                p.block(u,.674,.264,1.45,-.12,h+.17,'opaque')
                p.block(u,-.037,.217,.263,.013,h+.184,'tile')
                p.block(u,.78,.424,1.318,.01,.468,'base')
            for j in range(5):
                z=.219+dz*j
                for k in range(n):
                    x=(k+.5-n/2)*width
                    # Two narrow centre lights, broad lights towards the jambs.
                    if not j and k==n//2 and ((side<0 and e.i!=1536430952) or (side>0 and e.i==1536430952)):
                        c.door(p,x,.838,z,width*.424,2.79)
                        for s in (-1,1):
                            p.block(x+s*width*.351,1.288,width*.25,.366,z,z+dz-.18,'tile')
                        p.block(x,1.222,width,.409,z+2.795,z+dz,'tile')
                        p.block(x,-.637,width*.724,2.12,3.056,3.181,'metal')
                        for s in (-1,1):p.block(x+s*width*.329,-1.483,.153,.164,-.12,3.1,'metal')
                        for q in range(3):p.block(x,-.61-q*.38,width*.689,.401,-1.41,z-q*.115,'paver')
                        continue
                    p.block(x,1.262,width-.159,.31,z-.056,z+.86,'cool')
                    p.block(x,1.212,width-.159,.413,z+2.632,z+dz-.084,'tile')
                    cursor=-width/2+.137
                    for u,t in ((-.353,.169),(-.111,.099),(.111,.099),(.353,.169)):
                        w=t*width
                        right=(u-.5*t)*width
                        p.block(x+(right+cursor)*.5,1.28,right-cursor+.012,.304,z+.859,z+2.634,'opaque')
                        c.sash(p,x+u*width,1.275,z+.836,w,1.827,2 if t>.14 else 1,1,
                               trim='lineblack',pane='resglass')
                        p.block(x+u*width,1.14,w+.081,.269,z+.796,z+.866,'tile')
                        cursor=right+w
                    p.block(x+(cursor+.5*width)*.5,1.28,.5*width-cursor,.304,z+.86,z+2.64,'tile')
                    p.block(x,.387,width-.273,.196,z+.097,z+.626,'balcony')
                    for h0 in (.701,.827,1.021):
                        p.block(x,.127,width-.178,.052,z+h0,z+h0+.043,'aluminium')
                    for r in np.linspace(-width*.438,width*.438,5):
                        p.block(x+r,.127,.039,.062,z,z+1.075,'chrome')
                    if j and (k+j*3)%4!=2:
                        c.condenser(p,x+width*.348,1.092,z+.131,False)
                    p.block(x,.59,width-.19,1.244,z+dz-.334,z+dz-.184,'tile')
    with c.part(l,'灰瓦环檐 · 屋顶平台与楼梯间') as b:
        parapet(b,length,depth,h)
        b.block(-4.11,0,5.43,5.36,h-.009,h+2.413,'plaster')
        b.block(-4.11,0,5.68,5.56,h+2.413,h+2.61,'coping')
        c.door(b,-4.11,-2.724,h+.1,1.57,2.228)
        for k in range(n-2):
            x=half-5.32-k*width
            for s in (-1,1):
                b.block(x,s*4.45,1.207,1.31,h,h+.439,'stone')
                b.block(x,s*4.45,.73,.78,h+.438,h+.799,'base')
                b.block(x,s*4.45,.841,.893,h+.798,h+.872,'metal')


def foyer(m,e,l):
    p=e.shape
    m.prism(p.buffer(-.21),0,e.height-.342,'depthglass')
    m.prism(p.buffer(.279,join_style=2),e.height-.342,e.height,'iron','zinc')
    for x,y,a,d in dirside(p):
        if d<1:continue
        for t in np.linspace(.0,d,max(2,round(d/1.29)+1)):
            u,v=rot(x,y,a,t,.034)
            m.block(u,v,.117,.166,.067,e.height-.265,'metal',a)
        for h in (.19,.886,3.24,e.height-.386):
            m.block(*rot(x,y,a,d/2,.016),d,.188,h,h+.091,'galv',a)

# Two unlike roof systems are visible from the west and south. LN1-03,
# LN1-04. The projected visible wing order is checked in research/roof_fit.py.
GABLES={381465645,381465657,381465678,381465681,381465648,381465652,
        381465644,381465666,381465654,381465679,381465675,381465667,381465683}
SOLAR={381465662,381465664,381465674,381465647,381465656,381465638,
       381465651,381465671,11497716,13052255,381465661,279349826,13052205}


def dormer(l,variant):
    """White triangular eyebrow with a recessed louvre and pitched returns."""
    l.block(0,.27,2.874,.48,-.319,1.286,'tile')
    for s in (-1,1):
        l.face([(s*1.427,0,.007),(s*1.427,2.946,1.218),(s*1.427,0,1.224)],'tile')
        l.face([(s*1.673,-.249,1.196),(s*1.673,2.579,1.196),
                (0,5.008,2.104),(0,-.249,2.116)][::s],'slate')
        l.beam((s*1.667,-.183,1.146),(0,-.183,2.096),.193,'ivory',.204)
    l.face([(-1.423,0,1.267),(1.423,0,1.267),(0,0,2.08)],'tile')
    l.beam((0,-.281,2.128),(0,4.882,2.113),.165,'ridge')
    l.block(0,-.081,1.724,.169,.202,1.225,'base')
    l.block(0,-.184,1.461,.065,.314,1.163,'dark')
    for i in range(6):
        l.block(0,-.241,1.461,.109,.339+i*.134,.391+i*.134,'pewter')
    l.block(0,-.264,.112,.131,.242,1.163,'ivory')
    l.block(0,-.147,1.98,.437,.063,.22,'tile')


def roofwork(m,e,l):
    from fixtures import place,LIBRARY
    LIBRARY['dormer']=('老虎窗与双坡披水',dormer)
    h=e.height
    if e.i in GABLES:
        with c.part(l,'双坡屋面与分翼屋脊') as a:
            r=a.m
            corners=np.asarray(e.shape.simplify(1.57).buffer(.351,join_style=2).exterior.coords)[:-1]
            assert len(corners) in (4,6),e.name
            if len(corners)==4 and np.linalg.norm(corners[0]-corners[1])<np.linalg.norm(corners[1]-corners[2]):
                corners=np.roll(corners,-1,axis=0)
            k=len(corners)//2
            north=corners[:k]
            south=corners[k:][::-1]
            mid=(north+south)/2
            for i in (0,-1):
                end=mid[i]
                other=mid[1]
                if i==-1:other=mid[-2]
                mid[i]=end+(other-end)/np.linalg.norm(other-end)*.309
            crest=3.79
            z=h+.065
            for j in (0,-1):
                r.face([(*north[j],z),(*south[j],z),(*mid[j],z+crest)][::-1 if j==0 else 1],'plaster')
                for v in (north,south):
                    r.beam((*v[j],z),(*mid[j],z+crest),.236,'tile')
            for j in range(k-1):
                a0,a1=mid[j:j+2]
                r.beam((*a0,z+crest+.048),(*a1,z+crest+.048),.189,'roofgrey',.206)
                for flip,row in [(-1,north),(1,south)]:
                    v0,v1=row[j:j+2]
                    run=np.linalg.norm(v1-v0)
                    q0,q1=(v0,v1) if flip>0 else (v1,v0)
                    az=atan2(q1[1]-q0[1],q1[0]-q0[0])
                    r.face([(*v0,z),(*v1,z),(*a1,z+crest),(*a0,z+crest)][::flip],'slate')
                    r.beam((*v0,h-.038),(*v1,h-.038),.271,'tile',.291)
                    r.beam((*v0,z+.034),(*v1,z+.034),.174,'metal',.151)
                    count=max(2,round(run/14.795))
                    for pos in np.linspace(.5/count,1-.5/count,count):
                        pt=q0+(q1-q0)*pos
                        x,y=rot(*pt,az,0,1.914)
                        place(e.code,'dormer',(x,y,float(m.props['base_m'])+z+.624),az,role='fitting',
                              parent_osm=m.props['osm'],group=m.group,refs='LN1-03 / LN1-04')
            if k>2:
                for v in (north[1],south[1]):
                    r.beam((*v,z),(*mid[1],z+crest),.215,'roofgrey')
        return True
    if e.i in SOLAR:
        # Roof-mounted dark sloping rows in LN1-04. Equipment type is uncertain.
        roof=e.shape.buffer(-1.411,join_style=2)
        with c.part(l,'屋面 · 设备列、支架与检修箱') as a:
            first=True
            for x,y,ang,d in dirside(roof.simplify(.35)):
                if abs(cos(ang))<.61 or d<15:continue
                for j in np.arange(1.41,d-1.,1.966):
                    base=rot(x,y,ang,j,1.47)
                    if not roof.contains(Point(base)):continue
                    if first:
                        first=False
                        a.m.block(*base,2.47,2.24,h,h+1.43,'base',ang)
                        a.m.block(*base,2.61,2.32,h+1.42,h+1.57,'tile',ang)
                    else:
                        u,v=rot(*base,ang,0,-.9)
                        p,q=rot(*base,ang,0,.9)
                        a.m.beam((u,v,h+.245),(p,q,h+1.378),1.932,'depthglass',.147)
                        a.m.block(p,q,.173,.229,h,h+1.37,'metal',ang)
                        a.m.block(u,v,.141,.209,h,h+.261,'metal',ang)
                        a.m.block(p,q,1.96,.185,h+1.25,h+1.46,'base',ang)
            if first:l.block(0,0,1.73,2.23,h,h+1.74,'tile')
    return False

# Fitted to SHAC-01/02 and the approach direction of the service roads.
COURT=sh.Polygon([(-296,534),(-253,538),(-257,560),(-298,556)])
DOORS={381465645:(-618.85,445.75,.017),381465648:(-708.78,614.05,.153),
       381465652:(-714.45,652.68,.15),381465678:(-642.81,539.27,.363),
       381465654:(-591.76,631.15,.013),381465644:(-725.55,694.93,.177)}
CROSSINGS=[sh.LineString([(-620,442),(-615,428),(-602,419)]).buffer(2.18)]


def courts():
    patches=[]
    for x,y,a in DOORS.values():
        patches.append(sh.Polygon([rot(x,y,a,u,v) for u,v in
                        [(-12,.18),(12,.18),(12,-7.56),(7,-9.64),(-7,-9.63),(-12,-7.56)]]))
    return patches+[COURT]


def furniture(ground):
    from geometry import Mesh
    from buildings import Local
    from fixtures import place
    from trees import plant
    m=Mesh('14 | 水榭与地标','麓南 · 七食堂东侧宿舍庭院',role='detail',campus='LN',
           basis='预验收照片拟合',refs='SHAC / SHAC-01 / SHAC-02',
           notes='以园路、浅色砖和深色廊架为参照。种植池、步道和廊架位置均为示意。')
    l=Local(m,-277.2,547.23,.095)
    for u in (-9.12,7.86):
        for v in (-4.26,4.29):
            x,y=l.xyz(u,v,0)[:2]
            z=ground(x,y)
            l.block(u,v,11.51,5.266,z-.207,z+.177,'stone')
            l.block(u,v,11.31,5.053,z+.176,z+.221,'field')
            for j in range(5):
                l.block(u-4.112+j*.812,v,.368,5.092,z+.217,z+.263,'paver')
            plant('LN',*l.xyz(u+2.237,v,z+.211),2.625)
            for j in range(8):
                place('LN','shrub',l.xyz(u-4.63+j*1.27,v+1.79,z+.213),j*3.19,
                      (.832,.627,.674 if j%3 else 1.021),j%4,'planting')
        place('LN','bench',l.xyz(u,1.16,ground(*l.xyz(u,1.16,0)[:2])+.017),l.a,variant=1)
    pergola=ground(*l.xyz(-6.56,0,0)[:2])
    for i in (-1,1):
        for u in (-4.27,0,4.27):
            l.block(u-6.56,1.414*i,.149,.144,pergola-.288,pergola+2.862,'iron')
        l.block(-6.56,1.412*i,8.933,.188,pergola+2.843,pergola+3.083,'iron')
    for j in range(24):l.block(-10.994+j*.382,0,.088,3.331,pergola+3.07,pergola+3.162,'iron')
    m.finish()
    for num,(x,y,a) in DOORS.items():
        for s in (-1,1):
            u,v=rot(x,y,a,s*10.14,-4.28)
            place('LN','light',(u,v,ground(u,v)),a,variant=1)
            for j in range(4):
                if (num+j)%5==0:continue
                u,v=rot(x,y,a,s*(5.445+j*1.028),-5.87)
                place('LN','bike',(u,v,ground(u,v)+.014),a+pi*.41+.26*sin(j*num),
                      .92+.054*cos(j+num),(j+num)%5,refs='STUDENTC')
