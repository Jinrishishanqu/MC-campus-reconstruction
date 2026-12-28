"""Schematic construction zones, kept separate from the completed buildings."""
from math import cos, sin, atan2, hypot, radians
import numpy as np
import shapely as sh
from shapely.affinity import rotate
from shapely.geometry import box
from layout import GEOM, WEN, SMART, DORMS
from xiao_grade import SMART_GRADE

SITES={
    'XX':WEN.buffer(10.7,join_style=2).intersection(GEOM[382885109].buffer(3)),
    'INT':SMART.buffer(6.2,join_style=2).intersection(GEOM[382891461].buffer(-1)),
    'SW1':DORMS[0],
    'SW2':DORMS[1],
    'YL':rotate(box(-836,1151,-766,1230),8.2,origin='centroid'),
    'LN':GEOM[1536430950].convex_hull.buffer(2.22,join_style=2),
}
STATUS={
    'XX':('潇湘 · 文科综合楼施工区示意','XX-SITE / NEWX-02 / ATWEN / WORKAX'),
    'INT':('潇湘 · 智能科学与信息技术大楼在建主体','SMARTNOW-01 / SMARTS / SMART / SMART2 / JJ1822'),
    'SW1':('潇湘 · 新宿舍一期西南侧施工范围示意','XDCAD / ATDOC / ATDORM-02 / DORMER4 / RLNEW'),
    'SW2':('潇湘 · 新宿舍二期东侧施工范围示意','XDCAD / ATDOC / ATDORM-02 / DORMER2 / RLNEW'),
    'YL':('岳麓山 · 交叉学科大楼施工区示意','YL-SITE / NEWB-03 / WORKYL / RLYLA'),
    'LN':('麓南 · 公共教学楼施工区示意','LN-BUILD / LN-HEIGHT / NEWL-02 / RLN2')
}


def build_sites(ground):
    from geometry import Mesh, rot, ring
    from landscape import surface
    for code,poly in SITES.items():
        name,refs=STATUS[code]
        m=Mesh('18 | 在建工程示意',name,role='works',site=code,
               campus=code if code in ('YL','LN') else 'XX',
               basis='现场航拍与设计指标拟合' if code=='INT' else '公开项目资料与周围楼栋推定',
               refs=refs,notes=(
               '2026 年 12 月 14 日现场轮廓。按双天井和南侧开口拟合，围护及楼板细节示意。'
               if code=='INT' else '场地坡向参考建设前地形，用地参考可研，二期和一期隔玉带路相望。分区和范围有变更可能。'
               if code.startswith('SW') else '仅标记所在区域。占地、临时围挡和设备均为示意，未模拟真实施工进度。'))
        surface(m,poly,ground,.104,'sand')
        buffer=poly.buffer(-5.1,join_style=2)
        if code not in ('LN','INT'):
            surface(m,ring(buffer,2.5),ground,.21,'base')
            surface(m,buffer.buffer(-3),ground,.16,'soil')
        coords=list(poly.exterior.coords)
        # Lightweight temporary fences broken by a gate in the longest side.
        longest=max(range(len(coords)-1),key=lambda k:hypot(coords[k+1][0]-coords[k][0],
                                                            coords[k+1][1]-coords[k][1]))
        for j,((x,y),(a,b)) in enumerate(zip(coords,coords[1:])):
            angle=atan2(b-y,a-x)
            length=hypot(b-y,a-x)
            n=max(1,round(length/3.08))
            for k in range(n):
                if j==longest and abs((k+.5)/n-.5)*length<5:continue
                u,v=rot(x,y,angle,(k+.5)*length/n,0)
                h=ground(u,v)
                m.block(u,v,length/n+.01,.15,h-.9,h+2.33,'inkblue',angle)
                m.block(u,v,length/n+.01,.22,h+2.33,h+2.48,'light',angle)
                m.block(*rot(u,v,angle,-.46*length/n,0),.26,.26,h-.59,h+2.49,'pewter',angle)
        if code=='INT':
            scaffold(m,ground)
            m.finish()
            continue
        for j in range(4):
            x,y=poly.centroid.coords[0]
            u,v=x+9*j-12,y+7
            z=ground(u,v)
            m.block(u,v,6,3.4,z-.72,z+2.46,'wall')
            m.block(u,v,6.46,3.98,z+2.46,z+2.71,'blue')
        # A simplified marker crane, not a representation of specific equipment.
        x,y=poly.centroid.coords[0]
        x+=11
        y-=12
        z=ground(x,y)
        for s in [-1,1]:
            for t in [-1,1]:
                m.block(x+s*.95,y+t*.95,.28,.28,z-.31,z+24,'honey')
            for j in range(11):
                a=z+2.09*j
                m.beam((x+s*.95,y-.95,a),(x+s*.95,y+.95,a+2.09),.16,'ochre')
                m.beam((x-.95,y+s*.95,a),(x+.95,y+s*.95,a+2.09),.16,'ochre')
        m.block(x,y,2.3,2.3,z+24,z+28.4,'honey')
        m.block(x-8,y,37,1.66,z+23,z+24.46,'honey')
        m.block(x+8.6,y,3.3,2.4,z+22.44,z+25.2,'base')
        for i in [-25,-16,8]:
            m.beam((x,y,z+28.41),(x+i,y,z+24.5),.19,'metal')
        m.finish()

