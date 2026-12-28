"""Report model terrain, centreline grades and an independent DEM comparison."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import shapely as sh
from PIL import Image

from extract import sample_tile,ATTR
from layout import (Ground, NORTH_ROADS, FEATURES, BORDERS, FOOTHILLS, DATUM,
                    EXTRA, DATA, NAMES, OUT)



def streets(ground):
    # Sample at 2 m intervals and compare elevations over 10 m of centreline,
    # excluding structures and short clips.
    segments=NORTH_ROADS+[(c,i,g,p) for c,k,i,g,p in FEATURES if c=='XX' and 'highway' in p]
    from crossings import TUBES
    # Open portions of the lower road are cut out of the grid, which
    # represents the height at the wall coping there.
    lower={i:TUBES[1] for i in (153147647,785842359,785842361,1026755233,
                                   1026755244,1026755247,1030743550,1030978610)}
    lower.update({i:TUBES[0] for i in (1024671590,1025796087,1025796088,1025796090)})
    grades={c:[] for c in NAMES}
    for c,i,g,p in segments:
        if p['highway']=='steps' or p.get('bridge') or p.get('tunnel'):continue
        if c=='XX':g=g.intersection(BORDERS[c])
        if i==532664599:
            from layout import PONDS,GEOM
            g=g.difference(GEOM[PONDS['YL']].buffer(2.8))
        for f in sh.get_parts(g):
            if f.length<10 or f.geom_type!='LineString':continue
            s=np.arange(0,f.length+.00001,2.)
            xy=sh.get_coordinates(sh.line_interpolate_point(f,s))
            z=ground(*xy.T)
            if i in lower:
                t=lower[i]
                use=(-xy[:,1]>=t.start-1.)&(-xy[:,1]<=t.end+1.)
                z[use]=t.profile(-xy[use,1],ground(t.centre(t.start),-t.start),ground(t.centre(t.end),-t.end))
            r=np.abs(z[5:]-z[:-5])*10
            j=r.argmax()
            grades[c].append((r,dict(way=i,road=p.get('name',p['highway']),
                                      east_north_m=np.round(xy[j+2]).astype(int).tolist())))
    result={}
    for c,items in grades.items():
        all_r=np.concatenate([a for a,b in items])
        top=max(items,key=lambda v:v[0].max())
        result[c]=dict(name=NAMES[c],segments=len(items),windows=len(all_r),
            median_pct=round(float(np.median(all_r)),2),p95_pct=round(float(np.percentile(all_r,95)),2),
            max_pct=round(float(np.max(all_r)),2),peak=top[1],
            over_15_pct=int((all_r>15).sum()))
    return result


def distribution(v):
    return dict(zip(('min','p05','median','p95','max'),np.round(np.percentile(v,[0,5,50,95,100]),2).tolist()))


def compare(terrain,path):
    # Independent raster product. Not a field survey, and still includes trees
    # and buildings. Do not transfer any of its sampled elevations to the scene.
    with Image.open(path) as raster:
        assert raster.size==(3600,3600)
        assert raster.tag_v2[33922][3:5]==(112.,29.)
        assert np.allclose(raster.tag_v2[33550][:2],[1/3600]*2)
        a=np.asarray(raster)
    east,north=np.meshgrid(np.arange(-1920,1030,30),np.arange(-910,2390,30))
    other=sample_tile(a,east,north)-DATUM
    site=terrain(east,north)
    result={}
    for c,g in BORDERS.items():
        ok=sh.contains_xy(g,east,north)
        d=site[ok]-other[ok]
        result[c]=dict(samples=int(ok.sum()),mean_delta_m=round(float(np.mean(d)),2),
            mean_absolute_difference_m=round(float(abs(d).mean()),2),
            p90_absolute_difference_m=round(float(np.percentile(abs(d),90)),2),
            correlation=round(float(np.corrcoef(other[ok],site[ok])[0,1]),3))
    return dict(product='Copernicus DEM GLO-30 · N28E112 · 30 m comparison grid',
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),campuses=result,
                note='仅比较经相同低分位滤波处理后的大尺度趋势。数据年代、树冠、屋顶和高程基准有差异，不能作为实测精度。')


def analyse(folder,cop=None):
    t=Ground()
    m,n=t.z.shape
    x,y=np.meshgrid(t.x0+np.arange(n)*t.step,t.y0+np.arange(m)*t.step)
    summary={}
    for c,g in {**BORDERS,'EDGE':FOOTHILLS}.items():
        keep=sh.contains_xy(g,x,y)
        source=t.source[keep]
        grid=t(x[keep],y[keep])
        r=distribution(grid)
        j=grid.argmax()
        summary[c]=dict(name=NAMES.get(c,'校外山林衔接带'),nodes=int(keep.sum()),
             source_m=distribution(source),model_m=r,
             relief_m=round(float(grid.max()-grid.min()),2),
             upper_east_north_m=[int(x[keep][j]),int(y[keep][j])])
        print(c,summary[c]['relief_m'],r)
    roads=streets(t)
    from routes import write
    profiles=write(folder)
    samples=[]
    for route in profiles['profiles']:
        for mark in route['labels']:
            _,e,y,z=route['points'][mark['sample']]
            samples.append(dict(section=route['key'],label=mark['label'],code=route['campus'],
                east_m=e,north_m=y,surface_m=z,ground_m=round(float(t(e,y)),2)))
    assert 0<summary['XX']['relief_m']<summary['LN']['relief_m']<summary['YL']['relief_m']
    print('Ground grades',[(k,d['max_pct'],d['over_15_pct']) for k,d in roads.items()])
    data=dict(datum_m=DATUM,source_glb=profiles["source_sha256"],
           patches={name:hashlib.sha256((DATA/(name+'.json')).read_bytes()).hexdigest()
                    for name in ('waterfront','entrance','lunan','xiaoxiang','arenas','taohua','alumni','geoscience','mining')},
           model_spacing_m=t.step,source_spacing_m=30,sites=summary,streets=roads,samples=samples,
           source_sha256=hashlib.sha256((DATA/'elevation.json').read_bytes()).hexdigest(),
           note='相对地形示意。坡度取沿路每 2 米采样、相隔 10 米的路面高差绝对值除以 10，排除不足 10 米的道路片段、台阶、桥梁和隧道。下沉道路露天段取下层纵坡。剖面单独取自模型网格的地面、桥板、梯道、覆土和下沉道路。样带仅用于比对模型。',
           attribution=ATTR+' · '+EXTRA)
    if cop:
        data['comparison']=compare(t,cop)
        print(data['comparison']['campuses'])
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'terrain.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
    return data


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=OUT)
    p.add_argument('--check',type=Path,help='Optional independent Copernicus N28E112 DEM GeoTIFF')
    a=p.parse_args()
    analyse(a.out,a.check)
