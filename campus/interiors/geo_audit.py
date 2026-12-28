"""Check the exported display, its supports and selected visitor routes."""
from collections import Counter
import csv
from pathlib import Path

import numpy as np
from . import earth_plan as p
from model import enu
from .audit import Faces
from .geo_inventory import index

HALLS={'地球奥秘厅','古生物地史厅','矿物岩石厅','矿石矿床厅','珍宝观赏厅','学科史厅','科普报告厅'}
LANES={
    1:[
        [(92.35,64.3),(86.96,64.3),(86.96,73.63),(89.092,75.16),(89.092,84.82)],
        [(86.96,68.93),(84.16,71.41),(78.727,71.41),(78.727,79.296),(81.629,79.296),(81.629,84.076)],
        [(78.727,79.296),(74.234,79.296),(74.177,76.424),(70.783,76.424),(70.783,71.418),(78.727,71.418)],
        [(78.727,71.41),(75.67,71.41),(75.67,67.733)],
        [(86.96,64.3),(86.96,50.04),(86.96,43.872),(85.523,41.982),(85.523,23.949),(89.443,23.949),(89.443,22.392)],
        [(86.96,51.896),(74.761,51.896),(74.761,48.52),(67.07,48.52)],
        [(86.96,46.809),(74.761,46.809),(74.761,48.52)]],
    2:[
        [(75.673,56.994),(75.673,53.036),(75.673,50.763),(73.841,50.763),(73.841,46.941),(86.447,46.941),
         (86.447,53.563),(87.223,55.094),(87.223,74.706),(73.824,74.706)],
        [(73.841,46.941),(72.216,46.941),(72.216,47.581),(68.445,48.648),(66.615,48.648),
         (66.615,46.33),(56.039,46.33),(56.039,50.893),(66.615,50.893),(66.615,48.648)],
        [(87.223,74.706),(88.941,74.706),(88.941,79.031),(65.849,79.031),(65.281,80.109),(65.437,81.875),(66.776,83.334),(89.574,83.334)],
        [(75.673,54.122),(73.375,54.122),(73.289,56.346),(73.289,68.557),(72.916,71.296),
         (83.931,71.296),(83.931,55.66),(84.767,54.141),(86.447,54.141)]]}


def sample(a,b):
    v=np.subtract(b,a,dtype=float)
    s=np.linalg.norm(v)
    d=np.array([-v[1],v[0]])*.253/s
    for q in np.linspace(a,b,int(np.ceil(s/.232))+1):
        for c in (q-d,q,q+d):yield c


def inspect(g,props,rows):
    assert Counter(props[i]['hall_name'] for i in rows if 'hall_name' in props[i])==Counter(HALLS)
    samples=Counter(props[i].get('family') for i in rows)
    assert samples['theropod']==samples['ceratopsian']==1 and samples['orb']==9
    with (Path(__file__).parents[1]/'data'/'specimens.csv').open(encoding='utf8') as f:
        table={int(r['序号']):r for r in csv.DictReader(f)}
    exhibits=index(g.nodes)
    measured=set()
    delta=0.
    supports=0
    lane_count=0
    for n,z in enumerate(p.GALLERY,1):
        level=[i for i in rows if props[i]['storey']==n]
        fixed=Faces(g,[i for i in level if not props[i].get('family')])
        ids=[i for i in level if props[i].get('family') in ('specimen','mineraltray','theropod','ceratopsian')]
        fixed.inspect(enu(g.offset[ids]))
        supports+=len(ids)
        for i in ids:
            if props[i]['family']!='specimen':continue
            k=props[i]['specimen_no']
            r=table[k]
            assert props[i]['assembly']==r['标本'] and props[i]['orientation']==r['图上顺序']
            assert k not in measured
            measured.add(k)
            # Determine extents before the azimuth rotation. A world-aligned
            # box would increase the nominal thickness of an angled sample.
            q=np.vstack([o.positions for o in g.parts(i)])
            d=(np.ptp(q,axis=0)*np.linalg.norm(g.linear[i],axis=0))[[0,2,1]]
            expect=np.array([float(r['模型'+a+'cm'])/100 for a in '宽深高'])
            delta=max(delta,float(abs(d-expect).max()))
            if int(r['标称总高cm']):
                h=enu(g.offset[i])[2]-p.BASE-z+d[2]-(.012 if k in (1,2) else 0)
                delta=max(delta,abs(float(h)-int(r['标称总高cm'])/100))
        test=Faces(g,level)
        for key,(level,_,eye,*_) in exhibits.items():
            if level!=n:continue
            try:test.inspect([(*eye[:2],p.BASE+z)],clearance=1.95)
            except AssertionError as err:raise AssertionError((key,eye,str(err))) from err
        for path in LANES[n]:
            for a,b in zip(path,path[1:]):
                points=[p.point(x,y,z+(.012 if n==1 and y>72.642 and x>85.37 else 0)) for x,y in sample(a,b)]
                try:test.inspect(points,clearance=1.95)
                except AssertionError as err:raise AssertionError((n,a,b,str(err))) from err
                lane_count+=len(points)
    assert measured==set(table)==set(range(1,33))
    assert delta<.0001,delta
    return dict(halls=len(HALLS),specimens=len(measured),max_size_error_mm=round(delta*1000,5),
                displays=supports,aisles=lane_count,exhibit_views=len(exhibits))
