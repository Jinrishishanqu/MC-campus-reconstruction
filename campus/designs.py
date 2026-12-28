"""Build three independent references from the closed batch of drawing data.
The display arrangement has local origins. It is not campus placement.
"""
import argparse,json,math,os
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import Polygon,box
import bpy
from mathutils import Vector
import assemble as campus
from geometry import Mesh
from buildings import Local
from fixtures import place,emit
from interiors import assembly_hall,academic
from craft import pipe

DATA=json.loads((Path(__file__).parent/'data/batch.json').read_bytes())
PALETTE=campus.geometry.PALETTE
PALETTE.update(designstone='aab4ad',designwood='a57951',designsteel='8b999f',designpaver='d6d0c4')
GROUP='01 | 设计参考 · 独立坐标'
NOTE='展示排列使用独立坐标。来源为公开设计图，未核实现场安装。高度含估值，详见各物件属性。'


def piece(title,code,refs):
    mesh=Mesh(GROUP,title,campus=code,role='design',refs=refs,notes=NOTE)
    return Local(mesh,0,0,0)


def bench(q,length=3,depth=.6,height=.45,slats=False):
    if not slats:
        q.block(0,0,length,depth,height-.18,height,'designstone')
        for s in (-1,1):q.block(s*(length/2-.32),0,.25,depth-.12,0,height-.18,'designstone')
    else:
        for x in (-length/2+.29,length/2-.29):
            q.block(x,0,.10,depth-.04,0,height-.06,'designsteel')
            q.block(x,0,.18,depth-.14,-.06,.043,'pewter')
        for y in np.arange(-depth/2+.054,depth/2,.082):
            q.block(0,y,length,.067,height-.059,height,'designwood')


def planter(q,w=1.5,d=.6,h=.5):
    shell=box(-w/2,-d/2,w/2,d/2)
    q.m.prism(shell.difference(shell.buffer(-.026)),0,h,'inox')
    q.m.prism(shell.buffer(-.043),h-.15,h-.11,'soil')
    for s in (-1,1):
        q.block(s*(w/2-.14),0,.05,d-.04,0,.05,'designsteel')
        q.block(s*(w/2-.016),0,.032,d+.034,h-.028,h,'inox')
    for j in range(4):
        x=(j-1.5)*.255
        q.block(x,0,.071,.186,h-.12,h+.091,'hedge')


def sample_lights():
    for pos,power,size in [((0,3,10),1300,10),((-10,-5,5),850,8),((10,0,7),850,8)]:
        light=bpy.data.lights.new('展台补光','AREA');light.energy=power;light.size=size
        obj=bpy.data.objects.new('展台补光',light);bpy.context.scene.collection.objects.link(obj);obj.location=pos
        obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()


