"""Shared, metre-based landscape and building rules for the three adjacent sites."""
from dataclasses import dataclass
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.ndimage import map_coordinates, gaussian_filter, distance_transform_edt
from shapely.geometry import box, shape, LineString, Point
from extract import DATA, HERE, LOCAL, IDS
import spans
import xiao_grade
import northwest
import earth_site
from interiors import library_plan as ylib, taohua_plan as peach, alumni_plan as history
from interiors import mining_plan as mine
from interiors import chemical_plan as chem
import lunan
from west_road import Approach

ROOT = HERE.parent
OUT = ROOT / 'output' / 'campus'
sys.path.insert(0, str(ROOT / 'xiaoxiang'))
NAMES = {'XX':'潇湘', 'LN':'麓南', 'YL':'岳麓山', 'LINK':'跨校区'}
OLD = {'XX':'新校区', 'LN':'南校区', 'YL':'校本部'}
EXTRA = 'Terrain Tiles / Mapzen · SRTM and GMTED2010 courtesy of USGS · ETOPO1 NOAA'
STREETS = {153145063,153149261,153150735,153183465,153183466,220084797,
           308054423,381465650,382796826,383419377,1023634492,1023634494,
           1023634495,1023634496,1023641967,1023641968,1023641969,1024671590,
           1025796087,1026652632,1026755240,1026755241,1026755242,1026755243,
           1029410059,1030743545,1030743546,1030743547,1030743548,1030743552,
           1030743553,1030743554,1030978611,1032449160,1212685514,1531600967,
           1531600968,153186086,1029568857,1030978608,1026914785,1026914786,
           1468743175,383031825,383031826,983566662,601688732,389412058,1026914784,
           1026914787,1030743550,1030743551,1030978610,1468743176,1530816258,1530816259}
# Four mapped outlines duplicate more detailed parts in the same snapshot.
OMITTED = {476828026:'按南北楼分件',1024565706:'按南北楼分件',
           383091373:'在二食堂轮廓内',1023991420:'在桃花村6栋轮廓内'}
# n, envelope control height, style, sources. Values in this table are estimates.
SPECIAL = {
    382877674:(3,15.1,'heritage','PR1211 / YL1-08 / YL5-09 / ARCHIVES-01 / HIST-YL / VISIT / REDEMO / HF-002 / HF-073 / HFD-065 / HFD-214 / HFD-226 / HFD-232 / HISTPHOTO'),
    382877694:(3,15.1,'heritage','PR1213 / YL2-06 / YL5-06 / ARCHIVES-01 / HIST-YL / HF-026 / HFD-208 / HFD-230 / HFD-235 / HISTPHOTO'),
    382877672:(4,19.3,'office','YL3-02 / PR1217-01 / LIB-YL'),
    382877673:(4,18.5,'red','YL3-07 / PR1216-01'),
    382877670:(4,18.6,'red','YL3-07 / PR1221-01'),
    382877669:(4,18.3,'red','YL3-07 / PR1215-01'),
    382877676:(4,18.2,'red','YL3-07 / PR1220-01'),
    382877671:(4,18.1,'red','YL3-07 / PR1218-01'),
    mine.OWNER:(4,mine.TOP,'mining',mine.REFS),
    382877677:(5,22.2,'shenghua','YL1-06 / YL3-07 / YL6-02'),
    382877678:(6,24.1,'modern','YL3-07'),
    382987492:(6,26.8,'sanyi','YL1-07 / YL3-07'),
    791601351:(10,46.3,'library','YL1-04 / YL3-08 / LIB-YL / FLAGMB-01 / FLAGM-01 / YRWORK / YRLATE / YRCAD'),
    **{i:(7,29.45,'booktower','YRCAD / YRWORK') for i in ylib.TOWERS},
    1023634498:(1,10.6,'gate','YL1-01 / YL4-01 / QUIZ-03 / EXPLOT'),
    712603885:(1,5.6,'depot','OSM / FLEETG'),
    278010222:(1,15.6,'gym','YL1-05'),
    224711918:(1,2.1,'pool','OSM · 游泳池范围'),
    1024565712:(4,16.8,'tiered','OSM / TERRAIN / SURVEY'),
    541068248:(5,19.2,'yunlu','CIVH-02 / ACCOM / ASCEND / RENOV / CLIMB14'),
    382877671:(3,13.68,'chemical','CHEM25 / CHCAD / PR1218-01 / YL3-07'),
    382863608:(7,26.75,'dorm','S58 / S58CAD / S58DONE / ZSH5-01 / MAP / PAFRESH-02 / CSEHOME-01 / CSEHOME-02'),
    383029265:(6,23.63,'dorm','S58 / S58CAD / S58DONE / MAP / PAFRESH-02 / CSEHOME-01 / CSEHOME-02'),
    382786877:(4,18.2,'first','LN2-04 / MAP / TOUR / B55 / LN-NAMES / BUS-2 / M1I-05 / M1S-01 / M1ALT-01 / M1NEWS-01 / CLSY-01 / M1R-04 / M1REPORT-01'),
    382863602:(1,13.7,'hall','HALL / HALLSPEC-03 / HALLORC-01 / HALL-ART / HALL-ME / HCE-01 / HFOR-01 / HPUB-04'),
    382863566:(4,18.9,'red','MAP / OSM / LNCLASS / LN2CLASS'),
    382796820:(6,24.9,'modern','M3CLR-02 / M3CAR / M3SPEC / M3SET / M3SIZE / M3CLR-01 / M3A-01 / M3B-01 / M3V-02 / MST / MVRBID / MVR-01 / LNTHIRD-01 / LNTHIRD-03 / LN6 / B55'),
    289010341:(4,21.12,'canteen','DINE / DINE2 / DINE4 / CUPPER / LN1-07 / NIGHT-09 / SHDEF-04 / TUAN / BS'),
    381465646:(3,14.4,'dining','MAP / BS / FOOD7 / FOOD7-2 / CAN7'),
    381465668:(3,14.4,'dining','MAP / BS / CEILINGS / CAN8-03 / CAN8B-02'),
    382987023:(3,13.6,'dining','OSM / CEILINGS'),
    peach.OWNER:(6,peach.TOP,'taohua',peach.REFS),
    382869894:(5,17.2,'southhall','OSM / SHAC / SHAC-01 / SHAC-02 / CEILINGS'),
    1536430951:(5,17.2,'southhall','OSM / SHAC / SHAC-01 / SHAC-02 / CEILINGS'),
    1536430952:(5,17.2,'southhall','OSM / SHAC / SHAC-01 / SHAC-02 / CEILINGS'),
    1536430953:(1,4.91,'foyer','OSM / SHAC-01'),
    1536430948:(1,4.85,'foyer','OSM / SHNET'),
    1536430950:(0,.6,'site','LN-BUILD / LN-HEIGHT / NEWL-02 / OSM'),
}
LABELS = {1032071233:'图书馆东侧梯廊',1032071234:'图书馆西侧梯廊',791601351:'岳麓山校区图书馆',382877672:'第二办公楼',382877673:'第一办公楼',
          1536430953:'升华 42、43 栋间连接体（推定）',1536430948:'升华 38、39 栋间配套（推定）',
          1023634498:'南门牌楼',382987492:'三一大楼',382863602:'麓南校区礼堂',
          1536430950:'施工地块（公共教学楼候选）',382786877:'第一教学楼（文法楼位置）',
          541068248:'云麓学术交流中心（云麓山庄）',278009935:'文法楼（地图名，现名待核）',
          382796820:'第三教学楼（马克思主义学院）',
          382877669:'原地信学院楼（地图名）', 224711918:'游泳池场地'}
