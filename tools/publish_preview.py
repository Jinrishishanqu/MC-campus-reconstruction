"""Publish a self-contained static snapshot. Run from the repository root."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import struct
import sys
import tarfile
from urllib.request import urlopen

p = argparse.ArgumentParser()
p.add_argument('folder', type=Path)
p.add_argument('--engine', type=Path, default=Path('local/tri/three.tgz'))
p.add_argument('--frames', type=Path, default=Path('campus/frames.py'))
p.add_argument('--poster', default='WalkFan.png')
args = p.parse_args()
out = Path('docs/assets')
out.mkdir(parents=True, exist_ok=True)
if not args.engine.exists():
    args.engine.parent.mkdir(parents=True, exist_ok=True)
    args.engine.write_bytes(urlopen('https://registry.npmjs.org/three/-/three-0.170.0.tgz',timeout=45).read())
assert hashlib.sha256(args.engine.read_bytes()).hexdigest()=='4a608a355dcaba72e0e5383cdc814303f5b6060b43c238cdf6932dceb699238d'
with tarfile.open(args.engine) as f:
    for file, name in [('build/three.module.min.js','three.js'),('examples/jsm/controls/OrbitControls.js','orbit.js'),('LICENSE','LICENSE.txt')]:
        data=f.extractfile('package/'+file).read()
        if name=='orbit.js':
            data=data.replace(b"from 'three'",b"from './three.js'")
        (out/name).write_bytes(data)
raw=(args.folder/'CSU.glb').read_bytes()
magic,ver,length,jslen,kind=struct.unpack_from('<4s4I',raw)
assert magic==b'glTF' and ver==2 and length==len(raw)
g=json.loads(raw[20:20+jslen])
assert not any('children' in n or 'matrix' in n for n in g['nodes'])
assert not any(v.get('byteStride') for v in g['bufferViews'])
assert all('bufferView' in v for v in g['images'])
assert all(v['componentType'] in (5123,5125,5126) and 'sparse' not in v for v in g['accessors'])
assert all('indices' in p and p.get('mode',4)==4 for m in g['meshes'] for p in m['primitives'])
config=out/'views.json'
views=json.loads(config.read_bytes()) if config.exists() else {}
if args.frames.exists():
    sys.path.insert(0,str(args.frames.resolve().parent))
    try:
        frames=runpy.run_path(str(args.frames))
    finally:
        sys.path.pop(0)
    names={k:t for k,t,_ in frames['MENU']}
    names.update(Fan='D 座扇形教室',NorthA='A 座门廊',GardenB='B 座内院',PortalD='D 座东翼',Mountain='山麓全景')
    views['aerial']={k:[names.get(k,k),*v] for k,v in {**frames['SOUTH'],**frames['VIEWS']}.items()}
    views['street']=frames['STREETS']
assert views.get('street') and views.get('aerial')
compressed=gzip.compress(raw,compresslevel=6,mtime=0)
assert len(compressed)<100*1024**2
views.update(version=args.folder.name,sha256=hashlib.sha256(raw).hexdigest(),size=len(compressed),
             buildings=sum(n['extras']['role']=='building' for n in g['nodes']))
(out/'campus.bin').write_bytes(compressed)
shutil.copyfile(args.folder/args.poster,out/'cover.png')
config.write_text(json.dumps(views,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(views['version'],views['buildings'],len(compressed),views['sha256'])