def cross():
    q=piece('交叉学科大楼 · 报告厅可读座椅图块','YL','YLCROSS')
    q.m.props.update(design_capacity=516,decoded_audience=512,decoded_reverse=9,
       notes='521个同名图块中512个朝向台口、9个反向。椅子平面位置来自图块，标高、踏步与外围墙高拟合。')
    seats=DATA['cross_hall']['seats']
    from collections import Counter
    counts=Counter(round(y,3)for x,y,a,rev in seats if not rev)
    rows=sorted((y for y,n in counts.items()if n>10),reverse=True)
    assert len(rows)==17
    # Slab boundaries are midway between the actual row centres. Tiers
    # are estimates because this partial plan does not register a section.
    zs={}
    for j,y in enumerate(rows):zs[y]=j*.15
    for j,y in enumerate(rows):
        a=y+.52 if j==0 else (y+rows[j-1])/2
        b=y-.54 if j==len(rows)-1 else (y+rows[j+1])/2
        z=zs[y]
        q.block(0,(a+b)/2,23.7,a-b,-.22,z,'creamfloor')
        for s in (-1,1):q.block(s*11.61,(a+b)/2,.23,a-b,z,z+1.05,'designstone')
    q.block(0,3.195,23.7,8.23,-.22,.73,'woodfloor')
    q.block(0,7.27,23.9,.24,0,7.5,'designwood')
    q.block(0,7.12,12.83,.16,2.13,6.25,'graphite')
    q.block(0,7.009,12.57,.031,2.24,6.13,'milk')
    for s in (-1,1):
        q.block(s*11.59,-5.9,.24,25.8,-.1,7.5,'roomwall')
        for y in np.arange(-17,7,1.20):
            q.block(s*11.434,y,.069,.212,1.05,7.28,'designwood')
        for j in range(5):
            q.block(s*11.36,4.91,.17,.073,2.5+.55*j,2.76+.55*j,'console')
    for x,y,a,rev in seats:
        z=.73 if rev else zs[min(rows,key=lambda f:abs(f-y))]
        place('YL','alumnichair',(x,y,z),a,variant='audience',role='design',group=GROUP,
              source='ylFitHall',design_seat=True,reverse=rev)
    q.m.finish()
    q=piece('交叉学科大楼 · 花箱、条石凳与隔墙','YL','YLCROSS')
    bench(Local(q.m,17,-4,0),*DATA['examples']['cross_bench'])
    planter(Local(q.m,17,0,0),*DATA['examples']['cross_planter'])
    for x in (13.46,17.53,21.81):
        q.block(x,5.51,.045,.075,0,3.2,'inox')
    for x,w in ((15.5,4.02),(19.73,4.24)):
        q.block(x,5.51,w,.035,.075,3.159,'earthclear')
    q.block(17.64,5.51,8.354,.075,3.159,3.20,'inox')
    q.m.props['partition_height']='3.2 m estimated, plan width 8.354 m'
    q.m.finish()
    return (1,-5.3,1.8),(35,-44,32),dict(seats=521,capacity_mark=516,estimated_tier_rise_m=.15)


def arc_points(item):
    p=np.asarray(item['xy']);b=item['bulges'];out=[]
    for i,a in enumerate(p):
        c=p[(i+1)%len(p)];bulge=b[i]
        out.append(a.tolist())
        if abs(bulge)<1e-8:continue
        chord=np.linalg.norm(c-a)
        if chord<.001:continue
        theta=4*math.atan(bulge)
        normal=np.array([-(c-a)[1],(c-a)[0]])/chord
        center=(a+c)/2+normal*chord*(1-bulge*bulge)/(4*bulge)
        start=math.atan2(*(a-center)[::-1])
        radius=np.linalg.norm(a-center)
        for angle in np.linspace(start,start+theta,max(3,math.ceil(abs(theta)/.045)))[1:-1]:
            out.append((center+radius*np.array([math.cos(angle),math.sin(angle)])).tolist())
    return Polygon(out)


def public():
    q=piece('公共教学楼 · 下沉庭院平面研究','LN','LNCAD')
    q.m.props['notes']='23971、23939、2391C、2391D、23959来自景观平面。图上独立轮廓以原比例展示。没有将示例高度当作原庭院竖向设计。'
    for item in DATA['court']:
        p=sh.make_valid(arc_points(item))
        if p.is_empty:continue
        kind=item['kind']
        if kind in ('paving','landing'):
            # These records are open partial outlines. Show their actual
            # edges rather than inserting an undocumented closing chord.
            points=np.asarray(item['xy'])
            for a,b in zip(points,points[1:]):
                q.beam((*a,.035),(*b,.035),.12,'designstone',.07)
        elif kind=='terrace':q.m.prism(p,0,.45,'designstone')
        elif kind=='planter':
            q.m.prism(p.difference(p.buffer(-.20,join_style=2)),0,.60,'designstone')
            q.m.prism(p.buffer(-.23,join_style=2),.35,.44,'soil')
    q.m.finish()
    q=piece('公共教学楼 · 坐凳、扶手与非机动车棚样件','LN','LNCAD')
    bench(Local(q.m,10,-9,0),*DATA['examples']['lunan_bench'],slats=True)
    for x in (-1.1,1.1):
        bench(Local(q.m,10+x,-4.5,math.pi/2),2.1,.50,.45,True)
    planter(Local(q.m,10,-4.5,0),1.75,1.75,.66)
    for x in (9,11):
        for y in (1.8,5.2):q.block(x,y,.12,.08,0,2.85,'designsteel')
        q.block(x,3.5,.08,5.,2.85,2.97,'designsteel')
    for y in np.arange(1,6.1,.6):
        q.block(10,y,2.85,.05,2.97,3.02,'designsteel')
    q.block(10,3.5,3.1,5.3,3.02,3.047,'earthclear')
    q.m.props['notes']='坐凳2.4×0.5米，车棚主构件2.85米及0.60米檩距取详图。样件排列、棚长、扶手接点及树池位置示意。'
    for u in (3,7):
        for j in range(7):
            z=.15*j
            q.block(u,-9+j*.3,2.2,.30,-.12,z+.15,'stone')
        for side in (-1,1):
            pipe(q,[(u+side,-9.15,.93),(u+side,-7.05,1.98),(u+side,-6.5,1.98)],.020,'inox',8)
    q.m.finish()
    return (-1,-3,0),(31,-47,39),dict(plan_parts=5,reference_origin=[44195,95365],courtyard_elevations='unassigned')


