"""Prepare the two northern campus footprints and connecting streets.

This is a one-off conversion of an OSM /map snapshot, not a network client.
Do not include edit usernames, changeset data or inferred household POIs.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, percentile_filter
from pyproj import Transformer
from shapely import make_valid, polygonize, union_all, get_parts, transform
from shapely.geometry import LineString, Point, Polygon, mapping, box

HERE = Path(__file__).resolve().parent
DATA = HERE / 'data'
CRS = '+proj=aeqd +lat_0=28.1575 +lon_0=112.9355 +datum=WGS84 +units=m'
LOCAL = Transformer.from_crs('EPSG:4326', CRS, always_xy=True)
WGS84 = Transformer.from_crs(CRS, 'EPSG:4326', always_xy=True)
IDS = {'YL': 1028934324, 'LN': 533289733, 'XX': 966198402}
OSM_URL = 'https://api.openstreetmap.org/api/0.6/map.json?bbox=112.915,28.155,112.937,28.183'
DEM_URL = 'https://s3.amazonaws.com/elevation-tiles-prod/skadi/N28/N28E112.hgt.gz'
LINK_URL = 'https://api.openstreetmap.org/api/0.6/map.json?bbox=112.9306,28.1500,112.9326,28.1555'
ATTR = '© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright'
KEEP = ('name', 'height', 'building', 'building:levels', 'roof:shape', 'roof:colour',
        'building:colour', 'building:material', 'highway', 'tunnel', 'bridge', 'foot',
        'landuse', 'leisure', 'sport', 'natural', 'water', 'amenity', 'layer',
        'surface', 'width', 'oneway', 'barrier', 'access')


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + '\n',
                    encoding='utf-8')


def region(path,link):
    raw = path.read_bytes()
    obj = json.loads(raw)
    nodes = {e['id']: (e['lon'], e['lat']) for e in obj['elements'] if e['type'] == 'node'}
    ways = {e['id']: e for e in obj['elements'] if e['type'] == 'way'}
    def line(w):
        return LineString([nodes[n] for n in w['nodes']])

    boundaries = {key: Polygon(line(ways[wid])) for key, wid in IDS.items()}
    for g in boundaries.values():
        assert g.is_valid
    features = []
    def put(e, geom, code, kind):
        props = {k: v for k, v in e.get('tags', {}).items() if k in KEEP}
        props.update(campus=code, kind=kind)
        features.append(dict(type='Feature', id=e['type']+'/'+str(e['id']),
                             properties=props, geometry=mapping(geom)))

    for code in ('YL', 'LN'):
        put(ways[IDS[code]], boundaries[code], code, 'campus')
    # Keep only the approach streets between the three university sites.
    # The Xiaoxiang base map covers the inside of XX.
    apron = box(-1095, -414, 266, 1260)
    links = transform(apron,WGS84.transform,interleaved=False).difference(union_all(list(boundaries.values())))
    members = set()
    for e in obj['elements']:
        t = e.get('tags', {})
        if e['type'] != 'relation' or t.get('type') != 'multipolygon' or 'building' not in t:
            continue
        if not all(m['ref'] in ways for m in e['members']):
            continue
        def rings(role):
            return union_all(get_parts(polygonize([line(ways[m['ref']]) for m in e['members']
                                                   if m['type']=='way' and m['role']==role])))
        geom = rings('outer').difference(rings('inner'))
        for code in ('YL','LN'):
            if not geom.is_empty and boundaries[code].covers(geom.representative_point()):
                put(e, geom, code, 'building')
                members.update(m['ref'] for m in e['members'] if m['role']=='outer')
    for i, e in ways.items():
        t = e.get('tags', {})
        if i in IDS.values() or i in members or not t:
            continue
        ln = line(e)
        if 'highway' in t and t.get('area')!='yes':
            if t['highway'] in ('construction', 'proposed', 'motorway') or t.get('tunnel')=='yes':
                continue
            for code, boundary in [('YL',boundaries['YL']), ('LN',boundaries['LN']), ('LINK',links)]:
                if code=='LINK' and t['highway'] not in ('primary','secondary','tertiary',
                    'residential','unclassified','primary_link','secondary_link','tertiary_link',
                    'pedestrian','footway','cycleway','path','living_street'):
                    continue
                if boundary.intersects(ln):
                    for part in get_parts(boundary.intersection(ln)):
                        if part.geom_type=='LineString' and part.length>.000006:
                            # Clipping creates new points on the boundary.
                            xy = [(round(x,9),round(y,9)) for x,y in part.coords]
                            put(e, LineString(xy), code, 'street')
            continue
        if i==57009806 and ln.is_ring:
            # Only the immediate wooded foothills adjoining Yuelu. Keep this
            # clipped context separate from the university boundary.
            boundary=transform(boundaries['YL'],LOCAL.transform,interleaved=False)
            woods=transform(make_valid(Polygon(ln)),LOCAL.transform,interleaved=False)
            belt=woods.intersection(boundary.buffer(82)).difference(boundary)
            put(e,transform(belt,WGS84.transform,interleaved=False),'YL','context')
            # The first stretch of the mountain walk is contiguous with the
            # back lane at Yunlu. Do not extend this to the mountain summit.
            track=ways[601741614]
            start=transform(line(track),LOCAL.transform,interleaved=False).intersection(belt)
            assert start.geom_type=='LineString' and 120<start.length<126
            put(track,transform(start,WGS84.transform,interleaved=False),'YL','trail')
            continue
        if not ln.is_ring:
            continue
        if 'building' in t and t['building']!='no':
            kind = 'building'
        elif t.get('natural')=='water':
            kind = 'water'
        elif t.get('leisure') in ('pitch','track','stadium','sports_centre','swimming_pool'):
            kind = 'sport'
        elif t.get('landuse') in ('forest','grass','meadow') or t.get('leisure') in ('park','garden') or t.get('natural')=='wood':
            kind = 'green'
        elif t.get('amenity') in ('parking','bicycle_parking') or t.get('highway')=='pedestrian':
            kind = 'paving'
        else:
            continue
        geom = make_valid(Polygon(ln))
        if geom.area == 0:
            continue
        for code in ('YL', 'LN'):
            if boundaries[code].intersection(geom).area > .5*geom.area:
                put(e, geom, code, kind)
                break
    for e in obj['elements']:
        t=e.get('tags',{})
        if e['type']=='node' and t.get('barrier')=='gate' and t.get('name'):
            p=Point(*nodes[e['id']])
            if links.distance(p) < .0001 or any(g.contains(p) for g in boundaries.values()):
                put(e,p,'LINK','gate')
    # Short additional extract across the gap at Houhu / Jinjiang Roads.
    # Existing roads within the campus polygon remain in the southern plan.
    second=link.read_bytes()
    street_data=json.loads(second)['elements']
    points={v['id']:(v['lon'],v['lat']) for v in street_data if v['type']=='node'}
    for e in street_data:
        if e['type']!='way' or e['id'] not in {389412058,1026914784,1026914787,1030743550,
                1030743551,1030978610,1468743176,1530816258,1530816259}:
            continue
        line=LineString([points[i] for i in e['nodes']])
        for g in get_parts(line.difference(boundaries['XX'])):
            if g.length>.000006:
                put(e,g,'LINK','street')
    # A street may cross a boundary more than once. Give clips unique IDs.
    counter = {}
    for f in features:
        oid=f['id']
        if f['properties']['kind']=='street':
            counter[oid]=counter.get(oid,0)+1
            f['id']=oid+'#'+str(counter[oid])
    assert len(features)==len(set(f['id'] for f in features))
    save(DATA/'north.geojson',dict(type='FeatureCollection', name='CSU north and links / WGS84',
        attribution=ATTR, url=OSM_URL, retrieval_date='2026-12-27',
        raw_sha256=hashlib.sha256(raw).hexdigest(), extra_url=LINK_URL,
        extra_sha256=hashlib.sha256(second).hexdigest(), features=features))
    print(len(features),'OSM features and line segments')


def sample_tile(hgt,east,north):
    """Common approximate lower surface for a one-degree, 1 arcsec DSM.

    Only work on the study area plus a buffer. Both SRTM and the independent
    Copernicus check use pixel-centre registration at the arcsecond posts.
    """
    h=hgt[2870:3110,3210:3470].astype(float)
    assert np.isfinite(h).all() and h.min()>0
    filtered=gaussian_filter(percentile_filter(h,25,size=5),(1.50,1.71))
    lon,lat=WGS84.transform(east,north)
    col=(lon-112)*3600-3210
    row=(29-lat)*3600-2870
    assert col.min()>9 and row.min()>9 and col.max()<250 and row.max()<230
    return map_coordinates(filtered,[row,col],order=3)


def relief(path):
    raw=path.read_bytes()
    hgt=np.frombuffer(gzip.decompress(raw),dtype='>i2').reshape(3601,3601)
    east,north=np.meshgrid(np.arange(-2040,1081,30),np.arange(-960,2521,30))
    h=sample_tile(hgt,east,north)
    # Preserve the ridge signal at Qiyuan, explicitly described as a small
    # wooded hill (GARDEN). Do not apply a 150 m lower-envelope filter here.
    x,y=np.meshgrid(np.arange(-1440,-1124,15),np.arange(1890,2191,15))
    lon,lat=WGS84.transform(x,y)
    q=map_coordinates(hgt,[(29-lat)*3600,(lon-112)*3600],order=1,output=np.float64)
    save(DATA/'elevation.json',dict(url=DEM_URL,source='Terrain Tiles / Mapzen, adapted from global elevation data',
        credit='https://github.com/tilezen/joerd/blob/master/docs/attribution.md',
        raw_sha256=hashlib.sha256(raw).hexdigest(), x0=-2040, y0=-960, step=30,
        filter='25th percentile over 5x5 posts, Gaussian sigma 46 m; estimated lower surface',
        metres=np.round(h,2).tolist(),qiyuan_surface=dict(x0=-1440,y0=1890,step=15,
            filter='Raw 1 arcsec DSM bilinearly sampled; includes the tree canopy.',
            metres=np.round(q,2).tolist())))


def skyline(path,osm):
    """The distant wooded ridge is independent from the campus footprints."""
    raw=path.read_bytes()
    hgt=np.frombuffer(gzip.decompress(raw),dtype='>i2').reshape(3601,3601)
    els=json.loads(osm.read_bytes())['elements']
    pts={e['id']:(e['lon'],e['lat']) for e in els if e['type']=='node'}
    wood=next(e for e in els if e['type']=='way' and e['id']==57009806)
    poly=transform(make_valid(Polygon([pts[k] for k in wood['nodes']])),
                   LOCAL.transform,interleaved=False).simplify(1.2)
    east,north=np.meshgrid(np.arange(-1860,1081,30),np.arange(1290,5221,30))
    lon,lat=WGS84.transform(east,north)
    a=hgt[2840:3040,3230:3450].astype(float)
    assert 0<a.min() and a.max()<500
    grid=map_coordinates(gaussian_filter(a,.68),
            [(29-lat)*3600-2840,(lon-112)*3600-3230],order=3,mode='nearest')
    save(DATA/'ridge.json',dict(source=DEM_URL,raw_sha256=hashlib.sha256(raw).hexdigest(),
         geometry_id='way/57009806',attribution=ATTR,crs=CRS,wood=mapping(poly),
         x0=-1860,y0=1290,step=30,filter='Gaussian sigma 0.68 arcseconds, surface only',
         metres=np.round(grid,2).tolist()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('osm',type=Path)
    p.add_argument('hgt',type=Path)
    p.add_argument('houhu',type=Path)
    args=p.parse_args()
    DATA.mkdir(exist_ok=True)
    region(args.osm,args.houhu)
    relief(args.hgt)
    skyline(args.hgt,args.osm)
