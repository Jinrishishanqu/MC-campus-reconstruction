"""Convert the archived Overpass response into a small, attributed WGS84 GeoJSON.
Run only when replacing the snapshot. Never query any private source.
"""
import json, sys
from pathlib import Path
from shapely.geometry import Polygon, LineString, mapping
from shapely import union_all

HERE = Path(__file__).resolve().parent
TARGET = HERE/'data'/'campus.geojson'
QUERY = '[out:json][timeout:40];(way(28.146,112.925,28.1655,112.948);rel["type"="multipolygon"](28.146,112.925,28.1655,112.948););out geom;'
BOUNDARY = 966198402

def line(e):
    return LineString([(p['lon'],p['lat']) for p in e['geometry']])

def extract(path):
    raw=json.loads(path.read_text('utf-8'))
    src=raw['elements']
    campus=Polygon(line(next(e for e in src if e['id']==BOUNDARY))).buffer(0)
    features=[]
    def put(e,geom):
        t=e.get('tags',{})
        props={k:t[k] for k in ('name','building','building:levels','height','highway','bridge',
                    'tunnel','natural','water','amenity','leisure','layer','landuse','sport','oneway','width') if k in t}
        features.append(dict(type='Feature',id=e['type']+'/'+str(e['id']),
                             properties=props,geometry=mapping(geom)))
    for e in src:
        t=e.get('tags',{})
        if e['type']=='relation':
            if not t.get('building') and t.get('amenity')!='bicycle_parking':
                continue
            def rings(role):
                return union_all([Polygon(line(m)).buffer(0) for m in e['members']
                    if m['type']=='way' and m['role']==role and m.get('geometry') and line(m).is_ring])
            g=rings('outer').difference(rings('inner'))
        elif e.get('geometry'):
            if e['id']==BOUNDARY:
                put(e,campus)
                continue
            if t.get('highway'):
                g=line(e)
            elif (t.get('building') or t.get('natural')=='water' or t.get('leisure') or
                  t.get('landuse') in ('grass','forest','meadow','construction') or
                  t.get('amenity') in ('parking','bicycle_parking')):
                g=line(e)
                if not g.is_ring: continue
                g=Polygon(g).buffer(0)
            else: continue
        else: continue
        if g.is_empty or not g.intersects(campus): continue
        if g.area:
            if g.intersection(campus).area < g.area*0.5: continue
        elif g.intersection(campus).length < .00001: continue
        put(e,g)
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    data=dict(type='FeatureCollection',name='Xiaoxiang campus context / WGS84',
              attribution='© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright',
              timestamp=raw['osm3s']['timestamp_osm_base'],overpass_query=QUERY,features=features)
    TARGET.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n','utf-8')
    print('OSM features',len(features),TARGET)

if __name__=='__main__':
    extract(Path(sys.argv[1]))