NOTES = {
    **dict.fromkeys((382869894,1536430951,1536430952),'七食堂东侧。后勤清单五层五站，基建近照可见五排窗和栏杆。灰瓦斜檐、立面模块按照片推测，高度与背面未测。'),
    **dict.fromkeys((1536430953,1536430948),'紧邻两栋宿舍，地图无层数，按低层联接体处理。用途、楼层和立面待核。'),
    peach.OWNER:peach.NOTE,
    mine.OWNER:mine.NOTE,
    382987023:'维保清单所载九食堂电梯服务三层。建筑高度及设备位置示意。',
    1536430950:'地图标为施工中。地上形态可在设计推演图层查看。',
    382877671:chem.NOTE,
    382863608:'5 舍。七层，层高 3.2 米，主屋面相对首层 22.4 米。模型楼高计入室外地坪和入口上方局部高点。按修缮图拟合，床具参考同类宿舍。',
    383029265:'8 舍。六层，层高 3.4 米。图纸北向朝下，东段为敞开式外廊。模型楼高含高侧女儿墙。房间、楼梯按修缮图拟合，家具推定。',
    382786877:'旧导览文法楼，地图第一教学楼。北面外观及 123、210、221、230、234、301、329 等房间按照片拟合。前后栋用途、内部分隔与房间位置待核。',
    382796820:'校方报道明确六层，无电梯见采购公告。按过刊室、阅览室、实训室、自习室、403、407、408、520、六层报告厅分别拟合。布置、层高和入口朝向待图纸确认。',
    382863566:'校方确认教学功能及 101 教室。以现有轮廓拟合四层，层数、坡顶、门窗、分隔与室内陈设待核。',
    381465646:'一层改造有后勤记录，上层数量及窗口布置为估计。',
    381465668:'按后勤资料设三层。三层自选区域、档口和座椅只取活动照片色调。',
    791601351:'南段十层，北段六层。南段顶层平台 +40.80 米，结构面 +44.40 米，最高边缘 +46.30 米。维修公告 47.3 米的起算面待核。用途兼参馆方服务表，陈设推定。',
    **{i:'主馆两侧梯廊的独立地图轮廓。六层通廊及其屋面梯间，楼板和梯段并入主馆分层。' for i in ylib.TOWERS},
    1023634498:'两张近远照片估计总高约为双柱中心距的 1.12 倍。柱饰、灯具和安全岛拟合，绝对高度依赖地图尺度。',
    712603885:'地图以车库标记汽车队整片轮廓，东侧支路伸入。按低层敞棚和停车坪处理，覆盖范围、棚高与泊位仅为推测。',
    224711918:'地图把泳池范围标作建筑，按露天场地示意，池型待核。',
    541068248:'楼名见后勤和土木学院照片。云麓山庄是登山报道与地图用名。五排窗、浅色立柱和檐下弧饰据照片估计，背立面待核。',
    1024565712:'沿求实路长约 126 米。参考地形分段退台，段数、外观、高度和铺位均未实测。',
    289010341:'餐饮楼扇形框架约 78 × 60.4 米，地上四层、地下一层。按后勤资料拟合总面积与开业功能，按照片拟合外廊、交叉楼梯和双层网架。地下室范围、内部隔断和餐位为推测。',
    382863602:'楚怡路旁，千人以上容量。墙面、红椅、舞台和吊顶参考学院实景。门厅、30 排合计 1,020 席的分组和进深为拟合，未取得正式平面。',
    382877674:'依两张正照，门楼砖墙檐下净高与宽之比约 1.64。弧顶窗、圆柱、蓝字按修缮前影像。低侧翼、北翼平屋顶与格架据校方短片。过厅深度、窗扇开合和设备细节估计。',
    382877694:'中央拱窗、右侧楼名和窄门据照片。地图中央凸部偏宽，按照片控制宽度。短片可见后翼坡屋顶和低侧翼，窗与门厅尺寸推测。',
    382877672:'旧馆用途按校方沿革记录，位置与现图书馆分开。'
}
ENTRANCES = {381465645:'14',381465648:'28南',381465652:'28北',
             381465678:'16',381465654:'29',381465644:'32'}
