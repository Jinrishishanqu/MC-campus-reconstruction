"""Main block and rear wing of the former arts and law building.

The archive and campus photograph identify the use, entrance facade and
event rooms. Their allocation to bays and the rear wing remains a fit.
"""
from math import pi

from .core import room,from_world,ceiling_grid,panel,passage,shift
from .classroom import suite,wall_to
from .school_shell import foundation,shell
from .college_plan import FIRST as PLAN
from .third import study_group

CAP=15.194
FRONT='LN2-04 / TOUR / BUS-2'
REAR={
    1:('123','M1A-02 / M1I-01 / M1I-05'),
    2:('221','M1ALT-01'),
    3:('329','M1REPORT-01'),
}
SIDES={
    (2,0):('210','M1L-01 / M1S-01 / M1S-02'),
    (2,3):('230','M1NEWS-01 / M1NEWS2-01'),
    (2,4):('234','CLSY-01'),
    (3,1):('301','M1R-04'),
}


def gallery(l,n,z,t):
    with room(l,n,'中轴门厅与前后栋连廊',refs=FRONT,evidence='北入口见照片，横廊、后栋和楼梯位置推定') as r:
        for x,y in [(-48.184,16.603),(-34.58,16.603),(-21.019,16.603),(-7.436,16.603),
                    (5.682,17.172),(19.432,17.172),(33.205,17.172),(46.941,17.172)]:
            wall_to(r,(x,9.62),(x,y),z,t)
        for x in [-36.062,-31.866,-19.087,-6.399,5.204,18.53,31.866,36.062]:
            wall_to(r,(x,-1.198 if x<0 else -.428),(x,6.328),z,t)
        for x in (-6.81,5.11):
            r.block(x,11.598,.446,.427,z,t,'brickblue')
            for b in [1.823,4.564]:r.block(x*.62,b,.447,.457,z,t,'brickblue')
        for y in (6.612,9.362):r.block(-.097,y,103.311,.084,z+.001,z+.006,'slate')
        for x in [-2.432,2.337]:
            r.block(x,9.918,.077,19.378,z+.001,z+.006,'slate')
        for y in (12.351,15.515):
            for x in [-5.728,4.404]:
                r.block(x,y,.596,2.507,z,z+.306,'base')
                r.block(x,y,.649,2.603,z+.302,z+.456,'oak')
        for x in [-1.144,4.346]:
            r.block(x,-11.267,.056,12.966,z+.001,z+.005,'slate')
        if n>1:
            r.block(-.654,18.748,7.571,.471,z,z+.42,'oak')
            r.block(-.654,18.71,7.702,.613,z+.406,z+.483,'paleoak')
    with room(l,n,'门厅、主廊和后栋前室灯具',ceiling=True) as r:
        ceiling_grid(r,0,7.993,t-.066,102.351,3.066,size=1.026)
        ceiling_grid(r,-.739,14.603,t-.068,11.933,9.653,size=1.182)
        ceiling_grid(r,.124,2.776,t-.076,9.121,6.703,size=1.101)
        ceiling_grid(r,1.584,-9.656,t-.063,5.976,17.904,size=1.144)
        ceiling_grid(r,.823,-19.392,t-.043,31.14,1.661,size=.822)


def main_rooms(l,n,z,t):
    west=[-48.184,-34.58,-21.019,-7.436]
    east=[5.682,19.432,33.205,46.941]
    north=list(zip(west,west[1:]))+list(zip(east,east[1:]))
    for j,(x0,x1) in enumerate(north):
        limits=x0,x1,9.62,16.603 if j<3 else 17.172
        if (n,j) in SIDES:
            label,refs=SIDES[n,j]
            suite(l,n,z,t,*limits,label,label+(' 教室' if label=='234' else ' 会议室'),
                  refs,label=label,direct=True)
        elif n==1 and j not in (0,5):
            suite(l,n,z,t,*limits,'chalk','教学空间 · 推定',FRONT,flip=j%2==0)
        else:study_group(l,n,z,t,*limits,2)
    south=[(-52.493,-36.062),(-31.866,-19.087),(-19.087,-6.399),
           (5.204,18.53),(18.53,31.866),(36.062,52.198)]
    for j,(x0,x1) in enumerate(south):
        limits=x0,x1,6.328,(-1.206 if j<3 else -.414)
        if j not in (0,5) and n in (3,4):
            study_group(l,n,z,t,*limits,2)
        else:
            suite(l,n,z,t,*limits,'chalk' if n%2 else 'modern','南侧教室 · 推定',FRONT,flip=j in (1,3,5))


def rear(l,n,z,t):
    with room(l,n,'后栋前室与侧通道',refs=FRONT,evidence='折形连接体见地图，后栋内部按可用空间拟合') as r:
        wall_to(r,(9.157,-34.317),(9.157,-20.498),z,t+.041)
        if n==1:
            # A return corridor behind the screen gives the photographed
            # pair of doors a usable landing on the other side.
            p=shift(r,-12.753,-27.303,pi/2)
            doors=[(x,1.373,z,z+2.378) for x in [-5.377,5.377]]
            panel(p,-6.987,6.813,0,z,t+.051,'plantfibre',doors)
            for x,w,b,h in doors:passage(p,x,0,b,w,h-b,leaf='walnut',opened=False)
        else:wall_to(r,(-14.776,-34.317),(-14.776,-20.498),z,t+.044)
    if n in REAR:
        kind,refs=REAR[n]
        suite(l,n,z,t,-12.753 if n==1 else -14.776,9.157,-20.498,-34.277,
              kind,kind+' 报告厅 · 后栋位置推定',refs,flip=True,label=kind,direct=True)
    else:study_group(l,n,z,t,-14.776,9.157,-20.498,-34.277,3)


def build(m,e,l):
    poly=from_world(l,e.shape).simplify(.141,preserve_topology=True)
    foundation(l,poly,PLAN,CAP)
    for k in range(4):
        n=k+1
        z,t=shell(l,poly,PLAN,k,CAP)
        gallery(l,n,z,t)
        main_rooms(l,n,z,t)
        rear(l,n,z,t)
