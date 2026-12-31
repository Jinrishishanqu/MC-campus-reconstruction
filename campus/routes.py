"""Ground sections measured by vertical intersection with the exported GLB.

Polylines are inspection sections, not surveyed routes or wayfinding advice.
No part of this script rebuilds paths from an independent terrain surface.
"""
from dataclasses import dataclass
from pathlib import Path
import argparse
import json
import numpy as np
import shapely as sh
from shapely.geometry import LineString
from model import Model,enu
from layout import ASCENT,OUT,PIERS,NORTH_ROADS,GEOM,BRIDGES
from lunan import COURT,DORM,eight
from interiors import library_plan as lib, taohua_plan as peach, alumni_plan as centre
from interiors import mining_plan as mine
from layout import WEST
from west_road import PARK
import northwest
import earth_site
from grove import WALKS
from lunan_cycle import RIDE
from skybridge import PLAN
from crossings import TUBES
from fan import WINGS


@dataclass(frozen=True)
class Section:
    key:str
    name:str
    group:str
    caption:str
    labels:tuple
    path:object
    step:float=1.


SPANS={b.key:b for b in BRIDGES}


def bridge_section(b):
    trace=b.trace()
    if b.key=='Zhizhi':
        from interiors import fan_plan as plan
        x,y,_=list(plan.south_doors())[3]
        points=[(x,plan.RAMP_START),(x,plan.RAMP_END),(x,y),(x,y-.93),*list(trace.coords)[1:]]
        return Section(b.key,b.title+' · D 座南厅至对岸','XX',
            '从首层双廊沿厅内缓坡上行，出中间开间东侧门后转到桥轴。坡段和桥面弧度为推定。',
            ('南厅','坡顶','南门','桥头','桥中','桥尾','接坡'),LineString(points),.19)
    return Section(b.key,b.title,'XX','由一侧接坡经桥面至另一侧。两端高程沿道路衔接，桥面弧度推定。',
                   ('引道','桥头','桥中','桥尾','接坡'),trace,.19)


def south_lobby(e):
    return (e.get('parent_osm')=='way/381902395' and e.get('part')=='首层双廊、正厅与楼梯')


