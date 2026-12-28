"""Reusable court fittings. Local +Y points from the post toward the play."""
from math import cos,sin,tau
import numpy as np
from craft import pipe
from fixtures import LIBRARY,lathe
from geometry import PALETTE

PALETTE.update(netpost='17685f',sportsblue='296d98',apron='689e83',acrylic='436664',
               keypaint='ce756f',steelring='df5528',nets='b8beb4',ballmesh='324943',
               tarcourt='575e62',tennisbank='4c8064',volbase='b9b2a1',netshade='209075')


def hoop(l,kind):
    # Origin is at the end line. Two back-to-back posts can share a narrow
    # space without the feet reaching into the next court.
    key='netpost' if kind==0 else 'shade'
    if kind==0:
        l.block(0,-.40,.79,.59,.0,.22,key)
        l.block(0,-.38,.37,.38,.21,2.72,key)
        l.block(0,-.37,.465,.42,.16,1.83,'netshade')
        for s in (-1,1):
            u=.115*s
            l.beam((u,-.36,2.69),(u,1.136,3.19),.11,key)
            l.beam((u,-.34,1.88),(u,.553,3.008),.072,key)
            l.beam((u,.38,2.94),(.61*s,1.14,3.72),.058,key)
    else:
        l.block(0,-1.69,1.28,2.14,0,.59,key)
        for s in (-1,1):
            l.beam((s*.37,-1.33,.5),(s*.29,-1.95,2.99),.165,key)
            l.beam((s*.29,-1.95,2.99),(s*.27,1.13,3.2),.139,key)
            l.beam((s*.37,-1.47,1.58),(s*.28,-.41,3.12),.13,key)
        l.beam((0,-1.49,.36),(0,-1.9,3.08),.387,'ink')
        l.block(0,1.09,.58,.14,4.09,4.44,'lineblack')
    l.block(0,1.163,1.80,.047,2.903,3.952,'sheetglass' if kind==2 else 'glass')
    for w,h,x0,z0 in [(1.8,1.05,0,2.9),(.59,.45,0,3.045)]:
        for s in (-1,1):
            l.block(x0+s*w*.5,1.195,.037,.023,z0,z0+h,'white')
        for z in (z0,z0+h):l.block(x0,1.195,w,.026,z-.017,z+.017,'white')
    l.block(0,1.206,1.83,.09,2.86,2.937,key)
    l.block(0,1.266,.17,.15,3.002,3.056,'steelring')
    def rim(r,z,a):return (r*cos(a),1.575+r*sin(a),z)
    pipe(l,[rim(.229,3.043,a) for a in np.linspace(0,tau,33)],.011,'steelring',6)
    for i in range(12):
        a=tau*i/12
        for s in (-1,1):
            l.beam(rim(.222,3.035,a),rim(.159,2.677,a+s*.50),.006,'white')
    for z,r in [(2.864,.191),(2.681,.159)]:
        for a in np.arange(12)*tau/12:l.beam(rim(r,z,a),rim(r,z,a+tau/12),.006,'white')


def net(l,kind):
    # Width, post and centre heights, nominal mesh depth and strand pitch.
    w,h,mid,depth,dx=[(12.76,1.07,.914,.905,.162),(10.2,2.36,2.32,1,.18),
                      (6.1,1.55,1.524,.76,.137)][kind]
    key='netpost' if kind!=2 else 'lemon'
    for s in (-1,1):
        x=w*s/2
        lathe(l,x,0,[(0,.104),(.12,.104),(.15,.046),(h+.07,.046)],key)
        if kind==2:
            l.block(x,-.226,.38,.515,0,.182,key)
            l.beam((x,-.429,.116),(x,0,.79),.033,key)
        else:
            l.block(x,.072,.072,.057,h-.35,h-.17,'chrome')
            l.beam((x,.088,h-.25),(x+.136,.088,h-.31),.019,'chrome')
        if kind==1:l.block(s*4.5,0,.026,.024,h-.98,h+.65,'steelring')
    def pt(x,d=0):return (x,0,mid+(h-mid)*(2*x/w)**2-d)
    for x in np.linspace(-w*.5,w*.5,round(w/dx)+1):
        l.beam(pt(x),pt(x,depth),.012,'ballmesh')
    for j in range(7):
        for x in np.linspace(-w*.5,w*.5,13)[:-1]:
            l.beam(pt(x,j*depth/6),pt(x+w/12,j*depth/6),.026 if j==0 else .011,
                   'white' if j==0 else 'ballmesh',.054 if j==0 else .012)
    if not kind:l.block(0,0,.047,.037,0,.914,'white')


