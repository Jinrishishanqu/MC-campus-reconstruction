"""The exhibit sequence is interpretive. The three galleries are not a survey."""
from math import cos,pi,sin
from random import Random

import numpy as np
from fixtures import lathe,LIBRARY
from . import alumni_plan as p
from .core import item,pipe,room,shift
from .museum_levels import wall

Z=p.THIRD


def relief(l,w,side):
    """A shallow bas-relief of old faculty buildings, hills and two time bands."""
    rng=Random(970+side)
    l.block(0,0,w,.182,Z,Z+5.28,'brelief')
    l.block(0,-.107,w,.113,Z+.02,Z+.127,'bbronze')
    l.block(0,-.13,w,.145,Z+1.913,Z+2.022,'bbronze')
    for k in range(2):
        z=Z+1.51-.561*k
        l.block(0,-.105,w,.115,z-.022,z+.02,'btime')
        for t in range(6):
            x=(t-2.5)*w/6+.22*(-1)**k
            l.block(x,-.18,rng.uniform(.39,.86),.056,z-.073,z+.073,'btime')
            for dx in (-.09,-.02,.04,.11):l.block(x+dx,-.212,.022,.016,z-.042,z+.039,'bshine')
    # Low plinth with a folded mountain profile.
    pts=[(x,-.18,Z+.391+.059*sin(x*2.71+side)+.038*cos(x*5)) for x in np.linspace(-w/2,w/2,42)]
    pipe(l,pts,.037,'bshine')
    for j,(a,b) in enumerate(zip(pts,pts[1:])):
        y=-.146
        l.face([(a[0],y,Z+.079),(b[0],y,Z+.079),b,a],'bbronze' if j%5==1 else 'brelief')
    for k in range(3):
        base=Z+4.58-.411*k
        step=[(x,-.156-k*.019,base+.132*sin(x*1.67+side+k*.53)+.08*sin(x*.76)) for x in np.linspace(-w/2,w/2,42)]
        pipe(l,step,.022,'bshine',5)
    if side==0:
        l.block(0,-.188,4.64,.178,Z+3.626,Z+4.155,'bbronze')
        for s,txt in [(-1,'知行合一'),(1,'经世致用')]:
            l.sign(txt,s*1.117,-.285,Z+3.89,.413,'bshine',spacing=1.12)
        for u in (-3.61,-2.66,2.66,3.61):
            l.block(u,-.15,.372,.183,Z+2.38,Z+3.363,'bshine')
            for n in range(6):l.block(u,-.253,.276,.041,Z+2.47+n*.149,Z+2.543+n*.149,'bbronze')
        for s in (-1,1):
            for n in range(3):
                pts=[(s*x,-.268,Z+2.18+n*.087+.182*x+.074*cos(1.72*x)) for x in np.linspace(.056,w*.492,26)]
                pipe(l,pts,.046,'bshine' if n!=1 else 'bbronze',6)
    else:
        for j in range(4):
            x=(j-1.5)*1.94
            h=rng.uniform(2.95,3.59)
            l.block(x,-.185,1.81,.167,Z+2.46,Z+h,'bshine')
            for n in range(5):
                l.block(x+(n-2)*.314,-.282,.181,.065,Z+2.522,Z+h-.119,'bbronze')
            for s in (-1,1):
                l.beam((x,-.314,Z+h+.29),(x+s*.982,-.314,Z+h),.098,'bbronze')
            l.block(x,-.236,1.931,.262,Z+2.33,Z+2.49,'bbronze')


def preface(l):
    # Back wall is on the east, return walls flank the incoming visitor.
    # A side opening leads into the next display. XHSPA-01, XHTRA-01.
    l=shift(l,14.89,10.05,-pi/2)
    relief(l,8.824,0)
    for s in (-1,1):
        relief(shift(l,s*4.337,-4.45,-s*pi/2),8.905,s)
        l.block(s*4.337,-11.974,.18,3.198,Z,Z+5.33,'bwood')
        l.block(s*4.337,-9.617,.18,1.598,Z+2.838,Z+5.33,'bwood')
        l.block(s*4.337,-9.631,.204,1.096,Z+2.972,Z+3.104,'hedge')
    l.block(0,-1.76,5.13,1.47,Z+.051,Z+.293,'bbronze')
    # Sloping light-coloured inscription table. Titles only, no dummy poem.
    a,b=-2.67,-.914
    low,high=Z+.275,Z+1.026
    l.face([(-2.69,a,low),(2.69,a,low),(2.69,b,high),(-2.69,b,high)],'bshine')
    for s in (-1,1):
        x=s*2.69
        l.face([(x,a,low),(x,b,high),(x,b,Z+.115),(x,a,Z+.115)],'bbronze')
        l.beam((x,a,low),(x,b,high),.04,'bbronze')
    l.block(0,a+.011,5.389,.045,Z+.096,low,'bbronze')
    l.block(0,b+.011,5.39,.039,Z+.096,high,'bbronze')
    for x,title in [(2.16,'百年中南'),(1.82,'务实报国')]:
        start=len(l.m.v)
        l.sign(title,x,-1.792,0,.253,'bwalnut',vertical=True,spacing=1.33)
        for i in range(start,len(l.m.v)):
            xx,yy,d=l.m.v[i]
            l.m.v[i]=(xx-sin(l.a)*d*.919,yy+cos(l.a)*d*.919,Z+.665+d*.394)
    for j in range(4):
        l.block(0,-2.102-j*.16,5.06,.035,Z+.101,Z+.166,'bbronze')


