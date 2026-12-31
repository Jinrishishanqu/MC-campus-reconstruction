"""Build one editable scene, one interoperable binary and a common register."""
import argparse
import csv
import json
import math
import os
from collections import Counter
from pathlib import Path

from layout import (BORDERS, Ground, DATA, NORTH, NAMES, OIDS, ENTRIES, FOOTHILLS,
                    OMITTED, FEATURES, NORTH_ROADS, NORTH_WATER, OUT, EXTRA, ROOT, DATUM)
from extract import ATTR
os.environ.setdefault('BLENDER_USER_RESOURCES',str(ROOT/'build/runtime'))
os.environ.setdefault('BLENDER_USER_EXTENSIONS',str(ROOT/'build/runtime/extensions'))
import build as base
from build import bpy, siteplan, sport, msg
import geometry
import architecture
import buildings
import axis
import landscape
import ridge
import south
import arenas
import museum
import athletics
import courts
import trees as arboretum
import surfaces
import schools
import fixtures
import lecture
import commons
import terraces
import crossings
from works import SITES,build_sites

from frames import VIEWS,SOUTH,STREETS
from interiors import render as indoor
from interiors import studies
from interiors.cameras import INTERIOR
ORIGINAL={k:r[-1] for k,r in SOUTH.items()}


def xiaoxiang(ground):
    from xiao_grade import PADS as graded
    from northwest import PADS as northpads
    revised=set(graded)|set(northpads)
    schools.teaching(ground)
    architecture.library()
    architecture.others(south.REVISIONS,south.CUSTOM,museum.build)
    arenas.halls()
    sport.bowl(crossings.PASSAGES,legacy_masts=False)
    terraces.site(ground,(*(p.buffer(3) for p in SITES.values()),geometry.box(714,-432,847,-400),
                            geometry.box(454,-755,530,-687),geometry.box(138,-769,205,-745),
                            geometry.box(402,-666,494,-594),geometry.box(480,-635,503,-600)))
    roles={'01':'land','02':'ground','07':'pitch','08':'trees'}
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH':continue
        ob['campus']='XX'
        if ob.get('role') in ('fitting','inside','detail') and ob.get('parent_osm'):
            terraces.move(ob,ground)
            continue
        ob['role']=roles.get(ob['layer'][:2],'building')
        if ob['role']=='building' and not ob.get('osm'):
            ob['role']='attachment'
        if '东门' in ob.name or '桥面' in ob.name:
            ob['role']='detail'
        if ob['role']=='building' and int(ob['osm'].split('/')[1]) in revised:
            ob['refs']=ob.get('refs','OSM')+' / XDCAD'
            ob['notes']=ob.get('notes','')+' 总图标高用于场坪拟合。'
        if '新校体育场' in ob.name:
            ob.name=ob.name.replace('新校体育场','潇湘体育场')
            ob['refs']+=' / RUN / RUNMAP'
            ob['notes']+='。西南入口按比赛路线定位，其余通道示意。'
        if '玉带湖' in ob.name:
            ob.name='潇湘 · 玉带河、天鹅湖与场馆水岸'
            ob['refs']='GREEN / REFLECT / RLXXB / OSM'
            ob['notes']='水系沿用地图六处轮廓。参考东岸旧图局部水线拟合玉带河水面，场馆侧另估。'
        if '南翼 · 报告厅' in ob.name:
            ob['source_name']=ob.name
            ob.name='图书馆 | 南翼 · 中南讲堂'
            ob['refs']+=' / '+lecture.REFS
            ob['notes']+='。中南讲堂位于南翼，座席区通高，内部楼层与格局待核。'
        if ob.get('osm')=='way/382786880':
            ob['refs']+=' / WALK-11'
        terraces.move(ob,ground)
    terraces.hillside(ground)
    terraces.wenqu(ground)
    south.faculties.forecourt(ground)
    missing=[i for i,t in geometry.tags.items() if 'building' in t
             and geometry.source[i] not in [a[0] for a in architecture.assets]]
    assert not missing,missing


def street_cameras():
    from mathutils import Vector
    for key,(_,eye,target,lens) in STREETS.items():
        name='Walk'+key
        camera=bpy.data.objects.get(name) or base.camera(name,target,1,0,0)
        camera.data.type='PERSP'
        camera.data.lens=lens
        camera.data.sensor_width=36
        camera.data.clip_start=.075
        camera.location=Vector(eye)
        camera.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()


