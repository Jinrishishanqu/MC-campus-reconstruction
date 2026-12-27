"""Approximate line of sight for the comparative view LN1-03.

Roof corners and visible footings read on a 1200 × 675 reference. Controls
mostly occupy the foreground. Distant matches are qualitative only.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from layout import ENTRIES,Ground
from scipy.optimize import least_squares
from math import *
import numpy as np
ground=Ground()
pts=np.array([
[-648,445,23,500,464],[-590,446,23,616,447],[-648,464,23,480,456],[-648,445,0,500,515],
[-685,487,23,378,457],[-627,488,23,503,441],[-685,506,23,363,449],[-685,487,0,378,502],
[-711,526,23,291,446],[-670,529,23,382,434],[-713,545,23,276,439],[-711,526,0,291,489],
[-732,569,23,219,431],[-660,581,23,358,416],[-735,587,23,204,424],[-732,569,0,219,473],
[-748,608,24,159,421],[-751,627,24,141,414],[-753,647,25,119,408],
[-576,408,23,691,451],[-503,408,23,809,437],[-579,414,23,673,445],
[-576,374,23,756,472],[-503,374,23,870,456],[-578,387,23,731,465],
[-539,343,23,881,473],[-491,343,23,962,458],[-539,359,23,860,467],
])
def camera(p):
 x,y,z,a,b,roll,f=p
 a,b,roll=np.deg2rad([a,b,roll])
 cx=np.array([cos(a),sin(a),0])
 cz=np.array([-sin(a)*cos(b),cos(a)*cos(b),-sin(b)])
 cy=np.cross(cz,cx)
 R=np.array([cos(roll)*cx-sin(roll)*cy,sin(roll)*cx+cos(roll)*cy,cz])
 return np.array([x,y,z]),R
def proj(p,pt):
 o,r=camera(p)
 h=(np.asarray(pt)-o)@r.T
 return p[-1]*h[...,:2]/h[...,2,None]+[600,337.5]

def residual(p):
 return np.r_[((proj(p,pts[:,:3])-pts[:,3:5])/5).ravel(),p[-2]/2]
p=least_squares(residual,[-897,192,93,-44,10,0,810],loss='soft_l1').x
print(p.round(3))
print("Median 2d residual, px",np.median(np.linalg.norm(proj(p,pts[:,:3])-pts[:,3:5],axis=1)))
for e in ENTRIES:
 if e.code=='LN' and (e.style=='shenghua-flat' or e.i in [382796820,289010341,1536430950,382786877,382863566]):
  x,y=e.shape.centroid.coords[0]
  u,v=proj(p,[x,y,ground.base(e.shape)+e.height])
  if 5<u<1200:print(e.name.replace('升华学生公寓',''),int(u),int(v))