def display(l,k):
    """A repeatable cabinet, glazed lid over looser folders and a bound book."""
    rng=Random(15+k)
    l.block(0,0,2.28,.876,0,.77,'bchar')
    l.block(0,-.018,2.33,.935,.753,.818,'bwalnut')
    l.block(0,0,2.29,.889,.814,.833,'bdesk')
    for a in (-1.138,1.138):
        for b in (-.432,.432):l.block(a,b,.028,.028,.826,1.275,'inox')
        l.block(a,0,.011,.862,.815,1.274,'bclear')
    for y in (-.43,.43):
        l.block(0,y,2.27,.012,.816,1.275,'bclear')
        l.block(0,y,2.296,.021,1.261,1.293,'bmetal')
    l.block(0,0,2.31,.9,1.273,1.294,'bclear')
    for i in range(4):
        x=(i-1.5)*.521
        u=shift(l,x,.061,rng.uniform(-.055,.055))
        key=('bblue','btime','bwalnut','bslate')[(i+k)%4]
        t=rng.uniform(.874,.932)
        u.block(0,0,.391,.469,.836,t,'paper')
        u.block(0,0,.411,.482,t,t+.012,key)
        u.block(0,.117,.26,.094,t+.011,t+.017,'foyer')
        u.block(0,-.329,.223,.081,.835,.85,'bsign')


LIBRARY['historycase']=('校史馆 · 文献玻璃展柜',display)


def unit(l,num,title=None):
    # Separate content units from the partitions and avoid fictitious texts.
    red=num in (1,7,10,15)
    key='bredvelvet' if red else 'roomwall'
    l.block(0,0,4.77,.19,Z,Z+4.47,key)
    l.block(0,-.106,4.69,.054,Z+.014,Z+.158,'bchar')
    l.block(-2.24,-.137,.199,.135,Z+.08,Z+4.46,'btime' if not red else 'bwalnut')
    if title:
        l.sign(title,0,-.156,Z+3.496,.433,'bsign' if red else 'btime',spacing=1.31)
    else:
        l.block(-.081,-.135,3.887,.077,Z+3.13,Z+3.287,'bboard' if red else 'btime')
    for j in range(3):
        x=(j-1)*1.37
        tint=['bblue','bbronze','bslate','bwalnut'][(j+num)%4]
        bottom=Z+1.314+((j+num)%3)*.17
        l.block(x,-.158,1.214,.124,bottom,Z+2.965,'bsign')
        l.block(x,-.23,1.118,.041,bottom+.281,Z+2.906,tint)
        # Small silhouettes of buildings in the inset plaques.
        for k in range(6):
            h=.081*(1+(k*k+j+num)%5)
            l.block(x+(k-2.5)*.172,-.266,.153,.042,bottom+.388,bottom+.384+h,'bpanel')
        l.block(x,-.268,1.029,.041,bottom+.341,bottom+.398,'bpanel')
    if num%2==1:
        item(l,'historycase',0,-.81,Z,variant=num%3,name='文献与实物')
    else:
        l.block(0,-.537,3.511,.751,Z,Z+.897,'bwalnut')
        l.block(0,-.529,3.64,.831,Z+.884,Z+.953,'bclear')
        for x in (-1.25,-.74,-.23,.28,.79,1.30):
            l.block(x,-.535,.371,.47,Z+.897,Z+.921,'foyer')


