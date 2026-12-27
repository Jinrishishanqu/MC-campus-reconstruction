"""Versioned refinements for the original site. Standalone v0.1 is unchanged."""
from math import atan2
import numpy as np
from shapely.geometry import box
from buildings import Local
import faculties
from architecture import facade
from geometry import ring

REVISIONS = {
    **faculties.REVISIONS,
    1546451604:('潇湘校区一食堂',5,23.9,'工程资料','MEAL-2 / OPENING-01 / OPENING-02',
                '地上五层，地下室未建模。按开业照片增加两层通高窗、白色外框和门厅。'),
    660915679:('金贵楼',5,21.2,'校方层数＋估高','GOLD / GOLD-2 / build6-10–13',
               '校方说明六层含地下一层，地图六层只保存在底图中。地上高度估算。'),
    660915680:('地球科学楼（地信楼）',5,21.7,'地图层数＋估高','GEO / LOWER-10 / LOWER-11 / GEO-HALL',
               '参考总平面与开馆照片。东翼地质博物馆独立分件，屋顶及高度推定。'),
    1029393708:('地球科学楼东翼 · 地质博物馆',2,11.6,'校方层数＋照片拟合',
                'GEO-HALL / GEO-MUS / GEONEWS-01 / GEOVIS-01 / RUNMAP',
                '校方明确两层七个主要展厅。与东侧附体轮廓的匹配按照片推定，室内分区和层高未测。'),
    1029393709:('地球科学楼中部连体',3,12,'轮廓＋估高','LOWER-10 / OSM','与东翼分开，位置按底图，层数待核。'),
    1257104114:('江湾商学楼 · 裙房',3,12.25,'工程资料＋照片拟合','BIZ / BIZ-LOC / JIANGPLAN-05 / WALK-11',
                '低区局部二至三层，参照照片和地图折线分段，分界以及门宽为估算。'),
    1257104115:('江湾商学楼 · 主楼',6,23.4,'工程资料＋照片拟合','BIZ / BIZ-H / BIZ-LOC / JIANGPLAN-05 / WALK-11',
                '按工程总高和地上六层建模。校方导览与建筑轮廓支持定位。保留原地图九层标签待核。')
}


def business(m,p,n,h):
    l=Local(m,p.centroid.x,p.centroid.y,atan2(-.4,124))
    l.block(0,0,124,18.52,0,h,'tile')
    l.block(0,0,124.25,18.78,h-.29,h,'light')
    l.block(0,0,122.5,17.5,h,h+.11,'roof')
    for side in [-1,1]:
        for x in [-39,17]:
            l.block(x,9.36*side,2,1.04,.24,h+.27,'light')
            l.block(x,9.91*side,1.14,.18,.24,h+.16,'blue')
        for x0,x1,k in [(-58.4,-40.2,8),(-37.7,15.8,23),(18.5,57.4,17)]:
            w=(x1-x0)/k
            for j in range(6):
                z=.78+(h-1.2)/6*j
                l.block((x1+x0)/2,9.31*side,x1-x0,.26,z,z+2.56,'sky' if j%3==1 else 'glass')
                l.block((x1+x0)/2,9.49*side,x1-x0,.36,z-.18,z,'coping')
                for a in range(k+1):
                    l.block(x0+a*w,9.51*side,.34,.54,z-.19,z+2.61,'light')
        l.block(62.05*side,1.8,.28,4.02,.5,h-1.54,'shade')
        for j in range(1,6):
            l.block(62.2*side,1.8,.21,4.1,j*3.81,j*3.81+.16,'metal')
    l.block(14,-1,12.2,7.5,h,h+2.7,'pewter')
    l.block(14,-1,13,8,h+2.69,h+2.98,'coping')


def annex(m,p,n,h):
    # The step midway along the north elevation is apparent in both the
    # student guide and the 2022 School of Business construction photograph.
    for west,e in [(True,12.25),(False,8.45)]:
        g=p.intersection(box(700,-480,777,-400) if west else box(777,-480,866,-400))
        m.prism(g,.06,e-.41,'dark')
        m.prism(g.buffer(.29,join_style=2,mitre_limit=2),e-.41,e,'pewter','roof')
        m.prism(ring(g,.42),e,e+.37,'dark')
        l=Local(m,718.7 if west else 778.24,-428.6 if west else -422,atan2(.2,1))
        if west:
            for j in range(3):
                l.block(29.6,0,53.1,.24,1+3.85*j,3.63+3.85*j,'inkblue')
                for k in range(23):
                    l.block(3.4+k*2.39,.18,.39,.61,.9+3.85*j,3.7+3.85*j,'metal')
            l.block(29,-2.7,52,2.5,e,e+.9,'hedge')
            l.block(29,-4.1,52,1.1,e,e+1.7,'moss')
        else:
            l.block(26.8,.16,44,.54,.56,6.5,'glass')
            for j in range(23):
                l.block(5+j*1.97,.55,.25,.88,.59,6.8,'charcoal')
            l.block(31.3,1,63,3.44,6.55,8.03,'pewter')
            l.block(55.3,.52,14,1.22,.14,6.59,'base')
            l.sign('江湾商学楼',55.3,1.17,3.44,1.23,'inkblue',turn=np.pi,spacing=1.25)
            for j in range(5):
                l.block(24,4.15-.66*j,37,.7,.07,.23+.13*j,'plaza')
            for j in range(4):
                l.block(7+j*8,-14,4.5,3,e,e+1.15,'pewter')


