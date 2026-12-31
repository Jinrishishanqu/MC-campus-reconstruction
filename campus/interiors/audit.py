"""Check the exported storeys, seat instances and tread surfaces.

Uses transformed triangles in the GLB, without importing Blender. A centre
sample is not a collision-free or accessibility certification for an aisle.
"""
from collections import Counter, defaultdict
from math import ceil,cos,sin
import json
import numpy as np
import shapely as sh

from model import enu
from . import dining_plan as dp
from .cameras import CUTS
from .college_plan import PLANS,THIRD
from layout import NORTH


class Faces:
    """Candidates for vertical intersections in campus ENU, including slabs above."""
    def __init__(self,g,ids):
        data=[]
        for i in ids:
            for p in g.parts(i):
                data.append(enu(g.world(i,p))[p.indices])
        t=np.concatenate(data)
        u=t[:,1]-t[:,0]
        v=t[:,2]-t[:,0]
        det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        good=abs(det)>1e-8
        t=t[good]
        self.det=det[good]
        self.u,self.v=u[good],v[good]
        self.o=t[:,0]
        x=t[:,:,:2]
        self.tree=sh.STRtree(sh.box(*(x.min(axis=1)-.0001).T,*(x.max(axis=1)+.0001).T))

    def inspect(self,points,clearance=0):
        points=np.asarray(points,dtype=float)
        u,v=self.u,self.v
        samples,faces=self.tree.query(sh.points(points[:,:2]))
        d=points[samples,:2]-self.o[faces,:2]
        a=(d[:,0]*v[faces,1]-d[:,1]*v[faces,0])/self.det[faces]
        b=(d[:,1]*u[faces,0]-d[:,0]*u[faces,1])/self.det[faces]
        hit=(a>=-1.e-5)&(b>=-1.e-5)&(a+b<=1.00001)
        z=self.o[faces,2]+a*u[faces,2]+b*v[faces,2]
        error=(z-points[samples,2])[hit]
        best=np.full(len(points),np.inf)
        np.minimum.at(best,samples[hit],abs(error))
        missing=best>.014
        assert not missing.any(),('No matching support',missing.sum(),points[missing][:3],best[missing][:3])
        if clearance:
            bad=(error>.024)&(error<clearance)
            assert not bad.any(),('Low clearance at a tread centre',points[samples[hit][bad]][:3],error[bad][:3])
        return float(best.max())


def stair_points(base):
    def point(u,v,h):
        x,y=dp.ORIGIN
        a=dp.ANGLE
        return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),base+h
    for k,z in enumerate(dp.LEVELS[:-1]):
        rise=dp.LEVELS[k+1]-z
        count=ceil(rise/.349)
        run=dp.SD-1.57
        for x in dp.STAIR_X:
            for j in range(count):
                d=(j+.5)/count*run
                h=(j+1)*rise/(2*count)
                yield point(x-dp.SW/4,dp.Y+d,z+h)
                yield point(x+dp.SW/4,dp.Y+run-d,z+.5*rise+h)
            yield point(x,dp.Y+dp.SD-.78,z+.5*rise)
        if k:
            for side in (-1,1):
                for j in range(28):
                    yield point(side*((j+.5)/28-.5)*13.27,4.64 if side==-1 else 6.756,z+rise*(j+1)/28)
    for j in range(31):
        yield point(14.543,-.45+9.43*(j+.5)/31,.04+(dp.LEVELS[2]-.04)*(j+1)/31)
        for side in (-1,1):
            yield point(10.659+side*1.023,-.47+9.5*(j+.5)/31,.04+(dp.LEVELS[2]-.04)*(j+1)/31)


def verify_aisles(g,plan,origin,base,nodes):
    """Test swept rectangles in plan-local axes, away from stairs.

    A conservative test of triangle bounds against straight horizontal strips
    catches vertical walls missed by a downward probe. Width 0.60, Z 0.045
    to 1.95. Declared strips are only the primary route, not every aisle.
    """
    main={
        382786877:[(-48,8.,48,8.),(1.474,8.,1.474,-19.511),(-12.,-19.511,11.77,-19.511)],
        382863566:[(-47.,0.,47.,0.)],
        382796820:[(-22.117,0.,22.117,0.)]}
    entry={382786877:(-.89,20.6,-.89,8.),382863566:(.921,-14.04,.921,0.),
           382796820:(-.02,-12.82,-.02,0.)}
    a=plan.angle*np.pi/180
    rot=np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])
    mid=np.array([*origin,base])
    paths=0
    for level,z in enumerate(plan.levels,1):
        boxes=[]
        for i in nodes[level]:
            for p in g.parts(i):
                t=((enu(g.world(i,p))-mid)@rot)[p.indices]
                lo=t.min(axis=1)
                hi=t.max(axis=1)
                good=(lo[:,2]<z+1.95)&(hi[:,2]>z+.045)
                if good.any():boxes.append((i,lo[good,:2],hi[good,:2]))
        routes=main[plan.owner]+([entry[plan.owner]] if level==1 else [])
        for x,y,u,v in routes:
            low=np.minimum([x,y],[u,v])-.3
            high=np.maximum([x,y],[u,v])+.3
            for i,p0,p1 in boxes:
                if not (np.all(p0<high,axis=1)&np.all(p1>low,axis=1)).any():continue
                raise ValueError(('Check passage',plan.owner,level,(x,y,u,v),g.nodes[i]['name']))
            paths+=1
    return paths


