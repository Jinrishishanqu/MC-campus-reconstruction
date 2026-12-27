"""Reproject D block against P7-05 (1200×900 px).

The relative heights here are referenced to the teaching plinth.
20 manually identified controls, with uncertain associations downweighted.
784 px is only a weak single-view DA3 prior. Fine geometry is checked by
image comparison, not recovered as survey-grade points from a single photo.
"""
import numpy as np
from scipy.optimize import least_squares
from math import sin,cos
# x,y,z,pixel column, pixel row, tolerance
pts=[
[-30,-555,25.7,374,260,13],[160,-554,25.7,1017,333,15],[174,-546,25.7,1074,330,10],
[47,-555,25.7,573,286,10],[76,-555,25.7,663,295,10],[61,-558,24,617,295,10],
[162,-495,26.8,1067,283,17],[-41,-605,8,179,341,30],
[179,-580,8,1052,468,7],[87,-663,8,459,503,6],[100,-663,8,517,519,5],[36,-662,8,247,449,5],
[87,-674,5,439,522,8],[36,-674,5,226,466,8],
[36,-674,0,183,508,18],[87,-674,0,389,585,16],
[73,-578,13,585,335,14],[51,-578,13,528,326,15],
[73,-660,7,433,459,15],[51,-660,7,323,465,12]
]
xyz=np.array(pts)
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
 return p[-1]*h[...,:2]/h[...,2,None]+[600,450]
def residual(p):
 return np.r_[((proj(p,xyz[:,:3])-xyz[:,3:5])/xyz[:,5,None]).ravel(),(p[-1]-784)/120,p[-2]/2]
def ray(p,img,z):
 o,r=camera(p);d=np.r_[(np.array(img)-[600,450])/p[-1],1]@r
 return o+d*(z-o[2])/d[2]
p=least_squares(residual,[159,-805,97,23,23,0,786],loss='soft_l1').x
print(p.round(3))
delta=proj(p,xyz[:,:3])-xyz[:,3:5]
print("Median Euclidean error, px",np.median(np.linalg.norm(delta,axis=1)))
print(delta.round(1).tolist())
def pix(a,z=8):
 for q in a:
  x,y,_=ray(p,q,z);print(q,'-> %.1f %.1f'%(x,y))
pix([(453,500),(519,519),(546,492),(594,500),(572,535),(672,542),(678,511),(731,514),(738,551),(840,548),(949,486),(1021,501),(1052,468)])
