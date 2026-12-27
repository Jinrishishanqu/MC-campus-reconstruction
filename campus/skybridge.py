"""Qingshui Road footbridge. Metered centreline shared by the profile tool.

LN1-02 and the edge of NIGHT-08 show the barrel roof, piers and railings.
End heights and flight divisions are fitted, they are not design documents.
"""
from math import atan2,cos,sin,pi,ceil
import numpy as np
from scipy.interpolate import CubicSpline
from shapely.geometry import LineString
from layout import SPAN

CONTROL=[(-521.4,246.2),*SPAN.coords,(-473,302.5)]
XY=np.asarray(CONTROL)
S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(XY,axis=0),axis=1))]
PATH=LineString(CONTROL)
START,END,L=S[1],S[-2],S[-1]
STATION=CubicSpline(S,XY,bc_type='natural',axis=0)
TRACE=np.unique(np.r_[np.arange(0,L,1.),S])
PLAN=LineString(STATION(TRACE))
HALF=2.314
BOTTOM=(.235,.151)
LANDING=5.557
CROWN=.611
RISERS=33


def centre(d):
    return tuple(STATION(d))


def p(d,w,z):
    x,y=centre(d)
    u,v=STATION(d,1)
    a=atan2(v,u)
    return x-sin(a)*w,y+cos(a)*w,z


def profile(d,smooth=False):
    if START<=d<=END:
        f=(d-START)/(END-START)
        return LANDING+CROWN*4*f*(1-f)
    if d<START:frac,b=d/START,BOTTOM[0]
    else:frac,b=(L-d)/(L-END),BOTTOM[1]
    if smooth:
        return b+(LANDING-b)*frac
    # Three flights separated by flat landings.
    j=min(2,int(frac*3))
    step=min(11,int((frac*3-j)/.793*11)+1)
    return b+(LANDING-b)*(step+j*11)/RISERS