# Gap in OSM between the two roads in front of Sany. Based on YL1-07 and YL3-07.
TRACKS = {'YL':(-1333,1878,math.radians(7.2),.976),
          'LN':(-221,738,math.radians(2.8),.976)}
PONDS = {'LN':153312635,'YL':402503736}
# Planar traces near the historic axis and over water are observations fitted to
# mapped edges. They deliberately carry separate identifiers from survey data.
# LN2-02, YL2-03. See research/pond_fit.py for the approximate reprojection.
PIERS = {'LN':[(-360.8,829.27),(-349.6,831.94),(-349.18,840.38),(-346.09,847.57),
               (-346.,856.48),(-334.3,864.29),(-332.55,858.94),(-310.24,861.61)],
         'YL':[(-1094.42,1983.67),(-1099.66,1983.5),(-1101.38,1982.02),
               (-1103.65,1983.48),(-1105.59,1982.07),(-1107.36,1983.42),(-1110.6,1983.55)]}
PAVILIONS={k:pts[-1] for k,pts in PIERS.items()}
BORDERS = {}
FEATURES = []
GEOM, TAGS, OIDS = {}, {}, {}


def project(data):
    geom=shape(data)
    if geom.geom_type=='Point' and not geom.is_empty:
        # pyproj's single-point path needs scalars, not one-element NumPy arrays.
        return sh.Point(*LOCAL.transform(geom.x,geom.y))
    return sh.make_valid(sh.transform(geom,LOCAL.transform,interleaved=False))


for path in (DATA/'north.geojson', ROOT/'xiaoxiang/data/campus.geojson'):
    source=json.loads(path.read_bytes())
    for f in source['features']:
        p=f['properties']
        oid=f['id'].split('#')[0]
        i=int(oid.split('/')[1])
        c=p.get('campus','XX')
        kind=p.get('kind','campus' if i==IDS['XX'] else 'old')
        if c=='LINK' and kind=='street' and i not in STREETS:
            continue
        g=project(f['geometry'])
        if kind=='campus':
            BORDERS[c]=g
        FEATURES.append((c,kind,i,g,p))
        if kind!='street':
            GEOM[i],TAGS[i],OIDS[i]=g,p,oid
assert set(BORDERS)==set(IDS)
for a,b in [('XX','LN'),('LN','YL'),('XX','YL')]:
    assert BORDERS[a].intersection(BORDERS[b]).area < 1.0


@dataclass(frozen=True)
class Entry:
    code: str
    i: int
    name: str
    floors: int
    height: float
    style: str
    refs: str
    basis: str
    notes: str

    @property
    def shape(self):
        return GEOM[self.i]


# Historical constraints are separate from the mutable, dated map snapshot.
ENTRANCE=json.loads((DATA/'entrance.json').read_bytes())


