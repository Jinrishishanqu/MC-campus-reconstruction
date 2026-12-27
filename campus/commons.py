


# Eastward order of the shop bays. 31 in total per SQUAREV. The allocation
# between the buildings is inferred from the lengths of their opposing walls.
BAYS=[(381465638,-539,12,359,1),(381465656,-576,19,374,-1)]
TRIM=['jade','inkblue','brass','cocoa','terra','light','red','charcoal']
BEDS=[(-551,16),(-537,8),(-510,14)]
GROUP='14 | 水榭与地标'


def plaza(ground):
    from geometry import Mesh,ring
    m=Mesh(GROUP,'麓南 · 升华学生生活服务广场',campus='LN',role='detail',
           basis='竣工记录、开业与档口照片，入口落差估计',
           refs='SQUAREV / SQUAREV-01 / SQUAREV-02 / SQUAREV-03 / SQUAREN-01 / SQUAREN-02 / SQUARE',
           notes='7、12 栋负一层原为架空层。按 2016 年竣工时的 31 个门面示意分配。东入口高出中庭约两米，未实测。')
    for i,x,count,n,d in BAYS:
        for k in range(count):
            u=x+4*k+2
            # Infill the former open ground floor. Its frontage faces inward.
            m.block(u,n+.86*d,3.99,2.13,-.1,3.45,'pewter')
            m.block(u,n+2*d,3.39,.14,.11,2.66,'shade')
            m.block(u+.74,n+2.12*d,1.42,.17,.11,2.55,'glass')
            for side in [-1,1]:
                m.block(u+side*1.82,n+2.12*d,.34,.77,-.39,3.58,'base')
                m.block(u+side*1.82,n+2.12*d,.41,.79,.07,.55,'charcoal')
            m.block(u,n+2.28*d,3.52,.44,2.6,3.37,TRIM[k%len(TRIM)])
            m.block(u,n+2.61*d,4,1.52,3.41,3.52,'sky')
            m.block(u+1.97,n+2.62*d,.09,1.56,3.38,3.56,'metal')
            m.block(u,n+3.42*d,4,.11,3.42,3.56,'charcoal')
    # Sloped access from the higher road to the east.
    for j in range(12):
        u=-496.5+j*.52
        m.block(u,366.5,.527,5,-.44,(j+1)/6,'gravel')
        if j%3==0:
            for d in (-2.49,2.49):
                m.block(u,366.5+d,.11,.11,j/6,1.2+j/6,'charcoal')
    for n in [364,369]:
        m.beam((-496.7,n,1.16),(-490.25,n,3.23),.11,'charcoal')
    for x,l in BEDS:
        m.block(x,366.5,l,3.35,-.12,.5,'stone')
        m.block(x,366.5,l-.39,2.86,.5,.56,'field')
        for dx in range(-l//2+2,l//2,4):
            m.prism(Point(x+dx,366.5).buffer(.72,quad_segs=2),.56,1.39,'hedge')
        for d in (-1,1):
            for side in (-1,1):
                u=x+side*(l/2-2.3)
                m.block(u,366.5+2.13*d,2.88,.58,.35,.54,'wood')
                for du in [-1,1]:m.block(u+du,366.5+2.13*d,.17,.51,0,.39,'dark')
    for u in [-558,-542,-518,-504]:
        for n in [364,369]:
            m.block(u,n,.11,.11,0,2.61,'charcoal')
            m.block(u,n,.52,.52,2.51,3.02,'ivory')
            m.block(u,n,.66,.66,3.02,3.12,'base')
    for radius,z,h in [(2.7,0,.52),(1.05,.51,1.25)]:
        circle=Point(-525.5,366.5).buffer(radius,quad_segs=9)
        m.prism(ring(circle,.23),z-.12,h,'stone')
        m.prism(circle.buffer(-.18),z,h-.09,'sky')
    m.block(-525.5,366.5,.18,.18,1.15,1.86,'sky')
    for x in [-566.3,-563.1]:
        for n in [361.5,365,368.5,372]:
            m.block(x,n,.34,.34,-.39,3.15,'brick')
        m.block(x,366.5,.25,12.58,3.08,3.34,'tile')
    for i in range(18):m.block(-564.7,360.51+i*.71,4.72,.15,3.34,3.56,'ivory')
    m.finish()


def gate(ground):
    from geometry import Mesh
    from buildings import Local
    m=Mesh(GROUP,'潇湘 · 丰顺路南门',campus='XX',role='detail',basis='基建处正视照与南界道路',
        refs='SOUTHG / SOUTHG-01 / SOUTHG-02 / way/382983073',
        notes='2024 年启用。由穿越校界的道路和邻楼推测门位。以白色横檐、门亭和校名石为识别特征，细部未测。')
    y=ground(177,-880)
    l=Local(m,177,-880,radians(-2.1))
    l.block(-15,1,17.6,6.51,y-.64,y+4.58,'charcoal')
    l.block(-14.3,-2.37,14.77,.24,y-.3,y+1.01,'pewter')
    l.block(-15.1,.41,19.11,8.36,y+4.17,y+5.39,'tile')
    l.block(-24,-1.15,.92,5.14,y-.67,y+4.8,'tile')
    l.block(-20.76,-2.71,2.36,.6,y-.4,y+4.83,'slate')
    for x in [-17.6,-14.26,-10.92]:
        l.block(x,-2.33,1.75,.22,y+1.46,y+3.25,'shade')
        l.block(x,-2.49,.07,.11,y+1.46,y+3.25,'metal')
    l.block(-7.3,-2.36,1.45,.29,y,y+3.45,'glass')
    for i in range(6):
        l.block(9.69+i*2.92,-.53,2.48,1.86,y-.48,y+3.79,'slate' if i%2 else 'charcoal')
    l.block(11.38,-2.48,10.24,1.54,y-.5,y+2.47,'stone')
    l.sign('中南大学',11.38,-3.31,y+1.48,1.06,'ink',spacing=1.93)
    for x in [-5,0,5]:
        l.block(x,-2,1.15,6.99,y-.56,y+.2,'base')
        l.block(x,-2,.23,.26,y+.18,y+2.66,'metal')
        l.block(x,-2,.83,.4,y+2.52,y+3.47,'inkblue')
    m.finish()


def terrace(ground):
    from geometry import Mesh
    from buildings import Local
    m=Mesh(GROUP,'岳麓山 · 图书馆前升旗台',campus='YL',role='detail',
           refs='FLAG / FLAGMB-03 / FLAGC-02 / FLAGE-01 / FLAGM-01 / YL3-09',
           basis='观礼区通知与双向实景',notes='台阶向北接云麓园，南面临池。尺寸与旗杆高度估计。')
    u,v=-898,1520
    z=ground(u,v)
    a=radians(8.2)
    l=Local(m,u,v,a)
    l.block(0,-.3,5.9,5.4,z-1.43,z+.89,'pewter')
    for j in range(3):
        l.block(0,2.64+.48*j,5.85,.49,z-.16,z+.72-j*.16,'tile')
    l.block(0,0,.24,.24,z+.89,z+21.8,'metal')
    # The tour shows the masonry and pole outside of a ceremony.
    l.block(0,0,.32,.32,z+21.78,z+22.04,'brass')
    for d in (-1,1):
        x,y,_=l.xyz(d*28,8,0)
        s=ground(x,y)
        m.block(x,y,.25,.25,s-.45,s+16.46,'tile')
        m.block(x,y,1.8,1.3,s+16.14,s+16.85,'metal',a)
        m.block(x,y,1.94,1.42,s+16.85,s+17.14,'tile',a)
    m.finish()


def draw(ground):
    plaza(ground)
    gate(ground)
    terrace(ground)
"""The sloping entrance to Shenghua, the southern gate and the Yuelu flag terrace."""
from math import radians
from shapely.geometry import Point
