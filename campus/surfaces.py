"""Portable material library. Geometry UVs are in real-world units.

Repeated objects share one mesh, including its texture coordinates. No
model depends on an external image directory once saved to Blender or GLB.
"""
import numpy as np
import bpy
from layout import DATA
from geometry import MATERIALS, PALETTE

ROOT=DATA/'materials'
# colour map, horizontal and vertical repeat distance, normal weight, roughness
SPEC={}
def surface(keys,texture,size,bump,rough=.77):
    w,h=(size,size) if isinstance(size,(float,int)) else size
    for k in keys.split():
        SPEC[k]=(texture,float(w),float(h),bump,rough)


PALETTE.update(cycleedge='e6bb56')
surface('road','asphalt',3.2,.56,.86)
surface('lawn bank','grass',3.8,.52,.94)
surface('field turf','grass',3.2,.43,.95)
surface('paver path','pavers',2.23,.44)
surface('plaza','squares',2.3,.52)
surface('stone','terrazzo',3.2,.71)
surface('sandbrick softbrick','oldbrick',1.42,.71)
surface('brick terra clay minebrick','redbrick',1.08,.59)
surface('slate','tiles',3.42,.55)
surface('zinc arenafoil sidemesh','panel',4.8,.52,.54)
surface('pooldeck','squares',1.36,.27,.41)
surface('courtwood','boards',2.28,.176,.419)
surface('plaster ivory','plaster',2.75,.14)
surface('limestone vanilla','limewash',2.8,.28)
surface('wall','ashlar',(4.71,4.71),.77)
surface('tile','ashlar',(4.55,4.55),.67)
surface('roof','roof',6.4,.16)
surface('wood','boards',1.8,.46)
surface('bark','bark',1.52,.62)
surface('willowbark','willow',1.38,.59)
surface('water','water',8.45,.57,.155)
surface('glass tinted','glass',4.6,.18,.132)
surface('thicket','foliage',1.6,.58,.91)
PALETTE.update(bark='675647',willowbark='584331',thicket='57743b')
IMAGES={}


def picture(name,normal=False):
    filename=ROOT/(name+('_N' if normal else '')+'.jpg')
    if not filename.is_file():
        if normal:
            if name in ('plaster','roof'):return picture('limewash',True)
            return None
        assert name=='water',name
        return None
    if filename not in IMAGES:
        img=bpy.data.images.load(str(filename),check_existing=True)
        img.colorspace_settings.name='Non-Color' if normal else 'sRGB'
        img.pack()
        IMAGES[filename]=img
    return IMAGES[filename]


def apply_materials():
    for key,mat in MATERIALS.items():
        if key not in SPEC:continue
        tile,_,_,factor,rough=SPEC[key]
        nt=mat.node_tree
        bs=nt.nodes.get('Principled BSDF')
        bs.inputs['Roughness'].default_value=rough
        if tile=='glass':
            bs.inputs['Metallic'].default_value=.20
            bs.inputs['IOR'].default_value=1.66
            bs.inputs['Specular IOR Level'].default_value=.59
        if tile=='water':
            bs.inputs['Base Color'].default_value=(.037,.158,.147,1)
            bs.inputs['IOR'].default_value=1.334
            bs.inputs['Specular IOR Level'].default_value=.68
        for normal in (False,True):
            im=picture(tile,normal)
            if im is None:continue
            node=nt.nodes.new('ShaderNodeTexImage')
            node.image=im
            node.location=(-780,-460 if normal else 210)
            if normal:
                n=nt.nodes.new('ShaderNodeNormalMap')
                n.location=(-368,-350)
                n.inputs['Strength'].default_value=factor
                nt.links.new(node.outputs['Color'],n.inputs['Color'])
                nt.links.new(n.outputs[0],bs.inputs['Normal'])
            else:nt.links.new(node.outputs['Color'],bs.inputs['Base Color'])


def array(collection,key,dim=1,dtype='f'):
    a=np.zeros(len(collection)*dim,dtype=dtype)
    collection.foreach_get(key,a)
    return a if dim==1 else a.reshape(-1,dim)


def project(o):
    m=o.data
    if m.uv_layers or not any(k.name in SPEC for k in m.materials):return
    vertices=array(m.vertices,'co',3)
    vertices+=np.array(o.location)
    p=m.polygons
    xyz=vertices[array(m.loops,'vertex_index',dtype='i')]
    normals=array(p,'normal',3)
    counts=array(p,'loop_total',dtype='i')
    keys=array(p,'material_index',dtype='i')
    size=np.array([SPEC.get(k.name,('',1,1,0,0))[1:3] for k in m.materials])
    isroof=np.array([k.name=='slate' for k in m.materials])[keys]
    # Continuous XY on plazas and roads even across banked triangles.
    horizontal=np.abs(normals[:,2])>.68
    horizontal &= (~isroof)|(np.abs(normals[:,2])>.998)
    u=np.column_stack((-normals[:,1],normals[:,0],np.zeros(len(p),'f')))
    u/=np.maximum(.0001,np.linalg.norm(u,axis=1,keepdims=True))
    v=np.cross(normals,u)
    u[horizontal]=(1,0,0)
    v[horizontal]=(0,1,0)
    uv=np.empty((len(xyz),2),'f')
    for axis,vectors in enumerate((u,v)):
        vectors/=size[keys,axis,None]
        uv[:,axis]=np.einsum('ij,ij->i',xyz,np.repeat(vectors,counts,axis=0))
    assert np.isfinite(uv).all(),o.name
    m.uv_layers.new(name='Meters',do_init=False).data.foreach_set('uv',uv.ravel())
    m.update()


def finish(meshes):
    seen=set()
    for o in meshes:
        if o.data in seen:continue
        project(o)
        seen.add(o.data)
    apply_materials()
    return len(IMAGES)
