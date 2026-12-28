"""The three map objects form one stepped academic complex (XX, north)."""
from math import pi
import numpy as np
import shapely as sh
from shapely.geometry import box

from buildings import Local
from craft import part
from geometry import ring
from interiors import earth_plan as g,earth_rooms,earth_garage,earth_hall
from interiors.core import (shift,room,solid,panel,passage,rail,turn_stair,stair_barrier)
from interiors.earth_parts import curtain,joints,narrow,stone,twin
from interiors.museum_levels import wall

H=g.P['main']['height']
REV={
    g.MAIN:('地球科学楼（地信楼）',5,H,'竣工验收＋总平面与照片',
        'JJWP1107 / GEO / GOPEN-01 / JJWP1107-01 / GREG / LOWER-10 / LOWER-11',
        '验收高度 19.45 米，底图 19.35 米。南北首层图注各为 37.15、37.75 米。地下室、两翼和廊桥分开。走廊分隔、各室所在开间与竖向接法推定。'),
    g.MUSEUM:('地球科学楼东翼 · 地质博物馆',2,g.P['east_height'],'总图局部两层＋馆内照片',
        'JJWP1107 / GEO-HALL / GEO-MUS / GEONEWS-01 / GEOVIS-01 / GMUSE1-02 / GMLIT',
        '两层七厅，东南有一层折返。中庭、楼梯和展柜据照片。二楼矿物岩石厅有报道，厅间方位及尺寸为复原假设。'),
    g.CENTRE:('地球科学楼 · 一层连体',1,g.P['centre_height'],'总图层高＋用途推定',
        'JJWP1107-01 / GREG / G127 / G127-01 / GCHAIR',
        '图注一层 5.30 米。按两侧采光和可用尺寸试置 127 报告厅，位置待核。容量按学院清单。')}


def start(m):
    m.props.update(base_m=g.BASE,campus='XX')
    return Local(m,*g.ORIGIN,g.A)


def facade(l,n,z,t):
    """North wing and the granite portal under the long strip of glazing."""
    b,h=z+g.NORTH,t+g.NORTH
    for y,side in ((70.31,1),(53.59,-1)):
        narrow(l,.125,7.1,y,b,h,2,'earthred',side)
        if side==1 and n==1:
            panel(l,7.1,13.3,y,b,h,'earthred',[(8.78,1.64,b,b+2.57)],.36)
            passage(shift(l,8.78,y,pi),0,0,b,1.64,2.57,.36,'grate')
            l.block(8.78,y+.736,2.36,1.29,b+2.723,b+2.801,'inox')
            l.block(8.78,y+.39,2.42,.62,b-.34,b-.106,'granito')
        elif side==-1:
            curtain(l,10.5,13.3,y,b,h,2,2,color='earthpane')
            l.block(6.838,y,.475,.42,b,h,'earthred')
        else:
            curtain(l,7.1,13.3,y,b,h,5,2,color='reflect')
        twin(l,13.3,20.3,y,b,h,2,side,low=n==1,court=side==-1)
    if n>=4:
        twin(l,20.3,72.14,70.297,b,h,15,1)
    elif n==3:
        curtain(l,20.3,72.11,70.368,b,h,34,2,color='reflect')
    else:
        curtain(l,20.3,26.4,70.39,b,h,4,2,color='reflect')
        # The north stone return is only 2.1 m deep. Keep a passage
        # through it into the structural opening of the first floor.
        l.block(26.525,71.485,.25,2.122,b,h,'limestonegrey')
        narrow(l,26.43,39.94,72.443,b,h,5,'limestonegrey',1)
        curtain(l,39.94,52.677,72.114,b,h,8,2,
                door=(44.73,3.076,2.665) if n==1 else None,color='reflect')
        narrow(l,52.677,56.17,72.443,b,h,2,'limestonegrey',1)
        for x in (40.019,52.61):
            l.block(x,72.348,.166,.605,b,h,'framegrey')
        if n==1:
            for x in (42.58,46.88):
                l.block(x,72.68,.487,1.284,b,b+3.11,'framegrey')
            l.block(44.73,72.68,4.821,1.284,b+2.827,b+3.215,'framegrey')
            l.block(44.73,72.774,5.034,1.914,b-.171,b+.004,'granito')
            l.block(44.73,73.86,5.531,.431,b-.229,b-.074,'limestonegrey')
    # Courtyard facade facing south. The meeting rooms look into the garden.
    twin(l,20.3,52.8,53.603,b,h,9,-1,low=n==1,court=True)
    if n>2:twin(l,52.8,72.17,53.603,b,h,6,-1,court=True)
    else:
        panel(l,52.8,72.2,53.411,b,h,'roomwall',[(69.99,1.76,b,b+2.45)],.17)
        passage(l,69.99,53.411,b,1.76,2.45,.17,'oak')
    end=shift(l,72.02,0,pi/2)
    if n>2:twin(end,53.61,70.32,0,b,h,5,-1)
    else:
        panel(end,53.4,70.48,0,b,h,'roomwall',[(61.943,2.49,b,b+2.47)],.27)
        passage(end,61.943,0,b,2.49,2.47,.27,None)