def sections():
    """Named anchors are distances on the specified line, not indices."""
    east=WINGS[0]
    a=31.0
    x,y=east.xy(a,east.r+1.75)
    lake=PIERS['LN']
    lanes={i:g for c,i,g,p in NORTH_ROADS if c=='YL'}
    frontage=next(g for c,i,g,p in NORTH_ROADS if i==1024565705 and g.distance(GEOM[peach.OWNER])<30)
    if peach.local(*frontage.coords[0])[0]>peach.local(*frontage.coords[-1])[0]:
        frontage=sh.reverse(frontage)
    stations=[(142,-662),(142,-676),(142,-694),(142,-714)]
    east_lane,west_lane=northwest.routes(GEOM)
    ln={i:g for c,i,g,p in NORTH_ROADS if c=='LN'}
    return [
        Section('MineYard','采矿楼 · 上坪至西北下庭院','YL','西侧四个有窗开间向下延伸。级数、庭院落差和步道接点按地形与校方影像拟合。',
            ('门廊西','上坪','梯脚','夹层北侧'),[mine.at(x,mine.STEP_Y)[:2] for x in (9.83,21.25,27.77,41.78)],.058),
        Section('MineGate','采矿楼 · 北前坪至门厅','YL','从纪念球雕像东侧南行，登三道浅阶后绕过门柱，回到北门中线。台阶进深和场地坡度推定。',
            ('纪念球东','阶下','北门入口'),[mine.at(x,y)[:2] for x,y in
            [(-3.641,-19.872),(-3.641,-14.12),(-3.641,-10.62),(0.,-10.62),(0.,-8.702)]],.047),
        Section('Yuxiu','毓秀楼至地球科学楼 · 东路','XX','毓秀楼场坪参考总图标高 35.50 米。地信楼东路按总图 36.20、36.90 和 37.80 米调整，东北角接原路。',
            ('毓秀楼东南','毓秀楼东北','冶金楼群','地球科学楼南','东路折角'),east_lane,.72),
        Section('Loop','地球科学楼至毓秀楼 · 西路','XX','经北门前场和总图半径 15.5 米的弧形转弯回到毓秀楼西北。设计坡度与现状可能有差异。',
            ('东路折角','地球科学楼西侧','金贵楼西侧','毓秀楼西北'),west_lane,.72),
        Section('EarthSlope','地信楼南路 · 金贵楼路口','XX','总图南路两段标注坡度均为 0.74%。中间路口较高。接到既有道路处平缓过渡。',
            ('西口','楼间路口','东口'),earth_site.cross(),.22),
        Section('EarthCourt','地球科学楼 · 院内高差','XX','总图南楼室内零点 37.15 米，北楼 37.75 米。院内两片绿地间铺装顺接两侧室外标高，步道坡形推定。',
            ('南楼前','横向步道','北楼前'),earth_site.yard(),.118),
        Section('Sideline','麓南 · 球场西南角梯道','LN','沿总图南北向梯道，从南侧上层路面下到场坪。台阶数按图示分格估计。',
            ('南侧路面','上阶','梯脚','场坪'),[COURT.xy(0,v) for v in (-3.18,0,COURT.length,22.45)],.076),
        Section('DormSteps','麓南 · 六舍至五舍','LN','沿宽梯中线检查上下平台。总图有宽度和进深，级数按相邻标高推定。',
            ('六舍前','梯顶','梯脚','五舍前'),[DORM.xy(1.4,v) for v in (-3.05,0,DORM.length,8.32)],.056),
        Section('WestRoad','麓南 · 清水路至一教前广场','LN','基建处记载约 400 米。由清水路东边线沿南侧上行至环岛。路缘、标线、坡度与两端接点均为推定。',
            ('清水路东侧','升华宿舍路口','三教西侧','分流岛','一教前环岛'),WEST.traces[0],.39),
        Section('WestReturn','麓南 · 一教前广场至清水路','LN','沿分流岛北侧返回，西段与南侧共用路面。两侧的坡度以邻近台地、接驳路段和高程底图拟合。',
            ('一教前环岛','分流岛','三教西侧','升华宿舍路口','清水路东侧'),sh.reverse(WEST.traces[1]),.39),
        Section('Pocket','麓南 · 三教西侧休闲口袋公园','LN','由路口向南，经三教西侧休闲区到达楼前。公园有校方记录，园路和休息区为推定。',
            ('北侧路口','树下小广场','休闲区东','三教西南','三教前'),PARK,.21),
        Section('CourtRoad','麓南 · 七食堂至半月湖南侧','LN','沿球场西路向北。中段参考两份工程附图，靠近半月湖的坡度为衔接推定。',
            ('七食堂南','六舍西','球场南','一教南路口','一教东北','环岛'),sh.reverse(ln[153188828]),.53),
        Section('SouthRoad','麓南 · 一教南侧东西路','LN','从综合楼向东，经过公共教学楼工地北沿。现状地形点与模型路心有平面偏差。',
            ('综合楼路口','工地北沿','庭院南侧','球场西路'),ln[153194334],.45),
        Section('EightRoad','麓南 · 八舍北侧横路','LN','总图 1C50 与标高 40.30、39.00 米约束前 55.58 米，保留与地图支路的接点。',('西端','东端'),eight.ROAD,.25),
        Section('EightParking','麓南 · 八舍北侧停车通道','LN','总图 5669，46.58 米标 2.8%，两端 40.30 与 39.00 米。保留两侧 54 处车位的分组缺口。',('高端','低端'),eight.RACK,.25),
        Section('DormRoad','麓南 · 八舍至五舍西路','LN','沿宿舍区南北向车道，检查由高处的平台降至五舍西侧的路段。',
            ('八舍北','升华宿舍','六舍西','五舍西','田径场南'),sh.reverse(ln[1183961760]),.48),
        Section('Hillside','情人坡 · D 座至柳岸','XX','取草坡纵向断面。末端是沿湖小径，水面标高另计。',
            ('D 座前','坡脚路','草坪','柳岸'),stations,.5),
        Section('Fan','D 座东翼 · 覆土与主坡','XX','自覆土坡顶穿过环路，下至柳岸。门口与挡墙会改变邻近断面。',
            ('覆土高点','环路','坡地','近岸'),[(x,y),east.xy(a,east.out(a)+3), (159,-690),(160,-712)],.35),
        *[bridge_section(b) for b in BRIDGES],
        Section('Bridge','清水路 · 两端踏步与拱顶','LINK','读取可走的桥面和踏步，避开上方棚顶。底图桥线只覆盖主跨。',
            ('潇湘侧','桥顶','麓南侧'),PLAN,.128),
        Section('Cycle','麓南 · 西门至升华公寓正门','LN','后勤部照片可见围墙内柏油骑行道、铺装和绿带。线位沿地图小路避让阳台，两端接点、宽度和坡度拟合。',
            ('西门路口','升华 32 栋','28 栋南侧','15 栋西侧','升华正门方向'),RIDE,.43),
        Section('Lotus','半月湖 · 曲桥至亭前','LN','桥面剖面体现桥板与水位差。桥位与尺寸由俯拍透视拟合。',
            ('西南岸','曲桥','六角亭'),lake,.43),
        Section('Qiuzhi','求知路 · 南门至校碑东侧','YL','单行道中心线。前段下凹后爬升，局部坡向按 2022 年附图校准。',
            ('分流处','低点','东西岔路','碑前'),lanes[601172632],.85),
        Section('CentreSteps','校史馆 · 从东侧广场到架空柱廊','XX','正面立字南北两侧分别入廊，按照片与广场高程拟合五级踏步。',
            ('广场','下级','中段','上级','柱廊'),[centre.at(x,7.78)[:2] for x in (40.63,38.47,36.45,34.51,31.47)],.068),
        Section('CentreRamp','素教 B 栋 · 低门厅到室外平台','XX','首层图示原坡道转折。入口与平台的相对标高据图，坡面中段为插值。',
            ('低门厅外','转入坡道','第一次折转','第二次折转','上平台'),
            [centre.at(x,y)[:2] for x,y in [(-12.04,-27.31),(-7.68,-27.31),(-2.23,-27.31),(.37,-28.38),(8.53,-28.38)]],.071),
        Section('PeachGrade','桃花路 · C 栋向东','YL','沿公寓南面的车道取样。为避开修缮图入口踏步局部移线，坡度为地形模型插值。',
            ('路西端','C 栋入口','B 栋西首','B 栋中段','东端弯道'),frontage,.46),
        Section('PeachSteps','桃花 C 栋 · 南门六级台阶','YL','入口分上下两组，平台接弧形踏步。总高差 0.85 米来自修缮图，按六级均分。',
            ('桃花路侧','下部直梯','中部平台','弧梯','门前'),
            [peach.at(1.12,y)[:2] for y in (-15.12,-9.706)],.048),
        Section('Xinmin','新民路 · 胜利村至观云池东','YL','从麓山南路向北沿道路取线。北端接近水池处为模型内插。',
            ('路口','东西岔路','转弯前','池东路口'),lanes[220084797],.9),
        Section('Avenue','岳麓山 · 牌楼至图书馆','YL','沿观云池东侧取地面样带。忽略行道树、花池与建筑，反映谷地坡向。',
            ('南门','南广场','池东岸','云麓园','馆前'),
            [(-845,1124),(-874,1384),(-842,1429),(-858,1517),(-891,1555),(-897,1614),(-909,1656)],1.55),
        Section('BookSteps','岳麓山图书馆 · 前坪至二层','YL','从车位间隙穿过前坪，取中段平台及两段主梯。级数依蓝图分格拟合，首层基准为估计。',
            ('前坪','梯脚','中段平台','门廊','二层大厅'),[lib.enu(.21,v,0)[:2] for v in (-51.6,-40,-33,-25,-20.32)],.075),
        Section('BookNorth','岳麓山图书馆 · 从二办一侧进馆','YL','北侧山坡与二楼入口相接，桥面和两道玻璃门按蓝图及北立面照片拟合。跨距与现时通行状态未核实。',
            ('二办前路','北坡','桥面','回廊','二层后厅'),[lib.enu(.08,v,0)[:2] for v in (57.46,48,37,26.4,16.36)],.08),
        Section('Grove','憩园 · 南坡至月云亭','YL','南侧曲折山路与广场铺地，局部石阶按地形示意。',
            ('南麓','山路','转角','月云亭'),[*WALKS[0],(-1294,2040),(-1302.4,2041.75)],.11),
        Section('Steps','云麓山庄 · 登山口至山林','YL','沿地图中向北延续的山径取样，仅表现校界附近的一段。',
            ('山庄后','石阶','山径上端'),ASCENT,.11),
        Section('HouhuNorth','后湖路 · 靳江路口至第一段下穿','LINK',
            '沿西侧车道接入低层路面，旧地形图只覆盖末端。北侧衔接为插值。',
            ('北侧路口','下坡','引道','盖板北端'),next(g for c,i,g,p in NORTH_ROADS if i==1030743550),.23),
        *[Section(key,t.name,'XX','纵剖仅取下层。后湖路参考地形点的沿程变化，玉带路按靳江路口双值标记及邻点推定。',
            ('北口','最低处','南口'),[(x+2.83,-s) for s,x in t.points],.614)
           for key,t in zip(('Cut','Crossing'),TUBES)]
    ]


