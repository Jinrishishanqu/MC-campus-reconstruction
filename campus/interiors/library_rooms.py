"""Reader services, stacks, report hall and offices.

Room numbers from the live service guide are not compass directions. Where
the maintenance drawing and the service guide use different names, the
fit is labeled and no room number is put on an uncertain door.
"""
from math import pi
import numpy as np
from craft import sash
from .core import room,shift,panel,item,flight
from .library_skin import window_wall
from . import library_plan as p

READ='YRCAD / YRTIMES / YRLAY'
FIT='YRCAD / YRTIMES / YRLAY / YR2019'


def glazed(l,a,b,y,z,t,doors,label='',key='libraryblue'):
    panel(l,a,b,y,z,t,holes=[(x,1.862,z,z+2.626) for x in doors])
    for x in doors:
        for s in p.SIDES:
            l.block(x+.908*s,y,.054,.219,z,z+2.641,'ylalu')
            k=shift(l,x+.85*s,y,-s*1.48)
            sash(k,-s*.408,0,z+.016,.818,2.238,1,1,trim='ylalu',pane='sheetglass')
            k.block(-.78*s,.054,.029,.051,z+.803,z+1.313,'inox')
        sash(l,x,y,z+2.243,1.811,.377,2,1,trim='ylalu',pane='iceglass')
        if label:
            l.block(x,y,2.28,.219,z+2.751,z+3.149,key)
            for s in p.SIDES:
                l.sign(label,x,y+.116*s,z+2.947,.196,'pearl',turn=pi if s>0 else 0)


def meeting(l,x,y,z,span=4.7):
    l.block(x,y,span,1.447,z+.655,z+.746,'walnut')
    l.block(x,y,span-.12,1.276,z+.743,z+.771,'leather')
    l.block(x,y,span-.632,.237,z+.77,z+.782,'ylindigo')
    for s in p.SIDES:
        l.block(x+.37*span*s,y,.267,1.002,z,z+.713,'conference')
        for u in np.arange(-span*.418,span*.44,.932):
            item(l,'council',x+u,y+s*1.086,z,pi if s>0 else 0)
            l.block(x+u,y+s*.437,.227,.301,z+.768,z+.781,'parchment')


def basement(l,z,t):
    with room(l,-1,'地下层 · 南翼箱形基础',refs='YRCAD',evidence='现状平面与原图',
              notes='保留负六米层、箱形分格、通道与双梯。设备和管线不展开。') as r:
        for x in (-35.753,35.753):
            r.block(x,-16.16,.362,14.795,z,t,'base')
        for y in (-23.41,-8.916):
            r.block(0,y,71.85,.286,z,t,'base')
        for s in p.SIDES:
            for x in (5.625,13.125,20.625,28.125):
                r.block(s*x,-20.1,.216,6.56,z,t,'sectionwall')
                if x>=20:r.block(s*x,-11.55,.235,5.233,z,t,'sectionwall')
            a,b=sorted((s*13.125,s*35.857))
            panel(r,a,b,-14.325,z,t,holes=[(s*x,1.717,z,z+2.43) for x in (16.452,24.3,32.)])
        panel(r,-35.79,35.79,-16.728,z,t,
              holes=[(x,1.551,z,z+2.337) for x in (-31,-25,-15,-1.5,15,25,31)])