def equipment_checks(g,props,ids,level,report):
    # Compare the exported local bounding boxes, in metres. Remove yaw
    # through the orthogonality of transform columns, retain GLB scale.
    expected={'shelf':(1.28,.70,2.28) if level==1 else (1.,.45,2.),
              'periodical':(1.2,.39,1.85),'singleshelf':(.9,.35,2.),
              'seat407':(.66,.55,.95),'studycarrel':(1.,.6,1.1)}
    for i in ids:
        family=props[i].get('family')
        if family not in expected:continue
        vertices=np.concatenate([p.positions for p in g.parts(i)])
        d=np.ptp(vertices,axis=0)*np.linalg.norm(g.linear[i],axis=0)
        delta=abs(d[[0,2,1]]-expected[family])
        assert max(delta)<.0012,(family,level,delta,d)
        report[f'{level}F {family}']+=1
    if level!=4:return
    # Each pair of neighbouring 403 seat centres is 0.520 m apart,
    # with larger gaps across the aisle.
    seats=[i for i in ids if props[i].get('family')=='seat403']
    pt=g.offset[seats]
    distances=np.linalg.norm(pt[:,None,:]-pt[None,:,:],axis=-1)
    pairs=distances[np.triu_indices(len(pt),k=1)]
    assert np.count_nonzero(np.abs(pairs-.52)<.001)==93-9*3 and min(pairs)>.519
    report['4F 403 adjacent centres']=93-9*3


def residences(g,props):
    """Check the actual plates, openings and objects. Furniture is linked,
    so index one storey at a time to bound the memory cost of the test."""
    from .dorm_plan import PLANS as dorms
    rooms=samples=0
    registration={}
    error=0.
    for owner,p in dorms.items():
        key='way/'+str(owner)
        building=NORTH[owner]
        fit=p.overlap(building.shape)
        assert fit>.93 and fit>p.overlap(building.shape,p.angle+180)+.035
        registration[key]=round(fit,4)
        ids=[i for i,e in enumerate(props) if key in (e.get('osm'),e.get('parent_osm'))]
        plate=[i for i in ids if props[i].get('osm')==key]
        assert len(plate)==1
        assert abs(props[plate[0]]['base_m']-p.grade)<.01
        assert {props[i]['storey'] for i in ids if 'storey' in props[i]}==set(range(1,p.levels+1))
        assert building.floors==p.levels
        for n in range(1,p.levels+1):
            level=[i for i in ids if props[i].get('storey')==n]
            above=[i for i in ids if props[i].get('storey')==n+1 and not props[i].get('family')]
            count=len(list(p.bays(n)))
            assert count==(31 if p.five else 25 if n==1 else 26)
            assert sum(props[i].get('room_count',0) for i in level)==count
            assert sum(props[i].get('illustrated_beds',0) for i in level)==4*count
            for kind in ('loftbeds','dormbay'):
                fixtures=[i for i in level if props[i].get('family')==kind]
                assert len(fixtures)==count
                assert np.max(abs(g.offset[fixtures,1]-p.grade-p.elevation(n)))<.0002
            test=list(p.probes(level=n))
            error=max(error,Faces(g,level+above+plate).inspect(test,clearance=1.93))
            samples+=len(test)
            rooms+=count
    return dict(openings_and_stairs=samples,illustrative_rooms=rooms,
                illustrative_beds=rooms*4,footprint_iou=registration,max_delta_m=round(error,6))