def model_table(l):
    """Two three-storey teaching wings with courtyards, inspired by XHTRA-02."""
    l.block(0,0,7.302,4.67,Z,Z+.764,'bchar')
    l.block(0,0,7.446,4.81,Z+.76,Z+.803,'bbronze')
    l.block(0,0,7.332,4.723,Z+.798,Z+.86,'bslate')
    for x in (-3.54,3.54):l.block(x,0,.088,4.651,Z+.861,Z+.896,'striplight')
    l.block(0,0,.702,4.574,Z+.848,Z+.874,'bmarble')
    for s in (-1,1):
        b=shift(l,s*1.866,0)
        for x,y,w,angle in [(0,1.32,2.74,0),(-1,-.194,2.623,pi/2),(1,-.194,2.623,-pi/2),(0,-1.516,2.591,0)]:
            u=shift(b,x,y,angle)
            tall=y>0
            stories=3 if tall else 1
            z=Z+.859
            u.block(0,0,w,.456,z,z+.258*stories,'bwalnut')
            for h in range(stories):
                t=z+.249*h
                for j in range(13):
                    for side in (-1,1):
                        u.block((j-6)*w/13,.229*side,.122,.014,t+.067,t+.208,'lampgold')
                u.block(0,0,w+.056,.507,t+.229,t+.261,'bpanel')
            # Full-size eaves are thicker than a whole storey of the model.
            # Keep its structure, sill and ridge in the display's own scale.
            z0=z+.26*stories
            e=w/2+.069
            r=.282
            u.block(0,0,e*2,.563,z0-.016,z0+.017,'bwalnut')
            for s0 in (-1,1):
                u.face([(-e,r*s0,z0),(e,r*s0,z0),(e-.212,0,z0+.141),
                        (-e+.212,0,z0+.141)],'bchar')
                u.face([(e*s0,-r,z0),(e*s0,r,z0),((e-.212)*s0,0,z0+.141)],'bslate')
                u.block(0,r*s0,e*2,.019,z0,z0+.024,'bslate')
            u.block(0,0,e*2-.388,.038,z0+.126,z0+.154,'bchar')
            if tall:
                u.block(0,-.339,.514,.236,z,z+.413,'btime')
                for q in (-.214,-.07,.07,.214):
                    u.block(q,-.461,.035,.037,z+.014,z+.396,'bpanel')
                u.block(0,-.407,.599,.218,z+.397,z+.439,'bpanel')
    l.block(0,2.85,8.42,.215,Z,Z+4.97,'bslate')
    l.block(0,2.705,5.97,.118,Z+1.87,Z+4.35,'bboard')
    for s,title in [(-1,'和平楼'),(1,'民主楼')]:
        l.sign(title,s*1.339,2.602,Z+3.114,.461,'bsign')
    l.block(0,-1.44,.287,.228,Z+.858,Z+1.438,'bmarble')
    l.sign('清华',0,-1.561,Z+1.165,.123,'bchar',vertical=True)
    for x in (-2.44,2.44):
        l.block(x,-2.019,1.65,.321,Z+.86,Z+.888,'bshine')


def engine(l):
    """Front fragment of the steam locomotive shown by the school archive."""
    l.block(0,1.12,4.06,.23,Z,Z+4.94,'bchar')
    for s in (-1,1):
        l.block(s*1.69,.233,.405,.482,Z,Z+4.31,'btime')
        l.block(s*.763,-.14,.191,3.189,Z,Z+.16,'bslate')
        for j in range(3):
            l.block(s*.89,.362-j*.56,.214,.459,Z+.163,Z+.854,'bchar')
        lathe(l,s*1.153,-1.313,[(Z+.693,.157),(Z+1.483,.126)],'btime')
    l.block(0,.098,2.60,2.33,Z+.631,Z+1.257,'btime')
    for x in range(-5,6):l.block(.214*x,-1.15,.137,.279,Z+.234,Z+.701,'bchar')
    for r,y0,y1,key in [(1.105,-.915,.886,'bchar'),(1.013,-1.005,-.917,'inox'),
                        (.952,-1.117,-1.004,'bslate'),(.38,-1.19,-1.111,'bchar')]:
        pipe(l,[(0,y0,Z+2.04),(0,y1,Z+2.04)],r,key,32)
    for j in range(22):
        a=j*2*pi/22
        u,v=.894*cos(a),.894*sin(a)
        pipe(l,[(u,-1.139,Z+2.04+v),(u,-1.106,Z+2.04+v)],.039,'inox',8)
    lathe(l,0,-.486,[(Z+2.873,.198),(Z+3.52,.211),(Z+3.88,.369),(Z+3.983,.373)],'bchar',18)
    pipe(l,[(0,-1.233,Z+3.108),(0,-.681,Z+3.108)],.234,'inox',20)
    pipe(l,[(0,-1.271,Z+3.108),(0,-1.225,Z+3.108)],.188,'lampgold',20)
    l.block(0,0,4.115,.449,Z+4.16,Z+4.682,'btime')
    l.sign('热烈庆祝韶山铁路通车',0,-.245,Z+4.426,.31,'bsign',spacing=1.14)