def assembly(l,z,t):
    with room(l,1,'报告厅与休息前厅',refs='YRCAD',evidence='图中房间边界，排椅拟合',
              notes='一层中部报告厅与两侧室外花园。席数、舞台、设备及其颜色为示意。') as r:
        for s in p.SIDES:
            k=shift(r,s*8.025,0,pi/2)
            window_wall(k,-8.435,10.215,0,z,t,[(v,1.5,1.28,1.796,2) for v in (-5.06,4.79,8.)],
                        [(.849,2.126,2.398)])
            r.block(s*9.16,-8.895,2.46,.24,z,t,'ylstone')
            r.block(s*9.12,10.215,2.36,.24,z,t,'ylstone')
        glazed(r,-8.048,8.048,-8.435,z,t,[-5.882,5.882],'报告厅')
        panel(r,-8.048,8.048,10.215,z,t,holes=[(x,1.41,z,z+2.3) for x in (-6.59,6.59)])
        r.block(0,7.649,10.331,4.305,z,z+.52,'oak')
        for x in (-5.714,5.714):
            flight(r,x,5.494,z,1.039,1.126,.52,3,'timber',sides=(),full=True)
        r.block(0,9.842,10.731,.342,z+.48,t-.252,'walnut')
        r.block(0,9.629,7.146,.151,z+1.05,t-.413,'frameblack')
        r.block(0,9.546,6.88,.023,z+1.139,t-.523,'boardlight')
        r.block(-3.76,6.538,.873,.584,z+.519,z+1.666,'timber')
        r.block(-3.76,6.538,1.028,.69,z+1.639,z+1.72,'walnut')
        for j in range(10):
            for x in (-4.53,0,4.53):
                item(r,'audience',x,-5.861+j*1.047,z,variant=(6,.558))
        for x in (-12.27,12.27,-19.,19.):
            item(r,'libplant',x,-20.56,z)
    with room(l,1,'首层 · 研讨、会务与采编',refs='YRCAD',evidence='维修前平面，家具推定',
              notes='西北研讨与西南会议，东侧采编与加工，依据为图上旧功能。') as r:
        for s in p.SIDES:
            k=shift(r,13.125*s,0,pi/2)
            glazed(k,-21.335,-14.58,0,z,t,[-15.88])
            a,b=sorted((13.125*s,35.685*s))
            glazed(r,a,b,-16.917,z,t,[s*17.58,s*26.428,s*30.108])
            for x in (20.625,28.125):
                r.block(x*s,-12.932,.167,8.026,z,t,'roomwall')
                panel(shift(r,x*s,0,pi/2),10.34,17.60,0,z,t,holes=[(16.678,1.554,z,z+2.28)])
            for x in (16.8,24.54,31.793):
                if s<0:meeting(r,-x,-12.961,z,4.33)
                else:
                    for v in (-14.728,-11.243):item(r,'libdesk',x,v,z,variant=1)
                item(r,'libdesk',x*s,13.986,z)
            a,b=sorted((8.168*s,35.78*s))
            glazed(r,a,b,17.876,z,t,[s*x for x in (10.82,16.675,24.619,31.854)],'研讨室' if s<0 else '')
            for x in (8.176,13.125,20.625,28.125):
                r.block(x*s,21.683,.168,7.527,z,t,'roomwall')
            for x in (16.8,24.432,31.822):
                if s<0:meeting(r,-x,21.672,z,4.49)
                else:item(r,'libdesk',x,21.89,z,variant=2)
        for x in (-3.039,3.039):
            item(r,'liblow',x,20.218,z,pi/2)


