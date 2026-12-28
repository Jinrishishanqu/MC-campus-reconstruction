"""Unplaced photographic studies belong to named scenes, never to the map.

Keep one glTF resource table so seats can use the same materials as the
campus. glTF viewers should open scene 0, our viewer can select each room.
"""
from contextlib import contextmanager
import json
import struct

LABELS={'T301':'采矿楼 · T301 红座报告厅','T302':'采矿楼 · T302 蓝座报告厅'}


def group(key):
    return '23 | '+LABELS[key]+' · 独立实景拟合'


def partition(path):
    """Split the Blender export's root list. The BIN chunk stays byte-identical."""
    blob=path.read_bytes()
    magic,version,total,n,t=struct.unpack_from('<4sIIII',blob)
    assert magic==b'glTF' and version==2 and total==len(blob) and t==0x4e4f534a
    doc=json.loads(blob[20:20+n])
    assert len(doc['scenes'])==1 and doc.get('scene',0)==0
    scene=doc['scenes'][0]
    todo=scene['nodes']
    scene['nodes']=[]
    groups={k:[] for k in LABELS}
    for i in todo:
        e=doc['nodes'][i]['extras']
        key=e.get('study')
        (groups[key] if key else scene['nodes']).append(i)
    for key,indices in groups.items():
        assert indices
        doc['scenes'].append(dict(name=LABELS[key],nodes=indices,extras={'study':key}))
    raw=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode()
    raw+=b' '*(-len(raw)%4)
    header=struct.pack('<4sIIII',magic,version,total+len(raw)-n,len(raw),t)
    path.write_bytes(header+raw+blob[20+n:])


def check(doc):
    """All nodes have exactly one scene, with no untagged attachments."""
    assert doc.get('scene',0)==0
    ids=[]
    keys=[]
    for j,scene in enumerate(doc['scenes']):
        study=scene.get('extras',{}).get('study')
        if j:
            assert study in LABELS and scene['nodes']
            keys.append(study)
        else:
            assert not study
        for i in scene['nodes']:
            e=doc['nodes'][i]['extras']
            assert e.get('study')==study
            if study:
                assert e['parent_osm']=='way/218454589' and e['role']=='inside'
                assert e['unit']==e['storey']==study
            ids.append(i)
    assert not keys or keys==list(LABELS)
    assert sorted(ids)==list(range(len(doc['nodes'])))


@contextmanager
def separate(main,cameras):
    """Give the editable file separate scenes and cameras as well."""
    import bpy
    detached=[]
    try:
        for key,label in LABELS.items():
            objects=bpy.data.collections[group(key)]
            scene=bpy.data.scenes.new(label)
            scene['study']=key
            scene['notes']='只拟合照片中可见的室内，坐标原点在本室，不指向校内位置。'
            scene.world=main.world
            scene.collection.children.link(objects)
            main.collection.children.unlink(objects)
            detached.append((scene,objects))
            for name,(_,level,_) in cameras.items():
                if level==key and name in main.objects:
                    cam=main.objects[name]
                    scene.collection.objects.link(cam)
                    if name.startswith('Walk') and not scene.camera:
                        scene.camera=cam
            scene.render.engine=main.render.engine
            scene.cycles.samples=16
        bpy.context.view_layer.update()
        yield
    finally:
        for scene,objects in detached:
            main.collection.children.link(objects)
            scene.collection.children.unlink(objects)
            bpy.data.scenes.remove(scene)
        bpy.context.view_layer.update()
