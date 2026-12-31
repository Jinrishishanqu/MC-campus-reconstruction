"""Create an offline record of one release, with optional Blender comparisons."""
import argparse
from base64 import b64encode
import csv
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from PIL import Image

from world import ROOT, NAME, POINTS, SPAWN, FOLDER, VERSION
sys.path.insert(0, str(ROOT/'campus'))
from interiors import mining_plan as mine

A = {
    'GateA': ('A 座北门', '出生在潇湘综合教学楼北面。向南看门头和入口雨棚，进门后从左侧楼梯上三层。'),
    'Teaching': ('北楼立面', '从更远处看入口、窗格与挑檐。建筑开间按立面照片和已有轮廓拟合。'),
    'TeachLobby': ('北门过厅', '从门外进入两组折返梯之间。木饰面上有楼层索引，正前方是通向南侧的出口。'),
    'TeachStair': ('双跑楼梯', '每层分两跑，中间平台可以转身。扶手随踏步抬升，楼层吊牌位于梯口上方。'),
    'TeachRoom': ('多媒体教室', '从后排看图表、黑板与讲台。桌板、桌腿、座面和直立椅背分开构造，中央留出过道。'),
    'TeachAisle': ('三层走廊', '两侧教室保留前后门。向东经过教室，沿 B 座连廊吊牌转向南。'),
    'TeachAB': ('A–B 连廊', '这是三层东侧连廊。两端位置分别贴合所在楼层，可以看见立柱、斜撑和三道水平扶手。'),
}
B = {
    'TeachCourt': ('东庭院北廊', 'B 座围绕两处露天庭院展开。玻璃护栏在通向对面的短桥处断开。'),
    'TeachWalk': ('庭院短桥', '这条短桥横穿东庭。庭院位置据分区图拟合，局部横梁与桥的高度尚待核实。'),
    'TeachBoard': ('东翼教室', '对照四幅滑轨黑板、粉笔托、讲桌和浅色座椅，幕面在这个房间处于收起状态。'),
    'TeachWell': ('采光中庭', 'B 座过厅的采光井从一层通至屋面。每层板边分别安装玻璃、立柱和压顶。'),
    'TeachBC': ('B–C 连廊', '从 B 座三层向南。沿长桥向 C 座走，实心桥面和玻璃窗格负责支承与碰撞。'),
    'Truss': ('桁架与支座', '从外面看双桥之间的距离和桥下空间。支座按已有桥下照片拟合。'),
}
C = {
    'TeachSouth': ('C 座北廊', '沿东西向外廊看桥头、教室和庭院。前往 D 座需要下到二层。'),
    'TeachSouthRoom': ('朝南教室', '这一间放下了投影幕。两侧保留黑板，蓝绿色靠背与木桌面帮助识别座席朝向。'),
    'TeachCD': ('C–D 连廊', '由 C 座二层跨庭院，进入 D 座北厅。注意桥头指向两边的双面吊牌。'),
}
D = {
    'TeachHall': ('D 座北厅', '从桥头看两跑楼梯、挑空和楼铭。下楼后进入一层双廊，去两翼阶梯教室。'),
    'TeachArcade': ('东通廊', '中轴三间阶梯教室与两条纵廊平行。经过侧面玻璃幕墙的开口可以转入东翼。'),
    'TeachLecture': ('中轴阶梯教室', '从后排看放映幕、讲台和两侧门。各排逐级抬升，折合方块后相邻几排有时共用一级。'),
    'TeachRadial': ('东内院连桥', '从 D 座二层横穿内庭，沿桥看弧形教室与侧廊。桥的朝向随放射轴变化。'),
    'TeachEast': ('东扇阶梯教室', '每一排按所在圆弧的半径排座。方块版按可用空间安装翻板座与连排桌，保留中间过道。'),
    'TeachWest': ('西扇阶梯教室', '从西翼看收起幕面的黑板。扇形隔墙、投影和吸声板按可用空间布置。'),
    'TeachStage': ('讲台回望', '从东扇讲台向上看阶梯、桌面和后窗。排数和座位数只描述模型。'),
    'TeachExit': ('南厅出口', '由教学楼向南走。缓坡跨过约 0.53 米的拟合高差，经双扇门走上致知桥。'),
    'Zhizhi': ('致知桥', '从桥上朝北回望 D 座。桥两端和南门的铺装标高已经接在一起。'),
}
LANDMARKS = {
    'Gate': ('岳麓山牌楼', '从正面看楹柱与校名。四个字的轮廓取自源模型，门洞保留原有净空。'),
    'Stele': ('求知路校碑', '潇湘校区校碑。对比同一字形在石材墙面上的比例、字距和朝向。'),
    'Second': ('麓南二教', '入口的第二教学楼题字与两翼开窗。台阶和首层入口的高差按已有地形拟合。'),
    'BookDoors': ('图书馆北门', '沿北侧道路从二层进入门厅。门框、吊顶与楼板分开转换。'),
    'SouthGate': ('潇湘南门', '从丰顺路朝北看南门、校名墙和进校道路。相机在校园地形外侧，近处可见虚空边界。'),
    'Entrance': ('民主楼门廊', '正对自动化学院门廊，核对民主楼的竖匾与下方横匾。'),
    'PeachGate': ('桃花公寓 C 栋', '从桃花路看入口、玻璃竖带和弧窗。继续到三层可看公共活动室。'),
}
MINING = {
    'MineFront': ('北门前坪', '从北侧朝南看，楼铭在左，雕像立在门外。对照球面凹槽、三拱窗和门廊收边。'),
    'MineApproach': ('东侧近景', '看柱脚、题石与三道浅阶的衔接。游戏中相邻浅阶可能共用一级半砖。'),
    'MineCourt': ('西侧下院', '西侧四个开间向下延伸。前坪与下院两个落点相差 7 格，绝对高程仍为拟合。'),
    'MineRoof': ('屋顶与山花', '中央闷顶高出两翼。观察三扇拱窗与屋脊的关系。此处是空中相机，没有地面落点。'),
    'MineEntry': ('北门内侧', '绕过雕像进楼，门的两半可以分开操作。开门后可从门厅绕过雕屏。'),
    'MineHall': ('一层门厅', '沿侧墙核对梁、门洞和地面。地板上方保留行走空间。'),
    'MineStair': ('二号主梯', '沿折返梯经过半层平台，到达二层梯口。行走检查区分踏面方向与整格高差。'),
    'Mine218': ('二层 218', '从二层走廊进入会议室，观察钢窗、桌面和屏幕。房间位置与家具按现有资料拟合。'),
    'Mine223': ('二层 223', '会议室入口已留出可通行的门洞。模拟封堵两处门口后，走廊到室内的路线按预期中断。'),
    'MineLab': ('夹层实验室', '西侧下院旁的局部夹层。层高与教学陈设仍待核对。'),
    'PeachLounge': ('桃花 C 活动室', '另一处室内样本。由三层门厅前往弧窗活动室，沿途检查墙厚、门扇和座椅间距。'),
}
CHAPTERS = {
    'A 座北楼': A, 'B 座庭院': B, 'C 座南廊': C, 'D 座讲堂': D,
    '三校区地标': LANDMARKS, '采矿楼与公寓': MINING,
}
CAMERAS = {k:scene for group in CHAPTERS.values() for k,scene in group.items()}
GROUPS = {k:name for name,group in CHAPTERS.items() for k in group}
CLOSEUPS = {'MineOrb': '纪念球与石座', 'MineSign': '楼铭', 'MineCrown': '扇形拱窗',
            'MineWindow': '钢窗分格', 'Mining': '采矿楼全貌'}
