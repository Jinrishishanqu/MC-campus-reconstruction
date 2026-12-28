"""中南讲堂. The mapped point and the event photos constrain different things."""

REFS='ZNMAP / ZNMPB / ZNTUAN-01 / ZNDII-01 / ZNSH-01 / ZNSH-04 / ZNGRAD-02'


def model():
    from geometry import Mesh
    m=Mesh('19 | 潇湘场馆剖看','中南讲堂 · 舞台与座席',campus='XX',role='inside',
           parent_osm='way/272333087',unit='1F',storey=1,part='中南讲堂舞台与座席',ceiling=False,
        refs=REFS,basis='点位、活动实景与功能拟合',
        notes='南翼位置由地图与资生院活动区核对。棕红座席、木饰面和浅墙取自典礼实景。舞台朝向、走道和排数示意。')
    def cub(x,z,w,d,b,t,p):m.block(x,-z,w,d,b,t,p)
    cub(352,555,49,45,0,.4,'courtwood')
    cub(352,540,48,7,.4,.46,'base')
    cub(352,538,47,.46,.41,4.7,'ivory')
    for s in (-1,1):
        x=352+s*23
        cub(x,556,.45,43,.36,6.7,'honey')
        for i in range(8):
            cub(x-s*.4,536+i*5.6,.76,.67,.36,6.7,'tile')
        for z in [546,561,569]:
            cub(x-s*.38,z,.57,2.7,.36,3.1,'wood')
            cub(x-s*.68,z,.15,.12,.52,2.93,'brass')
        for z in [537,576]:
            cub(x-s*.38,z,.57,3.7,.38,6.8,'ivory')
    cub(352,574,44,7.6,.4,1.38,'tile')
    cub(352,575,44,1.3,1.38,8.8,'ivory')
    cub(352,574,32,.6,1.64,8.79,'red')
    for s in (-1,1):
        for i in range(12):
            cub(352+s*(16.25+.38*i),573.5,.4,.93+(i%2)*.36,1.4,8.8,'brass')
        for j in range(5):
            cub(352+s*19,570.3-.36*j,4.2,.4,.4,1.22-j*.174,'tile')
    cub(366,571.7,1,.8,1.36,2.38,'wood')
    cub(366,571.7,1.35,1,2.36,2.51,'wood')
    for i in range(19):
        z=566-i*1.16-(i>8)*1.72
        h=.41+.054*i
        cub(352,z,41,1.23,.33,h,'courtwood')
        for j in range(-23,24):
            if abs(j) in (10,11,22):continue
            x=352+j*.836
            cub(x,z,.68,.66,h,h+.48,'cocoa')
            cub(x,z-.31,.7,.19,h+.31,h+1.05,'terra')
            cub(x+.346,z,.075,.49,h+.45,h+.63,'wood')
    from xiao_grade import PADS
    ob=m.finish()
    ob.location.z=PADS[272333087]
    ob['base_m']=float(ob.location.z)
