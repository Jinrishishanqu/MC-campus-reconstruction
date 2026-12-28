"""Independent photographic fits. No room here is georeferenced.
Width, depth, floor levels and seat counts are estimates.
"""
from math import pi
import numpy as np
import bpy
from geometry import Mesh,PALETTE
from buildings import Local
from fixtures import place,LIBRARY
from craft import pipe,sash
from interiors import academic,assembly_hall
from interiors.core import panel,passage

PALETTE.update(hallwood='b17f43',hallpad='9caca8',stonewrap='798980',artred='a52d3d')


def woodseat(l,k):
    frame='hallwood';pad='hallpad'if k==0 else'artred'
    for x in (-.227,.227):
        l.block(x,0,.064,.51,0,.04,'graphite')
        l.block(x,0,.041,.39,.025,.62,frame)
        l.block(x,-.02,.069,.47,.591,.652,frame)
    l.block(0,-.019,.458,.44,.379,.46,pad)
    l.beam((0,.18,.435),(0,.292,.978),.51,frame,.066)
    l.beam((0,.217,.532),(0,.262,.916),.448,pad,.049)


LIBRARY['batchseat']=('实景座椅拟合',woodseat)


def geometry(title,offset,ref,w,d,height=4.0,windows=False,back_windows=False):
    mesh=Mesh('01 | 独立实景拟合',title,campus='XX',role='design',refs=ref,
              notes='室内照片拟合。平面长宽、椅数、排距和天花高估计。独立坐标，无校园定位。')
    l=Local(mesh,offset,0,0)
    l.block(0,0,w+.24,d+.24,-.20,0,'creamfloor')
    l.block(0,-d/2,w+.24,.20,0,height,'roomwall')
    if not back_windows:l.block(0,d/2,w+.24,.20,0,height,'roomwall')
    for s in (-1,1):
        if s<0 and windows:continue
        l.block(s*w/2,0,.20,d,0,height,'roomwall')
    return l


def ceiling(l,w,d,h):
    # Keep the actual roof in the editable model and omit it in the
    # cut view camera so the interior can be inspected.
    m=Mesh('02 | 可隐藏顶棚',l.m.name+' · 顶棚',campus='XX',role='design',ceiling=True)
    q=Local(m,l.x,l.y,l.a)
    q.block(0,0,w,d,h,h+.11,'milk')
    for x in np.arange(-w/2+.8,w/2,.6):
        q.block(x,0,.011,d,h-.01,h,'pewter')
    for y in np.arange(-d/2+.8,d/2,.6):
        q.block(0,y,w,.011,h-.01,h,'pewter')
    for x in np.linspace(-w*.34,w*.34,6):
        for y in np.linspace(-d*.38,d*.35,5):
            q.block(x,y,.067,1.60,h-.042,h-.017,'striplight')
            q.block(x+.139,y,.067,1.60,h-.042,h-.017,'striplight')
    ob=m.finish();ob.hide_render=True


def screen(l,x,y,z,w,h,face='milk'):
    pos=l.xyz(x,y,0)
    academic.display(Local(l.m,pos[0],pos[1],l.a+pi),0,0,z,w,h,face)


def b214():
    l=geometry('中铝科技大楼 B214 · 双向照片拟合',0,
               'SM16367-02 / SM16367-04 / SM16367-05 / YJC01-01 / YJC02-01 / YJC07-03 / BALGR',21.6,20.2,4.5,back_windows=True)
    l.m.props.update(illustrative_seats=264,estimated_dimensions_m='21.6 x 20.2 x 4.5')
    l.block(0,-8.445,21.45,3.49,0,.60,'woodfloor')
    for s in (-1,1):
        l.block(s*10.67,0,.12,20.2,0,4.49,'designwood')
        for y in np.arange(-9.8,10,.18):l.block(s*10.59,y,.04,.016,.13,3.99,'hallwood')
    l.block(0,-10.025,21.36,.20,.6,4.47,'designwood')
    for x,w in ((0,10.52),(-8.135,3.6),(8.135,3.6)):
        screen(l,x,-9.849,1.20,w,2.78,'milk')
    for x in (-5.42,5.42):
        for y in (-6.54,3.56):
            l.block(x,y,.75,.75,0,4.49,'stonewrap')
            l.block(x,y,.83,.83,0,.17,'graphite')
            for z in (1.5,3.0):l.block(x,y,.763,.763,z,z+.013,'pewter')
    panel(l,-10.8,10.8,10.05,0,4.5,'roomwall',[(x,1.44,.68,3.76)for x in np.linspace(-9.14,9.14,10)],.20)
    for x in np.linspace(-9.14,9.14,10):sash(l,x,10.05,.655,1.48,3.14,2,3,pane='sheetglass')
    for r in range(11):
        y=-5.25+r*1.22
        for bank in (-1,0,1):
            for k in range(8):
                x=bank*6.72+(k-3.5)*.72
                place('XX','batchseat',l.xyz(x,y,0),variant=0,role='design',group='01 | 独立实景拟合')
    academic.lectern(l,-6.36,-8.16,.60)
    for x in (-4,0,4):academic.projector(l,x,-2.12,4.43)
    ceiling(l,21.6,20.2,4.5)
    l.m.finish()


