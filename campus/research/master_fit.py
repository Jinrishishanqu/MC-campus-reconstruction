"""Match the Xiaoxiang master drawing to persistent building outlines.

Use two distinct scales. The scattered design arrows are not spot surveys.
The dorm project includes a denser pre-construction surface. Keep that
surface separate and reserve drilling tables for a check, never for training.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from layout import BORDERS,DATA,DATUM,GEOM,YUDAI

# Match minimum bounding rectangles. Do not fit extensions or projections
# that appear in only one footprint (library, A, pool, light alloy institute).
ANCHORS={660915679:'13BF',601681750:'7426',983556518:'6552 656D',
         382796822:'4CF5 4CF9',382863583:'3B61 3B63 3B65'}
CHECKS={1029393717:'8943',382786879:'4576',382796818:'4CFF 4D01',983566665:'5020'}
OUT=DATA/'xiaoxiang.json'


def register(doc):
    def centre(g):
        p=g.minimum_rotated_rectangle.centroid
        return complex(p.x,p.y)
    def pairs(items):
        def source(handles):
            return centre(sh.MultiPoint([p for key in handles.split() for p in doc['control'][key]]))
        return np.array([(source(handles),centre(GEOM[i])) for i,handles in items.items()]).T
    a,b=pairs(ANCHORS)
    u,v=pairs(CHECKS)
    # Similarity only. A general warp would also absorb mistakes in the
    # two source outlines, especially in the extended south-west quadrant.
    rot=np.vdot(a-a.mean(),b-b.mean())/np.sum(abs(a-a.mean())**2)
    shift=b.mean()-rot*a.mean()
    err=abs(u*rot+shift-v)
    baseline=abs(u+(b-a).mean()-v)
    assert abs(abs(rot)-1)<.002 and abs(np.angle(rot,deg=True))<.5
    assert err.max()<5.5 and np.all(err<baseline)
    print('Fitted centres, m',abs(a*rot+shift-b).round(2))
    print('Withheld centres, translation and similarity, m',baseline.round(2),err.round(2))

    def transform(xy):
        x,y=np.asarray(xy).T
        a=(x+1j*y)*rot+shift
        return np.c_[a.real,a.imag]
    info=dict(anchors=len(a),checks=len(u),scale=round(abs(rot),6),
              degrees=round(np.angle(rot,deg=True),4),check_m=err.round(2).tolist(),
              translation_check_m=baseline.round(2).tolist())
    return transform,info


def arrows(doc,move):
    rows=doc['grades']
    assert len(rows)==len({e['id'] for e in rows})==332
    rows=[e for e in rows if e['layer']=='DM-标高' and '(' not in e['reading']]
    heights={e['id']:float(e['reading']) for e in rows}
    assert len(rows)==314 and heights['5868']==heights['586B']==35.5
    xy=move([e['a'] for e in rows])
    z=np.array(list(heights.values()))
    inside=sh.contains_xy(BORDERS['XX'],*xy.T)
    wet=sh.union_all([GEOM[i] for i in (*YUDAI,382863580,382863590)])
    # Do not let a grade marker displaced onto open water pull up the bank.
    # The tall points west of the underpass and the isolated high point
    # between the north wings cannot be assigned to the lower roadway.
    dry=inside&~sh.intersects_xy(wet,*xy.T)
    near=cKDTree(xy[dry]).query(xy,k=7)[1]
    high=z-np.median(z[dry][near],axis=1)>2.15
    use=dry&~high
    print('Arrows, single values on grade layer, inside, dry, retained',
          332,len(rows),inside.sum(),dry.sum(),use.sum())
    return xy[use],z[use]-DATUM


def spots(doc,move):
    circles=np.unique(np.round(doc['symbols'],3),axis=0)
    labels=doc['labels']
    h=np.array([e['h'] for e in labels])
    # All the text Z values in this particular insert have the same offset.
    # This is a consistency test. Use the printed height, not the entity Z.
    assert np.max(abs(h-[e['z'] for e in labels]-39.088))<.0051
    xy,idx,groups=np.unique(np.round([e['a'] for e in labels],3),axis=0,
                            return_index=True,return_inverse=True)
    assert np.allclose(h,h[idx][groups])
    h=h[idx]
    d,i=cKDTree(circles).query(xy,k=2)
    r,j=cKDTree(xy).query(circles,k=2)
    match=(j[i[:,0],0]==np.arange(len(xy)))&(d[:,0]<3.75)
    match&=(d[:,1]-d[:,0]>.8)&(r[i[:,0],1]-d[:,0]>.8)
    p=move(circles[i[match,0]])
    z=h[match]
    # Keep the west side of the depressed road. The east edge of the
    # survey contains BOTH the cut bottom and the elevated crossings.
    use=sh.contains_xy(BORDERS['XX'],*p.T)&(p[:,0]<-387)
    near=cKDTree(p[use]).query(p,k=7)[1]
    use&=abs(z-np.median(z[use][near],axis=1))<=1.60
    print('Symbols, distinct, distinct labels, matched, retained',
          len(doc['symbols']),len(circles),len(xy),len(p),use.sum())
    return p[use],z[use]-DATUM


def check_geology(move,stats):
    """Local translation only. Keep road grades in the campus frame."""
    spec=json.loads((DATA/'geoscience.json').read_bytes())
    local,fit=spec['drawing'],spec['placement']
    assert abs(local['degrees']+stats['degrees']-fit['degrees'])<.0002
    def corner(key,i,j):
        p=spec[key]
        return [p[i],p[j]]
    a=np.array([corner('north',0,3),corner('north',2,3),corner('south',2,1),corner('south',0,1),
                corner('centre',0,3),corner('centre',2,1),spec['east_outer'][4],spec['east_outer'][6]])
    b=np.vstack([sh.get_coordinates(GEOM[i])[indices] for i,indices in (
        (660915680,[0,2,13,14]),(1029393709,[0,2]),(1029393708,[12,13]))])
    c,s=np.cos(np.deg2rad(fit['degrees'])),np.sin(np.deg2rad(fit['degrees']))
    offsets=b-a@np.array([[c,s],[-s,c]])
    origin=np.median(offsets,axis=0)
    assert np.max(abs(origin-fit['origin']))<.001
    error=np.linalg.norm(offsets-origin,axis=1)
    shift=np.linalg.norm(move([local['anchor']])[0]-origin)
    assert np.median(error)<.60 and error.max()<1.82 and 6.20<shift<6.22
    print('Geoscience shift, m',round(shift,2),'fitted residuals, m',error.round(2))


def observations(folder):
    doc=json.loads((folder/'xxDormSite.survey.json').read_bytes())
    with (HERE/'drawings.csv').open(encoding='utf8') as f:
        hashes={r['key']:r['sha256'] for r in csv.DictReader(f)}
    assert doc['key']=='xxDormSite' and doc['hash']==hashes[doc['key']]
    move,stats=register(doc)
    check_geology(move,stats)
    return move,stats,arrows(doc,move),spots(doc,move)

def predict(p,z,query,step,radius):
    d,i=cKDTree(p).query(query,k=7)
    w=(d*d+(step*.77)**2)**-1.26
    return (w*z[i]).sum(axis=-1)/w.sum(axis=-1),np.clip(1.-d[...,0]/radius,0.,1.)


def error_summary(e):
    return [len(e),*np.percentile(abs(e),[50,90]).round(3).tolist()]


def field(p,z,step,radius,block):
    # Block validation on the interpolator before quantization and grading.
    blocks=np.floor(p/block)
    errors=[]
    for k in np.unique(blocks,axis=0):
        mask=(blocks==k).all(axis=1)
        h,w=predict(p[~mask],z[~mask],p[mask],step,radius)
        errors.extend((h-z[mask])[w>.18])
    stats=error_summary(np.asarray(errors))
    print('Cross-check, blocks of',block,'m, n, median and P90 absolute, m',stats)
    x0,y0=np.floor((p.min(axis=0)-radius-step)/step).astype(int)*step
    x1,y1=np.ceil((p.max(axis=0)+radius+step)/step).astype(int)*step
    y,x=np.mgrid[y0:y1:step,x0:x1:step]
    h,w=predict(p,z,np.stack([x,y],axis=-1),step,radius)
    assert not np.any(w[[0,-1],:]) and not np.any(w[:,[0,-1]])
    h=np.where(w>.004,gaussian_filter(h,.44),0.)
    return dict(count=len(p),block_m=block,holdout=stats,step=step,x0=int(x0),y0=int(y0),
                metres=np.round(h,1).tolist(),support=w.round(2).tolist())


def compare(samples,mesh):
    if mesh:
        from routes import Surface,Model
        s=Surface(Model(mesh))
        get=lambda p:s.query(p,['site'])
    else:
        from layout import Ground
        ground=Ground()
        get=lambda p:ground(*p.T)
    for tag,(p,h) in samples.items():
        e=get(p)-h
        e=e[np.isfinite(e)]
        print(tag,'of',len(h),'bias',round(float(np.median(e)),3),
              'covered, median and P90 absolute, m',error_summary(e))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,nargs='?',default=Path('local/tri/trade'))
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--compare',action='store_true')
    parser.add_argument('--mesh',type=Path)
    parser.add_argument('--holes',action='store_true',help='Check against the local xdGround table.')
    a=parser.parse_args()
    move,stats,plan,sw=observations(a.folder)
    data=dict(reference='XDCAD',datum_m=DATUM,**stats,overview=field(*plan,16,141,96),
              dormitory=field(*sw,8,44,32))
    if a.save:OUT.write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf8')
    else:assert data==json.loads(OUT.read_bytes())
    p,h=plan
    samples={'Plan':plan,'North':(p[p[:,1]>400],h[p[:,1]>400]),'SW':sw}
    region=sh.intersects_xy(sh.box(-45,-675,186,-380),*p.T)
    samples['Teaching']=p[region],h[region]
    if a.holes:
        holes=np.loadtxt(a.folder/'xdGround.local.csv',delimiter=',')
        assert list(holes[:,0])==[i for i in range(1,155) if i!=85]
        v=move(holes[:,1:3]+[0,1000])
        hz=holes[:,3]-DATUM
        dist,i=cKDTree(sw[0]).query(v)
        print('Drilling vs nearest retained ground symbol, median distance, m',
              round(float(np.median(dist)),2),error_summary(hz-sw[1][i]))
        samples['Drilling']=v,hz
    if a.compare or a.mesh:compare(samples,a.mesh)