CAMPUSES = {'XX': '潇湘', 'LN': '麓南', 'YL': '岳麓山', 'LINK': '校区间'}


def table(base, name, header=True):
    with (base/(name+'.tsv')).open(encoding='utf8', newline='') as f:
        return list((csv.DictReader if header else csv.reader)(f, delimiter='\t'))


def digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def require(condition, problem):
    if not condition:
        raise ValueError(problem)


def command(spot):
    x, y, z, yaw, pitch = spot
    return f'/tp @s {x+.5} {y} {z+.5} {yaw} {pitch}'


def zip_summary(base, spots):
    archive = base/(FOLDER+'.zip')
    with ZipFile(archive) as z:
        names = z.namelist()
        require(FOLDER+'/level.dat' in names and len(names) == len(set(names)), 'Wrong world archive')
        functions = {n for n in names if n.endswith('.mcfunction')}
        for alias, key in POINTS.items():
            name = f'{FOLDER}/datapacks/csu/data/csu/function/{alias}.mcfunction'
            functions.remove(name)
            expected = 'execute in minecraft:overworld run teleport '+command(spots[key])[4:]
            require(z.read(name).decode('ascii').strip() == expected, 'Waypoint mismatch '+key)
        require(not functions, 'Unexpected functions')
        require(z.read(FOLDER+'/校园导览.md') == (base/'校园导览.md').read_bytes(), 'Guide mismatch')
    return dict(name=archive.name, sha256=digest(archive), bytes=archive.stat().st_size,
                files=len(names), regions=sum('/region/' in n for n in names),
                entityRegions=sum('/entities/' in n for n in names), waypoints=len(POINTS))