def shelter(q,length,depth,height,double=False):
    # Four 4 m bays in the single-row standard, two in the double-row.
    n=round(length/4)
    for i in range(n+1):
        x=i*4-length/2
        for side in ((-1,1)if double else (1,)):
            y=0 if double else depth/2-.20
            q.block(x,y,.20,.20,-.16,height-.18,'designsteel')
            q.block(x,y,.4,.4,-.25,.10,'stone')
            q.beam((x,y,height-.45),(x,-depth/2,height-.1),.10,'designsteel',.125)
            if double:q.beam((x,y,height-.45),(x,depth/2,height-.1),.10,'designsteel',.125)
    for y in np.arange(-depth/2,depth/2+.01,.95):
        q.block(0,y,length+.17,.06,height-.1,height-.04,'designsteel')
    q.block(0,0,length+.21,depth+.12,height-.04,height,'earthclear')
    for j in range(round(length/.8)):
        x=(j+.5)*.8-length/2
        for side in ((-1,1)if double else (1,)):
            z=0;y=side*(depth/2-.95)if double else 0
            pipe(q,[(x-.23,y-.49,0),(x-.23,y-.49,.70),(x-.17,y-.49,.77),
                    (x+.17,y-.49,.77),(x+.23,y-.49,.70),(x+.23,y-.49,0)],.029,'inox')
            if j%3!=1:
                place('XX','bike',q.xyz(x,y,.015),math.pi/2 if side>0 else -math.pi/2,
                      variant=j%5,role='design',group=GROUP)


def dorm():
    q=piece('潇湘宿舍 · 单侧16米棚与双侧8米棚','XX','XDCAD')
    e=DATA['examples']
    shelter(Local(q.m,0,0,0),*e['xiao_shelter_single'])
    shelter(Local(q.m,0,7.8,0),*e['xiao_shelter_double'],True)
    q.m.props['notes']='xxYardShelter单侧16米、双侧8米，0.80米节距、2.75米最高点。管截面、连接件及构件排列含估值。'
    q.m.finish()
    q=piece('潇湘宿舍 · 消防门、景墙与绿篱围墙','XX','XDCAD')
    for x in (-2.4,2.4):
        q.block(x,-5.76,.30,.35,0,2.60,'designstone')
        q.block(x,-5.76,.38,.42,2.56,2.66,'ivory')
    for s in (-1,1):
        q.block(s*1.125,-5.76,2.25,.10,.05,2.45,'graphite')
        for x in np.arange(-2.2,2.21,.125):
            q.block(x,-5.833,.025,.025,.17,2.31,'inox')
        q.block(s*1.11,-5.847,2.15,.03,.89,.99,'designsteel')
    # Keep the gate open in a second assembly would require a different
    # mounting reference. This reference retains the closed elevation.
    q.block(-8.9,9.51,6.,.35,0,1.60,'designstone')
    q.block(-8.9,9.51,6.06,.42,1.56,1.65,'ivory')
    q.block(-8.9,9.31,3.29,.04,.57,1.29,'slate')
    for i in range(3):
        x=7.2+i*2.4
        q.block(x,8.3,.24,.6,0,2.10,'designstone')
        if i:
            q.block(x-1.2,8.3,2.15,.60,0,.31,'designstone')
            for z in (.88,1.72,2.1):q.block(x-1.2,8.3,2.15,.04,z-.03,z,'designsteel')
            for y in np.arange(7.9,8.75,.22):
                q.block(x-1.2,y,2.02,.19,.36,1.78,'hedge')
    for i,x in enumerate((-9.5,-5.5,-1.5)):
        q.block(x,13.6,2.4,.6,0,.45,'designstone')
    q.m.finish()
    return (0,3.7,.7),(29,-35,25),dict(single_bays=4,double_bays=2,bike_pitch_m=.8,fire_gate_m=4.5)