def category(n,mat):
    e=n['extras']
    name=n['name']
    r=e['role']
    if south_lobby(e) and mat=='creamfloor':return 'lobby'
    if e.get('mine_steps') and mat=='stone':return 'mine'
    if e.get('museum_entry') and mat in ('plaza','bmarble','paver'):return 'museum'
    if e.get('peach_entry') and mat in ('paver','creamfloor'):return 'peach'
    if e.get('library_entry') and mat in ('stone','ylbase','ylfloor','yljoint'):return 'library'
    if e.get('field_steps') and r=='detail' and mat in ('stone','paver','ivory'):return 'external_stairs'
    if r=='pitch' and 'family' not in e:return 'sport'
    if r in ('ground','land') and mat not in ('soil','hedge','metal','wall','lane','water'):return 'site'
    if r=='underpass' and mat=='road':return 'cut'
    if r=='underpass' and mat=='base':return 'soffit'
    if e.get('skybridge') and '主梁' in name and mat in ('stone','paver'):return 'qingshui'
    if '桥面、栏板' in name and mat in ('paver','road'):return 'deck'
    if '半月湖' in name and '折桥' in name and mat=='paver':return 'pier'
    if '登山口与青石步道' in name:return 'steps'
    if '憩园与月云亭' in name and mat=='paver':return 'garden'
    if e.get('parent_osm')=='way/381902395' and mat=='field':return 'terrace'
    return ''


