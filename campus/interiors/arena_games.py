"""A match layout with two reversible practice configurations.

The exchange GLB always opens in match mode. The practice frames carry
their landing offsets as extras. The Blender renderer and the web viewer
apply the same translations and then restore the original equipment.
"""
from math import pi,sin,cos
import numpy as np
import court_parts
import courts
from . import arena_plan as ap
from .arena_parts import net,PALETTE
from .core import room,item,LIBRARY
from .bleachers import UPPER

F=ap.GROUND
PALETTE.update(faintcourt='eed5ae',courtblend='bf976d',volleyline='c69769',racepad='262935')


def basket(l,k):
    court_parts.hoop(l,2)
    # Photo GXOPEN-03. Pad, sloping link, two wheels, and separate shot clock.
    l.block(0,-1.85,1.22,1.87,.27,1.101,'racepad')
    l.beam((0,-1.58,.56),(0,-1.697,2.876),.71,'racepad',.619)
    l.beam((0,-1.741,2.77),(0,.169,3.121),.527,'racepad',.349)
    for s in (-1,1):
        l.block(s*.547,-1.221,.178,.34,.037,.241,'charcoal')
        l.beam((s*.56,1.134,3.912),(s*.21,1.02,4.309),.043,'midnight')
    l.block(0,1.05,.699,.172,4.069,4.511,'score')
    l.sign('24',0,1.144,4.281,.275,'netyellow',turn=pi,spacing=.65)


def court_lines(l):
    # The central court has one complete set of light markings. Subsidiary
    # layouts are lighter inlay. Exact subsidiary markings are not documented.
    courts.basket(l,F,'XX',False,fill='courtwood',paint='courtwood')
    def border(x,y,w,d,z,key):
        for s in (-1,1):
            l.block(x+s*w/2,y,.048,d,z-.011,z,key)
            l.block(x,y+s*d/2,w,.048,z-.011,z,key)
    for sign in (-1,1):
        cy=17.65*sign
        border(0,cy,15,28,F+.011,'faintcourt')
        l.block(0,cy,15,.049,F+.001,F+.013,'faintcourt')
        courts.circle(l,0,cy,F+.012,1.812,.043,'faintcourt')
        for s in [-1,1]:
            border(0,cy+s*11.1,4.9,5.8,F+.009,'faintcourt')
            courts.circle(l,0,cy+s*8.2,F+.012,1.78,.043,'faintcourt')
            x=s*10.131
            y=sign*12.63
            border(x,y,9,18,F+.015,'volleyline')
            for k in (-3.,0.,3.):l.block(x,y+k,9,.049,F+.003,F+.016,'volleyline')


def move(l,key,start,end,mode,variant=0,angle=0):
    a,b=(*start,0),(*end,0)
    x,y,z=l.xyz(*a)
    u,v,w=l.xyz(*b)
    item(l,key,*start,F,angle,variant=variant,deploy=mode,practice_dx=u-x,practice_dy=v-y)


def court(l):
    with room(l,1,'主场木地板、练习场划线与移动器材',
              refs='GXOPEN / GXOPEN-03 / GXOPEN-04 / GXQ1795 / GXQ2106 / GXFLOOR',
              evidence='场地数按开馆资料，训练布置示意',
              notes='篮球赛场居中，伸缩看台展开。两组练习篮架、四副排球网平时寄放端部，训练视角移至场内。') as b:
        b.block(0,0,56,98.44,F-.156,F,'courtwood')
        court_lines(b)
        for s in (-1,1):
            item(b,'shotclock',0,s*14,F,pi if s>0 else 0,folds=True)
            for j in (-1,1):
                move(b,'shotclock',(j*17.342,s*45.781),(0,s*17.65+j*14),'basket',
                     angle=(0 if j<0 else pi))
                move(b,'game_net',(j*6.22,s*45.57),(j*10.131,s*12.63),'volley',variant=1)
        b.m.props.update(games=1,basket_practice=2,volley_practice=4)
    with room(l,3,'侧台八片可移动羽毛球场',
              refs='GXSINA / GXQ1833 / GXOPEN / GXBADMIN / GXTEAM',
              evidence='摄影与校方场地记录，分布推定',
              notes='蓝色活动看台收起后使用。八片分排和摆放方向缺少逐场平面图。') as b:
        for s in (-1,1):
            x=s*39.024
            for j,y in enumerate((-23.4,-7.8,7.8,23.4)):
                item(b,'shuttle',x,y,UPPER+.018,variant=0)
                v=(-1 if j<2 else 1)*(32.52+.91*(j%2))
                item(b,'game_net',x,v,UPPER+.018,variant=0,deploy='practice',practice_dx=0.,practice_dy=y-v)
        b.m.props['court_count']=8


def games_net(l,kind):
    if kind:net(l,4.5,2.43,volley=True)
    else:net(l,3.05,1.55)


LIBRARY.update(shotclock=('室内篮架与计时器',basket),game_net=('训练网柱与球网',games_net))