def tunnel(l):
    """A partly curved time wall inspired by the school's gallery."""
    a=shift(l,9.11,-16.73)
    pts=[(4.008*cos(t),4.008*sin(t)) for t in np.linspace(-pi*.86,-pi*.152,17)]
    for j,(u,v) in enumerate(zip(pts,pts[1:])):
        for b,t,mat in [(0,.19,'bchar'),(.19,1,'bblue'),(1,3.61,'bboard'),(3.61,4.21,'bblue')]:
            a.beam((*u,Z+(b+t)/2),(*v,Z+(b+t)/2),.18,mat,t-b)
        for k in range(4):
            y=Z+1.18+.581*k
            for r in range(2):
                f=lambda d:(.974*(u[0]+d*(v[0]-u[0])),.974*(u[1]+d*(v[1]-u[1])),y)
                a.beam(f(.5*r+.049),f(.5*r+.46),.046,('bshine','brelief','bsign','bpanel')[(k+j+r)%4],.41)
        a.beam((*u,Z+.991),(*v,Z+.991),.221,'striplight',.037)


def draw(base):
    with room(base,3,'序厅、实物陈列与历史建筑沙盘',evidence='三层施工图与开馆实景',
              notes='三层陈列空间见 2024 年校方清单。展墙位置与参观顺序推定，展品和浮雕用简化几何表达。') as l:
        preface(l)
        model_table(shift(l,23.05,20.55))
        engine(shift(l,30.34,1.21,-pi/2))
        tunnel(l)
        # Free-standing walls inside the column bays. Sixteen content
        # groups, not sixteen invented rooms. No reproduction of photos.
        groups=[(4.85,23.62,0,'百年华章'),(10.02,23.62,0,'源远流长'),
            (15.18,23.62,0,None),(31.34,18.55,-1,None),(31.34,13.22,-1,'湖南医科大学'),
            (31.34,7.89,-1,None),(30.7,-5.53,-1,'长沙铁道学院'),(30.7,-10.96,-1,None),
            (30.7,-16.39,-1,'2000'),(26.16,-23.83,2,'时代新篇'),(20.94,-23.83,2,'凯歌奋进'),
            (15.63,-23.83,2,None),(10.35,-23.83,2,None),(5.1,-23.83,2,None),
            (20.53,-10.11,1,None),(20.53,-4.47,1,'2024')]
        for j,(x,y,k,title) in enumerate(groups):
            unit(shift(l,x,y,k*pi/2),j,title)
        l.m.props.update(gallery_groups=len(groups),interpretation='展项相对位置推定')
        for y in (-27.21,27.21):wall(l,(.95,y),(35.38,y),Z,Z+5.91,key='bpanel')
        wall(l,(35.18,-27.31),(35.18,27.31),Z,Z+5.91,key='bpanel')
        for y in (-11.56,10):
            for x in (22,24.3):item(l,'historycase',x,y,Z,variant=0,name='实物展柜')
        for x in (9,17,25):
            for y in (-15.,-5.,5.,15.):
                l.block(x,y,.766,.768,Z,Z+4.90,'bchar')
                l.block(x,y,.90,.889,Z+1.22,Z+2.16,'btime')
                l.block(x,y,.931,.918,Z+2.182,Z+2.256,'bshine')
    with room(base,3,'序厅灯轨与展厅开放顶棚',ceiling=True,evidence='展厅照片拟合') as l:
        l.block(18.07,15.68,34.12,23.133,Z+5.78,Z+5.98,'bchar')
        l.block(18.07,-15.68,34.12,23.133,Z+5.78,Z+5.98,'bchar')
        l.block(25.45,0,19.44,8.31,Z+5.78,Z+5.98,'bchar')
        l.block(8.02,10.07,13.9,9.56,Z+5.226,Z+5.337,'bpanel')
        for x in (4.81,7.74,10.67,13.59):
            l.block(x,10.07,.056,9.373,Z+5.126,Z+5.314,'bceiling')
            for y in (6.208,7.461,10.08,12.662,13.871):
                lathe(l,x,y,[(Z+4.91,.10),(Z+5.14,.081)],'bceiling')
                lathe(l,x,y,[(Z+4.881,.078),(Z+4.915,.078)],'striplight')
        for y in (6.96,10.,13.04):
            l.block(8.02,y,13.848,.046,Z+5.111,Z+5.264,'bceiling')
        for y in (-22,-16,-10,11,17,22):
            l.block(18.03,y,34.11,.094,Z+5.39,Z+5.84,'frameblack')
            for x in (5,9,13,17,21,25,29):
                lathe(l,x,y,[(Z+5.21,.096),(Z+5.431,.104)],'bslate')
                lathe(l,x,y,[(Z+5.187,.087),(Z+5.213,.087)],'striplight')
