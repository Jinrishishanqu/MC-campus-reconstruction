"""Quickly regenerate selected buildings or garden details for camera-matched comparison.

Uses an existing scene as context, never overwrites it. No GLB is written
here. For all release assets run assemble.py without --reuse.
"""
from assemble import *
from layout import GEOM


def replace(scene,ids,teaching=False,lakes=False,bridge=False,sports=False,halls=False):
    bpy.ops.wm.open_mainfile(filepath=str(scene.resolve()))
    for m in bpy.data.materials:
        geometry.MATERIALS[m.name]=m
    for c in bpy.data.collections:
        geometry.LAYERS[c.name]=c
    import earth
    complex_ids=sorted(set(earth.g.IDS)&set(ids))
    ids=[i for i in ids if i not in complex_ids]
    history=museum.p.OWNER in ids
    ids=[i for i in ids if i!=museum.p.OWNER]
    items=[e for e in ENTRIES if e.i in ids]
    assert len(items)==len(ids)
    names=[OIDS[e.i] for e in items]+['way/'+str(i) for i in complex_ids]
    if history:names.append("way/"+str(museum.p.OWNER))
    if teaching:names.extend(['way/'+str(i) for i in (382786880,382796822,382796818,381902395)])
    if halls:names.extend(['way/'+str(i) for i in arenas.IDS])
    def chosen(o):
        if halls and '两馆广场 · 弧形大阶梯' in o.name:return True
        if halls and o.get('family')=='bike':
            x,y,_=o.location
            if -535<x<-501 and -13<y<40:return True
        if sports and o.get('role')=='pitch':return True
        if bridge and ('清水路 · 过街天桥' in o.name or o.get('skybridge')):return True
        if lakes and (o.get('waterside') or '曲桥与亭' in o.name):return True
        if teaching and any(x in o.name for x in ['玻璃桁架连廊','A–B | 庭院跨廊']):return True
        if teaching and o.get('role')=='trees' and o.get('campus')=='XX':
            x,y,_=o.location
            if (5<x<113 and -388<y<-340) or (-10<x<162 and -481<y<-463):return True
        return o.get('osm') in names or o.get('parent_osm') in names
    old=[o for o in bpy.context.scene.objects if chosen(o)]
    if old:bpy.data.batch_remove(ids=old)
    ground=Ground()
    if items:buildings.generate(ground,items)
    n0=set(bpy.context.scene.objects)
    # Reuse the existing landscape when replacing an academic wing. Tree
    # and bench positions are already present in the loaded campus.
    ntrees,nitems=len(arboretum.POSITIONS),len(fixtures.QUEUE)
    for i in complex_ids:
        name,n,h,basis,refs,note=earth.REV[i]
        m=architecture.register(i,name,architecture.CAMP,n,h,basis,refs,note)
        earth.CUSTOM[i](m,GEOM[i],n,h)
        m.props.update(campus='XX',role='building')
        terraces.move(m.finish(),ground)
    if complex_ids:
        del arboretum.POSITIONS[ntrees:]
        fixtures.QUEUE[nitems:]=[record for record in fixtures.QUEUE[nitems:] if record[6]!='amenity']
    if teaching:
        schools.teaching(ground)
        for ob in set(bpy.context.scene.objects)-n0:
            if not ob.get('role'):ob['role']='building' if ob.get('osm') else 'attachment'
            terraces.move(ob,ground)
    if history:
        museum.build()
        for ob in set(bpy.context.scene.objects)-n0:
            if ob.get('osm')=='way/'+str(museum.p.OWNER):
                ob['role']='building'
                ob['campus']='XX'
                terraces.move(ob,ground)
    if halls:
        arenas.halls()
        for ob in set(bpy.context.scene.objects)-n0:
            if ob.get('osm') in names:
                ob['role']='building'
                ob['campus']='XX'
    if lakes:
        import waterside
        waterside.model(ground)
    if bridge:landscape.skybridge.draw(ground)
    if sports:
        courts.xiaoxiang(ground)
        athletics.main_field()
        athletics.north_field(ground)
        landscape.games(ground)
    if arboretum.POSITIONS:arboretum.generate()
    fixtures.emit()
    indoor.lamps()
    for o in bpy.context.scene.objects:
        if (chosen(o) or o not in n0) and o.type=="MESH":surfaces.project(o)
    for k,(target,w,a,b,_) in VIEWS.items():
        if bpy.data.objects.get(k) is None:base.camera(k,target,w,a,b)
    street_cameras()
    bpy.context.view_layer.update()
    for key in names:
        group=[o for o in bpy.context.scene.objects if key in [o.get('osm'),o.get('parent_osm')]]
        print(key,len(group),sum(len(o.data.loop_triangles) for o in group),group[0].name,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--ids',nargs='+',type=int,default=[])
    p.add_argument('--teaching',action='store_true')
    p.add_argument('--lakes',action='store_true')
    p.add_argument('--bridge',action='store_true')
    p.add_argument('--sports',action='store_true')
    p.add_argument('--halls',action='store_true',help='Use a base with the two pool excavations for water-level tests')
    p.add_argument('--views',nargs='+',required=True)
    p.add_argument('--device',default='CPU')
    p.add_argument('--width',type=int,default=1130)
    p.add_argument('--samples',type=int,default=10)
    p.add_argument('--clay',action='store_true')
    a=p.parse_args()
    assert a.out.resolve()!=a.source.resolve().parent
    a.out.mkdir(exist_ok=True,parents=True)
    replace(a.source,a.ids,a.teaching,a.lakes,a.bridge,a.sports,a.halls)
    render(a.out.resolve(),a.views,a.width,a.samples,'',a.device,a.clay)
