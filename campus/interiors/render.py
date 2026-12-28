"""Render-only switches, never persistent edits to the delivered model."""
from contextlib import contextmanager

import bpy

from .cameras import CUTS,LIGHTS,SPORT_LAYOUTS,INTERIOR
from . import studies
from geometry import MATERIALS


def lamps():
    for surface,opacity in [('poolwater',.32),('bclear',.167),('displayglass',.066),('bprivacy',.42),('earthpane',.625),('reflect',.47),('earthclear',.155)]:
        if surface not in MATERIALS:continue
        m=MATERIALS[surface]
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Roughness'].default_value=.114
        bs.inputs['Specular IOR Level'].default_value=.34
        bs.inputs['Alpha'].default_value=opacity
        m.surface_render_method='BLENDED'
        m.use_backface_culling=False
    for key,rough,metal in [('bfold',.38,.24),('bmetal',.33,.42),('bglass',.18,.26),('bbronze',.39,.24),
                            ('limestonegrey',.48,.163),('granito',.26,.193),('earthbeige',.33,.08),
                            ('parkfloor',.53,.076),('lapjoint',.42,.23),('citygrey',.375,.184),
                            ('bseat',.757,.018),('bmarble',.33,.04),('inox',.24,.52),('cafeceiling',.29,.33),('steamtable',.35,.59),
                            ('orangechair',.42,.06),('oak',.56,.13),('linoleum',.3,.11),
                            ('gallerytile',.38,.081),('darkfloor',.352,.147),('specgold',.238,.551),
                            ('speccopper',.36,.64),('specsilver',.36,.433),('specquartz',.239,.152),
                            ('specsage',.251,.132),('specsalt',.265,.069),('bonecast',.53,.013),
                            ('spheremetal',.147,.88),('minegranite',.404,.079),('striplight',.19,.03)]:
        m=MATERIALS.get(key)
        if m:
            bs=m.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Metallic'].default_value=metal
            bs.inputs['Roughness'].default_value=rough
    for key,amount in [('striplight',2.15),('boardlight',2.3),('lampgold',4.8),('stageled',.55),('lilac',2.4),
                       ('museumled',1.53),('planetblue',.48),('starwhite',2.35)]:
        m=MATERIALS.get(key)
        if m:
            bs=m.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Emission Color'].default_value=m.diffuse_color
            bs.inputs['Emission Strength'].default_value=amount


@contextmanager
def prepare(scene,name):
    hidden=[]
    temp=[]
    isolated=None
    moved=[]
    mode=SPORT_LAYOUTS.get(name)
    study=INTERIOR.get(name,(None,None))[1]
    if study not in studies.LABELS:study=None
    added=None
    try:
        # --reuse opens a file with the unplaced rooms in their own scenes.
        if study:
            group=bpy.data.collections[studies.group(study)]
            if group.name not in scene.collection.children:
                scene.collection.children.link(group)
                added=group
        else:
            for key in studies.LABELS:
                group=scene.collection.children.get(studies.group(key))
                if group and not group.hide_render:
                    group.hide_render=True
                    hidden.append(group)
        if mode:
            for o in scene.objects:
                if name not in CUTS and o.get('folds') and not o.hide_render:
                    hidden.append(o)
                    o.hide_render=True
                if o.get('deploy') in (mode,'practice'):
                    moved.append((o,o.location.copy()))
                    o.location.x+=o['practice_dx']
                    o.location.y+=o['practice_dy']
        if name in CUTS or study:
            building,level=INTERIOR[name][:2]
            owner='way/'+str(building)
            # Changing hide_render on 20,000+ instances invalidates the graph
            # 20,000+ times. Hide their root layers and link the selected
            # storey into a temporary, visible collection instead.
            selected=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and
                      o.get('role')=='inside' and o.get('parent_osm')==owner and
                      o.get('storey')==level and (name not in CUTS or not o.get('ceiling')) and not (mode and o.get('folds'))]
            assert selected,name
            isolated=bpy.data.collections.new('Section · '+name)
            for o in selected:isolated.objects.link(o)
            for c in scene.collection.children:
                if c.hide_render:continue
                if all(o.type=='MESH' and o.name!='Studio floor' for o in c.all_objects):
                    hidden.append(c)
                else:
                    hidden.extend(o for o in c.all_objects if o.type=='MESH' and not o.hide_render
                                  and o.name!='Studio floor' and o not in selected)
            hidden.extend(o for o in scene.collection.objects if o.type=='MESH' and not o.hide_render
                          and o.name!='Studio floor' and o not in selected)
            for o in hidden:o.hide_render=True
            scene.collection.children.link(isolated)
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
        for o,pos in moved:o.location=pos
        if isolated:bpy.data.collections.remove(isolated)
        if added:scene.collection.children.unlink(added)
        for o in hidden:o.hide_render=False
        for o in temp:
            lamp=o.data
            bpy.data.objects.remove(o,do_unlink=True)
            bpy.data.lights.remove(lamp)
