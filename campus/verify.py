"""End-to-end checks on the *delivered* meshes and register.

No Blender instance, network access or raw photo directory is required.
These are internal consistency tests, not an external survey.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import numpy as np

from layout import NAMES,OUT,DATA,ENTRIES,DATUM,BORDERS,LNCOURTS,court_edge
from model import Model,enu
import routes
import sources


def read(folder,key):
    return json.loads((folder/(key+'.json')).read_bytes())


def geometry(folder,g):
    numbers=g.stats()
    items=g.nodes
    metrics=read(folder,'metrics')
    assert np.isfinite(g.bounds).all() and np.max(np.abs(g.bounds))<10000
    assert numbers['objects']==metrics['objects']
    assert numbers['triangles']==metrics['triangles']
    assert metrics['texture_images']==numbers['embedded_images']
    assert len(set(i['name'] for i in items))==len(items)
    info=[i['extras'] for i in items]
    assert all(i['campus'] in NAMES and i['layer'] for i in info)
    roles=Counter(i['role'] for i in info)
    assert roles['trees']==metrics['planting']['placements']
    assert roles['works']>0 and roles['inside']>0
    expected=metrics['building_parts']
    assert sum(expected.values())==roles['building']
    index={(i['osm'],n['name']):i for n,i in zip(items,info) if i['role']=='building'}
    features=set(k for k,_ in index)
    assert all(i.get('parent_osm') in features for i in info if 'parent_osm' in i)
    assert len(features)==metrics['building_features']
    assert len(ENTRIES)==expected['麓南']+expected['岳麓山']
    assert metrics['terrain_datum_m']==DATUM
    with (folder/'parameters.csv').open(encoding='utf-8-sig',newline='') as f:
        header,*rows=csv.reader(f)
        assert len(header)==12 and len(rows)==len(index)
        assert Counter(r[0] for r in rows)==expected
        for row in rows:
            assert len(row)==len(header)
            e=index.pop((row[1],row[2]))
            assert NAMES[e['campus']]==row[0] and e['refs']==row[10]
            assert np.isfinite(np.array(row[4:9],float)).all()
        assert not index
    counts,links=sources.catalogue()
    refs=sources.references(items,links)
    assert all(refs.values())
    sheet=folder/'Sources.html'
    if sheet.exists():
        assert sources.js(counts) in sheet.read_text('utf8')
    for code,p in BORDERS.items():
        assert p.is_valid and abs(p.area-metrics['site_m2'][NAMES[code]])<.06
    # A tiny accidental shift between the parent building and all attached
    # meshes is hard to see from above. Report obviously separated groups.
    main={}
    for i,e in enumerate(info):
        if e['role']=='building':main.setdefault(e['osm'],[]).append(g.bounds[i])
    outliers=[]
    for i,e in enumerate(info):
        if 'parent_osm' not in e:continue
        q=g.bounds[i]
        p=np.stack(main[e['parent_osm']])
        delta=np.maximum(np.maximum(q[0]-p[:,1],p[:,0]-q[1]),0.)
        if np.min(np.linalg.norm(delta,axis=1))>20:outliers.append(items[i]['name'])
    assert not outliers,outliers[:20]
    return dict(**numbers,roles=roles,building_features=len(features),parts=expected,
                references=counts['counts'],resolved_reference_groups=len(refs))


def driveway(surface,g):
    # Contact is the midpoint of the lowest of 14 tyre faces, not the
    # object pivot. Recompute in the exported, possibly tilted, frame.
    z=.32-.321*np.cos(np.pi/14)
    points=[enu(g.linear[i]@np.array([x,z,-y])+g.offset[i])
            for i,n in enumerate(g.nodes) if n['extras'].get('family')=='parked'
            and n['extras'].get('forecourt')
            for x in [-.87,.87] for y in [-1.386,1.356]]
    assert len(points)==44
    p=np.asarray(points)
    delta=p[:,2]-surface.query(p[:,:2],['site'])
    assert (abs(delta)<.014).all(),delta
    spires=[g.bounds[i,1,1]-g.offset[i,1] for i,n in enumerate(g.nodes)
            if n['extras'].get('forecourt') and n['extras'].get('canopy')=='spire']
    assert len(spires)==4 and np.allclose(sorted(spires),[12.46,12.46,13.23,13.23],atol=.001)
    return dict(wheels=len(points),spires=len(spires),max_delta_m=round(float(np.max(np.abs(delta))),6))


def sports(surface,g):
    """Compare the bottoms of the actual fixture feet to the exported slabs."""
    test=[]
    kinds=[]
    counts=Counter()
    campus=Counter()
    for i,n in enumerate(g.nodes):
        e=n['extras']
        if e['role']!='pitch' or 'family' not in e:continue
        family=e['family']
        counts[family]+=1
        campus[(e['campus'],family)]+=1
        def sample(x,y):
            test.append(enu(g.linear[i]@np.array([x,0,-y])+g.offset[i]))
            kinds.append(family)
        if family=='hoop':sample(0,-.40)
        elif family=='net':
            d=g.bounds[i,1,1]-g.offset[i,1]
            w=6.38 if d<1.4 else 3.05 if d<2 else 5.10
            for s in [-1,1]:sample(s*w,0)
        elif family=='goal':
            mini=g.bounds[i,1,1]-g.offset[i,1]<2.31
            for s in [-1,1]:sample(s*(1.54 if mini else 3.7165),0)
        elif family=='courtshelter':
            for x in (-1.79,-.62,.62,1.79):sample(x,0)
        elif family in ('courtframe','mast'):sample(0,0)
        else:raise ValueError(family)
    assert campus['XX','hoop']==44 and campus['LN','hoop']==16
    assert counts['courtshelter']==4 and counts['goal']>=8
    p=np.asarray(test)
    delta=p[:,2]-surface.query(p[:,:2],['sport','site'])
    limits=np.where(np.asarray(kinds)=='mast',.13,.042)
    bad=np.where(abs(delta)>limits)[0]
    assert not len(bad),(len(bad),[(kinds[j],p[j].round(3),round(delta[j],4)) for j in bad[:16]])
    # Traverse the two stair flights on the same union of faces as a visitor.
    flights=[]
    for v,n in [(698.1,11),(761.6,17)]:
        cx,edge,level=court_edge(v)
        xs=np.linspace(cx+3.02,edge+.123,n,endpoint=False)+(edge+.123-cx-3.02)/(2*n)
        surfaces=[]
        for y in (v-.9,v,v+.9):
            xy=np.column_stack((np.r_[xs,edge+.52],np.full(n+1,y)))
            peaks=surface.query(xy,['sport','site'])
            risers=-np.diff(peaks)
            assert (risers>.10).all() and (risers<.20).all(),(v,y,peaks)
            surfaces.append(peaks)
        assert np.ptp(surfaces,axis=0).max()<.04,surfaces
        flights.append(n)
    import shapely as sh
    x,y=np.meshgrid(np.arange(-324,-263,.75),np.arange(675,793,.75))
    inside=sh.contains_xy(LNCOURTS.buffer(-1.25),x,y)
    xy=np.c_[x[inside],y[inside]]
    court=surface.query(xy,['sport'])
    bed=surface.query(xy,['site'])
    assert np.isfinite(court).all() and np.isfinite(bed).all()
    assert (court>bed).all(),(xy[court<=bed][:3],float((bed-court).max()))
    return dict(instances=dict(counts),supports=len(p),bank_stairs=flights,plateau_samples=len(court),
                max_delta_m={k:round(float(abs(delta[np.asarray(kinds)==k]).max()),4) for k in counts})


def sections(folder,g):
    src=read(folder,'routes')
    terrain=read(folder,'terrain')
    assert g.digest==src['source_sha256']==terrain['source_glb']
    assert terrain['source_sha256']==hashlib.sha256((DATA/'elevation.json').read_bytes()).hexdigest()
    sampler=routes.Surface(g)
    actual={t.key:routes.measure(sampler,t) for t in routes.sections()}
    assert list(actual.values())==src['profiles']
    for k,s in actual.items():
        xyzh=np.asarray(s['points'])
        assert np.isfinite(xyzh).all() and np.all(np.diff(xyzh[:,0])>0)
        assert all(0<=i['sample']<len(xyzh) for i in s['labels'])
        if k in ('Steps','Grove','Bridge'):assert s['max_jump_m']<=.191,(k,s['max_jump_m'])
        if k in ('Cut','Crossing'):assert s['low_m']<min(xyzh[0,-1],xyzh[-1,-1])-2
        if k=='Lotus':assert s['high_m']-s['low_m']<.015
        if k=='Bridge':assert s['high_m']>max(xyzh[0,-1],xyzh[-1,-1])+4
    assert actual['Steps']['change_m']>0 and actual['Hillside']['change_m']<0
    assert actual['Yuxiu']['change_m']>1 and actual['Loop']['change_m']<-.75
    assert max(actual[k]['max_jump_m'] for k in ('Yuxiu','Loop'))<.09
    assert actual['Sideline']['change_m']<-2 and actual['Sideline']['max_jump_m']<.21
    return dict(forecourt=driveway(sampler,g),athletics=sports(sampler,g),
                section_count=len(actual),samples=sum(len(s['points']) for s in actual.values()),
                section_change_m={k:s['change_m'] for k,s in actual.items()})


def verify(folder):
    g=Model(folder/'CSU.glb')
    result=geometry(folder,g)
    result.update(sections(folder,g))
    from interiors import audit
    result['interior']=audit.verify(folder,g)
    blend=folder/'CSU.blend'
    with blend.open('rb') as f:result['blend_sha256']=hashlib.file_digest(f,'sha256').hexdigest()
    (folder/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps(result,ensure_ascii=False))
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=OUT)
    verify(ap.parse_args().out)
