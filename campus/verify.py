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

from layout import NAMES,OUT,DATA,ENTRIES,DATUM,BORDERS,LNCOURTS
from lunan import COURT,FLIGHTS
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
        # Independently rooted local-coordinate study scenes are validated
        # in Model and by the seating audit. They have no campus transform.
        if e.get('study'):continue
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


def crossings(surface):
    """Check actual paved surfaces, both edges of joints and the lower carriageway."""
    from layout import BRIDGES
    from crossings import TUBES
    import shapely as sh
    report={}
    for b in BRIDGES:
        d=np.linspace(.033,b.axis.length-.033,1+int(np.ceil(b.axis.length/.22)))
        samples=np.vstack([b.station(d,k*b.width) for k in (0,.34,-.34)])
        z=surface.query(samples[:,:2],['deck'])
        assert np.all(np.isfinite(z)) and np.max(abs(z-samples[:,2]))<.012,b.key
        above=surface.query(samples[:,:2],['site'])-z
        assert above.max()<.012,(b.key,above.max())
        # Include graded land on both sides of the sills. No isolated holes
        # can be hidden between profile labels or beside the centre line.
        path=b.trace(7.)
        d=np.linspace(0.,path.length,1+int(np.ceil(path.length/.124)))
        p=sh.get_coordinates(sh.line_interpolate_point(path,d))
        v=np.gradient(p,axis=0)
        unit=v[:,::-1]*[-1,1]/np.linalg.norm(v,axis=1)[:,None]
        xy=np.vstack([p+k*b.width*unit for k in (-.34,-.15,0,.15,.34)])
        # The northern lead-in of Zhizhi includes the lobby threshold.
        q=surface.query(xy,['site','deck','lobby']).reshape(5,-1)
        assert np.all(np.isfinite(q)),b.key
        jump=np.max(abs(np.diff(q,axis=1)))
        assert jump<.045,(b.key,jump)
        report[b.key]=dict(width_checks=len(z),passage_checks=len(xy),max_jump_m=round(float(jump),4))
    caps=[]
    for t in TUBES:
        for a,b in t.covers:
            d=np.arange(a+.18,b,.29)
            x=np.array([t.centre(v) for v in d])
            xy=np.vstack([np.c_[x+j,-d] for j in (-5.7,-2.7,2.7,5.7)])
            low=surface.query(xy,['cut'])
            slab=surface.query(xy,['soffit'])
            high=surface.query(xy,['deck','site'])
            clearance=slab-low
            assert np.all(np.isfinite(high)) and np.max(abs(clearance-4.35))<.002
            assert np.min(high-slab)>.22,(a,np.min(high-slab))
            caps.append((len(xy),round(float(np.min(high-low)),3)))
    return dict(decks=report,covered_checks=sum(n for n,_ in caps),surface_gaps_m=[h for _,h in caps])


def bank_seams(surface):
    """Probe both sides of exterior and shared triangle edges at the
    school, court and dormitory stairs. Offsets and heights are metres."""
    from lunan import FLIGHTS
    sites=(surface.tag=='site')
    triangles=np.stack((surface.o,surface.o+surface.u,surface.o+surface.v),axis=1)[sites]
    reports=[]
    for f in FLIGHTS:
        u,v=f.uv(*triangles[:,:,:2].mean(axis=1).T)
        use=(abs(u)<f.width/2+7.5)&(v>-6)&(v<f.length+6)
        t=triangles[use,:,:2]
        a,b=t.reshape(-1,2),np.roll(t,1,axis=1).reshape(-1,2)
        d=np.linalg.norm(b-a,axis=1)
        valid=d>.19
        p=.511*a[valid]+.489*b[valid]
        n=(b-a)[valid,::-1]*[.003,-.003]/d[valid,None]
        h=surface.query(np.vstack([p+n,p-n]),['site']).reshape(2,-1)
        delta=abs(h[0]-h[1])
        err=~np.isfinite(delta)|(delta>.035)
        assert not err.any(),(f,err.sum(),p[err][:3],delta[err][:3])
        reports.append((len(p),delta.max()))
    return dict(pairs=sum(n for n,_ in reports),max_jump_m=round(float(max(v for _,v in reports)),5))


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
    # Check the actual GLB on the centre and both sides of every flight.
    # Include the foot of the flight so a buried last riser is detectable.
    flights=[]
    for f in FLIGHTS:
        n=f.treads
        d=(np.arange(n)+.5)*f.length/n
        surfaces=[]
        groups=['site','sport' if f is COURT else 'external_stairs']
        for u in (-.32*f.width,0.,.32*f.width):
            xy=np.column_stack(f.xy(u,np.r_[d,f.length+.279]))
            peaks=surface.query(xy,groups)
            risers=-np.diff(peaks)
            assert (risers>.10).all() and (risers<.20).all(),(f,u,peaks)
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


