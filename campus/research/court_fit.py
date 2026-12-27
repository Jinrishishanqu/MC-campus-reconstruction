"""Check relative spacing within the flat courts visible in xx5-05.

The projective fit is local to the outdoor courts, not the distant stands,
nearby road slopes, or raised roof of the main hall. Source is 2400x1599.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from layout import GEOM

# Tennis doubles lines in order SE, SW, NW, NE. Pixel estimates by eye.
TENNIS=[[[1529,921],[1634,945],[1560,1065],[1445,1037]],
        [[1704,960],[1812,987],[1764,1118],[1630,1084]],
        [[1883,1005],[2006,1034],[1984,1179],[1839,1141]],
        [[2079,1042],[2225,1080],[2237,1248],[2068,1205]]]
CIRCLES=[
    [(1500,790),(1653,821),(1822,852),(2017,889),(2224,931)],
    [(1548,700),(1689,725),(1863,754),(2031,784),(2211,811)],
    [(1612,635),(1733,657),(1897,679),(2043,702),(2194,725)]]


def project(points,coeff):
    p=np.c_[points,np.ones(len(points))]@np.r_[coeff,1].reshape(3,3).T
    return p[:,:2]/p[:,2:]


def solve(pixels,world):
    start=np.linalg.lstsq(np.c_[pixels,np.ones(len(pixels))],world,rcond=None)[0]
    result=least_squares(lambda c:(project(pixels,c)-world).ravel(),
                        np.r_[start.T.ravel(),0.,0.],x_scale='jac')
    assert result.success
    return result.x


if __name__=='__main__':
    offsets=np.array([[5.485,-11.885],[-5.485,-11.885],[-5.485,11.885],[5.485,11.885]])
    target=np.concatenate([np.array(GEOM[1547744242-k].centroid.coords)+offsets for k in range(4)])
    uv=np.array(TENNIS).reshape((-1,2))
    solution=solve(uv,target)
    err=project(uv,solution)-target
    print('Fit RMS (m)',round(np.linalg.norm(err)/4,3))
    validation=[]
    for i in range(4):
        test=np.arange(16)//4==i
        coeff=solve(uv[~test],target[~test])
        validation.extend(np.linalg.norm(project(uv[test],coeff)-target[test],axis=1))
    print('Leave one tennis court out: median, max (m)',np.round([np.median(validation),max(validation)],3))
    for row in CIRCLES:
        xy=project(np.asarray(row),solution)
        print('Basketball centre estimates',xy.round(1).tolist(),'median north',round(np.median(xy[:,1]),2))
