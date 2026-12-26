"""Geometry helpers. UTM-like LOCAL metres, with X east, Y north, Z up."""
from pathlib import Path
import json, math
from math import sin, cos, radians, hypot, pi
import bpy
from mathutils import Vector
import numpy as np
import mapbox_earcut as earcut
from pyproj import Transformer
from shapely.geometry import shape, Polygon, LineString, Point, box
from shapely.geometry.polygon import orient
from shapely.ops import transform
from shapely import union_all, make_valid, affinity

HERE=Path(__file__).resolve().parent
SRC=json.loads((HERE/'data/campus.geojson').read_text('utf-8'))
PROJ='+proj=aeqd +lat_0=28.1575 +lon_0=112.9355 +datum=WGS84 +units=m'
TO_LOCAL=Transformer.from_crs('EPSG:4326',PROJ,always_xy=True)
G={}; tags={}; source={}
for f in SRC['features']:
    i=int(f['id'].split('/')[1])
    source[i]=f['id']
    tags[i]=f['properties']
    G[i]=make_valid(transform(TO_LOCAL.transform,shape(f['geometry'])))
CAMPUS=G[966198402]

# sRGB colour keys are also material names in the portable scene.
PALETTE=dict(
    plaster='eadfc9', tile='e2dfd3', wall='d2c8b9', light='f8f6e9', stone='c6b59c',
    base='a8a59a', coping='eee9dd', roof='bebfba', zinc='d4dadd', ribs='ebefed',
    dark='52606a', charcoal='334450', metal='85979a', glass='43677a', sky='7499a5',
    shade='304c5c', blue='385972', terra='a25b45', brick='bb7156', cream='e8cfaf',
    soil='b9ab91', lawn='a4bc83', lime='b3c98f', field='94b47b', turf='80ac70',
    water='68aeb3', edge='c4bda6', road='858e92', lane='f6ecc7', gravel='d4d1be',
    paver='daceba', path='e4d6ba', plaza='e1ddd0', redpath='c58779', sand='d3aa81',
    court='56998c', tennis='55849c', play='bb7564', track='bd6250', white='faf7e7',
    wood='88644e', leaf1='56815a', leaf2='789954', leaf3='4c8067', leaf4='8ea862',
    leaf5='759654', leaf6='669777', hedge='63804a', bank='85a768', seat='8fa6b4',
    gold='b88e52', ink='344948', paper='edece4'
)
MATERIALS={}
LAYERS={}
def linear(c):
    a=c/255.
    return a/12.92 if a<.04045 else ((a+.055)/1.055)**2.4
def material(key):
    if key in MATERIALS:return MATERIALS[key]
    m=bpy.data.materials.new(key)
    m.use_nodes=True
    color=tuple(linear(c) for c in bytes.fromhex(PALETTE[key]))+(1.,)
    m.diffuse_color=color
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=color
    bs.inputs['Roughness'].default_value= .32 if key in ('glass','water','sky','shade') else .82
    bs.inputs['Specular IOR Level'].default_value=.24
    MATERIALS[key]=m
    return m
def layer(key):
    if key not in LAYERS:
        c=bpy.data.collections.new(key)
        bpy.context.scene.collection.children.link(c)
        LAYERS[key]=c
    return LAYERS[key]