def gable(l,n,z,t,start,end,center):
    # Narrow band of stair light, set into the middle of the blank west wall.
    r=shift(l,.181,0,pi/2)
    for a,b in ((start+.18,center-1.232),(center+1.232,end-.18)):
        r.block((a+b)/2,0,b-a,.363,z,t,'earthred')
        joints(r,a,b,.184,z,t,1.165,.554,'earthshade')
    curtain(r,center-1.232,center+1.232,0,z,t,2,2,
            door=(center,1.836,2.39) if n==1 else None,color='reflect')


def south(l,n,z,t):
    gable(l,n,z,t,0,20.8,10.4)
    gable(l,n,z+g.NORTH,t+g.NORTH,53.4,70.5,61.95)
    for y,s in ((.211,-1),(20.596,1)):
        front=s>0
        twin(l,.165,6.6,y,z,t,2,s,low=n==1,court=front)
        if front:
            curtain(l,10.5,13.3,y,z,t,2,2,color='earthpane')
        else:
            curtain(l,6.6,13.3,y,z,t,5,2,door=(10.36,2.443,2.574) if n==1 else None)
        twin(l,13.3,40.3,y,z,t,8,s,low=n==1,court=front)
        if n<5:
            curtain(l,40.3,52.7,y,z,t,7,2,door=(46.62,3.042,2.67) if n==1 else None,
                    color='earthclear' if front else 'reflect')
            for x in (40.385,52.622):
                l.block(x,y+.401*s,.226,1.223,z,t,'earthred')
            if front and n>1:
                rail(l,(40.71,20.115,z),(52.42,20.115,z),1.134,'grate','grate',1.42)
        else:twin(l,40.3,52.7,y,z,t,4,s,court=front)
        end=82.5 if front and n==1 else 92.39
        twin(l,52.7,end,y,z,t,round((end-52.7)/3.35),s,low=n==1,court=front)
        if front and n==1:
            panel(l,82.5,92.49,y,z,t,'roomwall',[(89.437,2.026,z,z+2.521)],.22)
    east=shift(l,92.29,0,pi/2)
    twin(east,.19,20.59,0,z,t,6,-1,low=n==1)
    # Alternating projections on the south and east basement plinth (1481).
    if n==1:
        for x in g.P['south_profiles']:
            l.block(x,-.691,2.6,.965,z-.372,z+.781,'earthshade')
            l.block(x,-.737,2.66,.882,z+.78,z+.883,'framegrey')
        for y in (.598,6.53,13.33,19.93):
            l.block(93.13,y,1.34,2.6,z-.31,z+.78,'earthshade')
            l.block(93.13,y,1.37,2.629,z+.78,z+.879,'framegrey')
        for x,y,w in ((10.36,-.98,6.72),(46.62,-.91,8.97),(46.62,21.416,6.448)):
            l.block(x,y,w,1.97,z-.36,z+.007,'limestonegrey')
            l.block(x,y+.964*(-1 if y<0 else 1),w+.388,.524,z-.31,z-.087,'granito')
            l.block(x,y,w+.384,2.12,z+3.043,z+3.254,'earthshade')
    # Two west entrance landings. The southern one continues around the corner.
    if n==1:
        l.block(-1.319,10.771,2.842,4.622,z-.326,z,'granito')
        for j,x in enumerate(g.P['west_steps']):
            l.block(x+.151,6.676,.303,5.108,z-.626,z-(2-j)*.102,'framegrey')
        l.block(-1.378,6.452,2.703,4.54,z-.46,z,'limestonegrey')
        l.block(-.981,61.95,2.21,3.71,z-.345,z+g.NORTH,'granito')
        for i in range(4):
            l.block(-2.267-.332*i,61.95,.332,3.71,z-.539,z+g.NORTH-.14*(i+1),'framegrey')


