"""Check ATDOC I, PDF p.215 (9914 x 7011 px, top-left origin).

Pixel picks refer to the approximate centres of rotated outer envelopes, not
to survey benchmarks. Keep the holdout separate and the main OSM data intact.
"""
from pathlib import Path
import argparse
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from layout import GEOM

# ID, u, v, label, used in fit
ANCHORS=[
    (660915679,2374,2310,'金贵楼',True),
    (660915680,2396,2096,'地信楼旧翼',False),
    (1029393717,2481,2229,'兵卿楼位置',True),
    (1029393718,2482,2381,'盖亚楼位置',False),
    (601681750,2436,2716,'毓秀楼',True),
    (1184141287,2631,2977,'北侧足球场',False),
    (1253865410,3127,3433,'游泳馆',False),
    (382863574,2865,3792,'体育场足球场',True),
    (983556518,3318,3532,'体育馆',True),
    (382863604,2773,4325,'轻合金院',False),
    (382786879,3786,4499,'外语网络楼',True),
    (381902397,4041,4555,'综合实验楼',False),
    (382796822,4369,4590,'教学楼B',True),
    (382796818,4353,4745,'教学楼C',False),
    (272333087,4915,4662,'图书馆',False),
    (382863583,5308,4860,'建艺院',True),
    (382873097,5388,5106,'化学院',False),
    (983566665,5502,4393,'素教B',True),
]


def solve(verbose=False):
    pixel=np.array([(u,v) for i,u,v,_,_ in ANCHORS])
    model=np.array([GEOM[i].minimum_rotated_rectangle.centroid.coords[0] for i,*_ in ANCHORS])
    calibrate=np.array([a[-1] for a in ANCHORS])
    source=np.c_[model,np.ones(len(pixel))]
    fit,_,rank,_=np.linalg.lstsq(source[calibrate],pixel[calibrate],rcond=None)
    assert rank==3
    inverse=np.linalg.inv(np.column_stack((fit,[0,0,1])))
    error=np.c_[pixel,np.ones(len(pixel))]@inverse[:,:2]-model
    distance=np.linalg.norm(error,axis=1)
    if verbose:
        print('east north 1 -> pixel u v',fit)
        for d,(_,u,v,label,fit) in zip(distance,ANCHORS):
            print('fit' if fit else 'check',label,round(float(d),2))
        for mask in (calibrate,~calibrate):
            d=distance[mask]
            print(int(d.size),'median/rmse/max metres',
                  *(round(float(v),2) for v in (np.median(d),np.sqrt(np.mean(d*d)),max(d))))
    return inverse[:,:2]


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('uv',nargs='*',type=float)
    a=p.parse_args()
    uv=np.asarray(a.uv).reshape((-1,2))
    convert=solve(True)
    for pair,xy in zip(uv,np.c_[uv,np.ones(len(uv))]@convert):
        print(*pair,'->',*xy.round(1))