class Surface:
    def __init__(self,glb):
        pieces=[]
        tags=[]
        paving=[]
        for i,node in enumerate(glb.nodes):
            e=node['extras']
            if e['role'] not in ('ground','land','detail','underpass','fitting','pitch') and not (
                    e.get('library_entry') or e.get('peach_entry') or e.get('museum_entry') or south_lobby(e)):continue
            if node['extras']['role']=='pitch' and 'family' in node['extras']:continue
            for part in glb.parts(i):
                tag=category(node,part.material)
                if not tag:continue
                p=enu(glb.world(i,part))[part.indices]
                pieces.append(p)
                tags.extend([tag]*len(p))
                paving.extend([part.material in ('road','plaza','paver','cycleedge')]*len(p))
        t=np.concatenate(pieces)
        u=t[:,1]-t[:,0]
        v=t[:,2]-t[:,0]
        self.det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        good=abs(self.det)>1e-8
        self.det=self.det[good]
        self.tag=np.array(tags)[good]
        self.paving=np.asarray(paving,dtype=bool)[good]
        self.o=t[good,0]
        self.u,self.v=u[good],v[good]
        corners=t[good,:,:2]
        self.tree=sh.STRtree(sh.box(*(corners.min(axis=1)-.0005).T,*(corners.max(axis=1)+.0005).T))

    def query(self,xy,groups,paved=False):
        idx,f=self.tree.query(sh.points(xy))
        ok=np.isin(self.tag[f],groups)
        if paved:ok &= self.paving[f]
        idx,f=idx[ok],f[ok]
        dx,dy=(xy[idx]-self.o[f,:2]).T
        a=(dx*self.v[f,1]-dy*self.v[f,0])/self.det[f]
        b=(dy*self.u[f,0]-dx*self.u[f,1])/self.det[f]
        good=(a>=-1.e-4)&(b>=-1.e-4)&(a+b<=1.0001)
        heights=self.o[f,2]+a*self.u[f,2]+b*self.v[f,2]
        z=np.full(len(xy),-np.inf)
        np.maximum.at(z,idx[good],heights[good])
        return z


