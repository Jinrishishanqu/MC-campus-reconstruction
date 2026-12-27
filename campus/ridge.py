"""Optional off-campus relief. The wooded skyline is not a campus extension."""
import json
from math import tau

import numpy as np
import shapely as sh
from scipy.ndimage import map_coordinates

from layout import DATA, BORDERS, FOOTHILLS, DATUM

LAYER='20 | 校外 · 岳麓山背景'
REF='way/57009806 / TERRAIN / SUMMIT'


class Mountain:
    def __init__(self,ground):
        self.ground=ground
        s=json.loads((DATA/'ridge.json').read_bytes())
        self.x0,self.y0,self.step=s['x0'],s['y0'],s['step']
        self.height=np.asarray(s['metres'])-DATUM
        self.wood=sh.geometry.shape(s['wood'])
        self.area=self.wood.difference(BORDERS['YL'].buffer(82))
        self.front=BORDERS['YL']
        assert self.area.intersection(FOOTHILLS).area<.01
        assert all(self.area.intersection(p).area<.01 for p in BORDERS.values())
        sh.prepare(self.area)

    def __call__(self,x,y):
        x,y=np.broadcast_arrays(x,y)
        coords=np.vstack((((y-self.y0)/self.step).ravel(),((x-self.x0)/self.step).ravel()))
        surface=map_coordinates(self.height,coords,order=3,mode='nearest').reshape(x.shape)
        # Fade in the original surface over 110 m beyond the 82 m belt. Both
        # sides of the shared boundary evaluate the same campus terrain.
        w=np.clip((sh.distance(sh.points(x,y),self.front)-82)/110,0,1)
        w=w*w*(3-2*w)
        z=self.ground(x,np.minimum(y,2515))
        return z+(surface-z)*w

    def summary(self):
        x,y=np.meshgrid(self.x0+np.arange(self.height.shape[1])*self.step,
                        self.y0+np.arange(self.height.shape[0])*self.step)
        mask=sh.contains_xy(self.area,x,y)
        z=self(x[mask],y[mask])
        j=z.argmax()
        return dict(source_spacing_m=self.step,outside_m2=round(self.area.area,1),
                  highest_grid_east_north_m=[int(x[mask][j]),int(y[mask][j])],
                  peak_grid_m=round(float(z[j]),2),nominal_peak_grid_m=round(float(z[j])+DATUM,2),
                  note='校外背景，仅取地图林地内的平滑表面。含树冠影响，最高格点不作为峰顶标志。')


def triangles(area,size):
    x1,y1,x2,y2=area.bounds
    x,y=np.meshgrid(np.arange(x1,x2,size),np.arange(y1,y2,size))
    cells=sh.box(x,y,x+size,y+size).ravel()
    parts=sh.get_parts(sh.intersection(cells[sh.intersects(area,cells)],area))
    tri=sh.get_parts(sh.constrained_delaunay_triangles(parts[sh.area(parts)>.005]))
    pts=sh.get_coordinates(tri).reshape(-1,4,2)[:,:3,:]
    xy,ids=np.unique(pts.reshape(-1,2),axis=0,return_inverse=True)
    return xy,ids.reshape(-1,3)[:,::-1]


def generate(ground):
    from geometry import Mesh,PALETTE,polygons
    hill=Mountain(ground)
    PALETTE.update(fir0='607f63',fir1='6d8961',fir2='718e69',fir3='769270',
                   fir4='739077',fir5='688b73',talus='a3a289')
    m=Mesh(LAYER,'岳麓山 · 山体与山脊线',role='ridge',campus='YL',context=True,
           refs=REF,basis='公开高程格网、地图林地界，向近景平滑拼接',
           notes='校外背景，山体与校园分开计量。高程含植被与地物影响，未逐处测定。')
    xy,ids=triangles(hill.area,18.)
    z=hill(*xy.T)
    assert z.max()>230 and z.min()>-5
    x,y=xy[ids].mean(axis=1).T
    tone=(np.sin(x/45+y/71)*.48+np.sin((x-2*y)/52)*.22+
          np.cos((x+y)/67)*.42+np.cos((y-x)/95)*.55+np.sin(x/133)*.43)
    indices=np.clip(np.floor(1.84+.008*z[ids].mean(axis=1)+tone),0,5).astype(int)
    m.add(np.column_stack((xy,z)).tolist(),ids.tolist(),'fir0')
    m.keys={'fir'+str(k):k for k in range(6)}
    m.m=indices.tolist()
    n_top=len(m.f)
    for area in polygons(hill.area):
        for line in (area.exterior,*area.interiors):
            pts=sh.get_coordinates(sh.segmentize(line,10))
            zp=hill(*pts.T)
            n=len(zp)
            m.add([(x,y,-5.68) for x,y in pts]+[(x,y,t) for (x,y),t in zip(pts,zp)],
                  [(i,i+1,i+1+n,i+n) for i in range(n-1)],'talus')
    ob=m.finish()
    ob.data.polygons.foreach_set('use_smooth',np.arange(len(ob.data.polygons))<n_top)
    # Relief above is a surface model. Sparse crowns in the transition belt
    # bridge the campus trees and the lower-detail forest without implying
    # a tree survey or displacing the distant profile again.
    rng=np.random.default_rng(2389)
    canopy=Mesh(LAYER,'岳麓山 · 近山林冠',role='ridge',campus='YL',context=True,
                refs=REF,basis='示意植被',notes='仅在校外近山过渡处添加林冠。')
    xx,yy=np.meshgrid(np.arange(-1770,280,12.2),np.arange(1380,2850,12.2))
    xy=np.column_stack((xx.ravel(),yy.ravel()))+rng.uniform(-4.6,4.6,(xx.size,2))
    pts=sh.points(xy)
    d=sh.distance(pts,hill.front)
    keep=sh.contains_xy(hill.area.buffer(-5),*xy.T)&(rng.random(len(pts))<np.clip((570-d)/325,0,1))
    xy=xy[keep]
    h=hill(*xy.T)
    for (x,y),level,d0 in zip(xy,h,d[keep]):
        a=rng.uniform(0,tau)+np.arange(5)*tau/5
        rad=rng.uniform(4.8,9.6)
        k=max(.22,1.06-(d0-82)/430)
        base=level+rng.uniform(2.3,5.2)*k
        top=base+rng.uniform(2.6,5.3)*k
        v=list(zip(x+np.cos(a)*rad,y+np.sin(a)*rad,[base]*5))
        v+=[(x+1,y+.6,top),(x,y,level-9.)]
        faces=[face for j in range(5) for face in ((j,(j+1)%5,5),((j+1)%5,j,6))]
        canopy.add(v,faces,'fir'+str(int(rng.integers(0,6))))
    canopy.finish()
    return hill.summary()