def draw(ground):
    from geometry import Mesh
    from buildings import Local
    from fixtures import lathe
    from craft import pipe
    def batch(title):
        return Mesh('17 | 校区间通道','清水路 · '+title,role='detail',campus='LINK',
            skybridge=True,basis='地图桥线与多视角照片',refs='way/382796826 / LN1-02 / LN1-04 / NIGHT-08 / MAP',
            notes='主桥沿地图折点拟合，两端接校园路网。桥高、跨距分配、梯级、雨棚板分段及端部形式依照片推测。')

    def board(m,d0,d1,l,r,b0,b1,t0,t1,base,top=None):
        pts=[p(d,w,h) for a,c in [(b0,b1),(t0,t1)] for d,w,h in
             ((d0,l,a),(d1,l,c),(d1,r,c),(d0,r,a))]
        m.add(pts,[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],base)
        m.face(pts[4:],top or base)

    m=batch('过街天桥 · 主梁、梯道与支座')
    l=Local(m,0,0,0)
    for side in (0,1):
        def offset(f):return f*START if not side else L-f*(L-END)
        z=BOTTOM[side]
        for k in range(RISERS):
            j,r=divmod(k,11)
            u=(j+.793*r/11)/3
            v=(j+.793*(r+1)/11)/3 if r<10 else (j+1)/3
            d0,d1=sorted([offset(u),offset(v)])
            top=z+(LANDING-z)*(k+1)/RISERS
            board(m,d0,d1,-HALF,HALF,top-.357,top-.357,top,top,'base','stone')
            a,b=sorted([offset(u),offset(u)+(.048 if not side else -.048)])
            board(m,a,b,-HALF+.14,HALF-.14,top-.059,top-.059,top+.007,top+.007,'metal')
        d0,d1=(-1.16,0) if not side else (L,L+1.439)
        board(m,d0,d1,-HALF-.172,HALF+.172,z-.891,z-.89,z+.014,z+.014,'base','paver')
    for d0,d1 in zip(np.linspace(START,END,43),np.linspace(START,END,43)[1:]):
        u,v=profile(d0),profile(d1)
        board(m,d0,d1,-HALF,HALF,u-.222,v-.222,u,v,'pewter','paver')
        board(m,d0,d0+.018,-HALF,HALF,u-.071,u-.071,u+.003,u+.003,'base')
    grid=np.r_[np.linspace(0,START,13),np.linspace(START,END,27)[1:],np.linspace(END,L,13)[1:]]
    for k,(d,e) in enumerate(zip(grid,grid[1:])):
        z,q=profile(d,True),profile(e,True)
        for sign in (-1,1):
            y=sign*(HALF-.369)
            m.beam(p(d,y,z-.521),p(e,y,q-.521),.269,'base',.542)
            for h in (.759,.336):
                m.beam(p(d,y,z-h),p(e,y,q-h),.469,'galv',.079)
            edge=sign*HALF
            m.beam(p(d,edge,z-.057),p(e,edge,q-.057),.186,'pewter',.603)
            m.beam(p(d,edge,z+.236),p(e,edge,q+.236),.186,'coping',.079)
        if k%2==0:m.beam(p(d,-HALF,z-.418),p(d,HALF,z-.418),.307,'pewter',.302)
    for d in (START/3,START*.67,START+.619,END-.619,END+(L-END)/3,END+(L-END)*.667):
        x,y=centre(d)
        v=ground(x,y)
        z=profile(d,True)-.85
        if z<v+.3:continue
        lathe(l,x,y,[(v-.95,.664),(v+.23,.665),(v+.42,.519),(z-.408,.488),(z,.794)],'concrete',16)
        m.beam(p(d,-1.964,z-.087),p(d,1.964,z-.087),1.26,'coping',.341)
        for sign in (-1,1):
            m.beam((x,y,z-.69),p(d,sign*1.66,z-.106),.467,'pewter')
    m.finish()

    m=batch('天桥 · 弧形雨棚与金属肋')
    l=Local(m,0,0,0)
    def roof(d,w):
        return p(d,w,profile(d,True)+3.32-.566*(w/2.66)**2)
    tt=np.linspace(-2.678,2.678,13)
    for j,d in enumerate(grid):
        pipe(l,[roof(d,w) for w in tt],.056,'galv',7)
        if j==len(grid)-1:continue
        e=grid[j+1]
        for k,w in enumerate(tt):
            if k%2==0:m.beam(roof(d,w),roof(e,w),.087,'pewter',.079)
            if k==len(tt)-1:continue
            u=tt[k+1]
            # Alternating sheet panels allow light through the ridge.
            key='sheetglass' if (j//3)%5 in (1,3) or k in (0,11) else 'retainer'
            m.face([roof(d,w),roof(e,w),roof(e,u),roof(d,u)],key)
        for side in (-1,1):
            w=side*(HALF-.078)
            m.beam(roof(d,2.664*side),roof(e,2.664*side),.137,'metal',.174)
            if not j%2:
                pipe(l,[p(d,w,profile(d,True)-.127),roof(d,w)],.066,'galv')
                m.beam(p(d,w,profile(d,True)+2.322),roof(d,w*.677),.064,'pewter')
                if not j%4:
                    m.beam(p(d,-.46,profile(d,True)+3.155),p(d,.46,profile(d,True)+3.155),.208,'lamp',.114)
    m.finish()

    m=batch('天桥 · 竖杆栏片、脚护板与连续扶手')
    l=Local(m,0,0,0)
    for sign in (-1,1):
        w=sign*(HALF-.225)
        for h in (.406,.926,1.261):
            pipe(l,[p(d,w,profile(d,True)+h) for d in grid],.041 if h>1 else .025,'chrome',8)
        for j,d in enumerate(grid):
            z=profile(d,True)
            m.beam(p(d,w,z-.078),p(d,w,z+1.243),.081,'metal')
            if j<len(grid)-1:
                for e in np.linspace(d,grid[j+1],9,endpoint=False)[1:]:
                    z=profile(e,True)
                    m.beam(p(e,w,z+.363),p(e,w,z+1.257),.029,'pewter')
    m.finish()
