"""Three flights systems and the new lift core. Dimensions are in metres."""
from math import pi

import numpy as np
from craft import pipe
from .core import panel,passage,rail,room,shift
from . import mining_plan as p


def wood(l,x,y,run,z,rise):
    """Solid timber panels with a short clear opening beneath the handrail."""
    for v,h in ((y,z),(y+run,z+rise)):
        l.block(x,v,.092,.092,h-.076,h+.945,'graphite')
        l.block(x,v,.109,.109,h+.73,h+.791,'oldbrass')
    n=4
    for i in range(n):
        a,b=i/n,(i+1)/n
        lo=y+run*a
        hi=y+run*b
        l.beam((x,lo,z+rise*a+.37),(x,hi,z+rise*b+.37),.062,'timber',.629)
        l.block(x,lo,.074,.052,z+rise*a+.082,z+rise*a+.748,'walnut')
    for h,w,mat in ((.046,.095,'graphite'),(.712,.089,'walnut'),(.956,.116,'frameblack')):
        l.beam((x,y,z+h),(x,y+run,z+rise+h),w,mat,.078)


def steps(l,x,y,z,w,run,h,count,*,central=False,sides=(-1,1)):
    # count rises but one fewer going. The last riser meets its landing.
    d=run/(count-1)
    r=h/count
    for j in range(count-1):
        t=z+r*(j+1)
        l.block(x,y+d*(j+.5),w,d+.003,t-r-.188,t,'creamfloor')
        l.block(x,y+d*j+.024,w,.061,t-.026,t+.003,'nonslip')
        if central:
            for s in (-1,1):
                l.block(x+s*(w/2-.096),y+d*(j+.5),.174,d+.005,t,t+.012,'granito')
    l.block(x,y+run+.018,w,.058,z+h-r-.206,z+h,'creamfloor')
    for side in sides:
        u=x+side*(w/2-.059)
        if central:
            wood(l,u,y,run,z+r,h-r)
        else:
            rail(l,(u,y,z+r),(u,y+run,z+h),.926,'inox','walnut',light=True)


def main(l,n,z,top):
    # The much wider central flight splits into two returns.
    run=4.495
    h=(top-z)*.5
    mid=z+h
    count=12 if n==1 else 11
    steps(l,0,1.32,z,4.35,run,h,count,central=True)
    l.block(0,7.015,8.83,2.4,mid-.215,mid,'creamfloor')
    for s in (-1,1):
        k=shift(l,3.362*s,5.815,pi)
        steps(k,0,0,mid,2.056,run,h,count,central=True,sides=(s,))
        if n==1:
            l.block(2.285*s,3.569,.173,4.493,z-.05,mid+.094,'sectionwall')
        pipe(l,[(s*4.291,1.39,top+.901),(s*4.291,5.815,mid+1.037),
                (s*4.291,8.,mid+1.037)],.044,'walnut',10)
        wood(l,2.246*s,5.794,.156,mid,0)
    for x in (-3.164,0.,3.164):
        l.block(x,8.102,1.717,.137,mid-.01,mid+.138,'mineplinth')


def end(l,n,z,top,first_end):
    # New #1 on the east, retained #3 on the west. Each begins behind
    # a short section of continuous landing along the main passage.
    cut=p.STAIR_1 if first_end else p.STAIR_3
    x0,y0,x1,y1=cut.bounds
    k=shift(l,(x0+x1)/2,y1,pi)
    width=(x1-x0)/2-.084
    a=(width+.074)*.5
    risers=(12 if n==1 else 11) if n>=1 else 10
    run=p.D['tread']*(risers-1)
    d=y1-y0
    h=(top-z)/2
    steps(k,-a,0,z,width,run,h,risers,sides=(1,))
    k.block(0,(d+run)/2,x1-x0,d-run,z+h-.222,z+h,'creamfloor')
    steps(shift(k,0,run,pi),-a,0,z+h,width,run,h,risers,sides=(1,))
    for s in (-1,1):
        x=s*(width-.042)
        f=z if s<0 else top
        r=h if s<0 else -h
        pipe(k,[(x,0,f+.917),(x,run,z+h+1.),(x,d-.124,z+h+1.)],.034,'galv')
    if n==(-1 if not first_end else 1):
        rail(k,(0,0,z),(width,0,z),.982,light=True)


