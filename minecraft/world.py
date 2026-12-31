"""Create 26.3 world data and optional player-triggered campus waypoints."""
import argparse
import gzip
import json
from pathlib import Path
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'demo'))
from anvil import nbt, long, num
from palette import TINT, SKY

VERSION = 5023
FOLDER = 'CSU-26.3-Teaching'
NAME = '中南大学 · 三校区｜潇湘教学楼 26.3'
SPAWN = 'GateA'
POINTS = {
    'teaching': 'GateA', 'teaching_lobby': 'TeachLobby', 'teaching_a': 'TeachRoom',
    'teaching_ab': 'TeachAB', 'teaching_b': 'TeachCourt', 'teaching_bc': 'TeachBC',
    'teaching_c': 'TeachSouthRoom', 'teaching_cd': 'TeachCD', 'teaching_hall': 'TeachHall',
    'teaching_d': 'TeachLecture', 'teaching_east': 'TeachEast', 'teaching_stage': 'TeachStage',
    'teaching_exit': 'TeachExit', 'zhizhi': 'Zhizhi',
    'xiaoxiang': 'PortalD', 'lunan': 'Third', 'yuelushan': 'Gate', 'caikuang': 'MineFront',
    'caikuang_218': 'Mine218', 'caikuang_stair': 'MineStair', 'class101': 'Class101',
    'caikuang_223': 'Mine223', 'caikuang_court': 'MineCourt', 'taohua_lounge': 'PeachLounge',
    'caikuang_hall': 'MineHall', 'huaxue': 'ChemOldHall', 'wushe': 'FiveClub',
    'bashe': 'EightClub', 'library': 'Library', 'bookhall': 'BookHall',
    'gym': 'Match', 'pool': 'Lengths', 'museum': 'Preface', 'geology': 'Fossil',
    'auditorium': 'Audience', 'bridge': 'Bridge', 'taohua': 'PeachHall',
    'dining': 'Meals', 'lecture': 'Roundtable',
}

def level(spawn):
    x,y,z,yaw,pitch=spawn
    return {'Data': {
        'version':19133, 'DataVersion':VERSION,
        'Version':{'Name':'26.3','Id':VERSION,'Series':'main','Snapshot':False},
        'version_history':[VERSION], 'LevelName':NAME, 'LastPlayed':long(int(time.time()*1000)),
        'spawn':{'dimension':'minecraft:overworld', 'pos':(11,struct.pack('>iiii',3,x,y,z)),
                 'yaw':(5,num('f',yaw)), 'pitch':(5,num('f',pitch))},
        'difficulty_settings':{'difficulty':'peaceful','locked':False,'hardcore':False},
        'Time':long(6000), 'GameType':1, 'initialized':True, 'allowCommands':True,
        'DataPacks':{'Enabled':['vanilla','file/csu'],
                     'Disabled':['minecart_improvements','redstone_experiments','trade_rebalance']},
    }}


def generation():
    flat={'type':'minecraft:flat','settings':{
        'biome':'minecraft:the_void','features':False,'lakes':False,
        'layers':[{'block':'minecraft:air','height':1}],'structure_overrides':[]}}
    dims={'minecraft:overworld':{'type':'minecraft:overworld','generator':flat}}
    for key,source in [('nether',{'type':'minecraft:multi_noise','preset':'minecraft:nether'}),
                       ('end',{'type':'minecraft:the_end'})]:
        dim='minecraft:the_'+key
        dims[dim]={'type':dim,'generator':{'type':'minecraft:noise','biome_source':source,
                                           'settings':'minecraft:'+key}}
    return {'seed':long(2026), 'generate_structures':False, 'bonus_chest':False, 'dimensions':dims}


def put(path,obj):
    with path.open('xb') as f:
        f.write(gzip.compress(nbt(obj),mtime=0))


