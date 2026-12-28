"""The upper ring. Only the mineral hall has a documented floor assignment."""
from math import cos,sin,pi,tau
from random import Random

import numpy as np
from shapely.geometry import Polygon
from fixtures import lathe
from .core import item,pipe,room,shift,solid
from .museum_levels import wall
from .geo_cases import pedestal,cabinet,label,illustration
from .earth_plan import GALLERY,P

Z=GALLERY[1]
H=GALLERY[0]+P['east_height']
COMMON='GEO-HALL / GSAM / GRESULT'
CAVEAT='图中标本序号取自采购表，现场展位与工艺为照片拟合。'


def rocks(base):
    ids=[5,6,7,8,9,10,11,12,13,14]
    with room(base,2,'矿物岩石厅',refs=COMMON+' / GMLIT / GEONEWS-18 / GEONEWS-20 / GEONEWS-10',
              evidence='楼层有文字记录，展台布局推定',notes=CAVEAT) as l:
        l.m.props.update(hall_name='矿物岩石厅')
        l.block(78.987,86.13,26.269,.229,Z,H-.33,'walnut')
        l.block(70.713,73.118,7.393,.291,Z,H-.365,'walnut')
        l.sign('矿物岩石厅',70.694,72.953,Z+2.533,.534,'paleamber',spacing=1.237)
        l.block(89.781,73.12,4.598,.278,Z,H-.356,'walnut')
        for j in range(5):
            cabinet(l,68.709+j*5.074,85.966,Z,0,4.99,'rock',j+13)
        for j,k in enumerate(ids):
            pedestal(l,k,66.594+j*2.331,81.315,Z,0,h=.27,timber=k in (6,8,14))
        for j,k in enumerate([22,23,24,25,26,27,28]):
            x=65.751+j*3.54-(.966 if k==25 else 0)
            pedestal(l,k,x,76.692,Z,-.093 if j%2 else .093,h=.578,hood=True)
        cabinet(l,91.997,79.194,Z,-pi/2,9.889,'rock',15)
        for j in range(2):
            # Follow the diagonal north-west exterior. Keep the lowest approach open.
            u=shift(l,61.974+j*3.339,79.323+j*4.744,pi*.3055)
            cabinet(u,0,0,Z,0,5.539,'rock',j+22)
        for j in range(3):
            k=shift(l,61.187+j*2.449,72.197)
            k.block(0,0,2.264,.39,Z,H-.35,'bboard')
            illustration(shift(k,0,.249,pi),0,0,Z+1.046,1.964,2.044,'casebronze',27+j)


def gems(base):
    with room(base,2,'珍宝观赏厅',refs=COMMON+' / GEONEWS-09 / GEONEWS-10 / GEONEWS-13 / GEONEWS-14 / GEONEWS-19',
              evidence='多层低座、六边形装饰与水晶形态拟合',notes=CAVEAT) as l:
        l.m.props.update(hall_name='珍宝观赏厅')
        # Freestanding cases stop before the portal and hide their back lights.
        v=shift(l,89.873,0,-pi/2)
        v.block(-63.868,0,17.454,.176,Z,H-.26,'casebronze')
        v.block(-63.868,.176,17.45,.264,Z,Z+.158,'granito')
        v.sign('珍宝观赏厅',-55.931,-.112,Z+2.279,.39,'milk',vertical=True,spacing=1.24)
        for j,k in enumerate((15,16,17,19,20)):
            y=57.849+j*3.219
            cabinet(l,89.694,y,Z,-pi/2,3.203,'gem',j+1,feature=k)
        for j,k in enumerate((29,30,31,32)):
            pedestal(l,k,85.485,56.681+j*4.163,Z,.5*pi,h=.956,hood=True)
        for y in (58.729,63.027,67.277):
            v=shift(l,85.482,y,pi/2)
            v.block(0,0,2.447,.992,Z,Z+.784,'frameblack')
            v.block(0,0,2.499,1.071,Z+.787,Z+.843,'casebronze')
            for j in range(2):
                item(v,'mineraltray',0,.21-j*.418,Z+.843,variant=int(y+j)%5)
            for s in (-1,1):
                v.block(0,s*.474,2.418,.009,Z+.839,Z+1.249,'displayglass')
                v.block(s*1.212,0,.013,.948,Z+.84,Z+1.249,'displayglass')
            v.block(0,0,2.425,.958,Z+1.249,Z+1.259,'displayglass')


