"""Two independent approximations to the sports hall forecourt.

Observations are in study crops of xxp4-04 and xxp3-03 (see xiaoxiang/data/
references.csv). The 2400 x 1599 photos retain camera metadata. Use reported
yaw, pitch and height above takeoff only to initialise the fits. The roof
heights and landing heights are approximate. Do not use as a site survey.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from interiors import arena_plan as p


def annex(x,y,z):
    return (*p.swing(x+p.U,y+p.V),z)


def basis(params):
    x,y,z,a,b,roll,f=params
    a,b,r=np.deg2rad([a,b,roll])
    right=np.array([np.cos(a),-np.sin(a),0])
    look=np.array([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),-np.sin(b)])
    down=np.cross(look,right)
    return np.array([x,y,z]),np.array([np.cos(r)*right-np.sin(r)*down,
                                    np.sin(r)*right+np.cos(r)*down,look])


class Photograph:
    def __init__(self,box,initial,controls):
        x0,y0,w,u=box
        self.ratio=u/w
        self.center=(np.array([1200.,799.5])-[x0,y0])*self.ratio
        xyz,pixels=map(np.array,zip(*controls))
        def residual(q):
            return np.r_[(self.project(xyz,q)-pixels).ravel(),q[-2]*3,(q[-1]-1540)/48]
        result=least_squares(residual,initial,x_scale='jac',loss='soft_l1',f_scale=3.5)
        assert result.success
        self.q=result.x
        self.errors=self.project(xyz)-pixels

    def project(self,points,q=None):
        if q is None:q=self.q
        cam,r=basis(q)
        uv=(np.asarray(points)-cam)@r.T
        return self.center+q[-1]*self.ratio*uv[...,:2]/uv[...,2,None]

    def locate(self,x,y,z=0):
        cam,r=basis(self.q)
        vec=np.r_[(np.array([x,y])-self.center)/self.ratio,self.q[-1]]@r
        return cam+vec*(z-cam[2])/vec[2]


def solve():
    sw=(-46.9,-63.4,27.06)
    se=(46.9,-63.4,27.06)
    a=annex(-21.4,-27.205,21.185)
    b=annex(17.4,-27.205,21.185)
    c=annex(-21.4,p.DEPTH,23.523)
    d=annex(17.4,p.DEPTH,23.523)
    f=annex(-24.4,-p.DEPTH,0)
    u=(-52.9,-23.4,.18)
    v=(-48.9,-23.4,.18)
    t=(22.25,-60.9,p.TOP)
    return (
        Photograph((60,815,2272,1264),[-77,-155,42.7,24,2.3,0,1550],[
            (sw,(514,116)),(se,(1186,61)),
            (a,(84,99)),(b,(311,77)),(c,(47,56)),(d,(218,41)),
            (f,(75,246)),
            (v,(445,248)),(t,(1031,225)),
            ((22.25,-75.3,.18),(1134,330)),((47.35,-75.3,.18),(1274,296)),
            ((-48.9,-9,p.TOP),(433,181)),
            (annex(-24.4,-p.DEPTH,p.TOP),(73,204))
        ]),
        Photograph((120,679,2150,1282),[-123,-123,30.3,42.6,0,0,1550],[
            (sw,(957,84)),(se,(1271,70)),
            (b,(391,132)),(a,(174,149)),
            (f,(219,319)),
            (u,(663,286)),
            (annex(-24.4,-p.DEPTH,p.TOP),(214,269)),(t,(1198,206))
        ]))


def triangulate(a,b,pa,pb):
    def error(pt):
        return np.r_[a.project(pt)-pa,b.project(pt)-pb]
    result=least_squares(error,a.locate(*pa,8))
    assert result.success
    return result.x


if __name__=='__main__':
    front,side=solve()
    # Print residuals on the original images, not at the crop display scale.
    for photo in (front,side):
        err=np.linalg.norm(photo.errors,axis=1)/photo.ratio
        print('controls, median/max px',len(err),np.round([np.median(err),max(err)],1))
    for label,pa,pb in [
        ('lobby W',(69,135),(201,187)), ('lobby E',(370,103),(445,156)),
        ('screen SW',(519,259),(919,234)), ('screen SE',(1022,190),(1175,179)),
        ('screen high W',(528,165),(953,137)), ('screen high E',(1044,114),(1202,110)),
        ('wall W',(430,331),(889,305)), ('wall E',(533,318),(951,288)),
        ('wall ground',(431,391),(889,367))]:
        print(label,triangulate(front,side,pa,pb).round(1))
    # The last control is outside the crop. Its height error is a reminder
    # that this is evidence for proportions only. Fit raised planters on z=0.
    for a,b in [((187,364),(331,342)),((184,313),(325,290)),((182,272),(331,249))]:
        print('garden',*(front.locate(*q)[:2].round(1) for q in (a,b)))
