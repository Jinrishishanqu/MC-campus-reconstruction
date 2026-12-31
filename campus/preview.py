"""Pack the verified GLB and one shared browser interface for file or HTTP use."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import struct
import tarfile

from layout import HERE,OUT,ROOT
import sources

DOCS=ROOT/'docs'
ENGINE_SHA='4a608a355dcaba72e0e5383cdc814303f5b6060b43c238cdf6932dceb699238d'
EXTRA=dict(EightSite='八舍北侧停车坡路',Plan='潇湘平面',Smart='智能信息大楼',West='潇湘西南片区',Humanities='文科楼',
    Public='公共教学楼地块',CrossDiscipline='交叉学科楼',Medical='医学生命科学楼',
    Physics='物理楼',Arts='建筑与艺术楼',Chemistry='化学楼',Faculties='东南院系楼群',
    Science='岳麓山西片区',Shenghua='升华雕塑',OldLibrary='老图书馆片区',
    Zhizhi='致知桥与情人坡',Yourong='有容桥',Qiuzhen='求真桥',Duxing='笃行桥',Yudai='玉带路跨后湖路',
    Fan='D 座扇形教室',NorthA='A 座门廊',GardenB='B 座内院',PortalD='D 座东翼',
    Mountain='山麓全景',Pavilion='半月湖亭台',MoonGate='半月湖月洞门',Roof='重檐屋顶',
    SouthHalls='升华公寓东区',Gables='升华公寓西区',Apt14='升华 14 栋',
    PeachFront='桃花 C 栋 · 南立面',Taohua='桃花公寓',Pond='观云池')


def engine_files(archive):
    if not archive:
        return {k:(DOCS/'assets'/k).read_bytes() for k in ('three.js','orbit.js','LICENSE.txt')}
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==ENGINE_SHA
    names={'three.js':'build/three.module.min.js','orbit.js':'examples/jsm/controls/OrbitControls.js',
           'LICENSE.txt':'LICENSE'}
    with tarfile.open(archive) as f:
        result={name:f.extractfile('package/'+key).read() for name,key in names.items()}
    result['orbit.js']=result['orbit.js'].replace(b"from 'three'",b"from './three.js'")
    return result


def snapshot(folder,frames=HERE/'frames.py',version=None):
    def take(key):return json.loads((folder/(key+'.json')).read_bytes())
    glb=(folder/'CSU.glb').read_bytes()
    header,ver,size,n,kind=struct.unpack_from('<4s4I',glb)
    assert header==b'glTF' and ver==2 and size==len(glb) and kind==0x4e4f534a
    g=json.loads(glb[20:20+n])
    assert not any('children' in v or 'matrix' in v for v in g['nodes'])
    assert not any('byteStride' in v for v in g['bufferViews'])
    assert all('bufferView' in v for v in g['images'])
    assert all(v['componentType'] in (5123,5125,5126) and 'sparse' not in v for v in g['accessors'])
    assert all('indices' in p and p.get('mode',4)==4 for m in g['meshes'] for p in m['primitives'])
    report,inside,trips=map(take,['verification','interiors','routes'])
    sha=hashlib.sha256(glb).hexdigest()
    assert sha==report['sha256']==inside['source_sha256']==trips['source_sha256']
    assert len(g['nodes'])==report['objects']
    cfg=runpy.run_path(str(frames))
    titles={k:title for k,title,_ in cfg['MENU']}
    titles.update(EXTRA)
    indoor=dict(cfg['INTERIOR'])
    streets=dict(cfg['STREETS'])
    from interiors import geo_inventory, teaching_index, teaching_walk
    inventory={}
    for tag,(level,title,eye,aim,lens,note) in geo_inventory.index(g['nodes']).items():
        assert tag not in streets
        indoor['Walk'+tag]=(1029393708,level,title)
        streets[tag]=(title,eye,aim,lens)
        inventory[tag]=note
    titles.update({key:t for key,(owner,level,t) in indoor.items() if key in cfg['CUTS']})
    angles={k:[titles[k],*v] for k,v in {**cfg['SOUTH'],**cfg['VIEWS']}.items()}
    floors=[]
    for p in inside['units']:
        assert all(g['nodes'][i]['extras']['parent_osm']==p['parent'] for i in p['nodes'])
        floors.append({k:v for k,v in p.items() if k not in ('nodes','fixtures')})
    pairs={(u['parent'],u['storey']) for u in floors}
    assert all(('way/'+str(i),n) in pairs for i,n,_ in indoor.values())
    assert all(k in angles or k.removeprefix('Walk') in streets for k in indoor)
    stats,links=sources.write(folder)
    refs=sources.references(g['nodes'],links)
    packed=gzip.compress(glb,compresslevel=6,mtime=0)
    data=dict(version=version or folder.name,sha256=sha,size=len(packed),rawBytes=len(glb),
              buildings=report['roles']['building'],aerial=angles,street=streets,inventory=inventory,
              rooms=indoor,teaching=teaching_index.index(g['nodes']),levels=floors,routes=trips['profiles'],links=refs,stats=stats,
              sports=cfg['SPORT_LAYOUTS'],
              datum=take('metrics')['terrain_datum_m'])
    if data["teaching"]:data["journeys"]=teaching_walk.routes()
    return packed,data


def link_game(data,path):
    """Include landings only for the world checked against this exact GLB."""
    game=json.loads(path.read_bytes())
    if game['source']!=data['sha256'] or game['commands'].keys()!=data['teaching'].keys():
        raise ValueError('Game and teaching model must have matching source and rooms')
    for key,command in game['commands'].items():
        prefix,target,x,y,z,yaw,pitch=command.split()
        a,b,h=data['teaching'][key]['eye']
        if (prefix!='/tp' or target!='@s' or abs(float(x)-2*a)>1.55 or abs(float(z)+2*b)>1.55
            or abs(float(y)-16-2*(h-1.62))>1 or abs(int(yaw))>180 or int(pitch)!=2):
            raise ValueError('Unexpected classroom landing '+key)
    data['game']=game


def b64(b):return base64.b64encode(b).decode('ascii')


def offline(folder,data,packed,engine):
    """Module map and plain base64 chunks. No server, CDN or network required."""
    def read(name):return (DOCS/name).read_text('utf8')
    def module(src):
        src=src.replace("'./assets/three.js'","'three'").replace("'./three.js'","'three'")
        src=src.replace("'./assets/orbit.js'","'orbit'").replace("'./scene.js'","'scene'")
        src=src.replace("'./walking.js'","'walking'").replace("'./classrooms.js'","'classrooms'")
        src=src.replace("'./journey.js'","'journey'").replace("'./visibility.js'","'visibility'")
        return 'data:text/javascript;base64,'+b64(src.encode('utf8'))
    imports={'three':module(engine['three.js'].decode()),'orbit':module(engine['orbit.js'].decode()),
             'scene':module(read('scene.js')),'visibility':module(read('visibility.js')),'classrooms':module(read('classrooms.js')),
             'journey':module(read('journey.js')),'walking':module(read('walking.js')),'app':module(read('viewer.js'))}
    html=read('index.html')
    tag='<link rel="stylesheet" href="./style.css">'
    assert html.count(tag)==1
    css=read('style.css').replace("url('./assets/cover.png')",'none')
    html=html.replace(tag,'<style>'+css+'</style>')
    marker='<script type="module" src="./viewer.js"></script>'
    assert html.count(marker)==1
    head,tail=html.split(marker)
    head+='\n<!-- '+engine['LICENSE.txt'].decode()+' -->\n'
    head+='<script type="importmap">'+sources.js({'imports':imports})+'</script>\n'
    head+='<script id="localConfig" type="application/json">'+sources.js(data)+'</script>\n'
    head+='<script id="localModel" type="application/octet-stream">'
    tail='</script>\n<script type="module">import "app"</script>'+tail
    dest=folder/'CSU.html'
    with dest.open('wb') as f:
        f.write(head.encode())
        f.write(base64.b64encode(packed))
        f.write(tail.encode())
    print('File viewer',dest,dest.stat().st_size)


def publish(folder,dest,data,packed,engine,poster):
    """The deployed binary is the complete GLB, losslessly compressed."""
    assert len(packed)<100*1024**2
    assert (folder/poster).is_file(),poster
    assets=dest/'assets'
    assets.mkdir(parents=True,exist_ok=True)
    for name,src in engine.items():
        (assets/name).write_bytes(src)
    if dest.resolve()!=DOCS.resolve():
        for key in ('viewer.js','scene.js','visibility.js','walking.js','classrooms.js','journey.js','style.css','index.html'):
            shutil.copyfile(DOCS/key,dest/key)
    shutil.copyfile(folder/poster,assets/'cover.png')
    shutil.copyfile(folder/'Sources.html',dest/'Sources.html')
    (assets/'campus.bin').write_bytes(packed)
    from streaming import publish_tiles
    publish_tiles(assets,packed)
    (assets/'views.json').write_text(sources.js(data)+'\n','utf8')
    print('Web viewer',dest,data['version'],data['buildings'],len(packed),data['sha256'])


def main(online=False):
    p=argparse.ArgumentParser(description=__doc__)
    if online:p.add_argument('folder',type=Path)
    else:p.add_argument('--out',dest='folder',type=Path,default=OUT)
    p.add_argument('--engine',type=Path,help='Optional local three-0.170.0.tgz')
    p.add_argument('--frames',type=Path,default=HERE/'frames.py')
    p.add_argument('--version')
    p.add_argument('--game',type=Path,help='Optional 教室定位.json from a verified 26.3 export')
    p.add_argument('--poster',default='WalkFan.png')
    p.add_argument('--web',type=Path,default=DOCS if online else None)
    a=p.parse_args()
    engine=engine_files(a.engine)
    packed,data=snapshot(a.folder,a.frames,a.version)
    if a.game:link_game(data,a.game)
    if not online:offline(a.folder,data,packed,engine)
    if a.web:publish(a.folder,a.web,data,packed,engine,a.poster)


if __name__=='__main__':main()