def west_walks(surface, actual, g):
    """Require an uninterrupted paved strip on either side of each route.
    A section lying on grass can otherwise have an acceptable elevation."""
    import shapely as sh
    from layout import WEST
    from west_road import PARK
    results={}
    for name, line in zip(('WestRoad','WestReturn','Pocket'), [*WEST.traces,PARK]):
        length=actual[name]['length_m']
        low,high=(100,106) if name=='Pocket' else (392,408)
        assert low<length<high,(name,length)
        assert actual[name]['max_jump_m']<.052
        assert all(f.shape.disjoint(line.buffer(1.05)) for f in ENTRIES)
        peaks=[]
        count=0
        for offset in (-1.05,0.,1.05):
            path=line.offset_curve(offset)
            d=np.linspace(.2,path.length-.2,1+int(np.ceil(path.length/.31)))
            xy=sh.get_coordinates(sh.line_interpolate_point(path,d))
            z=surface.query(xy,['site'],paved=True)
            assert np.isfinite(z).all(),(name,offset,xy[~np.isfinite(z)][:4])
            assert abs(np.diff(z)).max()<.049,(name,offset,abs(np.diff(z)).max())
            steps=round(10./(d[1]-d[0]))
            peaks.append(np.max(abs(z[steps:]-z[:-steps])/(d[steps:]-d[:-steps]))*100)
            count+=len(d)
        assert max(peaks)<8.6,(name,peaks)
        results[name]=dict(paving_samples=count,max_grade_10m_pct=round(float(max(peaks)),2))
    assert 315<WEST.triangle.area<380 and WEST.triangle.disjoint(PARK)
    rooms=[n['extras']['levels'] for n in g.nodes
           if n['extras'].get('parent_osm')=='way/381465666' and n['extras'].get('bay_type')=='loggia']
    assert rooms==[7]*10,rooms
    # Test vertices and triangle centres at the designed 4 mm separation.
    spans=[]
    for i,n in enumerate(g.nodes):
        if not n['extras'].get('west_road') or n['extras']['role']!='detail':continue
        for part in g.parts(i):
            if part.material in ('white','lane'):
                v=enu(g.world(i,part))
                spans.extend(v)
                spans.extend(v[part.indices].mean(axis=1))
    marks=np.unique(np.asarray(spans).round(4),axis=0)
    height=surface.query(marks[:,:2],['site'],paved=True)
    delta=marks[:,2]-height
    assert np.all(np.isfinite(delta)) and abs(delta-.004).max()<.0005,(delta.min(),delta.max())
    results['markings']=dict(checks=len(marks),max_above_m=round(float(delta.max()),4))
    return results


