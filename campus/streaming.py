"""Prepare a small overview and independently verifiable local detail packs."""
from collections import defaultdict
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image


class Pack:
    def __init__(self):
        self.data = bytearray()
        self.entries = []

    def add(self, buf):
        self.data.extend(b'\0' * (-len(self.data) % 4))
        p = len(self.data)
        self.data.extend(buf)
        return p, len(buf)

    def save(self, folder, name, **meta):
        head = json.dumps(dict(entries=self.entries, **meta), ensure_ascii=False,
                          separators=(',', ':')).encode()
        head += b' ' * (-len(head) % 4)
        raw = struct.pack('<I', len(head)) + head + self.data
        blob = gzip.compress(raw, compresslevel=6 if name=='overview' else 4, mtime=0)
        (folder / (name+'.bin')).write_bytes(blob)
        return [len(blob), sha256(raw).hexdigest()]


def publish_tiles(assets, packed):
    root = assets / 'lod'
    root.mkdir(exist_ok=True)
    raw = gzip.decompress(packed)
    n, = struct.unpack_from('<I', raw, 12)
    g = json.loads(raw[20:20+n])
    body = memoryview(raw)[28+n:]

    def view(i):
        v = g['bufferViews'][i]
        off = v.get('byteOffset', 0)
        return body[off:off+v['byteLength']]

    def array(i):
        a = g['accessors'][i]
        assert 'byteStride' not in g['bufferViews'][a['bufferView']]
        dtype = {5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]
        k = dict(SCALAR=1,VEC2=2,VEC3=3)[a['type']]
        return np.frombuffer(view(a['bufferView']), dtype, a['count']*k, a.get('byteOffset',0))

    images = []
    for i, image in enumerate(g['images']):
        pack = Pack()
        data = view(image['bufferView'])
        pack.add(data)
        with Image.open(io.BytesIO(data)) as pic:
            mean = [(v/255)**2.2 for v in pic.convert('RGB').resize((1,1)).getpixel((0,0))]
        images.append([mean,pack.save(root, 'im'+str(i), mime=image['mimeType'])])

    base = Pack()
    by = defaultdict(list)
    for node in g['nodes']:
        by[node['mesh']].append(node)
    groups = defaultdict(list)
    bounds = []
    for i,m in enumerate(g['meshes']):
        node = by[i][0]
        e = node['extras']
        role = e['role']
        x,y,z = node.get('translation',[0,0,0])
        group = (role, int(x//130), int(z//130))
        if role=='inside':
            group = (role,e.get('parent_osm'),e.get('storey'))
        if len(by[i])>1:
            group = ('shared',role,e.get('family'))
        items = []
        lo, hi = np.full(3,np.inf), np.full(3,-np.inf)
        for p in m['primitives']:
            xyz = array(p['attributes']['POSITION']).reshape(-1,3)
            idx = array(p['indices']).reshape(-1,3)
            lo,hi = np.minimum(lo,xyz.min(0)),np.maximum(hi,xyz.max(0))
            if role in ('inside','trees','planting','amenity','fenestration') and not e.get('outer_shell'):
                continue
            tri = xyz[idx]
            # Keep terrain boundaries coincident across adjoining patches.
            if role not in ('ground','land','ridge'):
                a,b,c = tri.transpose(1,0,2)
                area = np.linalg.norm(np.cross(b-a,c-a),axis=1)
                tri = tri[area>(.76 if e.get('outer_shell') else 1.6 if role=='building' else 4.)]
            if len(tri):
                q = np.rint(tri*10)
                assert abs(q).max()<32768
                items.append([p['material'],*base.add(q.astype('<i2').tobytes())])
        bounds.append([lo.tolist(),hi.tolist()])
        base.entries.append(items)
        groups[group].append(i)

    pages = []
    def write(ids):
        page = Pack()
        seen = {}
        def attr(index):
            if index is None:return None
            if index not in seen:
                seen[index] = [*page.add(array(index).tobytes()),g['accessors'][index]['componentType']]
            return seen[index]
        for i in ids:
            pieces = []
            for p in g['meshes'][i]['primitives']:
                a = p['attributes']
                pieces.append([p['material'],attr(p['indices']),attr(a['POSITION']),
                               attr(a.get('NORMAL')),attr(a.get('TEXCOORD_0'))])
            page.entries.append([i,pieces])
        pages.append([ids,page.save(root,'p'+str(len(pages)))])
    for group, ids in groups.items():
        batch, size = [],0
        for i in ids:
            cost = sum(g['accessors'][p['indices']]['count'] for p in g['meshes'][i]['primitives'])
            if batch and size+cost>180000:
                write(batch)
                batch,size = [],0
            size+=cost
            batch.append(i)
        if batch:write(batch)
    for node in g['nodes']:
        if node['extras']['role']=='trees':
            node['name']=''
            for tag in ('translation','scale','rotation'):
                if tag in node:
                    node[tag]=[round(x,4) for x in node[tag]]
    result = base.save(root,'overview',nodes=g['nodes'],bounds=bounds,materials=g['materials'],
                       textures=g['textures'],images=images,pages=pages)
    (root/'index.json').write_text(json.dumps(dict(sha256=sha256(raw).hexdigest(),overview=result))+'\n','utf8')
    print('Overview bytes',result[0],'detail pages',len(pages),'textures',len(images))
    return result


if __name__=='__main__':
    assets = Path('docs/assets')
    config = assets/'views.json'
    cfg = json.loads(config.read_bytes())
    packed = (assets/'campus.bin').read_bytes()
    assert sha256(gzip.decompress(packed)).hexdigest()==cfg['sha256']
    cfg['lod'] = publish_tiles(assets,packed)
