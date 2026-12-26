"""Reproducible Xiaoxiang site model. Use the pinned CPython environment."""
import os,sys,math,time,json,argparse
from pathlib import Path
from math import sin,cos,radians
HERE=Path(__file__).resolve().parent
out=HERE.parent/'output'/'xiaoxiang'
out.mkdir(parents=True,exist_ok=True)
os.environ.setdefault('BLENDER_USER_RESOURCES',str(out/'.runtime'))
os.environ.setdefault('BLENDER_USER_EXTENSIONS',str(out/'.runtime/extensions'))
from architecture import *
import siteplan, sport
start=time.monotonic()
def msg(t):print(f'{time.monotonic()-start:.1f}s  {t}',flush=True)

def camera(name,target,width,az,elev):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d)
    layer('09 | 视角与光照').objects.link(o)
    d.type='ORTHO';d.ortho_scale=width;d.clip_end=7500;d.clip_start=.5
    z=radians(az);e=radians(elev)
    v=Vector((sin(z)*cos(e),-cos(z)*cos(e),sin(e)))
    o.location=Vector(target)+v*3300
    o.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    if name=='Plan':
        o.location=Vector(target)+Vector((0,0,3300))
        o.rotation_euler=(0,0,0)
    return o

def studio(s):
    for name,t,w,a,e in [
      ('Campus',(-254,-38,2),2720,-46,51),
      ('Core',(121,-508,6),825,17,38),
      ('Teaching',(73,-555,9),354,12,29),
      ('Library',(312,-499,14),250,-58,24),
      ('Museum',(638,-371,8),147,52,23),
      ('Arena',(-586,-6,5),636,35,43),
      ('Plan',(-5,18,0),2105,0,89.999)]:
        camera(name,t,w,a,e)
    s.camera=bpy.data.objects['Campus']
    s.unit_settings.system='METRIC'
    s.unit_settings.scale_length=1.
    s.world=bpy.data.worlds.new('Diffuse sky')
    s.world.use_nodes=True
    bg=s.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.83,.895,1,1)
    bg.inputs[1].default_value=.71
    l=bpy.data.lights.new('Daylight','SUN')
    l.energy=3.2;l.angle=radians(5.0);l.color=(1,.945,.86)
    sun=bpy.data.objects.new('Daylight',l);layer('09 | 视角与光照').objects.link(sun)
    sun.rotation_euler=Vector((.66,.83,-1.05)).to_track_quat('-Z','Y').to_euler()
    m=Mesh('09 | 视角与光照','Studio floor')
    m.block(0,0,11800,11800,-8,-5.75,'paper')
    plane=m.finish();plane.hide_set(True);plane.hide_render=False
    s.render.engine='CYCLES'
    s.cycles.device='CPU';s.cycles.use_denoising=True;s.cycles.max_bounces=2
    s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
    s.render.threads_mode='FIXED';s.render.threads=min(7,os.cpu_count() or 4)
    s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.resolution_x=1920;s.render.resolution_y=1080
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=.15
    s['attribution']=SRC['attribution']
    s['local_projection']=PROJ
    s['model']='CSU Xiaoxiang • v0.1 • interpreted massing, not a survey'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.clip_end=10000;space.clip_start=.25
                space.shading.type='SOLID';space.shading.color_type='MATERIAL'
                space.shading.light='STUDIO';space.shading.show_cavity=True
                space.overlay.show_floor=False;space.overlay.show_axis_x=False;space.overlay.show_axis_y=False
                region=space.region_3d
                region.view_distance=604;region.view_location=(78,-524,4)
                region.view_rotation=bpy.data.objects['Core'].rotation_euler.to_quaternion()
                region.view_perspective='ORTHO'
    bpy.context.view_layer.update()

def make(folder,glb=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    msg('Architecture')
    teaching();library();others()
    msg('Sports')
    sport.halls();sport.bowl();sport.courts()
    msg('Ground and paths')
    plan=siteplan.details()
    msg('Planting')
    siteplan.plants(plan)
    studio(bpy.context.scene)
    write_register(folder)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name!='Studio floor']
    metrics=dict(siteplan.stats,features=len(G),build_features=len(set(a[0] for a in assets)),
          objects=len(meshes),verts=sum(len(o.data.vertices) for o in meshes),
          triangles=sum(len(o.data.loop_triangles) for o in meshes),source_date=SRC['timestamp'])
    missing=[i for i,t in tags.items() if 'building' in t and source[i] not in [a[0] for a in assets]]
    assert not missing,missing
    for ob in meshes:
        assert all(math.isfinite(f) for v in ob.bound_box for f in v),ob.name
        assert len(ob.data.polygons)>0,ob.name
    msg(metrics)
    (folder/'metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n','utf-8')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Xiaoxiang.blend'),compress=True)
    if glb:
        bpy.ops.object.select_all(action='DESELECT')
        for ob in meshes:ob.select_set(True)
        status=bpy.ops.export_scene.gltf(filepath=str(folder/'Xiaoxiang.glb'),use_selection=True,export_format='GLB',
              export_cameras=False,export_lights=False,export_extras=True,export_yup=True,
              export_animations=False,export_texcoords=False,export_normals=True,
              export_copyright=SRC['attribution'])
        assert 'FINISHED' in status,status
        bpy.ops.object.select_all(action='DESELECT')
    msg('Saved')
def render(folder,views,res,samples,suffix=''):
    s=bpy.context.scene
    s.cycles.samples=samples
    for name in views:
        msg('Rendering '+name)
        s.camera=bpy.data.objects[name]
        s.render.resolution_x=res
        s.render.resolution_y=round(res*({'Campus':.55,'Plan':.945,'Core':.578,'Arena':.70,'Teaching':.635,'Library':.675,'Museum':.65}[name]))
        s.render.filepath=str(folder/(name+suffix+'.png'))
        bpy.ops.render.render(write_still=True)
        msg('Rendered '+name)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=out)
    ap.add_argument('--reuse',action='store_true')
    ap.add_argument('--no-glb',action='store_true')
    ap.add_argument('--views',nargs='*',default=[])
    ap.add_argument('--width',type=int,default=1800)
    ap.add_argument('--samples',type=int,default=6)
    ap.add_argument('--suffix',default='')
    arg=ap.parse_args()
    folder=arg.out.resolve()
    folder.mkdir(parents=True,exist_ok=True)
    if arg.reuse:bpy.ops.wm.open_mainfile(filepath=str(folder/'Xiaoxiang.blend'))
    else:make(folder,not arg.no_glb)
    render(folder,arg.views,arg.width,arg.samples,arg.suffix)
