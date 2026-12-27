"""Infer a coarse patch of terrain from the university's 2023 site exhibit.

One-time import from LibreDWG JSON (see README). The scene only needs the
aggregated surface. No DWG, drawing entities, or original point table are
redistributed. The local engineering axes have no declared WGS84 tie.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.optimize import minimize
from scipy.spatial import cKDTree
import shapely as sh
from shapely.affinity import translate

from extract import DATA, save
from layout import GEOM, DATUM

GROUPS={
    382863581:'4110 4167 4179 42BB',              # north wing of Physics
    382863583:'4126 418E 42C7 42D3 43C2',        # south wings of Art
    382873097:'40F3 416F 420D 4224',             # north + central Chemistry
}


def offset(pt):
    return pt['x']-545000,pt['y']-94000


def fit(entities):
    # Some polygons are small connectors or parts cut by the frame.
    # Fit the overlapping area, without equating noncorresponding corners.
    parts={k:sh.union_all([sh.make_valid(sh.Polygon(list(map(offset,entities[i]['vertices']))))
                    for i in ids.split()]) for k,ids in GROUPS.items()}

    def best(keys):
        def obj(delta):
            x,y=delta
            return -sum(parts[i].intersection(translate(GEOM[i],-x,-y)).area for i in keys)
        return minimize(obj,[349.,-720.],method='Powell',
                        bounds=[(338,360),(-732,-709)]).x

    d=best(parts)
    site=translate(sh.Polygon(list(map(offset,entities['5AFB']['vertices']))),*d)
    match=site.intersection(GEOM[21214696]).area/GEOM[21214696].area
    assert match>.98
    return d,dict(source='RLXXB',translation_m=d.round(2).tolist(),
                  individual_fits_m={k:best([k]).round(2).tolist() for k in parts},
                  medical_outline_inside_fraction=round(match,3),
                  note='局部平移拟合，仅核验区位。楼间有数米配准差。用地范围不能替代建筑轮廓。')


def controls(entities,d):
    layer=lambda s:[e for e in entities.values() if e['layer']==s]
    pts=np.array([offset(e['boundaryPaths'][0]['edges'][0]['center']) for e in layer('高程点')])
    notes=[e for e in layer('地貌注记') if e['type']=='TEXT']
    xy=np.array([offset(e['endPoint']) for e in notes])
    z=np.array([float(e['text']) for e in notes])
    diff=z-np.array([e['elevation'] for e in notes])
    _,ix=cKDTree(pts).query(xy-[.5,0])
    # Retain standard label offsets only. The isolated contour label "35"
    # is not a height point, nor are the manually displaced texts reliable.
    dx,dy=(xy-pts[ix]).T
    ok=(np.abs(diff)<.01)&(np.abs(dy)<.002)&(np.minimum(abs(dx-.5),abs(dx-1.1))<.006)
    assert len(set(ix[ok]))==ok.sum()
    matches=int(ok.sum())
    site=pts[ix]+d
    # Some high returns on the Art courtyard terraces are 6-10 m above
    # adjacent paving and could be structures. Don't deform the street.
    ok&=~((site[:,0]>483)&(site[:,1]>-660)&(z>35))
    ground=site[ok]
    controls=np.column_stack((ground,z[ok]))
    # Extra contour constraints capture a low mound SW of the new building.
    contours=[]
    for e in layer('等高线'):
        line=sh.LineString(list(map(offset,e['vertices'])))
        if line.length<15:continue
        for u in np.arange(3,line.length,9.):
            point=np.array(line.interpolate(u).coords[0])+d
            contours.append([*point,e['elevation']])
    counts=dict(point_symbols=len(pts),paired=matches,used_points=len(ground),
                contour_samples=len(contours))
    return np.vstack((controls,contours)),counts


def convert(path):
    entities={e['handle']:e for e in json.loads(path.read_bytes())['entities']}
    d,meta=fit(entities)
    pts,counts=controls(entities,d)
    # Fit a 6 m surface with inverse-distance weighting. Keep just an
    # aggregated 5 cm quantisation, fading towards each unsampled edge.
    x0,y0,step=306,-864,6
    x,y=np.meshgrid(np.arange(x0,648,step),np.arange(y0,-486,step))
    dist,near=cKDTree(pts[:,:2]).query(np.stack((x,y),axis=-1),k=8)
    w=(dist**2+4**2)**-1.16
    z=(w*pts[near,2]).sum(axis=-1)/w.sum(axis=-1)-DATUM
    z=gaussian_filter(z,.56)
    weight=np.clip((38-dist[:,:,0])/27,0,1)
    weight=weight*weight*(3-2*weight)
    # No nonzero weight at the edge of the local grid.
    assert np.max(weight[[0,-1],:])==0 and np.max(weight[:,[0,-1]])==0
    save(DATA/'waterfront.json',dict(**meta,**counts,x0=x0,y0=y0,step=step,datum_m=DATUM,
        metres=(np.rint(z*20)/20).tolist(),blend=np.round(weight,2).tolist(),
        dwg_sha256=hashlib.sha256(path.with_suffix('.dwg').read_bytes()).hexdigest()))
    print(meta,counts)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('json',type=Path)
    convert(parser.parse_args().json)
