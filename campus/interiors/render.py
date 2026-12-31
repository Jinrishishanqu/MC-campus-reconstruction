"""Render-only switches, never persistent edits to the delivered model."""
from contextlib import contextmanager

import bpy

from .cameras import CUTS,LIGHTS,SPORT_LAYOUTS,INTERIOR
from . import studies
from geometry import MATERIALS


def passage_lights(scene,name):
    """Sample real strip fixtures in the camera's gallery or bridge.

    These lights are used for a Cycles walkthrough only. In particular the
    open B court has luminaires on its two banks, not over the short span.
    """
    if name not in ('WalkTeachAB','WalkTeachBC','WalkTeachCD',
                    'WalkTeachCourt','WalkTeachWalk','WalkTeachSouth'):
        return
    import numpy as np
    from . import teaching_plan as plan
    x,_,z=scene.camera.location
    pair=name[-2:]
    across=pair in ('AB','BC','CD')
    court=name in ('WalkTeachCourt','WalkTeachWalk')
    if across:
        link=min(plan.links(pair),key=lambda p:abs(p.x-x))
        left,right=link.x-.1,link.x+.1
        lanes=[(link.south,link.north)]
    else:
        wing='B' if court else 'C'
        if court:
            middle=min(plan.COURTS,key=lambda q:abs(x-(q[0]+q[1])*.5))
            left,right=middle[0]-5,middle[1]+5
        else:left,right=x-46,x+6
        lanes=[(v-.1,v+.1) for v in plan.CORRIDOR_LIGHTS[wing]]
    # A daylight bridge has light from both sides. Keep the truss shadows
    # and illuminate every visible floor around the open court equally.
    power=62 if across else 52 if court else 155
    for obj in scene.objects:
        if obj.type!='MESH' or obj.hide_render or obj.get('family'):continue
        mesh=obj.data
        slot=mesh.materials.find('striplight')
        if slot<0:continue
        indices=np.empty(len(mesh.polygons),dtype=np.int32)
        mesh.polygons.foreach_get('material_index',indices)
        for index in np.flatnonzero(indices==slot):
            face=mesh.polygons[int(index)]
            if face.normal.z>-.99:continue
            a,b,h=obj.matrix_world@face.center
            if not left<=a<=right or (not court and not z+.65<h<z+3):continue
            if not any(low<=b<=high for low,high in lanes):continue
            corners=[obj.matrix_world@mesh.vertices[i].co for i in face.vertices]
            size=tuple(max(p[i] for p in corners)-min(p[i] for p in corners) for i in (0,1))
            yield (a,b,h-.025),face.area*power,size,(1,.953,.878)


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
        for point,energy,size,color in (*LIGHTS.get(name,()),*passage_lights(scene,name)):
            light=bpy.data.lights.new(name+' fill','AREA')
            if isinstance(size,tuple):
                light.shape='RECTANGLE'
                light.size,light.size_y=size
            else:
                light.shape='DISK'
                light.size=size
            light.energy=energy
            light.color=color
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