def island(l):
    # Three offset courses with the same meandering centreline.
    outline=[(-4.981,-.466),(-3.187,-.632),(-1.112,-.674),(1.062,-.513),(2.794,-.716),
             (4.341,-.684),(4.782,-.079),(4.581,.464),(3.095,.428),(1.973,.667),
             (.643,.776),(-.914,.964),(-2.036,.718),(-3.641,.632),(-4.717,.973)]
    slab=Polygon(outline)
    for j,key in enumerate(['displaygray','galleryedge','casewhite','casechalk','paleamber']):
        solid(l,slab.buffer([-.202,-.073,-.126,.054,.063][j],join_style=2),
              Z+[0,.146,.422,.674,.875][j],Z+[.146,.422,.674,.875,.883][j],key)
    for j in [-3.534,-1.317,1.124,3.318]:
        item(l,'mineraltray',j,.093,Z+.883,variant=int(j*10)%5,scale=(.911,1.436,1.686))


def ore(base):
    refs=COMMON+' / GFM-02 / GEONEWS-03 / GEONEWS-11 / GEONEWS-12'
    with room(base,2,'矿石矿床厅',refs=refs,evidence='门头、曲线形白台和蜂窝顶灯拟合',notes=CAVEAT) as l:
        l.m.props.update(hall_name='矿石矿床厅')
        wall(l,(68.461,53.15),(92.21,53.15),Z,H-.215,[(7.163,3.07,3.232),(17.947,3.241,3.24)],
             'orehall',leaf=None)
        k=shift(l,0,53.309,pi)
        k.sign('矿石矿床厅',-79.206,0,Z+2.043,.465,'milk',vertical=True,spacing=1.176)
        l.block(80.188,44.438,23.478,.217,Z,H-.344,'orehall')
        for j in range(5):cabinet(l,70.941+j*4.567,44.621,Z,pi,4.501,'ore',j*6)
        cabinet(l,91.982,48.993,Z,-pi/2,8.443,'ore',51)
        cabinet(l,71.052,52.912,Z,0,4.957,'ore',61)
        cabinet(l,81.023,52.912,Z,0,6.711,'ore',46)
        island(shift(l,79.619,48.665,-.044))
        pedestal(l,3,88.327,49.294,Z,-pi/2)
        pedestal(l,4,70.682,48.887,Z,pi/2,h=.74,hood=True)
    with room(base,2,'矿石矿床厅 · 六边吊灯',refs=refs,ceiling=True) as l:
        for i in range(-2,3):
            for j in (-1,0,1):
                x,y=79.464+i*1.426,48.687+j*1.551+i%2*.778
                lathe(l,x,y,[(H-.936,.845),(H-.919,.865),(H-.795,.87)],'gallerywhite',6)
                lathe(l,x,y,[(H-.96,.182),(H-.933,.199)],'boardlight',12)
                l.block(x,y,.025,.022,H-.79,H-.408,'grate')

def figure(l,b):
    """An anonymous silhouette, preserving the scale of the exhibit beside the shelves."""
    skin='casebronze'
    coat='specbronze'
    l.block(0,0,.833,.759,b,b+.12,'frameblack')
    z=b+.119
    for s in (-1,1):
        d=.084*s
        l.block(.143*s,d-.06,.146,.312,z,z+.091,'specdark')
        pipe(l,[(s*.149,d,z+.074),(s*.144,d*.88,z+.468),(s*.123,.01,z+.918)],
             [.079,.091,.124],'speccarbon',10)
        pipe(l,[(s*.21,0,z+1.393),(s*.282,-.047,z+1.124),(s*.288,-.179,z+.924)],
             [.108,.092,.062],coat,9)
        lathe(l,s*.289,-.18,[(z+.787,.042),(z+.842,.062),(z+.953,.051)],skin,8)
        l.beam((.046*s,-.224,z+1.168),(s*.168,-.174,z+1.408),.062,'casebronze',.021)
    lathe(l,0,0,[(z+.718,.251),(z+.972,.22),(z+1.292,.236),(z+1.372,.246),
          (z+1.452,.18),(z+1.502,.092)],coat,12)
    lathe(l,0,0,[(z+1.463,.063),(z+1.548,.076),(z+1.589,.119),(z+1.723,.127),
          (z+1.79,.101),(z+1.822,.035)],skin,14)
    lathe(l,0,0,[(z+1.707,.149),(z+1.78,.123),(z+1.824,.094),
          (z+1.842,.023)],'speccarbon',14)
    pipe(l,[(0,-.111,z+1.68),(0,-.137,z+1.621)],.016,skin)
    for s in (-1,1):l.block(.054*s,-.112,.038,.018,z+1.667,z+1.679,'speccarbon')
    for j in range(4):lathe(l,0,-.235,[(z+.83+j*.126,.015),(z+.85+j*.126,.016)],'brass',7)


