"""Validate the historical entrance grade against ten surviving buildings.

The public expert building parcel attachment has two unrelated frames in
the same file. Only use the dated topography block, never the main redline
frame. Do not publish the drawing or a survey point list.
"""
import argparse
import sys
from pathlib import Path
import json,re,hashlib
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.spatial import cKDTree
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from layout import GEOM,DATUM,DATA
from extract import save

PAIRS={'5D7C':1009657131,'5D62':1009657132,'5D0F':1023657773,'5E4A':1023657775,
       '5E68':1023726181,'5D98':1023726180,'5E05':644418432,'5E13':1023726177,
       '5CB3':1023726176,'5E9F':1023726179}


def xy(p):
    return np.array([p['x']-544000,p['y']-96000])


def select(path):
    d=json.loads(path.read_bytes())
    chunks=[b['entities'] for b in d['blocks'].values() if
            any(e.get('text')=='中南大学交叉学科大楼项目现状地形图' for e in b['entities'])]
    assert len(chunks)==1
    src=chunks[0]
    assert any('2022年09月14日' in e.get('text','') for e in src)
    lookup={e['handle']:e for e in src}
    shapes={i:sh.Polygon([xy(v) for v in lookup[h]['vertices']]) for h,i in PAIRS.items()}
    offset=np.array([np.array(GEOM[i].centroid.coords[0])-p.centroid.coords[0] for i,p in shapes.items()])
    delta=np.median(offset,axis=0)
    err=np.linalg.norm(offset-delta,axis=1)
    assert np.median(err)<1.5 and err.max()<4.5
    catalog={}
    txt=[e for e in src if e['type']=='TEXT']
    for i,p in shapes.items():
        texts=[t['text'] for t in txt if sh.contains_xy(p.buffer(.4),*xy(t['endPoint']))]
        elev=sorted(float(t[1:]) for t in texts if re.fullmatch(r':\d+\.\d+',t) and float(t[1:])>35)
        floors=[int(t[:-1]) for t in texts if re.fullmatch(r'[0-9]F',t)]
        assert len(elev)==2 and len(floors)==1 and 14<elev[1]-elev[0]<23,(i,texts)
        # Round the base and height. Do not substitute the engineering
        # outline for the public map's geometry.
        catalog[str(i)]=[floors[0],round(elev[0]-DATUM,1),round(elev[1]-elev[0],1)]
    marks=[e['boundaryPaths'][0]['edges'][0] for e in src if e['type']=='HATCH'
           and e['boundaryPaths'][0].get('edges')]
    pts=np.array([xy(v['center']) for v in marks if abs(v.get('radius',0)-.125)<.00001])
    tree=cKDTree(pts)
    matches={}
    for e in txt:
        if not re.fullmatch(r'\d+[.]\d+',e['text']):continue
        h=float(e['text'])
        if not 30<h<55 or abs(h-e['elevation'])>.006:continue
        for off in [.5,1.1]:
            d,j=tree.query(xy(e['endPoint'])-[off,0.])
            if d<.006:
                assert j not in matches
                matches[j]=h-DATUM
                break
    indices=list(matches)
    p=pts[indices]+delta
    z=np.array(list(matches.values()))
    # A few drops are probably at channels and excavation edges. Keep
    # continuous surface trends only, using a local median as the test.
    dist,order=cKDTree(p).query(p,k=7)
    good=abs(z-np.median(z[order],axis=1))<=1.32
    print('Fitted road/bank observations',len(z),int(good.sum()))
    print('Centroid residuals, m',err.round(2))
    meta=dict(reference='EXPLOT',date='2022-09-14',datum_m=DATUM,
        anchors=len(PAIRS),residual_m=[round(float(n),2) for n in (np.median(err),np.max(err))],
        point_symbols=len(pts),matched=len(z),used=int(good.sum()),buildings=catalog)
    return p[good],z[good],meta


def fit(p,z):
    cell=12
    x0,y0=-984,1008
    x,y=np.meshgrid(np.arange(x0,-600,cell),np.arange(y0,1440,cell))
    dist,j=cKDTree(p).query(np.stack((x,y),axis=-1),k=10)
    weights=1./(dist**2+50.)**1.21
    h=(weights*z[j]).sum(axis=-1)/weights.sum(axis=-1)
    h=gaussian_filter(h,.48)
    # Farther values must not extend the survey: use a separate falloff.
    fit=np.maximum(0,1-dist[:,:,0]/57)
    h[fit<=0]=0
    assert np.max(fit[[0,-1],:])==0 and np.max(fit[:,[0,-1]])==0
    return dict(step=cell,x0=x0,y0=y0,metres=np.round(h,1).tolist(),support=np.round(fit,2).tolist())


def summarize(path):
    p,z,meta=select(path)
    drawing=path.with_name(path.name.removesuffix('.selection.json')).with_suffix('.dwg')
    return dict(**meta,**fit(p,z),
                dwg_sha256=hashlib.sha256(drawing.read_bytes()).hexdigest(),
                note='历史标高只取趋势。十栋保留楼的标签分别为地上层数、相对零点和主屋面高度。校界、路面与楼形使用地图。')


def check(path):
    from layout import Ground
    p,z,meta=select(path)
    # A grouped check on the smoothed patch alone. Leave a 36 m square
    # out at once and ignore predictions outside the remaining support.
    cells=np.floor(p/36).astype(int)
    out=[]
    for cell in np.unique(cells,axis=0):
        test=(cells==cell).all(axis=1)
        data=fit(p[~test],z[~test])
        coords=(p[test,::-1].T-np.array([[data['y0']],[data['x0']]]))/data['step']
        def sample(field):return map_coordinates(field,coords,order=1)
        support=np.asarray(data['support'])
        strength=sample(support)
        usable=strength>.25
        out.extend((sample(np.asarray(data['metres'])*support)[usable]/strength[usable]-z[test][usable]).tolist())
    print('36 m block holdouts on interpolated field alone',len(out),'median and 90th absolute delta',
          np.percentile(np.abs(out),[50,90]).round(3))
    from layout import ENTRANCE
    data=fit(p,z)
    assert all(data[k]==ENTRANCE[k] for k in data)
    assert all(meta[k]==ENTRANCE[k] for k in meta)
    g=Ground()
    estimates=g(*p.T)
    diff=estimates-z
    print('Relative to retained historic surface observations (not an independent test)',
          'n',len(p),'median bias, MAD, 90th abs, max abs',
          [round(float(v),3) for v in (np.median(diff),np.median(abs(diff)),np.percentile(abs(diff),90),max(abs(diff)))])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('drawing',type=Path)
    ap.add_argument('--save',action='store_true')
    args=ap.parse_args()
    if args.save:save(DATA/'entrance.json',summarize(args.drawing))
    else:check(args.drawing)
