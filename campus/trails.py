"""Fitted stone flights. Work in station/elevation, trim at switchbacks.

The source lines give no stair count. Interpolate *heights* before stationing
to avoid a varying riser height. Each bed is recessed in the path surface.
"""
from math import atan2, ceil
import numpy as np
import shapely as sh
from shapely.geometry import LineString, Polygon
from layout import ASCENT
from grove import WALKS

def flights(ground):
    for index,path in enumerate([ASCENT,*map(LineString,WALKS[:5])]):
        width=2.86 if index==0 else 3.2
        for a,b in zip(path.coords,list(path.coords)[1:]):
            segment=LineString((a,b))
            if segment.length<7:continue
            # Leave a landing of at least one path width at a change of heading.
            d=np.linspace(1.65,segment.length-1.65,2+int(segment.length/.37))
            xy=sh.get_coordinates(sh.line_interpolate_point(segment,d))
            z=ground(*xy.T)
            if z[0]>z[-1]:
                xy,z=xy[::-1],z[::-1]
            grade=np.diff(z)/np.diff(d)
            on=np.flatnonzero(grade>.122)
            for run in np.split(on,np.flatnonzero(np.diff(on)>3)+1):
                if len(run)<6:continue
                j,k=run[0],run[-1]+1
                # Several short runs on long, uninterrupted inclines.
                cuts=np.rint(np.linspace(j,k,1+ceil((z[k]-z[j])/2.02))).astype(int)
                for start,end in zip(cuts,cuts[1:]):
                    i=start+(1 if start!=j else 0)
                    h=end-(1 if end!=k else 0)
                    if h<=i:continue
                    rise=z[h]-z[i]
                    n=ceil(rise/.153)
                    if n<3:continue
                    height=rise/n
                    locks=np.linspace(z[i],z[h],n+1)
                    s=np.interp(locks,z[i:h+1],d[i:h+1])
                    p=xy[i]
                    u=(xy[h]-p)/(d[h]-d[i])
                    v=np.array([-u[1],u[0]])
                    t=p+(s[:,None]-s[0])*u
                    angle=atan2(u[1],u[0])
                    r=v*(width*.5-.035)
                    # Slight overlap of the vertical sides into the bank.
                    bed=Polygon([p-r,t[-1]-r,t[-1]+r,p+r])
                    yield index,bed,width,t,angle,v,locks[:-1]+height/2+.041


def draw(m,data,garden):
    for index,bed,width,t,angle,v,heights in data:
        if bool(index)!=garden:continue
        for j,(p,q,z) in enumerate(zip(t,t[1:],heights)):
            x,y=(q+p)*.5
            d=np.linalg.norm(q-p)
            material='paver' if garden else ('pewter' if j==0 else 'base')
            m.block(x,y,d+.016,width,z-.8,z,material,angle)
            # A separate, slightly projecting nosing and paired stone ends.
            m.block(*p,.084,width-.19,z-.062,z+.003,'stone',angle)
            for sign in (-1,1):
                mx,my=(q+p)*.5+v*(width*.5-.047)*sign
                m.block(mx,my,d+.006,.165,z-.71,z+.117,'base' if garden else 'pewter',angle)