def instrument(l,b):
    """A generic survey tripod with a tilting telescope and separate eyepiece."""
    for j in range(3):
        a=j*tau/3
        v=shift(l,0,0,a)
        for side in (-1,1):
            v.beam((.112,side*.047,b+1.225),(.531,side*.038,b+.339),.033,'oak')
        v.beam((.366,0,b+.714),(.648,0,b+.037),.049,'laminate')
        v.block(.532,0,.063,.149,b+.286,b+.36,'brass')
        v.block(.657,0,.064,.061,b,b+.073,'specdark')
    lathe(l,0,0,[(b+1.187,.145),(b+1.249,.147),(b+1.269,.082),
              (b+1.313,.143),(b+1.347,.144)],'specmica',18)
    for s in (-1,1):
        l.block(0,.089*s,.118,.045,b+1.332,b+1.534,'specmica')
        pipe(l,[(0,.108*s,b+1.52),(0,.142*s,b+1.52)],.114,'specgold',14)
    pipe(l,[(-.247,0,b+1.453),(-.169,0,b+1.48),(-.152,0,b+1.49),(.24,0,b+1.583)],
         [.034,.037,.068,.076],'specmica',12)
    pipe(l,[(.238,0,b+1.582),(.25,0,b+1.586)],.061,'specdark',12)


def heritage(base):
    with room(base,2,'学科史厅',refs='GEO-HALL / GIPC / GEONEWS-15 / GEONEWS-16',
              evidence='深红墙面、玻璃文物柜、人物塑像照片',
              notes='展柜内仪器、人物及墙面档案还原可见类型与尺度。未判定具体人物与年代。') as l:
        l.m.props.update(hall_name='学科史厅')
        wall(l,(68.461,43.9),(68.461,53.265),Z,H-.217,[(4.742,2.597,2.726)],'reddesk',leaf=None)
        l.sign('学科史厅',68.594,48.622,Z+3.166,.437,'galgold',turn=pi/2,spacing=1.23)
        for y in (44.356,53.058):l.block(60.713,y,15.391,.218,Z,H-.294,'reddesk')
        l.block(53.401,48.693,.191,8.833,Z,H-.223,'reddesk')
        v=shift(l,53.565,48.727,pi/2)
        v.sign('学科史厅',0,0,Z+2.667,.517,'paleamber',spacing=1.33)
        figure(shift(l,55.756,52.127,-.373),Z)
        instrument(shift(l,55.557,45.736,.22),Z)
        l.block(58.85,52.832,3.211,.344,Z+.501,Z+3.123,'amberwood')
        rng=Random(962)
        for j in range(4):
            z=Z+.521+j*.847
            l.block(58.85,52.539,3.224,.594,z,z+.065,'reddesk')
            if j==3:continue
            for s in (-1,0,1):
                u=58.85+s*1.043
                l.block(u-.51,52.679,.057,.586,z,z+.884,'reddesk')
                for a in range(rng.randint(3,8)):
                    h=rng.uniform(.296,.571)
                    l.block(u-.385+a*.111,52.53,.101,.281,z+.065,z+h,
                            rng.choice(['casewhite','amberwood','specdark','silt','laminate']))
        for x,y,w in [(64.218,52.893,4),(61.859,44.559,6)]:
            v=shift(l,x,y,0 if y>50 else pi)
            for j in range(w):
                u=(j-(w-1)*.5)*1.758
                v.block(u,0,1.335,.098,Z+.813,Z+3.272,'amberwood')
                v.block(u,-.059,1.232,.036,Z+.884,Z+3.206,'casechalk')
                v.block(u,-.084,.866,.019,Z+2.414,Z+3.072,'casebronze')
                for r in range(12):
                    h=Z+1.042+r*.098
                    v.block(u,-.083,rng.uniform(.663,.939),.019,h,h+.018,'mapleline')
        for x in [58.496,63.466]:
            v=shift(l,x,48.693)
            v.block(0,0,4.342,1.437,Z,Z+.828,'specdark')
            v.block(0,0,4.405,1.464,Z+.828,Z+.926,'casechalk')
            for s in (-1,1):
                v.block(0,s*.685,4.333,.012,Z+.926,Z+1.558,'displayglass')
                v.block(s*2.174,0,.015,1.386,Z+.926,Z+1.558,'displayglass')
                v.block(0,s*.65,4.303,.023,Z+.923,Z+.951,'striplight')
            v.block(0,0,4.364,1.398,Z+1.558,Z+1.571,'displayglass')
            for j in range(5):
                t=(j-2)*.789
                v.block(t,.145,.588,.521,Z+.926,Z+1.218,'silt' if j%2 else 'specsilver')
                v.block(t,.145,.598,.54,Z+1.187,Z+1.239,'casebronze')
                for r in range(4):v.block(t-.174+r*.119,-.122,.047,.041,Z+.982,Z+1.124,'grate')
                label(v,t,-.469,Z+.928)