def meal(m,p,n,h):
    m.prism(p,.04,h-.75,'shade')
    m.prism(p.buffer(.14),h-.75,h,'tile','roof')
    m.prism(p.buffer(.22),10.22,10.93,'light')
    m.prism(ring(p,.35),h,h+.43,'tile')
    # Recessed glazing behind a perimeter frame, with an open landing to the north.
    from geometry import dirside,rot
    for x,y,a,d in dirside(p.simplify(.18)):
        if d<2:continue
        l=Local(m,x,y,a)
        for bottom,top in [(.38,4.9),(5.14,10.18),(10.98,14.85),(15.02,18.64),(18.89,22.91)]:
            l.block(d/2,-.05,d,.23,bottom,top,'glass' if bottom<10 else 'sky')
        for j in np.linspace(.47,d-.47,max(2,round(d/1.96))):
            l.block(j,-.19,.17,.24,.34,h-.57,'inkblue')
        l.block(d/2,-.43,d,1.62,10.19,10.94,'tile')
        for dx in (.51,d-.51):
            l.block(dx,-.4,1.76,1.61,.12,h,'tile')
        for u in np.arange(2,d,6.6):
            l.block(u,-.47,.54,.96,10.41,h-.73,'tile')
        if d>28:
            l.block(d*.24,-.54,4.76,1.23,.02,h,'tile')
    m.block(-96,-544,53,9,10.4,11.14,'tile')
    for x in range(-120,-68,8):
        m.block(x,-541.4,1.2,1.86,.03,10.41,'plaster')
    m.block(-96,-543.4,54,6.74,5.02,5.67,'tile')
    m.block(-96,-539.88,23,.48,4.51,5.98,'red')
    Local(m,-96,-539.6,np.pi).sign('中南大学一食堂',0,0,5.26,1.14,'ivory',spacing=1.58)
    for j in range(6):
        m.block(-96,-535-j*.85,31,.9,.04,.21+j*.16,'tile')
    for x in (-102,-92):
        m.block(x,-561,6.65,12,h,h+2.2,'pewter')
        m.block(x,-561,7.5,12.8,h+2.2,h+2.35,'light')


def geology(m,p,n,h):
    # The glazed entrance faces the road on the east of the red brick block.
    m.prism(p,0,h,'charcoal','roof')
    m.prism(ring(p,.38),h,h+.34,'dark')
    l=Local(m,-862.36,786.8,np.radians(97.3))
    l.block(0,-.38,46,1.42,0,1.1,'base')
    for s in (-1,1):
        l.block(s*16,-.4,14,1.34,2.84,h,'charcoal')
        l.block(s*8.75,-.65,1.23,.96,.14,10.61,'shade')
        for j in range(6):
            l.block(s*(9.75+2.3*j),-1.086,.045,.055,3.15,h,'dark')
        l.block(s*15.53,-.47,13.4,.39,.46,2.91,'glass')
        for j in range(7):l.block(s*(9.31+j*2.07),-.7,.11,.17,.37,3.01,'metal')
    l.block(0,-.41,46,1.39,10.4,h,'charcoal')
    l.block(0,-.14,16.78,.32,.1,9.84,'blue')
    for i in range(-5,6):
        l.block(i*1.59,-.34,.086,.15,.17,10.13,'charcoal')
    for z in (2.75,5.1,7.53,9.83):
        l.block(0,-.37,16.8,.18,z,z+.12,'metal')
    l.block(0,-1.8,14.58,3.15,2.96,3.26,'inkblue')
    l.sign('中南大学地质博物馆',-18.31,-1.14,7.16,.94,'gold',vertical=True,spacing=1.07)
    for j in range(4):
        l.block(0,-4.37+.83*j,15.26,.88,-.43,.16+.11*j,'tile')
    for x in (-12,12):
        l.block(x,-3.4,6.68,2.14,-.1,.42,'base')
        l.block(x,-3.4,6.57,1.91,.43,.97,'hedge')


CUSTOM = {**faculties.CUSTOM,1546451604:meal,1257104114:annex,1257104115:business,1029393708:geology}