def services(l,z,t):
    with room(l,2,'入口大厅 · 总服务台与新书阅览区',refs=FIT,evidence='图纸、服务表、2019 改造记录',
              notes='入口为二楼，东侧总服务台位置有依据。门禁、自助机数量及屏幕次序为拟合。') as r:
        for x in (-3.61,-1.82,1.82,3.61):
            r.block(x,-18.832,.264,1.135,z,z+.926,'ylalu')
            r.block(x,-18.832,.272,1.146,z+.918,z+.978,'ylindigo')
            r.block(x,-19.209,.158,.192,z+.972,z+.988,'aqua')
            r.block(x,-18.801,.081,.638,z+.976,z+1.308,'iceglass')
        for x in (-4.288,4.288):
            item(r,'libplant',x,-19.778,z)
        r.block(0,-17.49,9.779,.206,z+4.114,z+4.902,'frameblack')
        r.block(0,-17.61,9.461,.051,z+4.252,z+4.759,'libred')
        r.sign('中南大学图书馆',0,-17.649,z+4.507,.312,'lampgold',spacing=1.684)
        k=shift(r,5.826,-2.028,-pi/2)
        k.block(0,0,7.658,1.178,z,z+.875,'leather')
        k.block(0,0,7.749,1.295,z+.86,z+.936,'ylstone')
        k.block(0,-.604,7.492,.04,z+.117,z+.762,'paleoak')
        k.block(0,-.63,2.502,.031,z+.235,z+.651,'libraryblue')
        k.sign('总服务台',0,-.653,z+.451,.224,'parchment',spacing=1.333)
        for s in p.SIDES:k.block(s*3.41,.932,.779,1.423,z,z+.929,'oak')
        for x in (-2.32,0,2.32):
            item(k,'council',x,1.234,z,pi,2)
            k.block(x,.273,.182,.164,z+.924,z+1.229,'graphite')
            k.block(x,.299,.535,.064,z+1.108,z+1.482,'ylindigo')
            k.block(x,.34,.468,.026,z+1.14,z+1.449,'ylteal')
        for y in (-4.938,-3.346,3.727,5.373):
            item(r,'libcheck',-6.54,y,z,pi/2)
        for y in (4.621,7.621):
            for x in (4.81,7.481):item(r,'liblow',x,y,z,variant=2)
        for x in (-5.92,-3.466,2.662):
            item(r,'libplant',x,6.532,z)
        # Three landscape panels and six portrait screens were reported.
        for j in range(9):
            s=-1 if j<4 else 1
            y=-14.045+(j%4 if s<0 else j-4)*1.271
            w,h=(1.116,.654) if j in (1,5,7) else (.644,1.159)
            k=shift(r,s*5.122,y,-s*pi/2)
            k.block(0,.076,.074,.152,z+2.92,z+3.06,'ylalu')
            k.block(0,0,w,.083,z+2.953-h/2,z+2.953+h/2,'ylindigo')
            k.block(0,-.05,w-.067,.027,z+2.991-h/2,z+2.912+h/2,'ylteal')
            for m in range(3):
                k.block(-.031,-.07,w*.623,.013,z+2.857+.084*m,z+2.878+.084*m,'paperedge')
        for s in p.SIDES:
            # Two walls support the screens, with open transverse stair entrances.
            k=shift(r,s*5.28,0,pi/2)
            panel(k,-14.592,-8.537,0,z,t,holes=[(-10.435,2.86,z,z+2.5)])
            for v in (-15.917,18.878):
                k=shift(r,s*13.125,0,pi/2)
                y0,y1=(-21.327,-14.498) if v<0 else (10.219,25.526)
                title='阅览室' if v<0 else ('红旗书吧' if s>0 else '阅览室')
                glazed(k,y0,y1,0,z,t,[v],title,'libred' if s>0 else 'libraryblue')
            for x in (16.144,19.022,22.298,25.92,29.946,33.15):
                for v in (-19.62,-13.687,-10.788):
                    item(r,'libdesk',x*s,v,z,variant=int(x)%3)
        r.block(5.634,2.12,3.068,.114,z+2.715,z+3.202,'libraryblue')
        r.sign('新书阅览区',5.634,2.051,z+2.947,.239,'pearl')
        for x in (4.451,6.784):
            r.block(x,2.12,.018,.02,z+3.185,t,'ylalu')


def reading(l,z,t):
    with room(l,2,'原电子阅览室 · 红旗书吧与特色阅览区',refs=FIT,evidence='区域有据，东西分配与席位推定',
              notes='两间原电子阅览室据 2019 报道更新。218 与 222 的确切左右分配未核。布置采用有桌面插座的四人组，不据此计算现有席位。') as r:
        for s in p.SIDES:
            for j,x in enumerate((15.79,17.95,22.43,24.45,26.48,29.95,32.,34.062)):
                for i,y in enumerate((11.833,14.529,17.112,20.782,23.487)):
                    item(r,'libdesk',s*x,y,z,variant=(j+i)%3)
            for x in (19.301,27.828):
                for y in (12.172,21.995):item(r,'liblow',s*x,y,z,variant=1)
            for v in (14.785,22.039):
                item(r,'libplant',s*13.915,v,z)
            k=shift(r,s*35.652,19.203,-s*pi/2)
            k.block(0,0,6.062,.118,z+.847,z+3.354,'libred' if s>0 else 'readgreen')
            k.sign('红旗书吧' if s>0 else '阅览室',0,-.077,z+2.169,.49,'parchment',spacing=1.314)