def create(base,views):
    source=json.loads((base.parent/'manifest.json').read_bytes())
    assert source['source']==views['sha256']
    world=base/'world'
    assert (world/'dimensions/minecraft/overworld/region').is_dir()
    assert not (world/'level.dat').exists()
    data=world/'data/minecraft'
    data.mkdir(parents=True)
    rules=dict(advance_weather=False,advance_time=False,spawn_mobs=False,
               spawn_wandering_traders=False,respawn_radius=0,random_tick_speed=0,
               fire_spread_radius_around_player=0)
    for key,obj in {
        'game_rules':{'minecraft:'+k:v for k,v in rules.items()},
        'world_gen_settings':generation(),
        'world_clocks':{'minecraft:overworld':{'total_ticks':long(6000)},
                        'minecraft:the_end':{'total_ticks':long(6000)}},
        'weather':{'raining':False,'thundering':False,'rain_time':0,'thunder_time':0,
                   'clear_weather_time':120000}
    }.items():
        put(data/(key+'.dat'),{'DataVersion':VERSION,'data':obj})
    spots={}
    for line in (base/'spots.tsv').read_text().splitlines():
        key,*coords,_=line.split('\t')
        spots[key]=tuple(map(int,coords))
    pack=world/'datapacks/csu'
    fn=pack/'data/csu/function'
    fn.mkdir(parents=True)
    # Only override the void biome in this save.
    biome=pack/'data/minecraft/worldgen/biome/the_void.json'
    biome.parent.mkdir(parents=True)
    biome.write_text(json.dumps({
        'attributes':{'minecraft:visual/sky_color':SKY},
        'effects':TINT, 'temperature':.5, 'downfall':.5,
        'has_precipitation':False, 'carvers':[], 'features':[]
    },indent=2),encoding='ascii')
    (pack/'pack.mcmeta').write_text(json.dumps({'pack':{'description':'中南大学 · 潇湘教学楼版传送点与自然色',
        'min_format':121,'max_format':121}},ensure_ascii=False),encoding='utf8')
    guide=['# '+NAME,'','创造模式，双击空格飞行。按 T 输入下列命令可前往各处。传送点均在主世界。',
           '','存档自带 csu 数据包，提供传送命令和虚空生物群系的草色、树叶色、水色与天空色。保留数据包可维持配色。',
           '','## 从 A 座北门走到致知桥',
           '','1. 出生在潇湘校区综合教学楼北侧。进 A 座，在门厅左手上楼到三层，向东走到 A–B 连廊。木门可右键开关。',
           '2. 从 B 座三层庭院边走至采光井东侧，向南过 B–C 桁架连廊。沿 C 座外廊找楼梯，下至二层。',
           '3. 从 C 座二层南侧过桥进 D 座。沿楼梯下一层，东侧环廊通往扇形阶梯教室。回到中轴，向南经过出口和坡道到致知桥。',
           '','用 `/function csu:caikuang` 到岳麓山校区采矿楼北侧前坪。绕过雕像进北门，'
           '从门厅走折返楼梯上二层，沿东侧走廊可到 218 和 223 室。',
           '','楼铭、连廊斜撑、部分窗棂、屏幕图形和纪念球外缘使用展示实体。'
           '它们不阻挡行走，拆除附近方块后仍会保留。教室分隔、座位布置和楼梯位置含推定。',
           '','每米两格，默认角色在这张图里约相当于 0.9 米高。可飞高一至两格观察陈设。',
           '','| 位置 | 游戏内命令 | 坐标及朝向 |','|---|---|---|']
    for alias,key in POINTS.items():
        x,y,z,yaw,pitch=spots[key]
        target=f'{x+.5} {y} {z+.5} {yaw} {pitch}'
        (fn/(alias+'.mcfunction')).write_text(
            'execute in minecraft:overworld run teleport @s '+target+'\n', encoding='ascii')
        guide.append(f'| {views["street"][key][0]} | `/function csu:{alias}` | `/tp @s {target}` |')
    guide+=['','从三校区主场景转换。每米两格，X 向东，Z 向南，模型基准面对应 Y=16。'
            '校外山体相对高程超过 100 米的部分改为每米 0.6 格。'
            '空气超平坦主世界，校园和山地范围之外为虚空。请留意边缘。',
            '','建筑与室内均含估算。半米以内的细部、台阶和门洞会有取整误差。'
            '部分建筑只有外壳。独立参考场景不在地图上。',
            '','地图数据 © OpenStreetMap contributors · ODbL 1.0 https://www.openstreetmap.org/copyright',
            '','Terrain Tiles / Mapzen · SRTM and GMTED2010 courtesy of USGS · ETOPO1 NOAA',
            '','模型及来源 https://github.com/Jinrishishanqu/MC-campus-reconstruction']
    (world/'校园导览.md').write_text('\n'.join(guide)+'\n',encoding='utf8')
    put(world/'level.dat',level(spots[SPAWN]))
    print(NAME,spots[SPAWN],len(POINTS),'waypoints')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    args=parser.parse_args()
    create(args.output, json.loads((ROOT/'docs/assets/views.json').read_bytes()))
