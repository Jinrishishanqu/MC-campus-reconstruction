"""North portico, commemorative sculpture and the lower west yard."""
from math import cos, pi, sin, tau
from random import Random

import numpy as np
from shapely.geometry import Polygon, box
from craft import part,pipe,wall
from fixtures import lathe,place
from trees import plant
from .core import rail,shift,solid
from . import mining_plan as p


def entrance(l):
    # Three shallow granite treads, the top continuing under the two posts.
    for i in range(3):
        z=p.GROUND+.17*(i+1)
        y=-14.11+.374*i
        w=14.48-.5*i
        l.block(0,y+.196,w,.407,p.GROUND-.19,z,'mineplinth')
        l.block(0,y+.165,w+.055,.441,z-.043,z,'stone')
        l.block(0,y+.044,w-.19,.028,z,z+.004,'minejoint')
    l.block(0,-10.766,13.469,4.471,-.798,-.033,'mineplinth')
    l.block(0,-10.766,13.507,4.478,-.033,0,'stone')
    for s in (-1,1):
        for x,y,w in ((2.31,-12.058,1.016),(5.28,-9.146,.613)):
            l.block(x*s,y,w,w,0,4.584,'minegranite')
            l.block(x*s,y,w+.091,w+.091,.003,.809,'granito')
            l.block(x*s,y,w+.137,w+.137,.776,.832,'minejoint')
            for z in (1.814,2.793,3.772):
                l.block(x*s,y,w+.008,w+.008,z,z+.016,'base')
    l.block(0,-9.146,11.24,1.306,3.483,4.46,'minegranite')
    l.block(0,-10.949,13.716,5.623,4.374,4.671,'mineplinth')
    # Open tray with a low front wall and a shaded return. No solid plug
    # in the view from the first row of windows above the entrance.
    for z,h,b,w,key in ((4.379,5.924,-13.835,13.91,'minegranite'),
                        (5.916,6.054,-13.901,14.044,'minejoint'),
                        (6.046,6.161,-13.952,14.16,'granito')):
        l.block(0,b,w,.25,z,h,key)
        for s in (-1,1):
            l.block((w/2-.125)*s,(b-8.53)/2,.25,-b-8.53,z,h,key)
    for x in np.arange(-5.76,5.78,1.436):
        l.block(x,-10.96,.013,5.487,4.359,4.381,'minejoint')
    for x in (-4.83,0,4.83):
        for y in (-10.35,-12.27):
            lathe(l,x,y,[(4.305,.115),(4.343,.158),(4.397,.165)],'striplight',14)


def globe(l,z):
    """A polished orb with a winding recessed band. Fitted silhouette,
    not a claim about the concealed reverse of the sculpture."""
    n=56
    # A dimple moves across the sphere in a winding arc. Smoothly open
    # the groove towards its ends to leave a heavy upper and lower lip.
    pts=[l.xyz(0,0,z-1.028)]
    for j in range(1,39):
        b=-pi*.5+j*pi/39
        for i in range(n):
            a=tau*i/n
            d=(a-1.52*b-.31*sin(b*3))%pi
            r=1.028-.363*np.exp(-((d-1.51)/.43)**2)*cos(b)**.64
            pts.append(l.xyz(r*cos(b)*cos(a),r*cos(b)*sin(a),z+r*sin(b)))
    pts.append(l.xyz(0,0,z+1.028))
    faces=[]
    for i in range(n):
        a=i+1
        b=(i+1)%n+1
        faces.append((0,b,a))
        for j in range(37):
            k=j*n
            faces.append((a+k,b+k,b+k+n,a+k+n))
        faces.append((a+37*n,b+37*n,len(pts)-1))
    l.m.add(pts,faces,'spheremetal')