def low(l):
    # Start at the bottom landing, go south to meet +/-0.000.
    n=p.D['risers'][0]
    run=(n-1)*p.D['tread']
    steps(l,-45.2,-1.08-run,p.SIDE_DOOR,2.03,run,-p.SIDE_DOOR,n,sides=(-1,1))
    l.block(-45.2,-5.61,2.033,2.831,p.SIDE_DOOR-.24,p.SIDE_DOOR,'stone')
    for x in (-46.395,-44.):
        l.block(x,-4.227,.37,6.321,p.SIDE_DOOR-.334,0,'mineplinth')
    panel(l,-46.22,-44.18,-7.20,p.SIDE_DOOR,0,'mineplinth',[(-45.20,1.524,p.SIDE_DOOR,.386)],.37)
    passage(l,-45.2,-7.184,p.SIDE_DOOR,1.524,2.32,.37,'oak')


def lift(l,n,z,t):
    # The visible well is placed between grids 15–16 / D–F, not against
    # the front portico. All added parts carry the design status.
    x=6.6
    for u in (4.852,8.348):
        l.block(u,3.9,.17,2.316,z,t,'sectionwall')
    l.block(x,4.987,3.5,.187,z,t,'sectionwall')
    panel(l,4.785,8.415,2.828,z,t,'minegranite',[(x,1.565,z,z+2.375)],.18)
    for s in (-1,1):
        l.block(x+s*.385,2.801,.758,.062,z,z+2.338,'inox')
        l.block(x+s*.811,2.72,.118,.138,z,z+2.451,'minejoint')
    l.block(x,2.717,1.74,.113,z+2.363,z+2.453,'minejoint')
    l.block(x,2.718,.504,.085,z+2.507,z+2.819,'frameblack')
    l.sign(str(n),x,2.652,z+2.662,.177,'lampgold')
    l.block(x+1.158,2.689,.184,.114,z+.867,z+1.252,'frameblack')
    for a in (1.008,1.137):
        l.block(x+1.158,2.616,.053,.037,z+a,z+a+.053,'lampgold')
    # Service doors beside the well face the rear bay. No invented extra elevator.
    l.block(6.607,6.631,3.586,3.124,z,z+.125,'graphite')


def build(l,n,z,t):
    if n<0:
        with room(l,n,'三号楼梯 · 夹层至首层',refs='MINCAD',
                  evidence='原梯位置与低侧出入口，层高推定') as k:
            end(k,n,z,t,False)
        return
    with room(l,n,'二号主梯 · 木护壁与分流平台',refs='MINCAD / ZMINH-42 / ZMINH-43 / ZMINH-44',
              evidence='保留梯间＋实景扶栏，踏步分配拟合') as k:
        if n<5:
            main(k,n,z,t)
        else:
            rail(k,(-2.279,1.39,z),(2.279,1.39,z),.98,'walnut','graphite')
    with room(l,n,'电梯及井道 · 维修设计',refs='MINCAD / RM2048',
              evidence='15 至 16 轴新增电梯，未核竣工') as k:
        lift(k,n,z,t)
    if n==5:
        return
    with room(l,n,'一号东梯与三号西梯',refs='MINCAD',
              evidence='一号按新增梯段详图，三号踏步拟合') as k:
        if n==1:
            low(k)
        for first_end in (True,False):
            if n<4:
                end(k,n,z,t,first_end)
            else:
                a,b,c,d=(p.STAIR_1 if first_end else p.STAIR_3).bounds
                rail(k,((a+c)/2,d,z),(c,d,z),light=True)