def smart_outline():
    # The photographed envelope has two rectangular wells. Impose a scale
    # check against gross above-ground area, without equating roof and GFA.
    from shapely.affinity import translate
    def place(p):
        return translate(rotate(p,-2.55,origin=(0,0)),84,-823.5)
    return SMART.difference(place(box(-36,-10,-14,11))).difference(
                            place(box(4,-12,28,13)))


def scaffold(m,ground):
    """Seven exposed slabs, roof in progress and hoists. SMARTNOW-01."""
    from geometry import PALETTE,ring
    from buildings import Local
    PALETTE.update(netting='2278ae',netstrip='2f91bc',rebar='825245',steelrod='a37b69')
    l=Local(m,84,-823.5,radians(-2.55))
    z=SMART_GRADE
    g=smart_outline()
    assert abs(g.area*7/42522.05-1)<.02
    m.prism(g,z-.86,z+.25,'base','zinc')
    # The southern notch opens beneath the upper storeys.
    entry=rotate(box(47,-858,64,-839),-2.55,origin=(84,-823.5))
    for j in range(1,8):
        slab=g if j>4 else g.difference(entry)
        top=z+j*4.16
        m.prism(slab,top-.33,top,'wall','base' if j<7 else 'stone')
    for x in np.linspace(-55,55,13):
        for y in np.linspace(-30,30,8):
            if not g.buffer(-.44).contains(sh.Point(l.xyz(x,y,0)[:2])):continue
            if -39<x<-20 and y<-17:continue
            l.block(x,y,.58,.58,z+.05,z+29.25,'base')
            if x<11:
                for dx in (-.2,.2):
                    l.block(x+dx,y,.065,.065,z+29,z+30.2,'rebar')
    # Fine seam grid is physically proud of the blue net surface.
    for side in (-1,1):
        for j in range(28):
            x=j*4-54
            start=16.82 if -38<x<-18 and side<0 else .35
            l.block(x,32.25*side,4,.38,z+start,z+29.42,'netting')
            l.block(x-1.94,32.47*side,.081,.088,z+start,z+29.5,'netstrip')
            for h in np.arange(1,29,2.13):
                if h>start:l.block(x,32.47*side,4,.07,z+h,z+h+.052,'netstrip')
        for j in range(16):
            y=j*4-30
            l.block(56.21*side,y,.39,4,z+.31,z+29.42,'netting')
            l.block(56.45*side,y-1.92,.064,.12,z+.35,z+29.46,'netstrip')
        for y in np.arange(1,29,2.13):
            l.block(56.46*side,0,.06,64,z+y,z+y+.06,'netstrip')
    for x in [-35,-14,4,28]:
        l.block(x,0,.13,21 if x<0 else 25,z+18,z+29.6,'netting')
    for x1,x2,y1,y2 in [(-55,-39,-31,30),(-38,8,-31,-13),(-38,8,14,30),(-12,3,-13,14)]:
        l.block((x1+x2)/2,(y1+y2)/2,x2-x1,y2-y1,z+29.12,z+29.17,'rebar')
        for x in np.arange(x1,x2,.85):
            l.block(x,(y1+y2)/2,.056,y2-y1,z+29.17,z+29.23,'steelrod')
        for y in np.arange(y1,y2,.88):
            l.block((x1+x2)/2,y,x2-x1,.055,z+29.23,z+29.28,'steelrod')
    for x,y,w,d in ((32,-21,9,15),(47,-23,8,9),(-49,12,6,14)):
        l.block(x,y,w,d,z+29.11,z+31.5,'netting')
        l.block(x,y,w+.24,d+.24,z+31.5,z+31.74,'netstrip')
        for r in np.arange(y-d*.45,y+d*.45,2.2):
            l.block(x+w*.5,r,.09,1.25,z+30.09,z+31.12,'glass')
    for x,y,s in [(-24,-.3,1),(57,16,-1)]:
        for i in (-.79,.79):
            for j in (-.79,.79):
                l.block(x+i,y+j,.17,.17,z,z+40.2,'honey')
            for top in np.arange(1.8,40.2,1.9):
                l.beam((x+i,y-.79,z+top-1.9),(x+i,y+.79,z+top),.105,'honey')
                l.beam((x-.79,y+i,z+top-1.9),(x+.79,y+i,z+top),.105,'honey')
        l.block(x,y,2.42,2.42,z+39.84,z+41.36,'honey')
        l.block(x-2,y,1.3,1.51,z+40,z+42.2,'white')
        l.block(x-2,y,1.44,1.56,z+40.88,z+41.91,'shade')
        for i in (-.78,.78):
            l.block(x+i,y+13*s,.14,50,z+41.3,z+41.54,'honey')
        l.block(x,y+13*s,.17,50,z+42.75,z+42.91,'honey')
        for i in np.arange(-12,37,1.53):
            for dx in (-.78,.78):
                l.beam((x+dx,y+i*s,z+41.51),(x,y+(i+.74)*s,z+42.83),.116,'honey')
                l.beam((x,y+(i+.74)*s,z+42.83),(x+dx,y+(i+1.53)*s,z+41.51),.116,'honey')
        l.block(x,y-10*s,2.4,3.39,z+40.09,z+42.53,'base')
        for i in [-10,0,30]:l.beam((x,y+i*s,z+42.8),(x,y,z+47),.092,'metal')
