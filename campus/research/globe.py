"""Prepare coastline geometry for the two small museum globes. No borders."""
import argparse
import json
from pathlib import Path

import numpy as np
import shapely as sh

SOURCE='https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_land.geojson'
OUT=Path(__file__).resolve().parents[1]/'data'/'coasts.json'


def contours(raw):
    land=sh.from_geojson(raw)
    # About 9 mm on the large display. The geometry is intended for that scale only.
    polys=sh.get_parts(sh.make_valid(land))
    rings=[]
    for part in polys:
        if part.geom_type!='Polygon' or part.area<1.22:continue
        points=part.simplify(.61,preserve_topology=True).exterior.coords
        edge=np.rint(np.array(points)[:-1,:2]*100).astype(int)
        rings.append(edge.tolist())
    return dict(credit='Made with Natural Earth · ne_110m_land',degrees_per_unit=.01,rings=rings)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',nargs='?',type=Path,default=Path('local/tri/ne_110m_land.geojson'))
    p.add_argument('--save',action='store_true')
    a=p.parse_args()
    data=contours(a.file.read_bytes())
    if a.save:
        OUT.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    assert json.loads(OUT.read_bytes())==data
    print(len(data['rings']),'coastlines at exhibit scale')