def measure(surface,sec):
    line=sec.path if isinstance(sec.path,LineString) else LineString(sec.path)
    d=np.linspace(.008,line.length-.008,int(np.ceil(line.length/sec.step))+1)
    xy=sh.get_coordinates(sh.line_interpolate_point(line,d))
    targets={'BookNorth':['site','library'],'BookSteps':['site','library'],'DormSteps':['site','external_stairs'],'Cut':['cut'],'Crossing':['cut'],'Lotus':['pier'],'Bridge':['qingshui','deck'],'Sideline':['site','sport'],
             'Steps':['site','steps'],'Grove':['site','garden'],'Fan':['site','terrace']}
    if sec.key in ('CentreSteps','CentreRamp'):targets[sec.key]=['site','museum']
    if sec.key in ('MineYard','MineGate'):targets[sec.key]=['site','mine']
    if sec.key=='PeachSteps':targets[sec.key]=['site','peach']
    if sec.key in SPANS:targets[sec.key]=['site','deck']
    if sec.key=='Zhizhi':targets[sec.key].append('lobby')
    h=surface.query(xy,targets.get(sec.key,['site']))
    if sec.key=='HouhuNorth':
        lower=surface.query(xy,['cut'])
        h=np.where(np.isfinite(lower),lower,h)
    valid=np.isfinite(h)
    if not valid.all():
        missing=np.where(~valid)[0]
        raise ValueError((sec.key,len(missing),np.round(xy[missing[:5]],2).tolist()))
    n=len(h)
    marks=np.linspace(0,n-1,len(sec.labels)).round().astype(int)
    if sec.key=='Zhizhi':
        start=line.length-9.-SPANS[sec.key].axis.length
        marks[1:-1]=[int(np.argmin(abs(d-v))) for v in (
            line.project(sh.Point(line.coords[1])),line.project(sh.Point(line.coords[2])),
            start,start+SPANS[sec.key].axis.length/2,line.length-9.)]
    elif sec.key in SPANS:
        marks[1:4]=[int(np.argmin(abs(d-v))) for v in (9.,line.length/2,line.length-9.)]
    if sec.key in ('Yuxiu','Loop'):
        picks=[(-826,503),(-833,598),(-844,716)] if sec.key=='Yuxiu' else [(-961,785),(-943,653)]
        marks[1:-1]=[int(np.argmin(np.hypot(xy[:,0]-x,xy[:,1]-y))) for x,y in picks]
    if sec.key in ('Cut','Crossing'):marks[1]=np.argmin(h)
    if sec.key=='Bridge':marks[1]=np.argmax(h)
    if sec.key=='MineYard':
        marks[1:3]=[np.argmin(abs(d-t)) for t in (11.42,17.94)]
    if sec.key=='MineGate':marks[1]=np.argmin(abs(d-5.752))
    if sec.key=='Qiuzhi':marks[1:3]=[np.argmin(h),np.argmin(abs(xy[:,1]-1251))]
    if sec.key in ('PeachGrade','PeachSteps'):
        x,y=peach.local(*xy.T)
        values,axis=([0,35,73],x) if sec.key=='PeachGrade' else ([-13.856,-13.246,-12.544],y)
        marks[1:4]=[np.argmin(abs(axis-v)) for v in values]
    if sec.key=='Xinmin':marks[1:3]=[np.argmin(abs(xy[:,1]-1265)),np.argmin(abs(xy[:,1]-1352))]
    if sec.key=='Avenue':marks[1:4]=[int(np.argmin(np.hypot(xy[:,0]-x,xy[:,1]-y))) for x,y in
                                    [(-874,1384),(-850,1470),(-891,1555)]]
    if sec.key in ('BookSteps','BookNorth','CentreSteps','CentreRamp'):
        marks[1:-1]=[int(np.argmin(abs(d-line.project(sh.Point(p))))) for p in line.coords[1:-1]]
    if sec.key=='Fan':marks[1]=np.argmin(np.abs(xy[:,1]-line.coords[1][1]))
    if sec.key in ('Sideline','DormSteps'):
        marks[1:3]=[int(np.argmin(np.hypot(xy[:,0]-x,xy[:,1]-y))) for x,y in line.coords[1:3]]
        marks[2]+=int(np.ceil(.225/sec.step))
    if sec.key in ('WestRoad','WestReturn'):
        xs=[-684.4,-565.85,-466]
        if sec.key=='WestReturn':xs.reverse()
        marks[1:4]=[np.argmin(abs(xy[:,0]-x)) for x in xs]
    if sec.key=='Cycle':marks[1:4]=[np.argmin(abs(xy[:,1]-y)) for y in (702,607,508)]
    if sec.key=='Pocket':
        marks[1:4]=[np.argmin(np.hypot(xy[:,0]-x,xy[:,1]-y)) for x,y in
                    [(-565.85,762),(-566,740),(-564,714)]]
    if sec.key in ('CourtRoad','DormRoad','SouthRoad'):
        axis,picks={'CourtRoad':(1,[593,651.62,698,777]),'DormRoad':(1,[554,601,638]),
                    'SouthRoad':(0,[-409,-382])}[sec.key]
        marks[1:-1]=[int(np.argmin(abs(xy[:,axis]-v))) for v in picks]
    if sec.key=='Hillside':marks[1:3]=np.rint([14/sec.step,32/sec.step]).astype(int)
    return dict(key=sec.key,title=sec.name,campus=sec.group,note=sec.caption,
        length_m=round(line.length,2),low_m=round(h.min(),3),high_m=round(h.max(),3),
        change_m=round(h[-1]-h[0],3),max_jump_m=round(np.max(abs(np.diff(h))),3),
        labels=[dict(label=k,sample=int(i)) for k,i in zip(sec.labels,marks)],
        # Each row is chainage, east, north, relative elevation.
        points=np.column_stack((d,xy,h)).round(3).tolist())


def write(folder,model=None):
    if model is None:model=Model(folder/'CSU.glb')
    surface=Surface(model)
    items=[]
    for sec in sections():
        item=measure(surface,sec)
        items.append(item)
        print(sec.key,len(item['points']),[(j['label'],item['points'][j['sample']][-1]) for j in item['labels']],
              'jump',item['max_jump_m'])
    data=dict(source_sha256=model.digest,columns=['distance_m','east_m','north_m','height_m'],profiles=items)
    (folder/'routes.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    return data


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=OUT)
    write(p.parse_args().out)