def sketch(base, spots):
    # X to the right, increasing Z downwards. Use cell centres in the save,
    # real eastings and northings for the original plan, at 4 SVG units/cell.
    def pos(x, z):
        return [round((x+2286)*4, 2), round((z+2884)*4, 2)]

    def cell(x, z):
        return pos(int(x)+.5, int(z)+.5)

    def polygon(shape):
        return [pos(2*x, -2*n) for x, n in mine.world(shape).exterior.coords]

    paths, endpoints = {}, {}
    routes = table(base, 'itinerary')
    for row in table(base, 'footsteps'):
        key = row['from'], row['to']
        pt = [int(row[k]) for k in ('x','y','z')]
        trail = paths.setdefault(key, [])
        require(len(trail) == int(row['index']) and not int(row['full_riser']), key)
        if trail:
            x, y, z = trail[-1]
            require(abs(x-pt[0])+abs(z-pt[2]) == 1 and abs(y-pt[1]) <= 1, key)
        trail.append(pt)
    layers = []
    for row in routes:
        a, b = row['from'], row['to']
        trail = paths.pop((a,b))
        require(len(trail) == int(row['steps'])+1 and row['full_risers'] == '0', (a,b))
        for key, point in ((a,trail[0]), (b,trail[-1])):
            require(endpoints.setdefault(key, point) == point, key)
            if key in spots:
                require(spots[key][:3] == point, 'Moved route endpoint '+key)
        if a.startswith('Mine'):
            layers.append(dict(start=a, end=b, floor=2 if a in ('MineUpper','MineCorridor') else 1,
                               points=[cell(x,z) for x,_,z in trail]))
    require(not paths and set(('MineFront','MineEntry','Mine218','Mine223','PeachLounge')) <= endpoints.keys(),
            'Missing itinerary')
    portal, = [r for r in table(base,'portals',False) if r[0] == 'MinePortal']
    gold = [(int(r['x']),int(r['z'])) for r in table(base,'north') if r['detail'] == 'core']
    x, n, _ = mine.at(*mine.MONUMENT)
    require(all(abs(i+.5-2*x) < 1 and abs(k+.5+2*n) < 1 for i,k in gold) and
            spots['MineFront'][2] < min(k for i,k in gold) and
            max(k for i,k in gold) < int(portal[5]) < -2*mine.ORIGIN[1], 'North / south mismatch')
    require(portal[6:8] == ['2','2'], 'Expected a south-facing pair when walking in')
    markers = {k:cell(v[0],v[2]) for k,v in spots.items() if k in CAMERAS and k.startswith('Mine')}
    markers['MineUpper'] = cell(endpoints['MineUpper'][0],endpoints['MineUpper'][2])
    markers.update(orb=pos(2*x,-2*n), door=pos(int(portal[3]),int(portal[5])+.5))
    return dict(outline=polygon(mine.MAIN), low=polygon(mine.CELLAR), porch=polygon(mine.FOOT),
                court=polygon(mine.APRON), stair=polygon(mine.STAIR_C), paths=layers, marks=markers,
                entranceZ=int(portal[5]), goldZ=sorted({k for i,k in gold}), sections=sections(base, spots))


