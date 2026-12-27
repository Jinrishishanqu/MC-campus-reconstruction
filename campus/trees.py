"""Procedural tree library plus linked placements. Unit is the metre.

The broad-leaved forms reference campus street photography. A separate
drooping crown is reserved for the D-block waterfront. Locations are samples.
"""
from math import atan2,cos,pi,sin,tau
import random

import bpy
import numpy as np
from mathutils import Vector,Matrix

from layout import NAMES
from geometry import Mesh,PALETTE,material,layer
from surfaces import ROOT,array

PLANTS='08 | 乔木与垂柳 · 联动实例'
PALETTE.update(camphor='597735',limegreen='859749',laurel='496844',streamer='879244')
CUTOUTS=('camphor','limegreen','laurel','streamer')
POSITIONS=[]
def plant(code,x,y,z,r,kind='park',context=False):
    POSITIONS.append((code,float(x),float(y),float(z),float(r),kind,context))


def materials():
    for key in CUTOUTS:
        mat=material(key)
        nt=mat.node_tree
        b=nt.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value=.84
        b.inputs['Specular IOR Level'].default_value=.14
        im=bpy.data.images.load(str(ROOT/(key+'.png')))
        im.pack()
        t=nt.nodes.new('ShaderNodeTexImage')
        t.image=im
        t.location=(-703,40)
        nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
        clip=nt.nodes.new('ShaderNodeMath')
        clip.operation='GREATER_THAN'
        clip.inputs[1].default_value=.35
        clip.location=(-387,-150)
        nt.links.new(t.outputs['Alpha'],clip.inputs[0])
        nt.links.new(clip.outputs[0],b.inputs['Alpha'])
        mat.use_backface_culling=False


def twig(a,length,h):
    return Vector((length*cos(a),length*sin(a),h))