def lighting(scene):
    # Preserve soft studio illumination. Give ground cameras a separate
    # visible sky, so the gradient does not tint the model or its scale sheet.
    nodes=scene.world.node_tree.nodes
    join=scene.world.node_tree.links.new
    coord=nodes.new('ShaderNodeTexCoord')
    axis=nodes.new('ShaderNodeSeparateXYZ')
    join(coord.outputs['Generated'],axis.inputs[0])
    ramp=nodes.new('ShaderNodeValToRGB')
    r=ramp.color_ramp
    r.elements[0].color=(1.23,1.56,1.86,1)
    r.elements[1].color=(.047,.25,.62,1)
    r.elements.new(.18).color=(.48,.89,1.47,1)
    r.elements.new(.58).color=(.166,.57,1.21,1)
    join(axis.outputs['Z'],ramp.inputs['Fac'])
    back=nodes.new('ShaderNodeBackground')
    join(ramp.outputs[0],back.inputs[0])
    ray=nodes.new('ShaderNodeLightPath')
    mix=nodes.new('ShaderNodeMixShader')
    join(ray.outputs['Is Camera Ray'],mix.inputs[0])
    join(nodes['Background'].outputs[0],mix.inputs[1])
    join(back.outputs[0],mix.inputs[2])
    join(mix.outputs[0],nodes['World Output'].inputs['Surface'])
    for k,m in geometry.MATERIALS.items():
        bs=m.node_tree.nodes.get('Principled BSDF')
        if k in ('sheetglass','iceglass'):
            bs.inputs['Roughness'].default_value=.124
            bs.inputs['Metallic'].default_value=.16
            bs.inputs['Alpha'].default_value=.31 if k=='sheetglass' else .57
            m.surface_render_method='BLENDED'
            m.use_backface_culling=False
        if k in ('glass','sky','blue','shade','inkblue'):
            bs.inputs['Roughness'].default_value=.23
            bs.inputs['Specular IOR Level'].default_value=.44
        elif k in ('metal','pewter','zinc','gold','brass'):
            bs.inputs['Roughness'].default_value=.46
            bs.inputs['Metallic'].default_value=.31
        elif k=='water':
            bs.inputs['Specular IOR Level'].default_value=.49
            bs.inputs['Roughness'].default_value=.19


def studio():
    s=bpy.context.scene
    base.studio(s)
    lighting(s)
    indoor.lamps()
    for name,(target,width,az,elev,_) in VIEWS.items():
        base.camera(name,target,width,az,elev)
    street_cameras()
    bpy.data.objects['Studio floor'].scale=(2.,2.,1.)
    s.camera=bpy.data.objects['Trio']
    s['attribution']=ATTR+' · '+EXTRA
    s['model']='中南大学 · 潇湘、麓南、岳麓山 | v0.3 · 建筑与分层空间'
    s.render.resolution_y=round(s.render.resolution_x*VIEWS['Trio'][-1])
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                r=area.spaces.active.region_3d
                r.view_distance=2300
                r.view_location=VIEWS['Trio'][0]
                r.view_rotation=s.camera.rotation_euler.to_quaternion()
    bpy.context.view_layer.update()


def registry(meshes,folder):
    rows=[]
    for ob in meshes:
        if ob['role']!='building':continue
        code=ob['campus']
        osm=ob['osm']
        if code=='XX':
            candidates=[a for a in architecture.assets if a[0]==osm]
            _,_,_,_,area,x,y,*_=next(a for a in candidates if len(candidates)==1 or a[1]==ob.get('source_name',ob.name))
        else:
            g=NORTH[int(osm.split('/')[1])].shape
            area,x,y=round(g.area,1),round(g.centroid.x,1),round(g.centroid.y,1)
        rows.append([NAMES[code],osm,ob.name,ob['floors'],ob['height_m'],area,x,y,
            ob.get('base_m',0),ob['basis'],ob['refs'],ob['notes']])
    assert len(rows)==len(architecture.assets)+len(ENTRIES)
    with (folder/'parameters.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['校区','OSM 编号','对象','层数或构成','控制高 m','参考轮廓面积 m²',
                         '中心东 m','中心北 m','相对地坪 m','依据','资料编号','备注'])
        writer.writerows(rows)
    return Counter(row[0] for row in rows),len(set(row[1] for row in rows))