def monument(l,z):
    lathe(l,0,0,[(z-.255,1.805),(z+.143,1.805),(z+.206,1.761)],'granito',48)
    lathe(l,0,0,[(z+.198,1.771),(z+.239,1.732)],'minejoint',48)
    left=[(-.574-1.055*(1-i/24)**3,z+.239+2.182*i/24) for i in range(25)]
    body=Polygon(left+[(-.574,z+3.918),(.59,z+3.918),(.59,z+1.143),
                       (1.369,z+1.143),(1.369,z+.239)])
    wall(l,body,-.584,.581,'minestone')
    for s in (-1,1):
        y=s*.622
        for x,w,b,t in ((-.41,.319,.26,3.91),(-.026,.321,1.488,3.91),
                        (.385,.317,1.488,3.91),(.004,.339,.277,1.269),
                        (.631,.438,.248,1.073),(1.143,.428,.242,1.073)):
            l.block(x,y,w,.145,z+b,z+t,'minegranite')
        l.block(.18,y+s*.084,.163,.031,z+2.14,z+3.528,'stone')
    lathe(l,0,0,[(z+3.909,.436),(z+3.978,.425)],'oldbrass',24)
    globe(l,z+4.932)


def rock(l,z,r=1.,carved=False):
    rng=Random(round(19*r))
    # The sign face is kept shallow and uncluttered. Rougher facets on
    # the back and the two shoulders give the stone a distinct silhouette.
    pts=[]
    n=24
    rows=[(-.31,.97),(.16,1.),(.599,.969),(.883,.825),(1.075,.53),(1.19,.148)]
    for j,(h,w) in enumerate(rows):
        for i in range(n):
            a=i*tau/n
            x=(w*cos(a)+.096*h)*rng.uniform(.954,1.031)
            y=max(-.685,w*sin(a)*rng.uniform(.89,1.16))*.48
            b=h*(.92+.114*cos(a-.37)+rng.uniform(-.042,.051))
            pts.append(l.xyz(x*r,y*r,z+b*r*(.874 if carved else .595)))
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
           for j in range(len(rows)-1) for i in range(n)]
    faces.append(tuple(range(5*n,6*n)))
    l.m.add(pts,faces,'minestone' if carved else 'stone')
    if carved:
        l.sign('礦業天下',.37,-.337*r,z+.476*r,.498,'cherryred',spacing=1.156,relief=.026)


def yard(l):
    y=p.STEP_Y
    w=p.STEP_W
    for j in range(p.STEP_N):
        x,z=p.stair_step(j)
        d=p.STEP_RUN
        l.block(x+d/2,y,d+.012,w,z-.356,z,'mineplinth')
        l.block(x+d/2,y,d+.035,w+.021,z-.037,z,'stone')
        l.block(x+d-.055,y,.022,w-.165,z,z+.005,'minejoint')
    mid=(p.GROUND+p.LOW)/2
    u,v=p.SLOPE
    m=(u+v)/2
    l.block(m,y,p.STEP_MID+.019,w,mid-.378,mid,'stone')
    for s in (-1,1):
        yy=y+s*(w/2-.092)
        for x0,z0,x1,z1 in [(u,p.GROUND,m-p.STEP_MID/2,mid),
                            (m-p.STEP_MID/2,mid,m+p.STEP_MID/2,mid),
                            (m+p.STEP_MID/2,mid,v,p.LOW)]:
            rail(l,(x0,yy,z0+.055),(x1,yy,z1+.055),.923,'inox','pewter',light=True)
            l.beam((x0,yy,z0-.053),(x1,yy,z1-.053),.204,'mineplinth',.364)
    # LAB is above the yard. The ramp runs north alongside the landing,
    # perpendicular to the short forward stair. Avoid the west neighbour.
    solid(l,p.GATE,p.LOW-.25,p.LAB,'stone')
    for j in (1,2):
        x=48.445+.185+(j-1)*.369
        l.block(x,0,.373,2.74,p.LOW-.157,p.LAB-j*.14,'mineplinth')
    for x in (46.749,48.348):
        rail(l,(x,-5.664,p.LOW),(x,-1.71,p.LAB),.944,'inox','pewter',light=True)
    for i in range(16):
        y0=-5.67+i*.2475
        z0=p.LOW+(p.LAB-p.LOW)*i/16
        l.beam((47.55,y0-.01,z0-.083),(47.55,y0+.257,z0-.065),1.734,'stone',.181)
    # Turn west along the gap in front of the side door. The former step
    # straight ahead would enter the neighbouring building.
    l.block(-45.2,-7.964,2.351,1.18,p.SIDE_DOOR-.41,p.SIDE_DOOR,'stone')
    l.block(-43.56,-7.964,.94,1.18,p.SIDE_DOOR-.38,p.SIDE_DOOR-.095,'mineplinth')