def sloped(l,a,b,h,k,roof=False):
    # Adjacent 7.60 and 7.20 m links each absorb half of the 0.60 m offset.
    for i,j in ((6.6,10.5),):
        lower=.19
        l.face([(i,a,h),(j,a,h),(j,b,k),(i,b,k)],'roof' if roof else 'creamfloor')
        l.face([(i,b,k-lower),(j,b,k-lower),(j,a,h-lower),(i,a,h-lower)],'ceiltile')
        for s,x in [(-1,i),(1,j)]:
            l.beam((x,a,h-.09),(x,b,k-.09),.129,'earthred',.232)
            if not roof:
                rail(l,(x,a,h),(x,b,k),1.096,'grate','grate',.845)
                l.face([(x,a,h+.128),(x,b,k+.128),(x,b,k+1.04),(x,a,h+1.04)],'bclear')
                for f in (.068,.913):
                    y=a+f*(b-a)
                    z=h+f*(k-h)
                    l.block(x,y,.184,.218,z,z+4.16,'earthred')


def link(l,n,z,t):
    b,h=z+g.MID,t+g.MID
    solid(l,g.WEST,b-.205,b,'base','creamfloor')
    for y in (28.59,46.01):
        for a,d in ((1.5,6.6),(10.5,15.6)):
            l.block((a+d)/2,y,d-a,.38,b,h,'earthred')
        for s in (-1,1):l.block(8.55+s*1.827,y,.245,.45,b,h,'earthshade')
    if n==1:
        l.block(15.474,37.3,.252,17.81,b,h,'roomwall')
    else:
        end=shift(l,15.42,0,pi/2)
        curtain(end,28.6,46.,0,b,h,10,2,color='earthpane')
        for x in np.linspace(28.726,45.864,43):
            end.block(x,-.27,.114,.492,b,h,'earthred')
        end.block(37.3,-.241,17.819,.498,b-.06,b+.344,'earthred')
    wall(l,(10.704,28.52),(10.704,46.09),b,h,[(4.31,1.54,2.302),(13.28,1.54,2.302)])
    wall(l,(6.4,28.61),(6.4,46.01),b,h,[(8.71,1.79,2.34)])
    l.block(13.18,37.3,4.578,.156,b,h,'roomwall')
    end=shift(l,1.702,0,pi/2)
    narrow(end,28.6,46.,0,b,h,6,'earthred',1)
    for x in (3.2,4.784):
        l.block(x,30.42,1.418,3.362,b,h,'base')
        l.block(x,32.133,1.21,.089,b,b+2.23,'inox')
        l.block(x,32.183,.035,.044,b,b+2.23,'graphite')
    for i,(a,y) in enumerate(((20.8,28.4),(46.2,53.4))):
        sloped(l,a,y,z+i*g.MID,z+(i+1)*g.MID)