def entry(c,i,g,p):
    name=LABELS.get(i,p.get('name', '配套建筑 '+str(i)))
    if name.isdigit():
        name='西区配套 '+name
    name=re.sub(r'(?<!麓)南校区','麓南校区',name).replace('中南大学','').replace(' ','')
    if i in SPECIAL:
        n,h,style,refs=SPECIAL[i]
        basis=('在建标记' if style=='site' else '维修图及实景参照' if style in ('dorm','library','booktower','taohua','mining','chemical') else '范围示意' if style=='pool'
               else '轮廓＋地形拟合' if style=='tiered' else '照片与资料推定')
        notes=NOTES.get(i,'位置取地图轮廓，外观为近似值，楼高未测。')
    else:
        flat=bool(re.search('公寓|宿舍|[0-9]舍|村|家坪|高坪|甘棠|静宜园|校区.*栋',name)) or p['building'] in ('residential','apartments','dormitory')
        if p.get('layer')=='1':
            style='bridge'
        elif '升华学生公寓' in name or '留学生公寓' in name:
            style='shenghua-flat'
        elif flat:
            style='flat'
        elif g.area<320:
            style='aux'
        else:
            style='modern'
        default=7 if style=='shenghua-flat' else 5 if flat else 1 if g.area<225 else 2 if g.area<450 else 4 if g.area<1500 else 5
        n=int(p.get('building:levels',default))
        h=float(p.get('height',round(n*(3.19 if flat else 4.04)+.65,1)))
        basis='地图标高' if 'height' in p else '地图层数＋估高' if 'building:levels' in p else '轮廓＋估高'
        refs='OSM'
        notes='窗组与屋顶按楼型示意，名称以本次地图快照为线索。'
        if style=='shenghua-flat':
            refs+=' / LN1-03 / LN1-04 / YLDORM-01 / YLDORM-02'
        if i in (381465673,381465653):
            refs+=' / CEILINGS'
            notes='后勤称两栋留学生公寓为升华 40、41 栋，未找到逐栋对应。电梯八站或含地下，地上仍依地图七层。'
        if i in (1536430945,1536430946,1029393713):
            refs+=' / SHNET / SHII'
            notes='37、38、39 栋以地图的五层与高度标签为准，不能仅凭二期工程临时编号逐一替换。'
        if i==476828020:
            refs+=' / HTW'
            notes='北向阳台设铝合金推拉窗，层数待核。'
        if i in (381465675,381465644) or '公寓33栋' in name:refs+=' / SHBATH'
        if i==381465666:
            refs+=' / JJWP1113-03'
            notes='竣工照临路一侧为浅弧形实栏阳台。按层数、走向与道路位置推定为 33 栋北侧，楼号、分组与开间仍待核实。'
        if i in (381465638,381465656):
            refs+=' / SQUARE / SQUAREN-01 / SQUAREV-02 / SQUAREV-03'
            notes='朝升华服务广场的原架空层设店面，按照片推测与街道间的落差。模型层数含可见的商业层。'
        if i in ENTRANCES:
            refs+=' / DORM'
            notes='入口格栅与配色取后勤改造报道，门位和尺度待核。'
        if p.get('building')=='construction':
            notes+=' 地图仍带施工标签。'
    if str(i) in ENTRANCE['buildings']:
        n,_,h=ENTRANCE['buildings'][str(i)]
        basis='工程附图注记＋地图轮廓'
        refs='OSM / EXPLOT'
        notes='层数和两处标高之差取自 2022 年现状附图，按主屋面估算。首层、窗组和改造后状态待核。'
    if i in lunan.STOREYS:
        n,h=lunan.STOREYS[i]
        basis='现状底图层数及标高'
        refs+=' / S58CAD'
        notes='总图层数及首层至屋顶的标高差。保留地图外轮廓，分层、窗位仍按类型推定。'
    return Entry(c,i,name,n,h,style,refs,basis,notes)


ENTRIES=[entry(c,i,g,p) for c,k,i,g,p in FEATURES if k=='building' and i not in OMITTED]
NORTH={e.i:e for e in ENTRIES}
assert len(NORTH)==len(ENTRIES)
NORTH_WATER={i:g for _,k,i,g,p in FEATURES if k=='water'}
NORTH_ROADS=list(lunan.lanes(peach.road(c,i,g,p) for c,k,i,g,p in FEATURES if k=='street'))
# The southern carriageway of Jinjiang Road lies just outside the northern
# download. Use the section from XX, excluding the part already paved there.
for g in sh.get_parts(GEOM[1030743549].difference(BORDERS['XX'])):
    if g.length>0:
        NORTH_ROADS.append(('LINK',1030743549,g,TAGS[1030743549]))
WEST=Approach(NORTH_ROADS)
SPAN=GEOM[382796826]
FOOTHILLS=GEOM[57009806].difference(BORDERS['YL'].buffer(.015))
ASCENT=GEOM[601741614]

# Local ties on the design exhibits. The eastern controls are the facades of
# the museum and Jiangwan. The dormitory phases straddle the arc of Yudai
# Road, not the entire parcel marked as a construction area in the open map.
from shapely.affinity import rotate as turn
WEN=turn(box(706,-371.95,815.5,-320.05),9.6,origin='centroid')
SMART=turn(box(28,-855.5,140,-791.5),-2.55,origin='centroid')
DORMS=(sh.Polygon([(-682,-550),(-617,-550),(-596,-586),(-558,-631),
                   (-500,-674),(-472,-688),(-471,-725),(-627,-725)]),
       GEOM[382863565].intersection(box(-605,-676,-391,-538)).buffer(-2,join_style=2))


def width(tag):
    # Two mapped one-way centrelines only four metres apart on the
    # entrance avenue. Wider single-carriageway streets are unchanged.
    if tag.get('name')=='求知路' and tag.get('oneway')=='yes':return 5.45
    if tag.get('name') in ('求知路','新民路','升华大道'):
        return 8.6
    return {'steps':2.6,'footway':3.1,'path':2.5,'residential':5.9,'service':4.6,
            'primary':9.7,'secondary':8.9,'tertiary':7.1,'pedestrian':4.2}.get(tag['highway'],5.3)


# Offsets above a nominal 35 m datum, not surveyed finished-floor heights.
# A level area is needed for each connected structure. Distinct lakes may
# have different levels. A one-metre offset places the boardwalks above water.
DATUM=35
PADS={chem.OWNER:chem.BASE-.60,peach.OWNER:peach.BASE,mine.OWNER:mine.BASE+mine.GROUND,
      382863581:-.33,382873097:-.06,382863583:-1.65,21214696:-1.48,
      **lunan.PADS,
      **xiao_grade.PADS,
      **northwest.PADS,
      381465638:0,381465656:0,
      983556518:0,1253865410:0,1253865411:0,17880215:0,1304083515:0,
      history.OWNER:history.BASE,1257104114:0,1257104115:0,
      289010341:4,382863602:12,1023634498:7.06,
      791601351:ylib.BASE,**dict.fromkeys(ylib.TOWERS,ylib.BASE),382877674:27,382877694:28}
