"""Photo-based aisle allocation. Only totals, chair colours and pan sizes are documented."""
from math import pi
import numpy as np
from .arena_parts import row
from .core import rail,room,shift
from .arena_plan import GROUND,TOP,SEATS

# Colour, side sectors, end sectors, first riser coordinates, row pitch and elevation.
# The foldable red and blue rows store under / behind the fixed ranks.
SIDES={
    'bleacher':(14,20,24,20,14),
    'amber':(14,17,18,18,18,17,14),
    'teal':(19,20,22,27,22,20,19),
    'upper':(18,10,8,22,8,10,18)}
ENDS={'bleacher':(12,12,12,12),'amber':(11,12,13,11,13,12,11)}
# storey, rows, longitudinal & end setbacks, initial deck, tread, rise
RANKS={'bleacher':(1,9,12.20,26.90,.515,.896,.390),
       'amber':(2,7,21.23,35.86,4.025,.88,.405),
       'teal':(3,4,31.12,None,9.868,.854,.39),
       'upper':(3,9,34.86,None,11.631,.895,.394)}
UPPER=11.438
AISLE=1.254


def broad(key,sgn,side,j):
    return key=='amber' and sgn==-1 and side and j==3


def split(key,sgn,side):
    sectors=SIDES[key] if side else ENDS[key]
    spans=[n*(.55 if broad(key,sgn,side,j) else .5) for j,n in enumerate(sectors)]
    half=(sum(spans)+(len(sectors)-1)*AISLE)/2
    u=-half
    result=[]
    for i,(length,n) in enumerate(zip(spans,sectors)):
        result.append((u+length/2,length,n))
        u+=length+AISLE
    return half,result


def units(key):
    level,rows,x,y,z,step,h=RANKS[key]
    for side in ((True,False) if y else (True,)):
        for sign in (-1,1):
            half,sections=split(key,sign,side)
            frame=(sign*x,0,-sign*pi/2) if side else (0,y*sign,0 if sign>0 else pi)
            yield frame,half,sections,side,sign


def bank(l,key,stow):
    level,rows,x,y,z,step,h=RANKS[key]
    fixed=not stow
    l.m.props.update(seat_type='fixed' if fixed else 'movable',folds=stow)
    for frame,half,sections,side,sign in units(key):
        q=shift(l,*frame)
        for j in range(rows):
            v=(j+.5)*step
            t=z+j*h
            k='gymapron' if fixed else 'midnight'
            q.block(0,v,2*half,step+.001,t-(h+.201 if fixed else .127),t,k)
            if stow:
                for u in np.arange(-half+.51,half,2.41):
                    q.block(u,v+.168,.057,.141,GROUND if level==1 else UPPER+.02,t-.077,'midnight')
                q.block(0,v-.36,2*half,.157,t-.208,t-.024,'charcoal')
            for i,(u,length,count) in enumerate(sections):
                a=u+length/2+AISLE/2
                # Shorten a rear bank by the access landing. Do not interpret
                # this inferred gap as a surveyed seating or evacuation plan.
                if key=='upper' and sign<0 and i==2 and j>=rows-3:
                    u-=1.25
                    count-=5
                if key=='amber' and not side and sign==1 and i==0 and j==rows-1:
                    u+=.25
                    count-=1
                vip=broad(key,sign,side,i)
                col='midnight' if vip and j>=2 else key
                row(q,u,v,t,count,col,wide=vip)
                if i+1==len(sections):continue
                if j:
                    q.block(a,j*step-step/4,AISLE,step/2,t-h,t-h/2,'arenaedge')
                q.block(a,v,AISLE,step,t-.039,t+.005,'gymapron')
                q.block(a,v-.36,AISLE,.037,t+.005,t+.011,'nonslip')
                if j==0 and fixed:
                    q.block(a,-.264,AISLE,.538,t-.368,t-h/2,'arenaedge')
        extent=rows*step
        for edge in (-half,half):
            rail(q,(edge,.052,z),(edge,extent,z+(rows-1)*h),.981,finish='charcoal',key='midnight',light=True)
            if stow:
                for j in range(rows):
                    q.block(edge,(j+.5)*step,.075,step-.031,GROUND if level==1 else UPPER+.022,
                            z+j*h-.114,'midnight')
        if fixed:
            for i,(u,length,count) in enumerate(sections):
                rail(q,(u-length/2,.018,z),(u+length/2,.018,z),.824,finish='charcoal',
                     key='charcoal',light=True,pitch=1.82)
            # The fixed deck is open underneath, with a rear edge beam and posts.
            for u in np.linspace(-half+.48,half-.48,9):
                q.block(u,extent-.59,.361,.392,GROUND if level==2 else TOP,z+(rows-2)*h,'white')
                q.beam((u,0,z-.537),(u,extent,z+(rows-1)*h-.418),.331,'arenaedge',.438)
        else:
            # Deep rack retained in training views when the chair bank is stowed.
            pad=GROUND if level==1 else UPPER+.018
            with room(q,level,'活动看台后架',refs='GXOPEN-10 / GXSINA-04') as back:
                back.block(0,extent+.247,half*2,.447,pad,z+(rows-1)*h-.067,'midnight')
                for j in range(rows):
                    t=z+j*h
                    back.block(0,extent+.019,half*2,.063,t-.187,t-.096,'pewter')
                for u in np.arange(-half,half,4.55):
                    back.block(u,extent+.01,.117,.192,pad,z+(rows-1)*h-.04,'charcoal')


def assemble(l):
    counts={'movable':0,'fixed':0}
    for key,title in [('bleacher','红色伸缩看台'),('amber','黄色固定看台与深色中区'),
                      ('teal','绿色固定看台'),('upper','蓝色伸缩看台')]:
        with room(l,RANKS[key][0],title,refs='GXOPEN / GYM-SEAT / GXSINA-01 / GXSINA-03 / GXOPEN-10',
                  evidence='开馆数量、后勤座椅尺寸与照片分区',
                  notes='按开馆口径示意活动和固定座位总数，实际排号、分区座数、座椅状态和通道位置待核。') as b:
            bank(b,key,key in ('bleacher','upper'))
            counts[b.m.props['seat_type']]+=b.m.props['seat_count']
    assert all(n==SEATS[k] for k,n in counts.items()),counts
