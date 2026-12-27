"""Inspect the self-contained, flat glTF 2 scene exported by assemble.py.

A mesh is decoded once irrespective of the number of placements. Object
transforms are glTF T*R*S in metres. Public methods use glTF coordinates
(east, height, -north) except where explicitly called 'enu'.
"""
from dataclasses import dataclass
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation


@dataclass
class Part:
    material: str
    positions: np.ndarray
    indices: np.ndarray
    normals: np.ndarray
    uv: np.ndarray | None


def components(node):
    assert not {'matrix','children','skin','camera'} & node.keys(),node['name']
    scale=np.asarray(node.get('scale',[1,1,1]),dtype=np.float64)
    offset=np.asarray(node.get('translation',[0,0,0]),dtype=np.float64)
    rot=np.asarray(node.get('rotation',[0,0,0,1]),dtype=np.float64)
    assert scale.shape==offset.shape==(3,) and rot.shape==(4,)
    assert np.isfinite([*scale,*offset,*rot]).all()
    assert (scale>0).all() and abs(rot@rot-1)<1.e-5
    return offset,rot,scale


def enu(xyz):
    return xyz[..., [0,2,1]]*np.array([1,-1,1])


class Model:
    def __init__(self,path):
        self.path=Path(path)
        buf=memoryview(self.path.read_bytes())
        self.digest=hashlib.sha256(buf).hexdigest()
        magic,version,total,n,kind=struct.unpack_from('<4sIIII',buf)
        assert magic==b'glTF' and version==2 and total==len(buf) and kind==0x4e4f534a
        g=self.doc=json.loads(bytes(buf[20:20+n]))
        size,tag=struct.unpack_from('<II',buf,20+n)
        assert tag==0x004e4942 and size+28+n==total and 'uri' not in g['buffers'][0]
        self.data=buf[28+n:]
        assert len(g['buffers'])==1 and g['buffers'][0]['byteLength']<=len(self.data)
        self.nodes=g['nodes']
        self.materials=g['materials']
        assert g['asset']['version']=='2.0' and not g.get('extensionsRequired')
        assert len(g['scenes'])==1
        scene=g['scenes'][g.get('scene',0)]
        assert sorted(scene['nodes'])==list(range(len(self.nodes)))
        for item in g.get('images',[]):
            v=g['bufferViews'][item['bufferView']]
            assert 'uri' not in item and v['buffer']==0
            j=v.get('byteOffset',0)
            assert j+v['byteLength']<=len(self.data)
            head={'image/png':b'\x89PNG\r\n','image/jpeg':b'\xff\xd8'}[item['mimeType']]
            assert bytes(self.data[j:j+len(head)])==head
        for t in g.get('textures',[]):assert 0<=t['source']<len(g['images'])
        self.meshes=[[self.decode(p) for p in m['primitives']] for m in g['meshes']]
        assert all(self.meshes)
        self.triangles=np.array([sum(len(p.indices) for p in m) for m in self.meshes],dtype=np.int64)
        assert np.all(self.triangles>0)
        self.mesh_ids=np.asarray([o['mesh'] for o in self.nodes])
        assert sorted(np.unique(self.mesh_ids))==list(range(len(self.meshes)))
        off,r,s=map(np.stack,zip(*(components(o) for o in self.nodes)))
        self.offset=off
        self.linear=Rotation.from_quat(r).as_matrix()*s[:,None,:]
        low,high=[],[]
        for mesh in self.meshes:
            low.append(np.min([p.positions.min(axis=0) for p in mesh],axis=0))
            high.append(np.max([p.positions.max(axis=0) for p in mesh],axis=0))
        a,b=np.asarray(low)[self.mesh_ids],np.asarray(high)[self.mesh_ids]
        mid=off+np.einsum('ijk,ik->ij',self.linear,(a+b)*.5)
        radius=np.einsum('ijk,ik->ij',np.abs(self.linear),(b-a)*.5)
        self.bounds=np.stack([mid-radius,mid+radius],axis=1)
        assert np.isfinite(self.bounds).all()
        # Establish exact, transformed bounds on demand for non-axis-aligned shapes.

    def array(self,k):
        g=self.doc
        acc=g['accessors'][k]
        view=g['bufferViews'][acc['bufferView']]
        assert 'sparse' not in acc and view['buffer']==0 and 'byteStride' not in view
        offset=view.get('byteOffset',0)+acc.get('byteOffset',0)
        width={'VEC2':2,'VEC3':3,'SCALAR':1}[acc['type']]
        dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[acc['componentType']]
        arr=np.frombuffer(self.data,dtype,count=acc['count']*width,offset=offset)
        assert offset+arr.nbytes<=view.get('byteOffset',0)+view['byteLength']<=len(self.data)
        return arr.reshape(-1,width)

    def decode(self,p):
        assert p.get('mode',4)==4
        attrib=p['attributes']
        xyz=self.array(attrib['POSITION'])
        normals=self.array(attrib['NORMAL'])
        uv=self.array(attrib['TEXCOORD_0']) if 'TEXCOORD_0' in attrib else None
        idx=self.array(p['indices']).reshape(-1,3)
        assert len(xyz)==len(normals) and np.isfinite(normals).all()
        assert len(xyz)>0 and len(idx)>0 and idx.max()<len(xyz) and np.isfinite(xyz).all()
        assert xyz.shape[1]==3 and normals.shape[1]==3
        if uv is not None:
            assert len(uv)==len(xyz) and np.isfinite(uv).all() and uv.shape[1]==2
        mat=self.materials[p['material']]
        for definition in (mat.get('pbrMetallicRoughness',{}).get('baseColorTexture'),mat.get('normalTexture')):
            if definition:
                assert uv is not None and definition.get('texCoord',0)==0
                assert definition['index']<len(self.doc['textures'])
        return Part(mat['name'],xyz,idx,normals,uv)

    def parts(self,i):
        return self.meshes[self.mesh_ids[i]]

    def world(self,i,part):
        return part.positions @ self.linear[i].T+self.offset[i]

    def bounds_enu(self,i):
        b=enu(self.bounds[i])
        return np.stack([b.min(axis=0),b.max(axis=0)])

    def stats(self):
        return dict(objects=len(self.nodes),unique_meshes=len(self.meshes),
                    distinct_mesh_triangles=int(self.triangles.sum()),
                    triangles=int(self.triangles[self.mesh_ids].sum()),
                    materials=len(self.materials),embedded_images=len(self.doc.get('images',[])),
                    sha256=self.digest)


if __name__=='__main__':
    import sys
    print(Model(sys.argv[1]).stats())