# Approximate the local apron 25 cm below the first floor, before easing.
PADS.update({int(k):round(z-.25,2) for k,(_,z,_) in ENTRANCE['buildings'].items()})
# Banks are terrain levels. Free water is lower, see terraces.site.
YUDAI=(382863603,382863560,1026539904,382873102)
WATER_Z=-4.45
BANK_Z=-3.52
LEVELS={**dict.fromkeys(YUDAI,BANK_Z),
        382863580:-1,382863590:-1,153312635:7,218455262:14.6,402503736:31}
TRACK_LEVEL={'YL':25,'LN':lunan.FIELD}
LNGAMES=tuple(range(1554824314,1554824328))
LNCOURTS=sh.union_all([GEOM[i] for i in LNGAMES]).minimum_rotated_rectangle.buffer(2.72,join_style=2)
COURT_STREET=np.asarray(next(g for c,i,g,p in NORTH_ROADS if c=='LN' and i==153188828).coords)[::-1]
COURT_WEST=np.asarray(sorted(LNCOURTS.exterior.coords[:-1])[:2])


def court_edge(y):
    """Locations of road centre, west edge of pad and estimated road profile."""
    x=np.interp(y,COURT_STREET[:,1],COURT_STREET[:,0])
    p,q=COURT_WEST
    west=p[0]+(q[0]-p[0])*(y-p[1])/(q[1]-p[1])
    z=np.interp(y,lunan.NORTH,lunan.LEVEL)
    return x,west,z
BRIDGES=spans.plans(GEOM)
HILLSIDE=sh.Polygon([(73,-674),(127,-665),(167,-637),(195,-601),
                     (220,-650),(175,-717),(127,-716),(88,-700)])