def build(m,ground):
    def xy(x,y):
        return p.at(x,y)[:2]

    def z(x,y):
        return float(ground(*xy(x,y)))-p.BASE

    with part(m,'北门花岗石门廊、挑檐与三道入口踏步') as k:
        k.m.props.update(mine_steps=True,mine_portico=True)
        entrance(k)
    with part(m,'北侧下庭院、两跑石阶与夹层坡道') as k:
        k.m.props.update(mine_steps=True,refs='MINCAD / E6699 / ZMINH-14 / ZMINH-17',
                         notes='下庭院台阶和坡道见图，坡向按实景及场地拟合，位置、高差与级数待核。')
        yard(k)
    with part(m,'北前坪 · 纪念球雕像与雕刻石座') as k:
        k.m.props.update(mine_sculpture=True,refs='ZMINH-04 / ZMINH-06 / ZMINH-08',
                         notes='北门轴线上，金色球体、石座高度及距门距离据实景拟合，背面未核。')
        monument(shift(k,*p.MONUMENT),z(*p.MONUMENT))
    with part(m,'北前坪 · 东侧题石与铺面') as k:
        k.m.props.update(refs='ZMINH-04 / ZMINH-08 / PR1214-02',
                         notes='按两期影像并置。纪念球和矿石外轮廓、相互位置、落款与背面不可完全确定。')
        rock(shift(k,-13.184,-17.085,.093),z(-13.184,-17.085),2.116,True)
        for u,v,r in [(-10.9,-18.2,.358),(-16.2,-16.9,.25),(-12.96,-19.37,.51),
                      (-15.43,-19.25,.279),(-10.21,-19.9,.489)]:
            rock(shift(k,u,v),z(u,v),r)
        for x in (-16.79,-16.091):
            for y in np.arange(-20.8,-14.9,.749):
                h=z(x,y)
                k.block(x,y,.589,.582,h-.163,h+.041,'plaza')
    for x,y,a,k in [(-19.7,-9.71,0,1),(-30.88,-9.632,0,1),(16.359,-9.48,0,1),
                    (38.46,-9.196,0,1),(-28.5,11.77,0,1)]:
        place('YL','bench',p.at(x,y,z(x,y)),p.A+a,1,k)
    for j in range(4):
        x,y=-8.666-j*.407,-10.57+j*.34
        place('YL','bike',p.at(x,y,z(x,y)),p.A+.71,1,j%3)
    for x,y,r in [(-15.532,-9.245,2.75),(-26.11,-9.418,2.49),(-36.48,-9.262,2.37),
                  (13.08,-9.53,2.13),(18.86,-9.064,2.2),(30.5,-18.624,3.3),(40.,-18.645,3.11),
                  (-23.5,-18.57,3.063),(-39.17,-19.25,3.56),(15.38,-18.212,2.623)]:
        plant('YL',*xy(x,y),p.BASE+z(x,y),r,'park')
    for j in range(11):
        x,y=-44.+j*8.1,14.09+.88*(j%3)
        if abs(x)<3.:continue
        plant('YL',*xy(x,y),p.BASE+z(x,y),3.471+.284*(j%3),'park')
    for x,y,r in [(-13.,-27.,3.65),(-15.,-34.,3.84),(14.,-28.4,3.34),
                  (17.,-34.,3.68),(7.6,-35.8,3.15),(-20.2,-28.8,3.86)]:
        plant('YL',*xy(x,y),p.BASE+z(x,y),r,'park')
    for j in range(12):
        for y,k in ((-9.61,1),(-15.884,2)):
            x=20.73+j*.66
            place('YL','shrub',p.at(x,y,z(x,y)),p.A+j*.618,.523,k,role='planting')