def other():
    # C506 has loose chairs and long desks. A222 uses connected desks.
    for title,offset,key,style in [('中铝科技大楼 C506 · 桌椅与侧窗',35,'ZLAR-01 / ZLAR-02',1),
                                  ('教学楼 A222 · 长桌与顶扇',55,'ZCME-03 / ZCME-04',0)]:
        l=geometry(title,offset,key,10.1,11.2,3.3,windows=True)
        l.m.props.update(illustrative_seats=48,estimated_dimensions_m='10.1 x 11.2 x 3.3')
        l.block(0,-5.49,9.93,.07,0,3.26,'ivory')
        screen(l,0,-5.34,1.04,4.5,1.96,'milk')
        academic.lectern(l,-3.78,-4.71,0)
        for r in range(6):
            for k in range(4):
                place('XX','deskbank',l.xyz((k-1.5)*1.98,-3.19+r*1.43,0),pi,
                      variant=style,role='design',group='01 | 独立实景拟合')
        for y in (-3.27,0,3.27):
            q=Local(l.m,*l.xyz(-5.05,0,0)[:2],pi/2)
            panel(q,y-1.25,y+1.25,0,0,3.3,'roomwall',[(y,2.10,.88,2.94)],.20)
            sash(q,y,0,.86,2.14,2.10,3,2,pane='sheetglass')
        if not style:
            for x in (-2.44,2.44):
                for y in (-2.7,2.7):academic.fan(l,x,y,3.27)
        academic.projector(l,0,-1,3.29)
        ceiling(l,10.1,11.2,3.3)
        l.m.finish()
    l=geometry('毓秀楼云麓阁238 · 前区墙面研究',74,'SM16386-02 / SM16386-05',9.3,5.7,3.6)
    l.block(0,-2.73,9.15,.14,.04,3.59,'designwood')
    for x in np.arange(-4.4,4.5,1.48):l.block(x,-2.641,.012,.014,.1,3.58,'bchar')
    screen(l,0,-2.52,.84,5.8,2.38,'milk')
    academic.lectern(l,-2.87,-1.03,0)
    academic.projector(l,-2.9,-.23,3.5)
    l.m.finish()
    l=geometry('艺术楼113 · 台口与红座示例',94,'SM16400-03 / SM16400-04',12.4,12.8,4.4)
    l.block(0,-5.09,12.29,2.46,0,.63,'woodfloor')
    screen(l,0,-6.13,1.16,8.94,2.94,'milk')
    for j in range(6):
        y=-2.85+j*1.22;z=j*.15
        l.block(0,y,12.1,1.22,-.1,z,'creamfloor')
        for side in (-1,1):
            for k in range(7):
                place('XX','batchseat',l.xyz(side*(1.11+k*.66),y,z),variant=1,role='design',group='01 | 独立实景拟合')
    l.m.props.update(illustrative_seats=84)
    ceiling(l,12.4,12.8,4.4)
    l.m.finish()


def build():
    b214();other()
    return (1,-1,1.6),(31,39,28),dict(rooms=['B214','C506','A222','云麓阁238前区','艺术楼113'],
                                    note='五处实景示例，尺寸和席位推测，未定位到校园轴网。')