class Branches(Mesh):
    def __init__(self,key,r):
        super().__init__(PLANTS,key,role='trees')
        self.uv=[]
        self.r=r

    def branch(self,points,radii,n=6,paint=False,bark='bark'):
        uv=self.uv
        xyz=[]
        v=0.
        frame=None
        for i,(pt,thick) in enumerate(zip(points,radii)):
            if i:v+=(pt-points[i-1]).length/1.45
            d=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
            if frame is None:
                frame=Vector((1,0,0)) if abs(d.x)<.85 else Vector((0,1,0))
            frame=(frame-d*frame.dot(d)).normalized()
            perp=d.cross(frame)
            for j in range(n+1):
                a=j*tau/n
                xyz.append(pt+(cos(a)*frame+sin(a)*perp)*thick)
                uv.append((j/n,v))
        start=len(self.v)
        self.v.extend(tuple(p) for p in xyz)
        for j in range(len(points)-1):
            m='chalk' if paint and j<2 else bark
            for k in range(n):
                a=start+j*(n+1)+k
                self.f.append((a,a+1,a+n+2,a+n+1))
                self.m.append(self.keys.setdefault(m,len(self.keys)))

    def spray(self,point,a,pitch,scale,key,tilt):
        d=twig(a,cos(pitch),sin(pitch))
        w=twig(a+pi/2,1,0)
        b=d.cross(w)
        e=w*cos(tilt)+b*sin(tilt)
        end=point+d*scale
        q=e*(self.r.uniform(.33,.49)*scale)
        # Centre ridge and two cupped sides. These folded sprays are attached
        # at the twigs. None rotate to face the camera.
        t=d.cross(e)*(scale*self.r.uniform(.063,.174))
        self.add([tuple(p) for p in [point-q,point+t,point+q,end-q-t,end,end+q-t]],
                 [(0,1,4,3),(1,2,5,4)],key)
        self.uv.extend([(0,0),(.5,0),(1,0),(0,1),(.5,1),(1,1)])

    def veil(self,point,a,h):
        w=twig(a+pi/2,self.r.uniform(.43,.78),0)
        pts=[]
        for j in range(5):
            s=j/4
            c=point+twig(a,1.06*s-s*s*.6,-s*h)+w*(sin(s*pi*3)*.18)
            chord=(w+twig(a,.32*sin(s*3.9),0))*(.87-s*.27)
            pts.extend([tuple(c-chord),tuple(c+chord)])
            self.uv.extend([(0,s),(1,s)])
        self.add(pts,[(j,j+1,j+3,j+2) for j in range(0,8,2)],'streamer')

    def spire(self,key):
        """Tapered upright form, open at knee height, irregular branch whorls."""
        u=self.r.uniform
        a=u(-pi,pi)
        axis=[twig(a,.23*(h/15)**2,h) for h in (-.47,.23,1.26,3.5,6.03,9.1,12,14.5)]
        self.branch(axis,[.44,.305,.27,.24,.19,.139,.079,.02],9,True)
        for j in range(61):
            t=(j+.35)/61
            a0=j*2.39996+u(-.14,.14)
            reach=(.2+2.41*(1-t**1.23))*u(.86,1.1)
            base=twig(a,.23*t*t,2.68+11.65*t)
            end=base+twig(a0,reach,u(-.21,.39)+.44*t)
            mid=base.lerp(end,.49)+twig(a0+.95,.134,-.182)
            self.branch([base,mid,end],[.062-.026*t,.042-.014*t,.014],4)
            for i in range(4):
                p=mid.lerp(end,u(-.45,.71))
                self.spray(p,a0+u(-1.59,1.59),u(-.45,1.32),u(.89,1.88)*(1-.38*t),key,u(-.72,.72))
        for i in range(11):
            self.spray(axis[-1],a+i*2.4,u(.7,1.47),u(.69,1.5),key,u(-.42,1.1))

    def tree(self,key,kind):
        if kind=='spire':return self.spire(key)
        u=self.r.uniform
        willow=kind=='willow'
        street=kind=='street'
        bark='willowbark' if willow else 'bark'
        col='limegreen' if willow else key
        # A rounded flared trunk narrows and bends after its white lime band.
        count=9 if willow else 8 if street else 7
        sizes=[.43,.32,.28,.21,.14,.091,.032]
        tilt=u(-pi,pi)
        trunk=[twig(tilt,t*(2.8 if willow else 1),z) for t,z in
               [(0,-.54),(0,.20),(.038,1.25),(.18,2.76),(.28,4.23),(.17,5.57),(.34,7.01)]]
        if not willow:
            trunk=[p+twig(tilt+u(.93,1.92),u(.09,.35),0) if j>2 else p for j,p in enumerate(trunk)]
        self.branch(trunk,sizes,10,willow or street,bark)
        for i in range(5):
            a=tilt+i*tau/5
            self.branch([trunk[1]+Vector((0,0,.19)),twig(a,.54,-.06),twig(a,.94,-.25)],
                        [.168,.11,.029],5,bark=bark)
        for j in range(count+3):
            a=j*2.39996+u(-.22,.22)
            t=j/(count+2)
            start=trunk[3 if t<.36 else 4 if t<.69 else 5]
            lateral=u(2.06,2.73)*(1.-max(0,t-.64)*1.94)
            tip=trunk[4]+twig(a,lateral,
                (1.03+1.65*t if willow else .17+3.18*t)+u(-.3,.3))
            mid=start.lerp(tip,.43)+twig(a+1,.26,u(.0,.57))
            half=mid.lerp(tip,.53)+twig(a-.73,u(-.22,.22),u(-.22,.21))
            self.branch([start,mid,half,tip],[.136,.096,.062,.03],6,bark=bark)
            for k in range(3):
                base=(mid,half,tip)[k]
                beta=a+(k-1)*u(.82,1.35)+u(-.21,.21)
                fork=base+twig(beta,u(.55,1.13),u(.16,.96) if k!=2 else u(-.19,.44))
                joint=base.lerp(fork,.52)+twig(beta+.63,.23,.07)
                self.branch([base,joint,fork],[.055,.036,.014],4,bark=bark)
                for index in range(7 if street or willow else 6):
                    ang=beta+index*2.39996
                    pitch=u(-.63,.4) if index%3==0 else u(.35,1.46)
                    size=u(.90,1.76)
                    self.spray(fork.lerp(joint,u(.02,.65)),ang,pitch,size,col,u(-1.35,1.35))
                if willow:
                    for i in range(3):
                        ang=beta+u(-1.3,1.3)
                        self.veil(fork+twig(ang,u(0,.47),0),ang,
                                  min(fork.z-u(.92,1.7),u(3.32,5.42)))
        # Crown core is irregular, leaving openings between the major limbs.
        for j in range(14):
            ang=j*2.39996
            b=trunk[4 if j<6 else 5]
            self.spray(b,ang,u(.22,1.39),u(1.25,2.22),col,u(-.82,.84))

    def finish(self):
        ob=super().finish()
        m=ob.data
        # Restore origin at root rather than centre of the bounding box.
        m.transform(Matrix.Translation(ob.location))
        ob.location=(0,0,0)
        uv=np.array(self.uv,'f')[array(m.loops,'vertex_index',dtype='i')]
        m.uv_layers.new(name='Meters',do_init=False).data.foreach_set('uv',uv.ravel())
        m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),dtype=bool))
        m.update()
        return ob


def generate():
    """The blend and glTF both link the same mesh at many positions."""
    materials()
    rng=random.Random(87523)
    library={}
    for i,(code,x,y,z,r,kind,context) in enumerate(POSITIONS):
        key='camphor' if kind=='willow' else rng.choice(('camphor','laurel','camphor','limegreen'))
        variant=(key,kind,i%2)
        if variant not in library:
            b=Branches('树型 · '+str(len(library)+1),random.Random(len(library)*71671+753))
            b.tree(key,kind)
            obj=b.finish()
            library[variant]=obj.data
        else:
            obj=bpy.data.objects.new('Tree',library[variant])
            layer(PLANTS).objects.link(obj)
        obj.name=NAMES[code]+' · '+{'willow':'垂柳','street':'行道乔木','park':'常绿林','spire':'塔形乔木','wood':'山地乔木'}[kind]+f' {i+1:04d}'
        obj.location=(x,y,z)
        obj.rotation_euler.z=rng.random()*tau
        height=(r+.26)/4.08
        scale=r/4.12
        if kind=='street':
            scale*=1.18
            height*=1.28
        if kind=='wood':
            scale*=1.26
            height*=1.34
        if kind=='spire':
            scale=r/3.15
            height*=1.19
        obj.scale=(scale,scale*rng.uniform(.89,1.06),max(.78,height*rng.uniform(.9,1.09)))
        obj['campus']=code
        obj['layer']=PLANTS
        obj['role']='trees'
        obj['canopy']=kind
        if context:obj['context']=True
    return dict(placements=len(POSITIONS),meshes=len(library),
                willows=sum(p[-2]=='willow' for p in POSITIONS))
