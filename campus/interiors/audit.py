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


def verify(folder,g):
    props=[n['extras'] for n in g.nodes]
    owners={p['osm']:i for i,p in enumerate(props) if p['role']=='building'}
    floors=defaultdict(list)
    for i,p in enumerate(props):
        if p['role']!='inside' or 'storey' not in p:continue
        identifier=p['parent_osm']
        assert identifier in owners
        assert props[owners[identifier]]['campus']==p['campus']
        j=int(p['storey'])
        assert j and p['unit']==('B'+str(-j) if j<0 else str(j)+'F')
        floors[identifier,j].append(i)
    assert all(('way/'+str(owner),level) in floors for owner,level in CUTS.values())
    seats={}
    items=[]
    probes=0
    worst=0.
    for (owner,level),nodes in sorted(floors.items()):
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
        contact=[i for i in nodes if props[i].get('family') in ('meal','audience','tables','shelf')]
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
    report=dict(source_sha256=g.digest,units=items,
        caution='房间边界、数量和布局含推测。座位数为模型摆放数量。踏步中心检查不等同于整条路径的碰撞或安全检查。')
    (folder/'interiors.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    return dict(storeys=len(floors),owners=len({k for k,j in floors}),support_checks=probes,
                max_support_delta_m=round(worst,6),tread_checks=len(points),
                max_tread_delta_m=round(step_error,6))
