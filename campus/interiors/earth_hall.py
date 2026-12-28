"""127. 180 is the published capacity, the ten rows are a reconstruction."""
import numpy as np
from math import pi
from geometry import ring
from .core import item,panel,passage,room,shift,solid,pipe
from .earth_furnish import armchair,rostrum
from .earth_parts import curtain,stone
from . import earth_plan as p
from .museum_levels import wall

REF='GREG / G127 / G127-01 / G127-03 / GCHAIR / G127X5-01 / XDCAD / JJWP1107-01'
H=p.P['centre_height']
PITCH=1.054


def platform(l):
    # Unit +Y faces the lobby (east). Stage screens face the audience.
    z=p.MID
    l.block(0,1.586,13.85,3.124,z,z+.315,'walnut')
    l.block(0,1.594,13.88,3.136,z+.315,z+.337,'geobark')
    for x in (-5.86,5.86):
        l.block(x,3.348,2.,.434,z,z+.166,'walnut')
        l.block(x,3.377,1.93,.371,z+.166,z+.179,'geobark')
    for s in (-1,1):
        x=s*5.19
        l.block(x,.215,3.72,.309,z+.34,z+4.3,'geooak')
        for i in range(33):
            l.block(x+(i-16)*.11,.386,.024,.043,z+.34,z+4.3,'dropshadow')
        l.block(x,.415,1.71,.138,z+2.05,z+3.06,'geochair')
        l.block(x,.495,1.606,.026,z+2.108,z+2.99,'geoscreen')
    l.block(0,.24,6.76,.354,z+.33,z+4.3,'earthbeige')
    l.block(0,.449,4.715,.094,z+1.39,z+4.043,'frameblack')
    l.block(0,.51,4.627,.045,z+1.432,z+4.001,'milk')
    l.block(0,.435,12.91,.189,z+4.042,z+4.396,'grate')
    # Narrow LED band and backlit strip. Avoid putting an event date on a permanent wall.
    l.block(0,.54,12.71,.04,z+4.093,z+4.337,'crimson')
    for j in range(3):
        x=(j-1)*2.47
        l.block(x,2.,2.45,.578,z+.337,z+1.076,'walnut')
        l.block(x,2.,2.46,.656,z+1.075,z+1.143,'geobark')
        for a in [-1,1]:
            l.beam((x-1,2.304,z+.719),(x,2.304,z+.719+a*.251),.022,'geooak')
            l.beam((x+1,2.304,z+.719),(x,2.304,z+.719+a*.251),.022,'geooak')
        for a in (-.617,.617):armchair(shift(l,x+a,1.41,pi),0,0,z+.337,'walnut','walnut')
    rostrum(l,-4.51,2.06,z+.338)


def body(base):
    l=shift(base,15.6,37.3,-pi/2)
    z=p.MID
    top=z+H-.34
    solid(base,p.CLUB,z+H-.28,z+H-.19,'lapjoint','roof')
    solid(base,ring(p.CLUB,.26),z+H-.19,z+H,'framegrey')
    with room(l,1,'127 报告厅 · 两列阶梯座席',evidence='容量和照片＋位置推断',refs=REF,
              notes='学院列 180 人。投影屏、左右窗及副屏有实景。10 排、台阶和置于一层连体内均为拟合。') as r:
        r.m.props.update(seat_count=180,number='127')
        r.block(0,10.35,17.8,20.7,z-.52,z,'creamfloor')
        r.block(0,0,17.78,.318,z,top+.062,'geooak')
        for s in (-1,1):
            k=shift(r,s*8.76,0,pi/2)
            if s==1:
                panel(k,0,3.94,0,z,top+.07,'geooak',[(2.314,1.878,z,z+2.72)],.28)
                passage(k,2.314,0,z,1.878,2.72,.28,'geobark',opened=False)
                k.block(2.314,.19,.49,.062,z+2.86,z+3.031,'geogreen')
            else:stone(k,0,3.94,0,z,top+.07,s)
            stone(k,16.,20.7,0,z,top+.07,s)
            for j in range(5):
                a=3.94+j*2.412
                stone(k,a,a+.284,0,z,top+.07,s)
                curtain(k,a+.284,a+2.412,s*.05,z+.931,top-.44,2,2,color='reflect')
                for b,t in [(z,z+.931),(top-.44,top+.07)]:
                    k.block(a+1.348,0,2.129,.246,b,t,'limestonegrey')
            r.block(7.55*s,10.3,2.25,20.52,z,z+.014,'creamfloor')
            r.block(7.54*s,11.18,.012,13.84,z+.014,z+.019,'nonslip')
        platform(r)
        for j in range(10):
            y=5.204+j*PITCH
            h=z+.07*j
            if j:r.block(0,y,12.88,PITCH,z,h,'geogrey')
            for x in (-5.9,0,5.9):
                r.block(x,y-.494,.96,.037,h+.001,h+.011,'nonslip')
            for s in (-1,1):
                item(r,'geo127',3.284*s,y,h,variant=9,positions=9)
            if j:
                for s in (-1,1):
                    r.block(s*7.24,y,1.6,PITCH,z,h,'geogrey')
        r.block(0,16.464,16.08,2.488,z,z+.63,'geogrey')
        wall(r,(-8.71,17.65),(8.71,17.65),z+.63,top+.077,[(8.71,2.14,2.47)],'geooak')
        r.sign('127',0,17.754,z+3.384,.297,'brass',turn=pi)
        # Drop towards the court on a full-width landing, in four short steps.
        for j in range(4):
            r.block(0,17.935+.327*j,6.88,.329,z,z+.63-.1575*j,'framegrey')
        for s in (-1,1):
            r.block(s*3.64,18.391,.39,1.52,z,z+1.37,'citygrey')
            pipe(r,[(s*3.44,17.77,z+1.57),(s*3.44,19.17,z+.95)],.037,'inox')
        curtain(r,-5.41,5.41,19.828,z,top,7,1,door=(0,2.89,2.76),color='earthpane')
        for x in (-5.30,-3.55,-1.79,1.79,3.55,5.30):
            r.block(x,20.211,.357,.963,z,top+.14,'limestonegrey')
        for a,b in ((-8.9,-5.36),(5.36,8.9)):stone(r,a,b,20.55,z,top+.14,side=1)
        stone(r,-8.9,8.9,20.49,top-.17,z+H,side=1,depth=.408)
        r.block(0,20.63,10.85,.19,z-.094,z+.018,'lapjoint')
    with room(l,1,'127 报告厅 · 投影、音响和线灯',ceiling=True,refs=REF,evidence='照片拟合') as r:
        r.block(0,10.3,17.37,20.36,top-.34,top+.072,'ceiltile')
        for x in (-7.441,0,7.441):
            r.block(x,9.16,.178,16.31,top-.392,top-.338,'lampgold')
        for y in np.arange(2.,17.41,2.09):
            for s in (-1,1):
                r.block(s*3.82,y,5.8,.172,top-.369,top-.324,'geochair')
                for x in (1.51,3.,4.67,6.21):
                    r.block(s*x,y,.112,.142,top-.385,top-.369,'striplight')
        r.block(0,6.36,.078,.075,top-.762,top-.357,'framegrey')
        r.block(0,6.36,.585,.379,top-.924,top-.731,'projector')
        r.block(.137,6.142,.164,.072,top-.885,top-.78,'grate')