def verify(folder,g):
    props=[n['extras'] for n in g.nodes]
    owners={p['osm']:i for i,p in enumerate(props) if p['role']=='building'}
    floors=defaultdict(list)
    for i,p in enumerate(props):
        if p['role']!='inside' or 'storey' not in p:continue
        identifier=p['parent_osm']
        assert identifier in owners
        assert props[owners[identifier]]['campus']==p['campus']
        j=p['storey']
        if p.get('study'):
            assert j==p['unit']==p['study'] and j in ('T301','T302')
        else:
            assert isinstance(j,int) and j and p['unit']==('B'+str(-j) if j<0 else str(j)+'F')
        floors[identifier,j].append(i)
    assert all(('way/'+str(owner),level) in floors for owner,level in CUTS.values())
    seats={}
    measured=Counter()
    items=[]
    probes=0
    worst=0.
    for (owner,level),nodes in sorted(floors.items(),key=lambda kv:(kv[0][0],isinstance(kv[0][1],str),kv[0][1])):
        parts=[i for i in nodes if not props[i].get('ceiling') and not props[i].get('family')]
        assert parts,(owner,level)
        count=sum(props[i].get('positions',0) for i in nodes)
        declared=sum(props[i].get('seat_count',0) for i in parts)
        if declared:
            assert count==declared,(owner,level,count,declared)
            seats[owner,level]=count
        families=Counter(props[i]['family'] for i in nodes if props[i].get('family'))
        if owner=='way/289010341':
            assert families['meal']==sum(props[i].get('table_count',0) for i in parts)
        if owner=='way/382863602':assert families['audience']==30*3
        if owner=='way/'+str(THIRD.owner):
            assert families['vrchairs']==(18 if level==3 else 0)
            assert families['studycarrel']==families['bowchair']==(74 if level==3 else 0)
            assert families['seat407']==(156 if level==4 else 0)
            assert families['seat403']==(93 if level==4 else 0)
            equipment_checks(g,props,nodes,level,measured)
            expected={1:(38,12,0),3:(8,0,8)}
            assert tuple(families[k] for k in ('shelf','singleshelf','periodical'))==expected.get(level,(0,0,0))
        contact=[i for i in nodes if props[i].get('family') in
                 ('meal','audience','tables','shelf','singleshelf','periodical','deskbank','tierpair','council','vrchairs',
                  'studycarrel','seat407','seat403','bowchair','librow','libdesk','liblow','libcheck')]
        if contact:
            surface=Faces(g,parts)
            deviation=surface.inspect(enu(g.offset[contact]))
            worst=max(worst,deviation)
            probes+=len(contact)
        items.append(dict(parent=owner,storey=level,campus=props[parts[0]]['campus'],
            name=g.nodes[owners[owner]]['name'],parts=[props[i]['part'] for i in parts],
            basis=list(dict.fromkeys(props[i].get('basis','') for i in parts)),
            refs=list(dict.fromkeys(props[i].get('refs','') for i in parts)),
            sample_positions=count,fixtures=families,nodes=nodes))
    assert seats['way/382863602',1]==1020 and seats['way/289010341',2]==1500
    dp.metrics()
    parent='way/289010341'
    dining=[i for i,p in enumerate(props) if (p.get('osm')==parent or p.get('parent_osm')==parent)
            and not p.get('family')]
    points=list(stair_points(float(props[owners[parent]]['base_m'])))
    step_error=Faces(g,dining).inspect(points,clearance=1.95)
    step_total=len(points)
    checked_spans=0
    for ident,building in PLANS.items():
        parent='way/'+str(ident)
        assert {k for key,k in floors if key==parent}==set(range(1,len(building.levels)+1))
        origin=NORTH[ident].shape.centroid.coords[0]
        base=float(props[owners[parent]]['base_m'])
        structural=[i for i,p in enumerate(props) if (p.get('osm')==parent or p.get('parent_osm')==parent)
                    and not p.get('family')]
        checked_spans+=verify_aisles(g,building,origin,base,
            {k:items for (key,k),items in floors.items() if key==parent})
        probes3d=list(building.probes(origin,base))
        step_error=max(step_error,Faces(g,structural).inspect(probes3d,clearance=1.95))
        step_total+=len(probes3d)
    from . import library_audit,arena_audit,taohua_audit,alumni_audit,earth_audit,mining_audit
    mining=mining_audit.inspect(g,props)
    geology=earth_audit.inspect(g,props)
    alumni=alumni_audit.inspect(g,props)
    peach=taohua_audit.inspect(g,props)
    halls=arena_audit.inspect(g,props)
    library=library_audit.inspect(g,props)
    from . import chemical_audit
    chemical=chemical_audit.inspect(g,props)
    dorms=residences(g,props)
    report=dict(chemical=chemical,source_sha256=g.digest,units=items,furniture_checks=measured,residences=dorms,geology=geology,alumni=alumni,taohua=peach,library=library,arenas=halls,mining=mining,
        caution='房间边界、数量和布局含推测。座位数为模型摆放数量。踏步中心检查不等同于整条路径的碰撞或安全检查。')
    (folder/'interiors.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    return dict(storeys=sum(isinstance(j,int) for _,j in floors),studies=sum(isinstance(j,str) for _,j in floors),
                owners=len({k for k,j in floors}),chemical=chemical,support_checks=probes,
                max_support_delta_m=round(worst,6),tread_checks=step_total,
                max_tread_delta_m=round(step_error,6),furniture_checks=sum(measured.values()),
                corridor_spans=checked_spans,residences=dorms,geology=geology,alumni=alumni,taohua=peach,library=library,arenas=halls,mining=mining)
