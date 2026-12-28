"""Check the two zeroes, links, staircase headroom, sample lanes and room counts."""
from collections import Counter
import numpy as np

from .audit import Faces
from . import geo_audit
from . import earth_plan as p
from model import enu
import earth_site


def campus_paths(surface):
    # The two SW arms have a camber in the design. Preserve the maximum at
    # the intersection, not a straight line between their equal endpoints.
    anchors=[(*place,z) for place,z in (
        (earth_site.E,36.2),(earth_site.W,36.2),(earth_site.M,36.6),
        ((98.805,35.74),36.9),(earth_site.N,37.8),(earth_site.U,37.10),
        (earth_site.A,37.2),((48.85,103.1),37.50),((50.17,86.62),37.6),((68.93,21.91),37.0))]
    xyz=np.asarray([p.point(x,y) for x,y,z in anchors])
    h=surface.query(xyz[:,:2],['site'])
    worst=abs(h+35-np.array(anchors)[:,2]).max()
    # A support at a CAD spot may be grass. Check actual paving separately.
    assert worst<.034,(worst,h)
    samples=0
    for path in (earth_site.cross(),earth_site.yard()):
        uv=np.arange(.03,path.length,.143)
        points=np.asarray([path.interpolate(s).coords[0] for s in uv])
        road=surface.query(points,['site'],paved=True)
        assert np.isfinite(road).all(),points[~np.isfinite(road)][:3]
        assert abs(np.diff(road)).max()<.021
        samples+=len(uv)
    # The open ramp must replace, rather than intersect, the grass triangle mesh.
    cavity=np.array([p.point(x,y) for x in np.arange(10.,33.1,.42) for y in (79.4,82.55,86.)])
    assert not np.isfinite(surface.query(cavity[:,:2],['site'])).any()
    return dict(paved=samples,opening=len(cavity),design_samples=len(h),max_delta_m=round(float(worst),5))


def corridors(z):
    points=[]
    for y,h,w in [(10.46,0.,91.94),(61.9,p.NORTH,71.45)]:
        points.extend(p.point(x,y,z+h) for x in np.linspace(.46,w,375))
    for y in np.linspace(10.544,61.925,387):
        rise=np.interp(y,[20.8,28.4,46.2,53.4],[0,p.MID,p.MID,p.NORTH])
        points.extend(p.point(x,y,z+rise) for x in (7.74,8.85,9.74))
    return points


def driveway():
    points=[p.point(x,y,float(p.ramp_level(x))) for x in np.linspace(9.695,33.28,107)
            for y in (80.87,84.64)]
    points.extend(p.point(36.67+r*np.cos(a),75.63+r*np.sin(a),p.GARAGE)
                  for r in (5.76,8.39) for a in np.linspace(0,np.pi/2,42))
    points.extend(p.point(x,y,p.GARAGE) for x in (42.43,45.06) for y in np.linspace(61.,75.63,44))
    return points


def inspect(g,props):
    checks=Counter()
    worst=0.
    for owner,levels in [(p.MAIN,{-1,1,2,3,4,5}),(p.CENTRE,{1}),(p.MUSEUM,{1,2})]:
        key='way/'+str(owner)
        rows=[i for i,e in enumerate(props) if e.get('parent_osm')==key and 'storey' in e]
        assert {props[i]['storey'] for i in rows}==levels
        assert all(abs(props[i]['base_m']-p.BASE)<.001 for i in rows if 'base_m' in props[i])
        counts=Counter({props[i]['number']:props[i]['seat_count'] for i in rows if 'number' in props[i]})
        if owner==p.MAIN:
            assert counts==dict(zip('112 124 214 216 217 324 338 341 424 507'.split(),
                                     [25,30,32,30,22,24,34,20,50,20]))
            assert {props[i].get('lounge') for i in rows if props[i].get('lounge')}=={
                'GOPEN-02','GOPEN-03','GOPEN-04','GOPEN-05','GOPEN-06'}
        if owner==p.CENTRE:assert counts=={'127':180}
        for n in sorted(levels):
            indices=[i for i in rows if props[i]['storey']==n]
            parts=[i for i in indices if not props[i].get('family')]
            furniture=[i for i in indices if props[i].get('family') in
                       ('geo127','geotable','geostack','geoplant','geoseat','geodiscuss','audience')]
            if furniture:
                worst=max(worst,Faces(g,parts).inspect(enu(g.offset[furniture])))
                checks['furniture']+=len(furniture)
            if owner==p.MAIN and n>0:
                route=corridors(p.LEVELS[n-1])
                worst=max(worst,Faces(g,indices).inspect(route,clearance=1.95))
                checks['corridors']+=len(route)
        if owner!=p.CENTRE:
            faces=Faces(g,[i for i in rows if not props[i].get('family')])
            if owner==p.MAIN:
                t=[v for x,y in p.STAIRS[2:] for v in p.stairs(x,y,p.GARAGE,p.NORTH-p.GARAGE)]
                for j,z in enumerate(p.LEVELS[:-1]):
                    for x,y in p.STAIRS:t.extend(p.stairs(x,y,z+(p.NORTH if y>50 else 0),p.LEVELS[j+1]-z))
                worst=max(worst,faces.inspect(driveway(),clearance=2.25))
                checks['driveway']+=len(driveway())
            else:
                t=list(p.stair_run())
                exhibits=geo_audit.inspect(g,props,rows)
            worst=max(worst,faces.inspect(t,clearance=1.95))
            checks['stairs']+=len(t)
    return dict(checks,museum=exhibits,garage_m2=round(p.CELLAR.area,2),max_delta_m=round(worst,6),
                units=9,south_zero=35+p.BASE,north_zero=35+p.BASE+p.NORTH)