def sections(base, spots):
    """Keep game-cell coordinates, including doors. Clip off neighbouring buildings in the SVG."""
    result = {}
    for row in table(base, 'slices'):
        level = row['level']
        y = int(row['y'])
        require(y == spots[{'1':'MineEntry','2':'MineCorridor'}[level]][1]+1, 'Wrong section height')
        section = result.setdefault(level, dict(y=y, x=int(row['x']), z=int(row['z']), rows=[]))
        require(section['x'] == int(row['x']) and section['z']+len(section['rows']) == int(row['z'])
                and len(row['cells']) == 225 and set(row['cells']) <= set('.#SGD'), 'Invalid section row')
        section['rows'].append(row['cells'])
    require(set(result) == {'1','2'} and all(len(s['rows']) == 107 for s in result.values()), 'Sections missing')
    s = result['1']
    for r in table(base,'portals',False):
        if r[0] == 'MinePortal':
            i, j = int(r[3])-s['x'], int(r[5])-s['z']
            require(s['rows'][j][i-1:i+1] == 'DD', 'North door not visible in section')
    return result


def crossings(base):
    rows = table(base,'clearance')
    names = ('from','to','index')
    require([[r[k] for k in names] for r in rows] ==
            [[r[k] for k in names] for r in table(base,'footsteps') if int(r['index'])], 'Step sequence')
    rise = max(float(r['max_step']) for r in rows)
    headroom = min(float(r['clear_height_capped']) for r in rows)
    require(rise <= .6 and headroom >= 1.8, 'Collision at step')
    doors = sorted({r['to'] for r in rows if int(r['closed_blocks'])})
    stairs = sorted({r['to'] for r in rows if int(r['solid_riser'])})
    require({'MineEntry','Mine218','Mine223','PeachLounge'} <= set(doors), 'Closed door counterexample')
    require({'MineLanding','MineUpper'} <= set(stairs), 'Stair counterexample')
    return dict(count=len(rows), intervals=sum(int(r['intervals']) for r in rows), maxStep=rise,
                minHeadroom=headroom, changes=sum(float(r['max_step'])>0 for r in rows),
                doorCounterexamples=doors, stairCounterexamples=stairs)


def summary(base, views, spots):
    manifest = json.loads((base/'manifest.json').read_bytes())
    require(manifest['source'] == views['sha256'], 'World and source preview differ')
    details = {k:int(v) for k,v in table(base,'details',False)}
    header, *blocks = table(base,'blocks',False)
    chunks, regions, count = map(int, re.match(r'(\d+) chunks, (\d+) regions, (\d+) non-air', header[0]).groups())
    archive = zip_summary(base, spots)
    require(sum(int(v) for k,v in blocks) == count and archive['regions'] == regions, 'Block totals')
    states = table(base,'states',False)
    require(sum(int(v) for k,v in states) == count, 'Block state totals')
    routes = {r['key']:r for r in views['routes']}
    roads = []
    for r in table(base, 'profiles'):
        key = r['route']
        source = routes[key]
        roads.append(dict(key=key, name=source['title'], campus=CAMPUSES[source['campus']],
                          samples=int(r['samples']), exact=int(r['exact']), near=int(r['near']),
                          steps=int(r['path_steps']), risers=int(r['path_risers'])))
    rooms = [r for r in table(base, 'rooms') if int(r['steps'])]
    legs = table(base,'itinerary')
    probes = [r for r in legs if r['door_test'] == 'blocked_as_expected']
    require({r['to'] for r in probes} == {'MineEntry','Mine223','PeachLounge'}, 'Door closure tests')
    issues = []
    for r in rooms:
        require(int(r['steps']) > 0, 'Inaccessible '+r['to'])
        if int(r['full_risers']):
            issues.append(dict(name=views['street'][r['to']][0], point=r['to'],
                               risers=int(r['full_risers']), command=command(spots[r['to']])))
    return dict(version=views['version'], source=manifest['source'], world=NAME, dataVersion=VERSION,
                spawn=spots[SPAWN], chunks=chunks, blocks=count, states=len(states), archive=archive,
                doors=details['door_checked']+details['passage_checked'], desks=details['desk_checked'],
                chairs=details['chair_checked'], displays=details['displays'], windows=details['window_soil_half'],
                rooms=len(rooms), noJump=len(rooms)-len(issues), issues=issues,
                legs=len(legs), blocked=len(probes), steps=len(table(base, 'footsteps')),
                roads=roads, sketch=sketch(base,spots), crossings=crossings(base))


