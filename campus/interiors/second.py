"""Second Teaching Building. Only room 101 and the teaching function have a source."""
from .core import room,from_world,ceiling_grid
from .classroom import suite,wall_to
from .school_shell import foundation,shell
from .college_plan import SECOND as PLAN
from .third import study_group

REFS='LNCLASS / LN2CLASS'
CAP=15.796


def build(m,e,l):
    poly=from_world(l,e.shape).simplify(.15,preserve_topology=True)
    foundation(l,poly,PLAN,CAP)
    for k in range(4):
        n=k+1
        z,t=shell(l,poly,PLAN,k,CAP)
        with room(l,n,'中央通道、门厅与侧翼',evidence='地图轮廓与功能推定') as r:
            for x in (-31.281,-26.728,-13.512,.071,13.512,26.728,31.281):
                wall_to(r,(x,1.803),(x,9.078),z,t+.039)
            for x in (-21.761,-6.279,7.906,22.434):
                wall_to(r,(x,-9.817),(x,-1.513),z,t+.039)
            for y in (-1.254,1.432):
                r.block(.342,y,98.991,.079,z+.003,z+.008,'base')
            # Actual steps and glazed entry are part of the exterior ring.
            for s in [-1,1]:
                for y in (-8.18,-5.574,-2.968):
                    x=.833+5.976*s
                    r.block(x,y,.47,2.341,z,z+.388,'base')
                    r.block(x,y,.561,2.413,z+.381,z+.473,'paleoak')
        with room(l,n,'中央走廊与两翼顶面',ceiling=True) as r:
            ceiling_grid(r,.343,.138,t-.082,99.937,3.048,size=1.102)
            ceiling_grid(r,.841,-7.207,t-.083,12.199,11.187,size=1.244)
        north=[(-49.825,-31.281),(-26.728,-13.512),(-13.512,.071),(.071,13.512),
               (13.512,26.728),(31.281,50.41)]
        south=[(-37.697,-21.761),(-21.761,-6.279),(7.906,22.434),(22.434,36.833)]
        for j,(x0,x1) in enumerate(north):
            if (j in (1,4) and n in (2,3)) or n==4 and j in (0,5):
                study_group(l,n,z,t,x0,x1,1.803,9.08,2)
            else:suite(l,n,z,t,x0,x1,1.803,9.08,'chalk' if n%2 else 'modern',
                       '北侧教室 '+str(j+1)+' · 推定',REFS,flip=j%2==1)
        for j,(x0,x1) in enumerate(south):
            known=n==1 and j==1
            if n==4 and j in (1,2):
                study_group(l,n,z,t,x0,x1,-1.513,-9.774,2)
            else:
                suite(l,n,z,t,x0,x1,-1.513,-9.774,'101' if known else 'chalk' if n<3 else 'modern',
                      '101 教室 · 位置推定' if known else '南侧教室 '+str(j+1)+' · 推定',
                      REFS,flip=j in (0,2),label='101' if known else '')
