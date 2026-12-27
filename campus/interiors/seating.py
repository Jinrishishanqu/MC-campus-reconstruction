"""Third Teaching Building, items 1, 3 and 9 from the 2025 quotation.

Use the upright overall box for 407, nominal pitch for 403, and the
unoccupied desk enclosure for study. Counts are proposals, not inventory.
"""
from .core import LIBRARY,item,room,ceiling_grid,pipe
from .classroom import lobby_door

REFS='M3SET / M3SIZE'


def seat407(l,k):
    # Auditorium chair, 660 mm wide, 550 mm front-back and 950 mm high.
    l.block(0,-.137,.456,.151,.221,.283,'pendant')
    for s in (-1,1):
        x=s*.286
        l.block(x,0,.077,.413,0,.038,'graphite')
        l.beam((x,0,.033),(x,-.062,.59),.065,'pendant',.091)
        l.block(s*.29,.016,.08,.425,.576,.646,'walnut')
        l.block(x,-.035,.067,.269,.264,.562,'fabricgrey')
    l.block(0,.047,.491,.456,.354,.455,'denim')
    l.block(0,.039,.456,.412,.446,.477,'denim')
    l.beam((0,-.172,.334),(0,-.222,.866),.514,'denim',.096)
    l.block(0,-.225,.472,.096,.811,.918,'denim')
    l.block(0,-.226,.378,.091,.909,.95,'denim')
    l.block(0,-.243,.384,.064,.522,.817,'indigo')
    l.block(0,-.273,.103,.004,.715,.744,'brass')
    for s in (-1,1):l.block(s*.232,-.226,.023,.047,.579,.854,'cadet')


def seat403(l,k):
    # The adjacent assemblies share a 520 mm pitch, the writing shelf
    # occupies the front 300 mm of its 820 mm open depth.
    for x in [-.196,.196]:
        l.block(x,.041,.041,.554,0,.048,'graphite')
        l.beam((x,-.199,.018),(x,-.332,.653),.037,'pendant')
        l.block(x,.243,.037,.047,.028,.737,'pendant')
        l.beam((x,-.297,.336),(x,.242,.351),.041,'graphite')
    l.block(0,-.109,.454,.375,.391,.44,'laminate')
    l.beam((0,-.314,.41),(0,-.377,.803),.468,'vintagedesk',.064)
    l.block(0,.26,.516,.300,.706,.75,'paleoak')
    l.block(0,.389,.499,.037,.401,.71,'vintagedesk')
    l.block(0,.243,.455,.227,.557,.586,'walnut')


def carrel(l,k):
    # One metre study desk with a high partition on three sides.
    for x in (-.487,.487):
        l.block(x,0,.026,.6,0,1.1,'paleoak')
        l.block(x,-.286,.026,.028,.024,1.051,'deskedge')
    l.block(0,0,.974,.593,.723,.76,'laminate')
    l.block(0,.279,.961,.039,.167,1.099,'bookcase')
    l.block(0,.259,.956,.008,.773,1.088,'creambrick')
    l.block(.331,.241,.194,.041,.818,.884,'pearl')
    for x in [.282,.377]:
        for u in (-.011,.011):l.block(x+u,.217,.007,.009,.844,.862,'graphite')
    if k:
        l.block(-.207,.016,.336,.242,.759,.784,'inkblue')
        l.block(-.207,.014,.329,.241,.783,.79,'milk')
        l.block(.092,.034,.017,.191,.764,.781,'graphite')


def studychair(l,k):
    for s in (-1,1):
        x=.268*s
        pipe(l,[(x,-.201,.018),(x,.233,.018),(x,.244,.064),(x,.195,.598),
                (x,.144,.627),(x,-.21,.627),(x,-.257,.564)],.017,'chrome',8)
        l.block(x,0,.064,.334,.616,.652,'castor')
    l.block(0,.026,.509,.442,.372,.451,'fabricgrey')
    l.beam((0,-.213,.344),(0,-.261,.851),.492,'pendant',.051)
    l.beam((0,-.187,.524),(0,-.225,.826),.448,'jacket',.034)
    l.block(0,.082,.553,.081,.324,.384,'pendant')


LIBRARY.update(seat407=('407 礼堂会议椅',seat407),seat403=('403 固定课桌椅',seat403),
               studycarrel=('自习室卡桌',carrel),bowchair=('自习弓形椅',studychair))


def seats(l,w,d,z,kind):
    if kind=='407':
        # Two blocks of six with a 1.10 m clear central aisle.
        for j in range(13):
            y=d-3.681-1.234*j
            for s in (-1,1):
                for i in range(6):item(l,'seat407',s*(.88+.66*i),y,z)
    else:
        # 6 x 10 + 3 x 11 places. Two lateral aisles.
        for j in range(9):
            y=d-2.768-j*1.434
            n=4 if j<6 else 5
            for i in range(n):item(l,'seat403',.52*(i-(n-1)/2),y,z)
            for s in (-1,1):
                for i in range(3):item(l,'seat403',s*(2.57+.52*i),y,z)


def carrels(l,n,z,t):
    note=('三楼自习室卡桌见 2025 年招标，规格取自中标附件第 1 页。'
          '位置和桌椅组合未经现场核实。椅型仅参考同单弓形椅，公告未给该房间的配椅数。')
    with room(l,n,'三楼自习室 · 74 张卡桌',refs=REFS,evidence='采购数与规格＋排布推定',notes=note) as r:
        lobby_door(r,0,17.27,1.781,1,z,t,'自习室',[1.283,15.902])
        for j in range(6):
            y=4.056+1.448*j
            nmid=6 if j==5 else 4
            for i in range(nmid):
                x=8.634+(i-.5*(nmid-1))*1.006
                item(r,'studycarrel',x,y,z,variant=int((j-i)%7==2))
                item(r,'bowchair',x,y-.758,z)
            for s in [-1,1]:
                for i in range(4):
                    x=8.634+s*(4.72+i*1.006)
                    item(r,'studycarrel',x,y,z,variant=int((i+j+2*s)%9==1))
                    item(r,'bowchair',x,y-.758,z)
    with room(l,n,'自习室格栅灯',refs=REFS,ceiling=True) as r:
        ceiling_grid(r,8.634,6.98,t-.038,17.022,10.167)
