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

CAMERAS = {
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
    if renders is not None:
        require(json.loads((renders.parent/'verification.json').read_bytes())['sha256'] == report['source'],
                'Blender renders and world differ')
        files = report['images'] = {}
        scenes = []
        aliases = {key:'/function csu:'+alias for alias,key in POINTS.items()}
        for key,(title,caption) in CAMERAS.items():
            eye = base/'previews'/(key+'.png')
            scenes.append(dict(key=key, title=title, caption=caption, spot=spots.get(key),
                               command=aliases.get(key) or (command(spots[key]) if key in spots else ''),
                               source=png(renders/('Walk'+key+'.png'), files, True),
                               blocks=png(base/'previews'/('Model'+key+'.png'), files, True),
                               player=png(eye, files) if eye.is_file() else None))
        detail = [[title,png(base/'previews'/(key+'.png'),files)] for key,title in CLOSEUPS.items()]
        destinations = [[views['street'][key][0],cmd] for key,cmd in aliases.items()]
        data = dict(scenes=scenes, detail=detail, report=report, destinations=destinations)
        html = Path(__file__).with_name('review.html').read_text(encoding='utf8')
        payload = json.dumps(data, separators=(',',':'), ensure_ascii=False).replace('<', r'\u003c')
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