def polygons(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        if g.area>0.015:yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from polygons(p)

def lines(g):
    if g.is_empty:return
    if g.geom_type in ('LineString','LinearRing'):
        if g.length>.05: yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from lines(p)

def ring(p,depth):
    return p.difference(p.buffer(-depth,join_style=2))
def disk(x,y,r,n=12):
    return Point(x,y).buffer(r,quad_segs=n)
def sector(cx,cy,inner,outer,a,b,n=26):
    angles=np.linspace(radians(a),radians(b),n+1)
    return Polygon([(cx+r*cos(t),cy+r*sin(t)) for r,ts in [(outer,angles),(inner,angles[::-1])] for t in ts])
def rot(x,y,a,u,v):
    return x+cos(a)*u-sin(a)*v,y+sin(a)*u+cos(a)*v
def dirside(p):
    for sub in polygons(p):
        sub=orient(sub,sign=1.)
        for loop in [sub.exterior,*sub.interiors]:
            for (x,y),(u,v) in zip(loop.coords,list(loop.coords)[1:]):
                d=hypot(u-x,v-y)
                if d>.01:yield x,y,math.atan2(v-y,u-x),d

class Mesh:
    def __init__(self,group,name,**props):
        self.group=group; self.name=name; self.props=props
        self.v=[]; self.f=[]; self.m=[]; self.keys={}
    def add(self,verts,faces,key):
        offset=len(self.v)
        self.v.extend(verts)
        idx=self.keys.setdefault(key,len(self.keys))
        for f in faces:
            self.f.append(tuple(offset+i for i in f));self.m.append(idx)
    def face(self,pts,key):
        self.add(pts,[tuple(range(len(pts)))],key)
    def prism(self,p,z0,z1,key,cap=None):
        for part in polygons(p):
            part=orient(part,sign=1.)
            xy=[]; ends=[]; walls=[]
            for loop in [part.exterior,*part.interiors]:
                start=len(xy);xy.extend(list(loop.coords)[:-1]);ends.append(len(xy))
                walls.extend((i,i+1 if i<len(xy)-1 else start) for i in range(start,len(xy)))
            if len(xy)<3: continue
            pts=np.asarray(xy,dtype=np.float64)
            tri=earcut.triangulate_float64(pts,np.asarray(ends,dtype=np.uint32)).reshape(-1,3).tolist()
            if not tri:continue
            n=len(xy);base=len(self.v)
            if z0==z1:
                self.add([(x,y,z1) for x,y in xy],tri,cap or key)
                continue
            self.add([(x,y,z) for z in [z0,z1] for x,y in xy],
                [(a,b,b+n,a+n) for a,b in walls]+[(c,b,a) for a,b,c in tri],key)
            idx=self.keys.setdefault(cap or key,len(self.keys))
            self.f.extend(tuple(base+n+i for i in t) for t in tri);self.m.extend([idx]*len(tri))
    def flat(self,p,z,key):
        self.prism(p,z,z,key)
    def block(self,x,y,l,w,z0,z1,key,a=0):
        if l<=.001 or w<=.001 or z1-z0<=.001: return
        u,v=cos(a)*l*.5,sin(a)*l*.5
        q,r=-sin(a)*w*.5,cos(a)*w*.5
        pts=[(x-u-q,y-v-r),(x+u-q,y+v-r),(x+u+q,y+v+r),(x-u+q,y-v+r)]
        self.add([(i,j,z) for z in (z0,z1) for i,j in pts],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],key)
    def beam(self,p,q,w,key,h=None):
        a=Vector(p);b=Vector(q);d=b-a
        if d.length<.001:return
        d.normalize()
        u=d.cross(Vector((0,0,1)) if abs(d.z)<.995 else Vector((0,1,0))).normalized()*(w*.5)
        v=d.cross(u).normalized()*((h or w)*.5)
        self.add([tuple(p+dv) for p in (a,b) for dv in (-u-v,u-v,u+v,-u+v)],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],key)
    def stripe(self,coords,width,z,key,close=False):
        if close:coords=list(coords)+[coords[0]]
        for a,b in zip(coords,coords[1:]):
            x,y=a;u,v=b
            self.block((x+u)/2,(y+v)/2,hypot(u-x,v-y)+.025,width,z-.025,z,key,math.atan2(v-y,u-x))
    def finish(self):
        if not self.f:return
        mesh=bpy.data.meshes.new(self.name)
        # Local pivot keeps individual architectural parts convenient to reposition.
        bounds=np.asarray(self.v)
        x,y,z=(bounds.min(axis=0)+bounds.max(axis=0))*.5
        origin=(round(x,3),round(y,3),0)
        mesh.from_pydata((bounds-np.array(origin)).tolist(),[],self.f)
        for key in self.keys:mesh.materials.append(material(key))
        mesh.polygons.foreach_set('material_index',np.array(self.m,dtype=np.int32))
        mesh.validate(verbose=False);mesh.update()
        ob=bpy.data.objects.new(self.name,mesh);ob.location=origin
        layer(self.group).objects.link(ob)
        ob['layer']=self.group
        for k,val in self.props.items():ob[k]=val
        self.v=[];self.f=[];self.m=[]
        return ob