def make(folder,export):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    msg('Xiaoxiang')
    ground=Ground()
    xiaoxiang(ground)
    courts.xiaoxiang(ground)
    athletics.main_field()
    athletics.north_field(ground)
    msg('Lunan and Yuelu')
    buildings.generate(ground)
    trees=landscape.generate(ground)
    commons.draw(ground)
    axis.island(ground)
    crossings.build(ground)
    build_sites(ground)
    lecture.model()
    msg('Mountain background')
    mountain=ridge.generate(ground)
    msg('Instancing trees')
    planting=arboretum.generate()
    fittings=fixtures.emit()
    landscape.forecourt.seat(bpy.context.scene.objects)
    msg('Cameras')
    studio()
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name!='Studio floor']
    for ob in meshes:
        assert all(math.isfinite(f) for v in ob.bound_box for f in v),ob.name
        assert len(ob.data.polygons)>0 and ob['role'] and ob['campus'],ob.name
    msg("Applying real-scale finishes")
    materials=surfaces.finish(meshes)+len(arboretum.CUTOUTS)
    per_campus,unique=registry(meshes,folder)
    counts={code:dict(Counter(k for c,k,i,g,p in FEATURES if c==code)) for code in ('YL','LN','LINK')}
    metrics=dict(version='0.3',texture_images=materials,site_m2={NAMES[c]:round(g.area,1) for c,g in BORDERS.items()},
        total_m2=round(sum(g.area for g in BORDERS.values()),1),
        terrain_datum_m=DATUM,mountain=mountain,foothills_outside_m2=round(FOOTHILLS.area,1),
        building_features=unique,building_parts=per_campus,skipped_envelopes=OMITTED,
        north_features=counts,north_water_m2=round(sum(g.area for g in NORTH_WATER.values()),1),
        roads_north_m=round(sum(g.length for c,i,g,p in NORTH_ROADS),1),
        trees_north=trees,south=siteplan.stats,
        planting=planting,fixtures=fittings,willows=planting['willows'],
        objects=len(meshes),vertices=sum(len(o.data.vertices) for o in meshes),
        triangles=sum(len(o.data.loop_triangles) for o in meshes),
        south_source_date=geometry.SRC['timestamp'],
        north_source_date=json.loads((DATA/'north.geojson').read_bytes())['retrieval_date'],
        projection=geometry.PROJ,attribution=bpy.context.scene['attribution'])
    msg(metrics)
    (folder/'metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n','utf-8')
    for ob in meshes:
        if ob['role']=='ridge':
            ob.hide_render=True
            ob.hide_set(True)
    bpy.context.preferences.filepaths.save_version=0
    with studies.separate(bpy.context.scene,INTERIOR):
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/'CSU.blend'),compress=True)
    if export:export_glb(folder,meshes)
    msg('Saved')


def export_glb(folder,meshes):
    # With tens of thousands of seats and trees, hide_set on every object
    # invalidates the view layer once per instance. Change it in a batch.
    msg('Selecting campus meshes')
    for ob in meshes:
        if ob['role']=='ridge':ob.hide_set(False)
    bpy.ops.object.select_by_type(type='MESH',extend=False)
    bpy.data.objects['Studio floor'].select_set(False)
    for ob in meshes:
        if ob.hide_render:ob.hide_render=False
    assert set(bpy.context.selected_objects)==set(meshes)
    msg('Exporting GLB')
    result=bpy.ops.export_scene.gltf(filepath=str(folder/'CSU.glb'),use_selection=True,
        export_format='GLB',export_cameras=False,export_lights=False,export_extras=True,
        export_yup=True,export_animations=False,export_texcoords=True,export_normals=True,
        export_copyright=bpy.context.scene['attribution'])
    assert 'FINISHED' in result,result
    studies.partition(folder/'CSU.glb')
    bpy.ops.object.select_all(action='DESELECT')