def png(path, records, match=False):
    data = path.read_bytes()
    with Image.open(path) as im:
        if match:
            require(abs(im.width/im.height-5/3) < .002, 'Frame aspect '+path.name)
        records[path.name] = dict(sha256=sha256(data).hexdigest(), width=im.width, height=im.height)
        im.verify()
    return 'data:image/png;base64,'+b64encode(data).decode('ascii')


def find_renders(folder, source):
    # A GLB extracted from Pages, or a partial local render, is sufficient
    # for a world and the audit JSON. Only attach a complete matching set.
    renders = folder/'renders'
    verified = folder/'verification.json'
    if (verified.is_file() and json.loads(verified.read_bytes()).get('sha256') == source
            and all((renders/('Walk'+k+'.png')).is_file() for k in CAMERAS)):
        return renders
    print('No complete set of matching source views. Writing the audit without the comparison page.')
    return None


def publish(base, renders=None):
    views = json.loads((ROOT/'docs/assets/views.json').read_bytes())
    spots = {k:list(map(int,xyz)) for k,*xyz,_ in table(base,'spots',False)}
    report = summary(base, views, spots)
    from class_atlas import build
    atlas, report['classrooms'] = build(base,spots,table)
    report['signs']=len(table(base,'signs'))
    # A small optional data set for the GLB viewer, keyed by model bay.
    # Coordinates come from tested world paths and are never extrapolated.
    game=dict(source=report['source'],world=report['world'],archive=report['archive']['sha256'],
              commands={f"Teach{p['layer']}-{p['bay']:02}":p['command'] for p in atlas['rooms']})
    require(len(game['commands'])==len(atlas['rooms']), 'Duplicate classroom')
    (base/'教室定位.json').write_text(json.dumps(game,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if renders is not None:
        require(json.loads((renders.parent/'verification.json').read_bytes())['sha256'] == report['source'],
                'Blender renders and world differ')
        files = report['images'] = {}
        scenes = []
        aliases = {key:'/function csu:'+alias for alias,key in POINTS.items()}
        for key,(title,caption) in CAMERAS.items():
            eye = base/'previews'/(key+'.png')
            scenes.append(dict(key=key, group=GROUPS[key], title=title, caption=caption, spot=spots.get(key),
                               command=aliases.get(key) or (command(spots[key]) if key in spots else ''),
                               source=png(renders/('Walk'+key+'.png'), files, True),
                               blocks=png(base/'previews'/('Model'+key+'.png'), files, True),
                               player=png(eye, files) if eye.is_file() else None))
        detail = [[title,png(base/'previews'/(key+'.png'),files)] for key,title in CLOSEUPS.items()]
        destinations = [[views['street'][key][0],cmd] for key,cmd in aliases.items()]
        data = dict(scenes=scenes, detail=detail, report=report, destinations=destinations, atlas=atlas)
        html = Path(__file__).with_name('review.html').read_text(encoding='utf8')
        payload = json.dumps(data, separators=(',',':'), ensure_ascii=False).replace('<', r'\u003c')
        for suffix in ('css','js','html'):
            tag = f'/*FINDER_{suffix.upper()}*/'
            html = html.replace(tag, Path(__file__).with_name('finder.'+suffix).read_text(encoding='utf8'))
        require(html.count('/*DATA*/') == 1, 'Review template')
        (base/'复原对照.html').write_text(html.replace('/*DATA*/',payload), encoding='utf8')
        print('Offline comparison:',len(scenes),'views,',len(files),'images')
    (base/'验收.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf8')
    print('Verified',report['archive']['name'],report['archive']['sha256'])


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('release', type=Path)
    p.add_argument('--renders', type=Path, help='matching output/campus/renders directory')
    args = p.parse_args()
    publish(args.release, args.renders)