def over(l):
    # The mass on the roof stays outside the five storey selections.
    for r,z in ((sh.union(g.SOUTH,g.TIP),0.),(g.WEST,g.MID),(g.WING,g.NORTH)):
        solid(l,r,z+H-.796,z+H-.569,'earthred','roof')
        solid(l,ring(r,.282),z+H-.578,z+H-.049,'earthred')
        cap=r.buffer(.039,join_style=2)
        solid(l,ring(cap,.357),z+H-.049,z+H,'lapjoint')
    for i,(a,b) in enumerate(((20.8,28.4),(46.2,53.4))):
        sloped(l,a,b,H-.496+i*g.MID,H-.496+(i+1)*g.MID,True)
    for y,lift in ((10.45,0.),(61.82,g.NORTH)):
        for x in (2.9,21.7,55.61,68.14):
            for i in range(3):
                u=x+i*.784
                l.block(u,y,.672,1.19,H+lift-.554,H+lift-.153,'framegrey')
                l.block(u,y,.556,1.09,H+lift-.154,H+lift-.117,'grate')
                for j in range(5):
                    l.block(u,y-.42+j*.21,.54,.059,H+lift-.118,H+lift-.073,'inox')
    b=g.NORTH+g.P['east_height']
    solid(l,g.FRONT,b-.97,b-.26,'limestonegrey','roof')
    solid(l,ring(g.FRONT,.27),b-.27,b,'framegrey')
    # White characters mounted just below the north parapet, as in GOPEN-01.
    l.block(8.97,70.32,17.78,.369,g.NORTH+H-1.27,g.NORTH+H-.063,'earthred')
    l.sign('地球科学楼',7.494,70.586,g.NORTH+H-.676,1.106,'milk',turn=pi,spacing=1.14,relief=.066)


def plates(l,n,z,t):
    for south,unit in [(True,sh.union(g.SOUTH,g.TIP)),(False,g.WING)]:
        lift=0 if south else g.NORTH
        b,h=z+lift,t+lift
        holes=[]
        for x,y in g.STAIRS[:2] if south else g.STAIRS[2:]:
            opening=g.stairhole(x,y)
            if n>1 or not south:holes.append(opening)
            if n<5:turn_stair(l,x,y,b,g.LEVELS[n]-z,g.SW,g.SD)
            stair_barrier(l,x,y,b,g.SW,g.SD,entry=(n==1 and south),top=n==5)
            l.block(x,y+g.SD+.057,g.SW,.115,b,h,'roomwall')
        if n==1:
            # Perimeter skirts bridge the irregular terrain, leaving B1 open.
            solid(l,ring(unit,.226),b-1.28,b-.17,'earthshade')
        # Only set back the slab where the two narrow north window rows
        # project. Keep continuous supports at all corridor transitions.
        plate=unit.difference(sh.union_all(holes))
        if not south:plate=plate.difference(box(-.1,70.439,7.08,70.59))
        solid(l,plate,b-.207,b,'base','creamfloor')
        if not south and n<=2:solid(l,g.FRONT,b-.206,b,'limestonegrey','creamfloor')
        cy=10.464 if south else 61.977
        for s in (-1,1):
            l.block(unit.bounds[2]/2,cy+s*1.267,unit.bounds[2]-.32,.134,b+.001,b+.008,'granito')


def main(m,shape,n,h):
    l=start(m)
    over(l)
    earth_garage.draw(l)
    for i,z in enumerate(g.LEVELS,1):
        top=g.LEVELS[i] if i<5 else H-.794
        with room(l,i,'两翼楼板、框架、楼梯与坡廊',refs='JJWP1107 / JJWP1107-01 / GOPEN-01 / XDCAD',
                  evidence='总图与竣工照＋分层推断') as r:
            plates(r,i,z,top)
            link(r,i,z,top)
        with room(l,i,'深窗、挑边与北门石材围护',refs='GOPEN-01 / JJWP1107-01 / XDCAD',
                  evidence='照片与总图开间拟合') as r:
            facade(r,i,z,top)
            south(r,i,z,top)
        earth_rooms.arrange(l,i,z,top-.201)
    with part(l,'院内绿地、入口台地与围边') as k:
        import earth_garden
        earth_garden.court(k)


def centre(m,shape,n,h):
    earth_hall.body(start(m))


def museum(m,shape,n,h):
    from interiors import geo_gallery
    geo_gallery.draw(start(m))


CUSTOM={g.MAIN:main,g.CENTRE:centre,g.MUSEUM:museum}
