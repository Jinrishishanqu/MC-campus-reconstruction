"""Approximate two bridge plans from the two original university aerials.
Errors are distances from manually selected shoreline pixels to the nearest
mapped shore. They do not measure the absolute error in the resulting plan.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from layout import GEOM, PONDS, NORTH_ROADS, sh
from scipy.optimize import least_squares
import numpy as np
# approximate projective fit to shoreline, reported coordinates on 1050×700,
# 766×510 plates respectively. Unseen shores and vegetation are excluded.
SETS={
 'LN': dict(center=[525,350],initial=[-325,856,-87,.082,.085,.265],prior=[10,6,6,.011,.011,.14],
    bank=[(386,90),(389,127),(404,160),(426,205),(433,254),(413,321),(373,368),(331,407),(259,541),(189,667),
          (822,76),(866,173),(890,241),(946,392),(998,571),(1012,658)],
    main=[(973,704),(910,565),(786,564),(676,524),(548,528),(435,378),(506,354),(466,119)],
    spur=[(319,417),(388,126),(640,526),(643,584),(492,266),(539,257),(470,153),(420,122)]),
 'YL': dict(center=[259,167],initial=[-1095,1982,-136,.123,.123,0],prior=[1.6,4.9,4,.007,.007,.04],
    bank=[(330,91),(388,71),(478,108),(590,144),(623,164),(643,196),(656,238),(639,336),
          (587,392),(545,416),(480,435),(390,422),(218,288)],
    main=[(324,68),(177,257)],
    spur=[(257,176),(290,196),(303,197),(310,216),(328,220),(334,236),(352,256),(467,305)])}
def transform(p,c,pts):
    x,y,a,d,e,k=p
    a=np.deg2rad(a)
    X,Y=(np.asarray(pts)-c).T
    return np.stack([(X*d*np.cos(a)+Y*e*np.sin(a))/(1+k*Y/1000)+x,
                  (X*d*np.sin(a)-Y*e*np.cos(a))/(1+k*Y/1000)+y],axis=-1)
def fit(c,s):
    b=GEOM[PONDS[c]].boundary
    def project(p,k):return transform(p,s['center'],s[k])
    def residual(p):
        shore=project(p,'bank')
        dist=sh.distance(b,sh.points(shore))
        road=sh.distance(next(g for _,i,g,_ in NORTH_ROADS if i==532664599),sh.points(project(p,'main'))) if c=='YL' else []
        if c=='LN':
            # Soft prior on pitch from intrinsics and foreshortening.
            scale=(p[3]*np.hypot(1,1.017*p[-1])-p[4])/.0026
            upper=sh.distance(b,sh.points(project(p,'spur')[:2]))
        else:
            scale=(p[3]-p[4])/.003
            upper=[]
        return np.r_[dist/1.37,np.asarray(road)*2.09,(p-s['initial'])/s['prior'],scale,upper]
    p=least_squares(residual,s['initial'],loss='soft_l1',max_nfev=2300).x
    print(c,p.round(4))
    for k in ('main','spur'):
        print(k,project(p,k).round(2).tolist())
    print(sh.distance(b,sh.points(project(p,'bank'))).round(1).tolist())
    return p
for c,s in SETS.items():fit(c,s)