def render(folder,views,width,samples,suffix,device,clay=False):
    if clay:
        mat=bpy.data.materials.new('Study | 无贴图素模')
        mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(.69,.659,.584,1)
        bs.inputs['Roughness'].default_value=.93
        # A view layer override seals the truss behind opaque glass. Hide
        # transparent panes only. Nothing is edited in the saved source.
        clear=bpy.data.materials.new('Study | 透明围护隐藏')
        clear.use_nodes=True
        t=clear.node_tree
        transparent=t.nodes.new('ShaderNodeBsdfTransparent')
        t.links.new(transparent.outputs[0],t.nodes['Material Output'].inputs[0])
        seen=set()
        for o in bpy.context.scene.objects:
            if o.get('role') in ('trees','planting'):
                o.hide_render=True
            elif o.type=='MESH' and o.data not in seen:
                seen.add(o.data)
                slots=o.data.materials
                for j in range(len(slots)):
                    slots[j]=clear if slots[j].name in ('sheetglass','iceglass','poolwater','bclear','displayglass','bprivacy','earthpane','reflect','earthclear') else mat
        s=bpy.context.scene
        s.view_settings.exposure=-.09
        s.world.node_tree.nodes['Background'].inputs[1].default_value=.48
        s.cycles.use_fast_gi=True
        s.cycles.ao_bounces=2
        suffix+= 'Clay'
    if not clay:
        # Transmitted light through thin leaves. Keep this Cycles-specific
        # approximation out of the material graph exported to glTF.
        for k in arboretum.CUTOUTS:
            t=bpy.data.materials[k].node_tree
            out=t.nodes['Material Output'].inputs['Surface']
            links=t.links
            bs=out.links[0].from_socket
            ray=t.nodes.new('ShaderNodeLightPath')
            strength=t.nodes.new('ShaderNodeMath')
            strength.operation='MULTIPLY'
            strength.inputs[1].default_value=.53
            mix=t.nodes.new('ShaderNodeMixShader')
            light=t.nodes.new('ShaderNodeBsdfTransparent')
            links.new(ray.outputs['Is Shadow Ray'],strength.inputs[0])
            links.new(strength.outputs[0],mix.inputs[0])
            links.new(bs,mix.inputs[1])
            links.new(light.outputs[0],mix.inputs[2])
            links.new(mix.outputs[0],out)
    msg('RENDER_PID '+str(os.getpid()))
    if device!='CPU' and views:
        pref=bpy.context.preferences.addons['cycles'].preferences
        pref.compute_device_type=device
        pref.refresh_devices()
        for dev in pref.devices:
            dev.use=(dev.type==device)
        if not any(dev.use for dev in pref.devices):
            raise RuntimeError('Requested rendering device is unavailable: '+device)
        msg(device+' '+str([dev.name for dev in pref.devices if dev.use]))
    s=bpy.context.scene
    s.cycles.device='CPU' if device=='CPU' else 'GPU'
    s.cycles.samples=samples
    s.cycles.transparent_max_bounces=26
    s.cycles.max_bounces=4
    s.cycles.diffuse_bounces=3
    if any(name.startswith('Walk') for name in views):street_cameras()
    for name in views:
        msg('Rendering '+name)
        s.camera=bpy.data.objects[name]
        ratio=.6 if name.startswith('Walk') else (ORIGINAL[name] if name in ORIGINAL else VIEWS[name][-1])
        s.render.resolution_x=width
        s.render.resolution_y=round(width*ratio)
        s.render.filepath=str(folder/(name+suffix+'.png'))
        ridge_objects=[o for o in s.objects if o.get('role')=='ridge']
        for o in ridge_objects:o.hide_render=not (name.startswith('Walk') or name=='Mountain')
        with indoor.prepare(s,name):
            bpy.ops.render.render(write_still=True)
        from PIL import Image, ImageStat
        with Image.open(s.render.filepath) as frame:
            stat=ImageStat.Stat(frame.convert('L'))
            if stat.stddev[0]<2 or stat.mean[0]<4 or stat.mean[0]>252:
                raise ValueError(f'{name} appears blank. Inspect eye position and view direction.')
        msg('Rendered '+name)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=OUT)
    ap.add_argument('--clay',action='store_true',help='Inspect physical relief without textures and trees.')
    ap.add_argument('--reuse',action='store_true')
    ap.add_argument('--no-glb',action='store_true')
    ap.add_argument('--views',nargs='*',choices=list(VIEWS)+list(ORIGINAL)+['Walk'+k for k in STREETS],default=[])
    ap.add_argument('--device',choices=['CPU','OPTIX','CUDA'],default='CPU')
    ap.add_argument('--width',type=int,default=1920)
    ap.add_argument('--samples',type=int,default=8)
    ap.add_argument('--suffix',default='')
    args=ap.parse_args()
    folder=args.out.resolve()
    folder.mkdir(exist_ok=True,parents=True)
    if args.reuse:bpy.ops.wm.open_mainfile(filepath=str(folder/'CSU.blend'))
    else:make(folder,not args.no_glb)
    render(folder,args.views,args.width,args.samples,args.suffix,args.device,args.clay)