def panel(l,height):
    # Three-metre frame. The outer rectangle and wires use separate sections.
    l.block(0,0,.077,.077,0,height+.11,'netpost')
    l.block(0,0,.11,.107,height+.085,height+.137,'netshade')
    for z in [.12,height/2,height]:l.block(1.5,0,3,.057,z-.025,z+.025,'netpost')
    for i in range(1,14):l.block(3*i/14,0,.008,.008,.12,height,'ballmesh')
    for j in range(1,int(height/.21)):l.block(1.5,0,3,.008,.12+j*.21,.13+j*.21,'ballmesh')


def shelter(l,k):
    for x in (-1.79,-.62,.62,1.79):
        l.block(x,0,.064,.065,.0,2.21,'netpost')
        l.block(x,-.329,.06,.06,.0,.42,'netpost')
        l.beam((x,-.46,.399),(x,.17,.44),.059,'netpost')
        l.beam((x,0,1.65),(x,-.745,2.17),.056,'netpost')
    for y in (-.355,-.192,-.029):l.block(0,y,3.81,.151,.41,.468,'wood')
    for z in [.632,.821]:l.block(0,.04,3.81,.054,z,z+.152,'wood')
    for j in range(10):
        a=-1.06+j*.21;b=a+.21
        l.beam((0,a-.224,2.39-.23*a*a),(0,b-.224,2.39-.23*b*b),4.29,'ivory',.061)
    for x in (-2.03,2.03):
        pipe(l,[(x,a-.224,2.34-.23*a*a) for a in np.linspace(-1.06,1.04,13)],.041,'netpost')


def flood(l,h):
    lathe(l,0,0,[(0,.4),(.32,.4),(.39,.27),(1,.27),(1.1,.198),(h,.112)],'metal')
    for i in range(6):
        a=tau*i/6
        lathe(l,.31*cos(a),.31*sin(a),[(.313,.033),(.41,.033)],'pewter',6)
    n=5 if h>12 else 3
    for j in range(3 if h>12 else 1):
        z=h-.48*j
        l.block(0,0,n*.55,.17,z-.06,z+.06,'dark')
        for i in range(n):
            u=.54*(i-(n-1)/2)
            l.beam((u,.09,z-.24),(u,.375,z+.12),.46,'charcoal',.227)
            l.beam((u,.207,z-.30),(u,.485,z+.046),.427,'lit',.033)


def goal(l,mini):
    w,h,d,t=(3.,2.,1.24,.08) if mini else (7.32,2.44,1.85,.113)
    for side in (-1,1):
        x=(w+t)*.5*side
        l.block(x,0,t,t,0,h,'white')
        l.block(x,-d/2,t,d,0,t,'white')
        l.beam((x,0,h),(x,-d*.51,h),.062,'white')
        l.beam((x,-d*.51,h),(x,-d,.06),.065,'white')
        for z in np.arange(.15,h,.18):
            l.beam((x,0,z),(x,-d+.49*d*z/h,z),.011,'nets')
        for a in np.linspace(.13,.92,7):
            l.beam((x,-a*d,.05),(x,-.51*d*a,h),.011,'nets')
    l.block(0,0,w+2*t,t,h,h+t,'white')
    l.block(0,-d,w+t,.062,.014,.08,'white')
    l.block(0,-.51*d,w+t,.048,h-.028,h+.035,'white')
    for z in np.arange(.16,h,.18):l.block(0,-d+.49*d*z/h,w,.012,z-.007,z+.007,'nets')
    for x in np.linspace(-w/2,w/2,int(w/.151)):
        l.beam((x,-d,.065),(x,-.51*d,h),.015,'nets')
        l.beam((x,-.51*d,h),(x,0,h),.015,'nets')


LIBRARY.update(hoop=('篮架和篮网',hoop),net=('球网与立柱',net),courtframe=('场边围网',panel),
               courtshelter=('遮雨棚和长椅',shelter),mast=('高杆照明',flood),goal=('球门及挂网',goal))