def sections(folder,g):
    src=read(folder,'routes')
    terrain=read(folder,'terrain')
    assert g.digest==src['source_sha256']==terrain['source_glb']
    assert terrain['source_sha256']==hashlib.sha256((DATA/'elevation.json').read_bytes()).hexdigest()
    assert all(state['over_15_pct']==0 for state in terrain['streets'].values()),terrain['streets']
    assert terrain['patches']=={name:hashlib.sha256((DATA/(name+'.json')).read_bytes()).hexdigest()
                                for name in ('waterfront','entrance','lunan','xiaoxiang','arenas','taohua','alumni','geoscience','mining')}
    sampler=routes.Surface(g)
    actual={t.key:routes.measure(sampler,t) for t in routes.sections()}
    assert list(actual.values())==src['profiles']
    for k,s in actual.items():
        xyzh=np.asarray(s['points'])
        assert np.isfinite(xyzh).all() and np.all(np.diff(xyzh[:,0])>0)
        assert all(0<=i['sample']<len(xyzh) for i in s['labels'])
        if k in ('Steps','Grove','Bridge'):assert s['max_jump_m']<=.191,(k,s['max_jump_m'])
        if k in ('Cut','Crossing'):
            assert s['max_jump_m']<.05
            assert s['low_m']<min(xyzh[0,-1],xyzh[-1,-1])-(.28 if k=='Cut' else 1.69)
        if k=='HouhuNorth':assert s['change_m']<-3.2 and s['max_jump_m']<.063,s['max_jump_m']
        if k in routes.SPANS:assert s['max_jump_m']<.034,(k,s['max_jump_m'])
        if k=='Lotus':assert s['high_m']-s['low_m']<.015
        if k=='Bridge':assert s['high_m']>max(xyzh[0,-1],xyzh[-1,-1])+4
    assert actual['Steps']['change_m']>0 and actual['Hillside']['change_m']<0
    assert actual['Yuxiu']['change_m']>1 and actual['Loop']['change_m']<-.75
    assert max(actual[k]['max_jump_m'] for k in ('Yuxiu','Loop'))<.09
    assert actual['Sideline']['change_m']<-2 and actual['Sideline']['max_jump_m']<.21
    assert actual['DormSteps']['change_m']<-1.6 and actual['DormSteps']['max_jump_m']<.21
    assert -3.6<actual['SouthRoad']['change_m']<-2.15
    assert -.95<actual['DormRoad']['change_m']<-.58
    assert abs(actual['EightRoad']['change_m']+1.30)<.035
    assert abs(actual['EightParking']['change_m']+1.30)<.035
    assert actual['CourtRoad']['low_m']<3.61 and actual['CourtRoad']['high_m']>5.9
    assert all(actual[k]['max_jump_m']<.102 for k in ('CourtRoad','SouthRoad','DormRoad'))
    frontage,entry=actual['PeachGrade'],actual['PeachSteps']
    assert 4.6<frontage['change_m']<6.2 and frontage['max_jump_m']<.115,frontage['max_jump_m']
    assert abs(entry['change_m']-.85)<.018 and entry['max_jump_m']<.15,entry['max_jump_m']
    north=actual['BookNorth']
    assert -.72<north['change_m']<0 and north['max_jump_m']<.03,north['max_jump_m']
    steps=actual['BookSteps']
    assert abs(steps['change_m']-5.1)<.014 and steps['max_jump_m']<=.14,steps['max_jump_m']
    steps,ramp=actual['CentreSteps'],actual['CentreRamp']
    assert abs(steps['change_m']-.75)<.02 and steps['max_jump_m']<=.155
    assert abs(ramp['change_m']-1.06)<.02 and ramp['max_jump_m']<.02
    assert .566<actual['EarthCourt']['change_m']<.621
    assert .36<actual['EarthSlope']['high_m']-actual['EarthSlope']['low_m']<.431
    assert -3.038<actual['MineYard']['change_m']<-2.984 and actual['MineYard']['max_jump_m']<.18
    # From the north plaza the walk descends slightly before climbing the
    # three granite treads. Net gain alone would miss an omitted tread.
    gate=np.asarray(actual['MineGate']['points'])
    dz=np.diff(gate[:,3])
    assert 1427.<gate[0,2]<1430. and 1416.<gate[-1,2]<1418.
    assert np.all(np.diff(gate[:,2])<=.001) and np.min(dz)>-.02
    assert .36<actual['MineGate']['change_m']<.43
    assert len(dz[dz>.05])==3 and np.allclose(dz[dz>.05],.17,atol=.004)
    from interiors import library_audit,taohua_audit,alumni_audit,earth_audit,mining_audit
    from batch_audit import inspect as batch_inspect
    return dict(closed_batch=batch_inspect(sampler),west_walks=west_walks(sampler,actual,g),earth_site=earth_audit.campus_paths(sampler),
                mining_site=mining_audit.site(sampler),
                crossings=crossings(sampler),alumni_site=alumni_audit.site(sampler),
                taohua_site=taohua_audit.site(sampler),
                library_site=library_audit.site(g,sampler),forecourt=driveway(sampler,g),athletics=sports(sampler,g),seams=bank_seams(sampler),
                section_count=len(actual),samples=sum(len(s['points']) for s in actual.values()),
                section_change_m={k:s['change_m'] for k,s in actual.items()})


def verify(folder):
    g=Model(folder/'CSU.glb')
    result=geometry(folder,g)
    result.update(sections(folder,g))
    from interiors import audit,teaching_audit
    result['interior']=audit.verify(folder,g)
    result['teaching']=teaching_audit.verify(g)
    blend=folder/'CSU.blend'
    with blend.open('rb') as f:result['blend_sha256']=hashlib.file_digest(f,'sha256').hexdigest()
    (folder/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps(result,ensure_ascii=False))
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=OUT)
    verify(ap.parse_args().out)