def collections(l,n,z,t):
    label={3:'三层阅览与过刊 · 北侧工科书库',4:'四层阅览与工具书 · 北侧综合书库',
           5:'五层阅览及北侧自然科学书库',6:'六层阅览与北侧密集书库'}[n]
    with room(l,n,label,refs=READ,evidence='现状图逐排量取，功能参照馆藏布局',
              notes='按现状图 0.6 米外框定位，长短排与中心距保留。书架高度、层板数量、藏书细节与阅览桌椅为示意。') as r:
        for x,y0,y1 in p.stacks(n):
            item(r,'librow',x,(y0+y1)/2,z,variant=(round((y1-y0)*1000),n==6))
        for s in p.SIDES:
            for y in (-7.004,7.968):
                if s>0:item(r,'libplant',8.835,y,z)
            item(r,'libplant',4.242*s,15.124,z)
            if n in (3,4):
                for v in (-23.085,-20.195):
                    item(r,'libdesk',11.822*s,v,z,pi/2,1)
            else:
                for j,x in enumerate((15.81,18.431,22.63,25.997,30.102,33.49)):
                    for k,y in enumerate((-23.681,-20.785,-17.9,-14.746,-11.523)):
                        item(r,'libdesk',x*s,y,z,variant=(j+k)%3)
                for y in (-22.026,-13.883):
                    item(r,'liblow',28.11*s,y,z,variant=n%2)
        if n==4:
            glazed(r,-9.361,9.361,-18.675,z,t,[0],'检索工具书阅览室')
            for x in (-7.245,-4.112,4.112,7.245):
                item(r,'liblow',x,-20.585,z,pi/2,1)
        if n>=5:
            for x in (-6.5,-3.41,3.41,6.5):
                item(r,'libdesk',x,-19.404,z,variant=1)
        if n==3:
            for x in (-4.112,0,4.112):item(r,'libdesk',x,22.012,z,variant=2)


def offices(l,n,z,t):
    label={7:'南楼 · 文献与检索教学空间',8:'南侧外文阅览、整理及会议空间',9:'顶层接待与办公'}[n]
    with room(l,n,label,refs=READ if n==8 else 'YRCAD',evidence='维修前房间分区，家具推定',
              notes='南侧外文区由服务表和原图交叉确认。上层其他功能依图中旧名称，桌椅、柜体位置为拟合。') as r:
        limit=16.87 if n==9 else 35.78
        for s in p.SIDES:
            if n==9:continue
            limits=(13.125,20.625,28.125,35.792)
            for i in range(3):
                a,b=sorted((s*limits[i],s*limits[i+1]))
                x=(a+b)/2
                if n==8 and i==2 and s>0:
                    glazed(r,a,b,-16.575,z,t,[x])
                    meeting(shift(r,x,-20.447,pi/2),0,0,z,5.16)
                else:
                    glazed(r,a,b,-16.575,z,t,[x])
                    item(r,'libdesk',x,-20.672,z,variant=1)
                if i<2:r.block(s*limits[i+1],-20.446,.179,7.83,z,t,'roomwall')
                glazed(r,a,b,-14.563,z,t,[x])
                item(r,'libdesk',x,-11.716,z,variant=2)
                if i<2:r.block(s*limits[i+1],-11.736,.175,5.591,z,t,'roomwall')
            r.block(s*13.125,-20.502,.182,7.998,z,t,'roomwall')
        if n==9:
            for a,b in ((-16.868,-5.625),(-5.625,5.625),(5.625,16.868)):
                x=(a+b)/2
                glazed(r,a,b,-16.575,z,t,[x])
                meeting(r,x,-20.06,z,5.23)
            for s in p.SIDES:r.block(s*5.625,-19.849,.216,6.472,z,t,'roomwall')
        else:
            glazed(r,-13.125,13.125,-16.575,z,t,[-4.22,4.22],
                   '外文图书阅览室' if n==8 else '')
            for x in (-10.88,-7.913,-4.99,-2.057,2.057,4.99,7.913,10.88):
                for y in (-18.92,-21.84):
                    if n==7 and abs(x)<9.37 and y<-21:continue
                    item(r,'libdesk',x,y,z,variant=(int(abs(x))+n)%3)
            if n==8:
                for x in (-6.774,-3.46,0,3.46,6.774):
                    item(r,'liblow',x,-23.71,z,pi/2,2)
        for s in p.SIDES:
            k=shift(r,s*(limit-.02),0,pi/2)
            window_wall(k,-24.644 if n==9 else -25.695,-8.895,0,z,t,
                        [(v,1.5,1.15,1.5,2) for v in (-12.525,-15.525,-18.525,-21.325)])
        window_wall(r,-limit,limit,-8.895,z,t,
                    [(x,1.66,.882,1.959,2) for x in np.arange(-limit+1.9,limit-1.3,3.75)
                     if not (6.34<abs(x)<14.)],[(0,1.623,2.381)] if n==7 else [])