class Ground:
    """A common elevation field in metres. Preserve slopes between terraces."""
    x0,y0,step=-2040,-960,4
    def __init__(self):
        src=json.loads((DATA/'elevation.json').read_bytes())
        X,Y=np.meshgrid(np.arange(self.x0,1081,4),np.arange(self.y0,2521,4))
        raw=map_coordinates(np.asarray(src['metres']),[(Y-src['y0'])/src['step'],
                            (X-src['x0'])/src['step']],order=3,mode='nearest')
        self.source=raw-DATUM
        # The former floodplain of the southern campus was regraded after
        # acquisition of the early radar data. Retain its lower-amplitude trend.
        gate_strength=self.survey_relief(self.source,X,Y,ENTRANCE,247)
        start=self.source.copy()
        xx=sh.intersects_xy(BORDERS['XX'].buffer(4),X,Y)
        start[xx]=np.clip(start[xx]*.69,-1.65,5.)
        xx_north,xx_north_weight=northwest.grade(X,Y,xx)
        start+=(xx_north-start)*xx_north_weight
        master=json.loads((DATA/'xiaoxiang.json').read_bytes())
        assert master['datum_m']==DATUM
        marks,sw=xiao_grade.restore(start,X,Y,xx,self.step,master)
        # The 5 x 5 low-quantile window erases the small hill at Qiyuan.
        # Blend back the original DSM inside the park, allowing roughly
        # 5 m for canopy returns. Neither the deduction nor the summit level
        # is a ground survey. Leave the main road and nearby dorms unchanged.
        q=src['qiyuan_surface']
        interior=sh.contains_xy(GEOM[532664593],X,Y)
        xq,yq=X[interior],Y[interior]
        raw=map_coordinates(np.asarray(q['metres']),[(yq-q['y0'])/q['step'],
                            (xq-q['x0'])/q['step']],order=3)
        weight=distance_transform_edt(interior)[interior]*self.step/38.
        start[interior]+=np.maximum(raw-DATUM-5-start[interior],0)*np.minimum(1.,weight)
        # Local datum tie is nominal. Keep a separate fading surface for the
        # 2023 engineering exhibit around the east shore of Yudai Lake.
        patch=json.loads((DATA/'waterfront.json').read_bytes())
        assert patch['datum_m']==DATUM
        coords=[(Y-patch['y0'])/patch['step'],(X-patch['x0'])/patch['step']]
        influence=map_coordinates(np.asarray(patch['blend']),coords,order=1)*xx
        local=map_coordinates(np.asarray(patch['metres']),coords,order=1)
        start+=(local-start)*influence
        # ATDOC I p.42, II p.41. North and south edge estimates are
        # interpolated between the published limits, before local grading.
        oldsite=sh.union_all(DORMS).convex_hull.buffer(4)
        mask=sh.intersects_xy(oldsite,X,Y)
        influence_sw=np.clip((distance_transform_edt(mask)-distance_transform_edt(~mask)+6)/6,0,1)
        lowland=.10+1.2*np.clip((Y+730)/198.,0,1)
        # Retain this broad fallback only where the pre-construction spot
        # survey gives out. The present excavations have unknown depths.
        lowland+=(start-lowland)*sw
        start+=(lowland-start)*influence_sw
        # ATWEN entrance and road spot labels. The tie to the local vertical
        # datum is approximate. Constrain only the area around the new building.
        for east,north,h in [(697,-315,-.4),(697,-370,-.20),(734,-396,-.19),
                             (763,-379,0),(833,-368,.20),(855,-300,.08),
                             (904,-365,.30),(885,-448,-.15),(866,-471,-.33)]:
            influence_spot=np.maximum(0,1-np.hypot(X-east,Y-north)/32)**2
            start+=(h-start)*influence_spot
        ln_strength=self.survey_relief(start,X,Y,json.loads((DATA/'lunan.json').read_bytes()),119)
        fixed=np.zeros_like(start,dtype=bool)
        pads=start.copy()
        def level(g,depth,value=None):
            if value is None:
                value=self.interpolate(start,g.centroid.x,g.centroid.y)
            x1,y1,x2,y2=g.bounds
            sl=np.s_[max(0,int((y1-self.y0-depth)/4)):int((y2-self.y0+depth)/4)+2,
                     max(0,int((x1-self.x0-depth)/4)):int((x2-self.x0+depth)/4)+2]
            hit=sh.intersects_xy(g.buffer(depth),X[sl],Y[sl])
            pads[sl][hit]=value
            fixed[sl][hit]=True
        for c,k,i,g,p in FEATURES:
            if k=='sport' and i not in LNGAMES and p.get('sport') not in ('running','soccer'):
                level(g,2)
            if (c=='XX' and 'building' in p) or (k=='building' and i not in OMITTED and i not in (1024565712,712603885)):
                level(g,3,PADS.get(i))
        level(LNCOURTS,3.2,TRACK_LEVEL['LN'])
        for c,(x,y,a,s) in TRACKS.items():
            level(LineString([(x+42*math.sin(a), y-42*math.cos(a)),
                              (x-42*math.sin(a), y+42*math.cos(a))]).buffer(49*s),3,TRACK_LEVEL[c])
        # Only the parking sheds form built mass. The access drive in the
        # middle of the depot rises gently to the west.
        yard=sh.intersects_xy(GEOM[712603885],X,Y)
        pads[yard]=12.6+(-X[yard]-940)*.066+(Y[yard]-1370)*.022
        fixed[yard]=True
        # Stadium and courts, the hall forecourt and cross-campus overpass.
        level(sh.Polygon(GEOM[17880215].exterior),10,0)
        level(sh.union_all([GEOM[382863552],GEOM[1029568860],
                           box(-837,193,-701,231)]),5,0)
        level(GEOM[1184141286].convex_hull,5,.10)
        level(box(-577,-28,-396,126),5,0)
        level(SPAN,23,0)
        level(box(902,-449,974,-302),6,1)
        # Colonnade between Shenghua 7 and 12. SQUAREV-02 places the
        # entrance above the flagstones, but the actual riser count is unknown.
        level(box(-564,357,-497,376),1,0)
        level(box(-488,361,-480,373),1,2)
        level(box(145,-886,211,-871),2,-2)
        level(WEN,1.5,.03)
        level(SMART,1.8,xiao_grade.SMART_GRADE)
        # Retain the broad slope across the two plots after smoothing.
        pads[mask]=lowland[mask]
        fixed[mask]=True
        # Courtyards, steps and the upper edge of the grass bank by D.
        for bounds,h in [
                ((-42,-569,177,-366),xiao_grade.TEACH),((-126,-610,-59,-520),PADS[1546451604]),
                ((281,-532,327,-463),PADS[272333087]),((606,-370,652,-318),0),
                ((759,-438,817,-402),0),((-871,771,-850,804),PADS[1029393708]),((-571,495,-515,558),4),
                ((-438,770,-348,797),PADS[382786877]),((-397,1019,-372,1043),12),
                ((-863,1112,-840,1142),PADS[1023634498]),((-943,1643,-892,1673),20),
                ((-1041,1810,-1001,1831),27),((-882,1831,-845,1857),28)]:
            level(box(*bounds),2,h)
        # The grass parterre sits between the raised flag terrace and the
        # foot of the library stairs. Photo YL3-08 shows no intervening crest.
        axis=GEOM[532664588].buffer(2).union(GEOM[791601352].buffer(1.8))
        pad=sh.intersects_xy(axis,X,Y)
        pads[pad]=np.clip(16.48+(Y[pad]-1544)*.036,16.48,20.)
        fixed[pad]=True
        # The paving at the two pool belvederes reaches a nearly level
        # balustrade in YL3-06. Avoid a low apron behind the water plane.
        a=math.atan2(10.56,71.94)
        u=(X+884.3)*math.cos(a)+(Y-1422.8)*math.sin(a)
        v=(Y-1422.8)*math.cos(a)-(X+884.3)*math.sin(a)
        plaza=(abs(u)<35.4)&(v>-36)&(v<124)
        # Keep the circular vehicular drive at the south edge unrestrained.
        plaza&=(v>=-11)|((u*u+v*v)<37.5**2)
        fixed[plaza]=True
        pads[plaza]=np.interp(v[plaza],[-37,-14,-4,83,89,110,125],
                             [11.22,13.53,14.6,14.6,15.08,16.23,16.53])
        level(GEOM[381902395],2.5,xiao_grade.TEACH)
        # The D-block event photos place the waterside path just above the bank.
        # Interpolate along the lawn between the fan-shaped facade and the river.
        river=GEOM[382863603]
        sl=sh.contains_xy(HILLSIDE,X,Y)
        p=sh.points(X[sl],Y[sl])
        a=sh.distance(p,GEOM[381902395])
        b=sh.distance(p,river)
        r=np.clip((a-4)/np.maximum(1,a+b-10),0,1)
        pads[sl]=xiao_grade.TEACH+(BANK_Z-xiao_grade.TEACH)*r*r*(3-2*r)
        fixed[sl]=True
        for i,g in {**NORTH_WATER,**{i:GEOM[i] for i in LEVELS}}.items():
            level(g,3.5,LEVELS.get(i))
        # Retain each distinct water table. The deck is a separate mesh.
        for span in BRIDGES:
            for p,h in span.lands:level(Point(p).buffer(6),0,h)
        # Keep surveyed trends visible between fixed, level foundations.
        ties=np.maximum.reduce([influence*.43,gate_strength*.62,xx_north_weight*.34,
                                marks*.47,sw*.60,ln_strength*.60])
        self.z=pads
        level(box(-1310,2034,-1281,2049),2,44)
        level(box(-1267,2111,-1231,2134),2,39)
        for _ in range(14):
            smooth=gaussian_filter(self.z,1.38)
            self.z=np.where(fixed,pads,smooth+(start-smooth)*ties)
        self.z=gaussian_filter(self.z,.89)
        self.smooth_roads(X,Y)
        self.library_edges=None
        xiao_grade.cut_grades(self.z,X,Y)
        spans.approaches(self.z,X,Y,BRIDGES)
        self.blend_grades(X,Y)
        spans.approaches(self.z,X,Y,BRIDGES)
        spans.substructure(self.z,X,Y,BRIDGES)
        # The smoothing pass can otherwise bring the uphill shoulder back
        # through the outer lanes. Restore the subgrade under the slab and
        # feather for five metres beyond the interpolation support.
        for c,(x,y,a,s) in TRACKS.items():
            axis=LineString([(x+41*s*math.sin(a),y-41*s*math.cos(a)),
                             (x-41*s*math.sin(a),y+41*s*math.cos(a))])
            bed=axis.buffer(47.5*s)
            if c=='LN':bed=bed.union(LNCOURTS)
            self.hardscape(X,Y,bed,TRACK_LEVEL[c])
        from interiors import arena_plan as halls
        self.hardscape(X,Y,halls.footprint(),PADS[halls.ANNEX])
        self.hardscape(X,Y,GEOM[1184141286].convex_hull,.10)
        self.hardscape(X,Y,sh.union_all([GEOM[382863552],GEOM[1029568860],
                         box(-837,191,-702,232),box(-822,190,-679,193),
                         box(-681,123,-658,128)]),0)
        peach.terrace(self.z,X,Y)
        history.terrace(self.z,X,Y)
        lunan.arrange(self.z,X,Y,NORTH_ROADS)
        WEST.grade(self.z,X,Y,ENTRIES)
        self.sport_approach(X,Y)
        # Remove sub-centimetre noise on ground floors without quantising slopes.
        self.z=np.where(np.abs(self.z-np.rint(self.z))<.015,np.rint(self.z),self.z)
        self.library_edges=ylib.profiles(self)

    def hardscape(self,X,Y,bed,h):
        region=sh.intersects_xy(bed.buffer(9),X,Y)
        r=sh.distance(bed,sh.points(X[region],Y[region]))
        t=np.clip((9-r)/5,0,1)
        self.z[region]+=(h-self.z[region])*t*t*(3-2*t)

    def sport_approach(self,X,Y):
        # West of the courts, the two lanes share a junction. Ease both
        # centre lines together while keeping the outer edge of the pad fixed.
        from scipy.spatial import cKDTree
        for _ in range(3):
            for c,i,line,_p in NORTH_ROADS:
                if c!='LN' or i not in (153194334,153188828,1029410059):continue
                d=np.linspace(0,line.length,math.ceil(line.length/1.35)+1)
                pts=sh.get_coordinates(sh.line_interpolate_point(line,d))
                z=self(*pts.T)
                slope=.065 if i!=1029410059 else .074
                # Raise local dips instead of lowering the foundations uphill.
                y=z.copy()
                for seq in (range(1,len(d)),range(len(d)-2,-1,-1)):
                    for j in seq:y[j]=max(y[j],y[j-seq.step]-slope*d[1])
                w=sh.intersects_xy(line.buffer(13),X,Y)
                q=np.c_[X[w],Y[w]]
                r,j=cKDTree(pts).query(q)
                amount=np.clip((13-r)/9,0,1)
                amount*=np.clip((sh.distance(LNCOURTS,sh.points(q))-2.5)/3.2,0,1)
                self.z[w]+=amount*amount*(3-2*amount)*(y[j]-z[j])

    @staticmethod
    def survey_relief(grid,X,Y,p,radius):
        """Tie the underlying height field to the registered terrain inserts.
        Fade the regional bias farther out than the individual observations."""
        assert p['datum_m']==DATUM
        coords=[(Y-p['y0'])/p['step'],(X-p['x0'])/p['step']]
        support=np.asarray(p['support'])
        strength=map_coordinates(support,coords,order=1)
        values=map_coordinates(np.asarray(p['metres'])*support,coords,order=1)
        values/=np.maximum(1.e-7,strength)
        # Spread just the regional bias of the DSM past the footprint, so
        # reverting to the source does not create a ring-shaped escarpment.
        known=strength>.44
        restrict=known*strength
        bias=gaussian_filter((values-grid)*restrict,6)/np.maximum(1.e-7,gaussian_filter(restrict,6))
        dist,idx=distance_transform_edt(~known,sampling=Ground.step,return_indices=True)
        bias=gaussian_filter(bias[tuple(idx)],6)
        fade=np.clip(1-dist/radius,0,1)
        grid+=bias*fade*fade*(3-2*fade)
        trust=np.clip(strength/.44,0,1)
        trust*=trust*(3-2*trust)
        grid+=(values-grid)*trust
        return strength

    def blend_grades(self,X,Y):
        """Fit continuous approach grades near the lower waterline.
        A bridge landing should not be depressed to meet the water itself."""
        from scipy.spatial import cKDTree
        lanes={i:g for c,i,g,p in NORTH_ROADS if c=='YL'}
        for i,cap,anchor in ((1023783421,.087,False),(221143494,.088,False),
                              (382885359,.063,False),(382885360,.063,False),
                              (382816117,.074,False),(382813620,.082,False),
                              (382983126,.07,False),(382884737,.099,True)):
            f=lanes[i] if i in lanes else GEOM[i]
            # Limit slopes along distance, retaining the rise to the west
            # landing of Zhizhi Bridge over a longer length of the promenade.
            d=np.linspace(0,f.length,math.ceil(f.length/1.25)+1)
            points=sh.get_coordinates(sh.line_interpolate_point(f,d))
            z=self(*points.T)
            low=z.copy()
            high=z.copy()
            dh=cap*d[1]
            for a in (range(1,len(d)),range(len(d)-2,-1,-1)):
                for k in a:
                    low[k]=min(low[k],low[k-a.step]+dh)
                    high[k]=max(high[k],high[k-a.step]-dh)
            target=(low+high)*.5
            if anchor:
                target=np.maximum(target,BRIDGES[0].start-(d[-1]-d)*cap)
            mask=(X>points[:,0].min()-18)&(X<points[:,0].max()+18)&(
                  Y>points[:,1].min()-18)&(Y<points[:,1].max()+18)
            q=np.column_stack((X[mask],Y[mask]))
            r,j=cKDTree(points).query(q)
            strength=np.clip((14-r)/10,0,1)
            wet=sh.distance(sh.points(q),GEOM[218455262 if i in lanes else 382863603])
            strength*=np.clip(wet/3.8,0,1)
            strength*=strength*(3-2*strength)
            self.z[mask]+=strength*(target[j]-z[j])
        self.z=gaussian_filter(self.z,.32)

    def smooth_roads(self,X,Y):
        """Ease short breaks caused by adjoining platforms. Keep steps and
        the overall gradient of the mountain. No claim of a measured grade."""
        roads=np.zeros_like(X,dtype=bool)
        protected=roads.copy()
        def paint(mask,g):
            if g.is_empty:return
            x1,y1,x2,y2=g.bounds
            s=np.s_[max(0,int((y1-self.y0)/4)):int((y2-self.y0)/4)+2,
                    max(0,int((x1-self.x0)/4)):int((x2-self.x0)/4)+2]
            mask[s]|=sh.intersects_xy(g,X[s],Y[s])
        for c,i,g,p in NORTH_ROADS:
            if c=='YL' and p['highway']!='steps':
                paint(roads,g.buffer(width(p)/2+.7))
        for g in NORTH_WATER.values():paint(protected,g.buffer(1))
        for e in ENTRIES:
            if e.code=='YL' and e.style not in ('tiered','depot'):paint(protected,e.shape.buffer(-.6))
        for g in [GEOM[791601351].buffer(5),box(-944,1645,-896,1671),
                  box(-1031,1816,-1001,1829),box(-882,1834,-850,1857)]:
            paint(protected,g)
        x,y,a,s=TRACKS['YL']
        paint(protected,LineString([(x+42*math.sin(a), y-42*math.cos(a)),
              (x-42*math.sin(a), y+42*math.cos(a))]).buffer(47*s))
        near=distance_transform_edt(~roads)*4
        far=distance_transform_edt(~protected)*4
        wt=np.clip(1-near/12,0,1)*np.clip(far/4,0,1)
        hit=np.hypot(*np.gradient(self.z,4))>.114
        dist=distance_transform_edt(~(hit&roads))*4
        wt*=np.clip(1-(dist-10)/32,0,1)*np.clip((Y-1190)/110,0,1)
        blend=gaussian_filter(self.z,6)*.68+self.source*.32
        self.z+=wt*(blend-self.z)
        # Preserve the gate threshold while easing its forecourt transition.
        gate=np.hypot(X+849,Y-1125)
        blend=gaussian_filter(self.z,4)
        blend-=self.interpolate(blend,-849,1125)-PADS[1023634498]
        self.z+=np.clip((87-gate)/57,0,1)*(blend-self.z)

    @classmethod
    def interpolate(cls,grid,x,y):
        u=(x-cls.x0)/cls.step
        v=(y-cls.y0)/cls.step
        if np.isscalar(u) and np.isscalar(v):
            i,j=int(u),int(v)
        else:
            i=np.asarray(u,dtype=int)
            j=np.asarray(v,dtype=int)
        a,b=u-i,v-j
        return ((grid[j,i]*(1-a)+grid[j,i+1]*a)*(1-b)+
                (grid[j+1,i]*(1-a)+grid[j+1,i+1]*a)*b)

    def __call__(self,x,y):
        height=self.interpolate(self.z,x,y)
        if self.library_edges is not None:
            height=ylib.grade(x,y,height,self.library_edges)
            height=peach.landing_grade(x,y,height)
            height=history.landing_grade(x,y,height)
            height=mine.grade(x,y,height)
            height=earth_site.grade(x,y,height)
        height=lunan.graded(x,y,height,court_edge)
        return lunan.eight.grade(x,y,height)

    def base(self,g):
        return round(float(self(g.centroid.x,g.centroid.y)),2)
