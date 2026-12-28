"""Compare two local terrain inserts. Only a rounded neighbourhood field
enters the model. The model still uses public map outlines for buildings.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.spatial import cKDTree
from shapely.geometry import Polygon

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from layout import DATA,GEOM,DATUM

# Kept buildings. Use the long wings and not the temporary attachments.
# South 6 is held out. Do not align on topography of demolished buildings
# inside the later sites of Shenghua 42–44 or the new Public Teaching Building.
PAIRS={'lnMaster':{'99C0':381465683,'9A5D':155469202,'9CE5':279349826,'9AFB':381465661},
       'lnPlace':{'47A5':382869900,'47EF':382869895}}
CHECK=('lnPlace','4769',382863582)
CELL=8
X0,Y0=-608,392
Y,X=np.mgrid[Y0:849:CELL,X0:-63:CELL]
DATASET=DATA/'lunan.json'


def difference(records,key,handle,i):
    point=GEOM[i].centroid
    source=Polygon(records[key]['control'][handle]).centroid
    return np.array(point.coords[0])-source.coords[0]


def match(data):
    pts=np.asarray(data['symbols'])
    txt=data['labels']
    xy=np.array([e['b'] for e in txt])
    h=np.array([e['h'] for e in txt])
    if data['key']=='lnMaster':
        assert np.max(abs(h-np.array([e['z'] for e in txt])))<.006
    else:
        # In the second drawing every elevation on the text entity is zero.
        assert not any(t['z'] for t in txt)
    a,i=cKDTree(pts).query(xy,k=2)
    b,j=cKDTree(xy).query(pts,k=2)
    # Offset labels in crowded areas can fall closer to a different point.
    # Retain mutual, unambiguous assignments, with an explicit distance cap.
    valid=(j[i[:,0],0]==np.arange(len(xy)))&(a[:,0]<4.25)
    valid&=(a[:,1]-a[:,0]>.9)&(b[i[:,0],1]-a[:,0]>.9)
    assert len(set(i[valid,0]))==valid.sum()
    return pts[i[valid,0]],h[valid]


def observations(folder):
    with (HERE/'drawings.csv').open(encoding='utf8') as f:
        hashes={r['key']:r['sha256'] for r in csv.DictReader(f)}
    docs={k:json.loads((folder/(k+'.survey.json')).read_bytes()) for k in PAIRS}
    assert all(v['key']==k and hashes[k]==v['hash'] for k,v in docs.items())
    anchors=[difference(docs,k,h,i) for k,v in PAIRS.items() for h,i in v.items()]
    delta=np.median(anchors,axis=0)
    errors=np.linalg.norm(np.array(anchors)-delta,axis=1)
    check=float(np.linalg.norm(difference(docs,*CHECK)-delta))
    assert errors.max()<2.1 and check<3.5
    print('Anchor offsets and check building, m',np.round(errors,2),round(check,2))
    (p,z),(q,v)=map(match,docs.values())
    d,i=cKDTree(p).query(q)
    same=d<.1
    assert same.sum()>=15 and np.max(abs(z[i[same]]-v[same]))<.011
    xy=np.vstack([p,q[~same]])+delta
    h=np.r_[z,v[~same]]-DATUM
    # Ignore local pits and the bottoms of channels. Later earthworks are
    # handled by the individual platform models, not by shifting this field.
    _,near=cKDTree(xy).query(xy,k=7)
    use=abs(h-np.median(h[near],axis=1))<=1.63
    stats=dict(references=['LNCAD','S58CAD'],datum_m=DATUM,anchors=len(anchors),
        median_m=round(float(np.median(errors)),2),check_m=round(check,2),
        matched=[len(p),len(q)],overlap=int(same.sum()),retained=int(use.sum()))
    print(stats)
    return xy[use],h[use],stats


def fit(xy,h):
    d,i=cKDTree(xy).query(np.stack([X,Y],axis=-1),k=6)
    w=1/(d*d+21.)**1.24
    z=gaussian_filter((w*h[i]).sum(axis=-1)/w.sum(axis=-1),.49)
    support=np.maximum(0.,1.-d[:,:,0]/49.)
    z[support<.005]=0.
    assert not np.any(support[[0,-1],:]) and not np.any(support[:,[0,-1]])
    return np.round(z,1),np.round(support,2)


def holdouts(xy,h):
    blocks=np.floor(xy/32).astype(int)
    errors=[]
    for group in np.unique(blocks,axis=0):
        pick=(blocks==group).all(axis=1)
        z,s=fit(xy[~pick],h[~pick])
        coords=(xy[pick,::-1].T-np.array([[Y0],[X0]]))/CELL
        w=map_coordinates(s,coords,order=1)
        use=w>.28
        v=map_coordinates(z*s,coords,order=1)[use]/w[use]
        errors.extend(v-h[pick][use])
    return [len(errors),*np.percentile(np.abs(errors),[50,90]).round(3).tolist()]


def report(xy,h,mesh):
    from layout import Ground,LNCOURTS
    from shapely import contains_xy,box
    if mesh is None:
        z=Ground()(*xy.T)
    else:
        from routes import Surface,Model
        z=Surface(Model(mesh)).query(xy,['site'])
        print('Model ground',mesh,'covered',int(np.isfinite(z).sum()))
    for key,mask in [('whole',np.ones_like(h,bool)),('south',xy[:,1]<577),
                     ('field',contains_xy(LNCOURTS.buffer(-2),*xy.T)),
                     ('north',contains_xy(box(-456,700,-323,784),*xy.T))]:
        mask&=np.isfinite(z)
        e=z[mask]-h[mask]
        print(key,len(e),'median bias, absolute median and P90, m',
            round(float(np.median(e)),3),np.percentile(abs(e),[50,90]).round(3))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,nargs='?',default=Path('local/tri/trade'))
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--compare',action='store_true')
    parser.add_argument('--mesh',type=Path,help='Check the exported ground rather than the height function.')
    a=parser.parse_args()
    p,z,info=observations(a.folder)
    field,weight=fit(p,z)
    info['holdout_32m']=holdouts(p,z)
    print('32 m blocks, n, median absolute, P90 absolute',info['holdout_32m'])
    payload=dict(**info,step=CELL,x0=X0,y0=Y0,metres=field.tolist(),support=weight.tolist())
    if a.save:DATASET.write_text(json.dumps(payload,separators=(',',':'))+'\n',encoding='utf8')
    else:assert payload==json.loads(DATASET.read_bytes())
    if a.compare or a.mesh:report(p,z,a.mesh)