def save(folder,key):
    folder=folder.resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if key=='PHOTO':
        from photo_studies import build
        focus,eye,info=build()
    else:focus,eye,info={'YLCROSS':cross,'LNCAD':public,'XDCAD':dorm}[key]()
    emit()
    campus.arboretum.materials()
    campus.studio()
    # The display gets its own camera. Campus cameras are omitted on export.
    for name,loc,target in [('Design',eye,focus),('DesignInside',(0,-14,3.8),(0,4,2.9))]:
        cam=bpy.data.cameras.new(name);cam.lens=42
        ob=bpy.data.objects.new(name,cam);bpy.context.scene.collection.objects.link(ob)
        ob.location=loc;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    if key=='PHOTO':
        for name,x in [('DesignC506',35),('DesignA222',55),('DesignYuxiu',74),('DesignArt',94)]:
            ob=bpy.data.objects.new(name,bpy.data.cameras.new(name))
            bpy.context.scene.collection.objects.link(ob)
            ob.data.lens=42
            ob.location=(x+12,16,14)
            ob.rotation_euler=(Vector((x,0,1.2))-ob.location).to_track_quat('-Z','Y').to_euler()
            campus.VIEWS[name]=((x,0,1),25,30,40,.68)
    sample_lights()
    campus.VIEWS['Design']=(focus,60,30,40,.68)
    campus.VIEWS['DesignInside']=(focus,30,30,40,.60)
    mesh=[o for o in bpy.context.scene.objects if o.type=='MESH'and o.name!='Studio floor']
    assert mesh
    for ob in mesh:
        assert ob.get('role')=='design' and len(ob.data.polygons)>0
    campus.surfaces.finish(mesh)
    folder.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.scene['description']=NOTE
    bpy.ops.wm.save_as_mainfile(filepath=str((folder/(key+'.blend')).resolve()),compress=True)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in mesh:ob.select_set(True)
    path=folder/(key+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(path.resolve()),use_selection=True,export_format='GLB',
        export_cameras=False,export_lights=False,export_extras=True,export_yup=True,
        export_animations=False,export_texcoords=True,export_normals=True)
    from model import Model
    model=Model(path)
    assert np.isfinite(model.bounds).all()
    info.setdefault('note',NOTE)
    info.update(file=path.name,sha256=model.digest,objects=len(model.nodes))
    (folder/(key+'.json')).write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n','utf8')
    campus.render(folder,['Design','DesignInside'] if key=='YLCROSS'else ['Design','DesignC506','DesignA222','DesignYuxiu','DesignArt']if key=='PHOTO'else ['Design'],1400,18,'','OPTIX')
    (folder/'Design.png').replace(folder/(key+'.png'))
    if (folder/'DesignInside.png').exists():(folder/'DesignInside.png').replace(folder/(key+'-inside.png'))
    print(key,info,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=Path('build/designs'))
    ap.add_argument('key',choices=['YLCROSS','LNCAD','XDCAD','PHOTO'])
    args=ap.parse_args()
    print('RENDER_PID',os.getpid(),flush=True)
    save(args.out,args.key)
