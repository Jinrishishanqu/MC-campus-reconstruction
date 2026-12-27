"""Render-only switches, never persistent edits to the delivered model."""
from contextlib import contextmanager

import bpy

from .cameras import CUTS,LIGHTS
from geometry import MATERIALS


def lamps():
    for key,rough,metal in [('inox',.24,.52),('cafeceiling',.29,.33),('steamtable',.35,.59),
                            ('orangechair',.42,.06),('oak',.56,.13),('linoleum',.3,.11),
                            ('striplight',.19,.03)]:
        m=MATERIALS.get(key)
        if m:
            bs=m.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Metallic'].default_value=metal
            bs.inputs['Roughness'].default_value=rough
    for key,amount in [('striplight',2.15),('boardlight',2.3),('lampgold',4.8),('stageled',.55)]:
        m=MATERIALS.get(key)
        if m:
            bs=m.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Emission Color'].default_value=m.diffuse_color
            bs.inputs['Emission Strength'].default_value=amount


@contextmanager
def prepare(scene,name):
    hidden=[]
    temp=[]
    try:
        if name in CUTS:
            building,level=CUTS[name]
            owner='way/'+str(building)
            for o in scene.objects:
                if o.type!='MESH' or o.hide_render or o.name=='Studio floor':continue
                if (o.get('role')=='inside' and o.get('parent_osm')==owner and
                        o.get('storey')==level and not o.get('ceiling')):continue
                hidden.append(o)
            assert len(hidden)<sum(1 for o in scene.objects if o.type=='MESH' and
                                  not o.hide_render and o.name!='Studio floor'),name
            for o in hidden:o.hide_render=True
        # Temporary area lights only for the corresponding walkthrough.
        for point,energy,size,color in LIGHTS.get(name,[]):
            light=bpy.data.lights.new(name+' fill','AREA')
            light.shape='DISK'
            light.energy=energy
            light.color=color
            light.size=size
            obj=bpy.data.objects.new(name+' fill',light)
            obj.location=point
            scene.collection.objects.link(obj)
            temp.append(obj)
        yield
    finally:
        for o in hidden:o.hide_render=False
        for o in temp:
            lamp=o.data
            bpy.data.objects.remove(o,do_unlink=True)
            bpy.data.lights.remove(lamp)
