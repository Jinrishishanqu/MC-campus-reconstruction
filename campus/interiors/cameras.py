"""Shared local coordinates for eye-level and exploded floor views.

No Blender import here. The offline viewer uses exactly the same eye points.
"""
from math import cos,sin,radians

CUTS={}
LIGHTS={}
INTERIOR={}
SPORT_LAYOUTS={'WalkBasketDrill':'basket','WalkVolleyDrill':'volley','Practice':'basket',
               'WalkSideShuttle':'basket','SideShuttle':'basket'}


def presets(views,streets):
    def building(owner,x,y,angle,base):
        a=radians(angle)
        def point(p):
            u,v,z=p
            return tuple(round(t,4) for t in (x+cos(a)*u-sin(a)*v,y+sin(a)*u+cos(a)*v,base+z))
        def cut(key,storey,title,target,width,azimuth,elevation,ratio=.66):
            assert key not in views,('Duplicate section view',key)
            views[key]=(point(target),width,angle+azimuth,elevation,ratio)
            CUTS[key]=(owner,storey)
            INTERIOR[key]=(owner,storey,title)
        def eye(key,storey,title,p,q,lens,lights=()):
            assert key not in streets,('Duplicate street view',key)
            streets[key]=(title,point(p),point(q),lens)
            name='Walk'+key
            INTERIOR[name]=(owner,storey,title)
            if lights:
                LIGHTS[name]=[(point(loc),power,size,color) for loc,power,size,color in lights]
        return cut,eye

    from . import teaching_views
    teaching_views.install(building)
    cut,eye=building(382863602,-353.10,1030.54,-83.7,12)
    cut('Auditorium',1,'麓南礼堂 · 观众席剖看',(0,1.4,4.3),73,65,52,.72)
    lamps=[((x,y,z),power,6.15,(1,.866,.734))
           for x in (-5,5) for y,z,power in ((-12,8.9,810),(.45,8.7,870),(10.72,8.74,1120),(19.85,8.35,1790))]
    eye('Audience',1,'麓南礼堂 · 观众席看舞台',(-5.68,-13.02,4.31),(.53,18.15,4.03),26,lamps)
    eye('Podium',1,'麓南礼堂 · 舞台望观众席',(4.62,16.21,3.25),(-2.86,-6.2,3.34),20,lamps)
    eye('Foyer',1,'麓南礼堂 · 门厅',(-9.41,-24.52,4.46),(8.51,-23.57,4.83),20,
        [((u,-23.7,6.12),430,3.42,(1,.95,.88)) for u in (-8,0,8)])
    eye('Hall',1,'楚怡路看礼堂',(-6.11,-52.7,1.79),(0,-27.4,5.2),22)
    INTERIOR.pop('WalkHall')

    cut,eye=building(289010341,-553.54,524.39,-31.74,4)
    for k,h,tag in [(-1,-3.74,'初加工间'),(1,.47,'一楼美食广场'),(2,5.15,'二楼快餐厅'),
                    (3,9.78,'三楼风味餐厅'),(4,14.42,'四楼餐厅')]:
        cut('Dining'+('B' if k<0 else str(k)),k,'二食堂 · '+tag,(0,28,h+1),
            75 if k<0 else 115,-9,55,.68)
    def fills(h):
        return [((x,y,h+3.8),158,3.85,(.918,.942,1)) for x in (-24,-14,-6,1,7,14,24)
                for y in (19.95,24.68,29.37)] + [((x,13.59,h+3.63),204,3.89,(.936,.958,1)) for x in (-25,25)]
    eye('Meals',1,'二食堂 · 一楼用餐区',(-.15,18.87,2.094),(-9.51,31.72,2.074),20,fills(.47))
    eye('Quick',2,'二食堂 · 二楼快餐厅',(6.97,22.29,6.87),(-5.87,25.02,6.31),22,fills(5.15))
    eye('Buffet',4,'二食堂 · 四楼自助区',(2.68,18.58,16.19),(8.46,24.72,15.88),19,fills(14.42))
    eye('Scissor',2,'二食堂 · 交叉外楼梯',(-11.42,5.37,6.83),(5.87,4.04,8.56),20)
    eye('Stage',1,'二食堂前坪',(-7.62,-24.25,1.68),(-.58,6.95,9.7),18)
    INTERIOR.pop('WalkStage')
    cut,eye=building(382796820,-534.57,736.50,5.44,6.83)
    cut('Stacks',1,'麓南三教 · 过刊室与门厅',(0,-.46,1.69),68,-2,55,.606)
    cut('Forum',4,'麓南三教 · 四层会议室',(0,-.67,13.5),68,-3,56,.607)
    def lightbox(x,y,z,n=3,spacing=6.05,energy=212):
        return [((x+(i-(n-1)*.5)*spacing,y+v,z+3.126),energy,4.486,(1,.943,.878))
                for i in range(n) for v in (-2.213,2.213)]
    eye('Stacks',1,'麓南三教 · 一层过刊室',(-14.202,-2.64,2.179),(-13.83,-10.967,1.622),
        18,lightbox(-14.86,-6.96,.438))
    eye('Reading',3,'麓南三教 · 三层图书阅览室',(-20.767,-3.013,10.043),(-12.038,-9.88,9.637),
        19,lightbox(-14.86,-6.96,8.382))
    eye('Seminar',4,'麓南三教 · 408 会议室',(16.438,-9.076,13.981),(4.268,-6.45,13.945),
        25,lightbox(14.835,-6.93,12.354))
    eye('Forum',4,'麓南三教 · 407 会议室',(-18.49,-4.656,14.084),(-4.36,-6.516,13.782),
        24,lightbox(-14.86,-6.93,12.354))
    eye('Chalk',3,'麓南三教 · 传统教室',(13.463,-5.382,10.038),(4.138,-7.237,9.975),
        24,lightbox(14.836,-6.93,8.382))
    eye('Sixth',6,'麓南三教 · 六楼报告厅',(-13.82,-7.682,21.948),(-4.322,-6.867,21.888),
        22,lightbox(-14.86,-6.93,20.298))
    eye('Carrels',3,'麓南三教 · 三楼自习室',(4.688,2.497,10.103),(10.362,10.94,9.673),
        20,lightbox(8.61,7.06,8.382,3,4.88,174))
    eye('Lecture403',4,'麓南三教 · 403 教室',(15.51,6.168,13.981),(.611,7.452,13.599),
        23,lightbox(8.61,7.06,12.354,3,4.88,191))
    cut('ThirdFloor',3,'麓南三教 · 三层阅览与实训室',(0,-.08,9.64),64,-3,59,.608)
    eye('Roundtable',5,'麓南三教 · 520 会议室',(15.78,3.649,17.973),(.66,7.548,17.874),
        21,lightbox(8.61,7.06,16.326,3,4.88))
    eye('Academy',1,'麓南三教 · 入口玻璃门',(.96,-22.728,1.774),(.91,-12.36,2.544),27,
        lightbox(0,-6.96,.438,1))
    INTERIOR.pop('WalkAcademy')
    eye('Immersive',3,'麓南三教 · 虚拟仿真实验室',(-15.92,6.984,10.721),(-.61,7.091,9.692),
        24,lightbox(-8.6,6.94,8.382,3,4.88,187))
    cut,eye=building(382786877,-388.94,752.85,4.7,4.12)
    cut('Law',2,'文法楼 · 二层一览',(.04,-3.15,5.669),128,-1,64,.564)
    cut('LawHall',1,'文法楼 · 123 报告厅',(.64,-26.59,1.717),41,0,63,.611)
    def rear(z):return [((x,y,z+2.674),209,4.3,(1,.894,.777))
                       for x in (-10.,-4.,2.15,6.8) for y in (-31.15,-26.96,-22.583)]
    for key,n,label,z in [('LawHall',1,'123',.724),('LawBlue',2,'221',4.334),('LawRed',3,'329',7.944)]:
        eye(key,n,'文法楼 · '+label+' 报告厅',(2.441,-29.869,z+1.693),(-12.769,-26.868,z+1.632),24,rear(z))
    eye('Humanities',2,'文法楼 · 230 会议室',(6.504,12.276,5.994),(19.121,13.692,5.918),
        22,lightbox(12.433,13.42,4.118,3,3.937,102))
    eye('Gilded',2,'文法楼 · 234 教室',(20.474,14.594,5.98),(33.084,12.955,5.712),
        22,lightbox(26.123,13.41,4.093,3,4.13,119))
    eye('Council',2,'文法楼 · 210 会议室',(-47.179,14.367,5.923),(-35.041,12.977,5.924),
        23,lightbox(-41.4,13.02,4.11,3,4.15,107))
    eye('First',1,'麓南一教 · 北门前坪',(-1.706,56.713,11.516),(-.379,16.042,7.517),13)
    eye('Forecourt',1,'麓南一教 · 由停车坪望主楼',(-2.211,47.216,1.566),(-.934,18.041,6.756),20)
    INTERIOR.pop('WalkForecourt')
    INTERIOR.pop('WalkFirst')

    cut,eye=building(382863566,-326.37,981.8,6.5,10.42)
    cut('Second',1,'麓南二教 · 一层一览',(.21,-1.488,1.703),121,-8,62,.522)
    eye('Class101',1,'麓南二教 · 101 教室推定',(-20.874,-6.734,2.136),(-6.471,-5.279,2.027),
        24,lightbox(-13.994,-5.622,.418,3,4.236,153))
    eye('Second',1,'麓南二教 · 门前',(-8.129,-30.913,.981),(.671,-10.731,6.93),16)
    INTERIOR.pop('WalkSecond')

    from .dorm_plan import FIVE,EIGHT
    for p in (FIVE,EIGHT):
        nm='五舍' if p.five else '八舍'
        code='Five' if p.five else 'Eight'
        cut,eye=building(p.owner,*p.origin,p.angle,p.grade)
        for j in (1,2,p.levels):
            cut(code+str(j),j,'麓南'+nm+' · '+str(j)+' 层',(0,0,p.elevation(j)+.86),
                p.span+10,0,67,.473)
        x=p.axis(8 if p.five else 11)
        z=p.elevation(2)
        cut(code+'Room',2,nm+' · 四人间与阳台',(x,5.516,z+.896),12.9,11,60,.823)
        eye(code+'Room',2,nm+' · 寝室内看阳台',(x,3.523,z+1.578),(x-.075,p.depth,z+1.338),
            15,[((x,4.541,z+2.77),78,1.36,(1,.935,.821)),((x,6.824,z+2.81),102,1.74,(1,.944,.884))])
        eye(code+'Hall',2,nm+' · '+('中走廊' if p.five else '东侧敞开式外廊'),
            (-29.556,-.034,z+1.618),(-7.57,.13,z+1.33),18,
            [((u,0,z+2.76),117,1.757,(1,.939,.866)) for u in (-28,-21,-14,-7,0,7,14,21,28)])
        u=p.hall[0]
        cut(code+'Foyer',1,nm+' · 入口高差与值班室',(u,-6.31,p.plinth+.68),23,12,64,.81)
        cut(code+'Club',2,nm+' · 活动室与雨棚',(u,-5.44,z+.58),21,-9,62,.78)
        loc=(u+2.81,-4.989,z+1.57) if p.five else (u+6.499,-2.107,z+1.572)
        target=(u-5.913,-4.95,z+1.34) if p.five else (u+.238,-5.641,z+1.250)
        eye(code+'Club',2,nm+' · '+('活动室维修课堂' if p.five else '220 活动室'),loc,target,19,
            [((u+x,v,z+2.618),129,1.96,(1,.958,.918)) for x in (-4,-.24,2.56,5.25)
             for v in (-6.18,-3.3)])
        outside=(u+2.64,-22.949,3.757) if p.five else (u+1.439,-22.342,1.871)
        eye(code+'Front',1,nm+' · 主入口',outside,(u,-7.845,5.835),16)
        INTERIOR.pop('Walk'+code+'Front')
        eye(code+'Lobby',1,nm+' · 门厅',(u,-6.927,p.plinth+1.24),(u+.36,.32,p.plinth+1.449),
            18,[((u,v,p.plinth+2.73),327,2.644,(1,.947,.859)) for v in (-7,-3,.25)])
        eye(code+'Stairs',3,nm+' · 楼梯间',(p.stairs[0],p.side*1.066,p.elevation(3)+1.633),
            (p.stairs[0],p.side*5.983,p.elevation(3)+1.634),19,
            [((p.stairs[0],p.side*v,p.elevation(3)+2.82),103,2.3,(1,.931,.866)) for v in (1,4.4)])

    from . import taohua_plan as tc
    cut,eye=building(tc.OWNER,*tc.ORIGIN,tc.ANGLE,tc.BASE)
    for n in (1,2,3,6):
        cut('Peach'+str(n),n,'桃花 C 栋 · '+str(n)+' 层',
            (0,-1.,tc.FLOOR[n-1]+1.13),68,0,68,.486)
    z=tc.FLOOR[2]
    cut('PeachBays',3,'桃花 C · 四人与六人间',(-17.,.13,z+.68),33,-6,62,.76)
    cut('PeachCore',2,'桃花 C · 洗衣房与端梯',(24.95,-.15,tc.FLOOR[1]+1.),22,23,63,.86)
    cool=(.823,.936,1.)
    warm=(1.,.922,.827)
    for key,title,x,y,d in [('PeachSix','六人间',-16.2,.15,1),('PeachFour','四人间',-12.6,-1.95,-1)]:
        eye(key,3,'桃花 C · '+title,(x+.019,y+d*2.963,z+1.552),(x-.05,y+d*7.3,z+1.398),15,
            [((x,y+d*4.26,z+2.726),106,1.734,warm),((x,y+d*6.77,z+2.714),117,1.53,cool)])
    eye('PeachHall',3,'桃花 C · 中走廊',(-21.54,-.914,z+1.525),(-11.85,-.811,z+1.39),20,
        [((x,-.9,z+2.74),124,1.904,warm) for x in range(-22,26,4)])
    eye('PeachLounge',3,'桃花 C · 弧窗活动室',(.038,-2.683,z+1.608),(-.324,-8.93,z+1.284),17,
        [((x,y,z+2.79),101,2.24,warm) for x in (-1.78,1.78) for y in (-4.4,-7.53)])
    eye('PeachWash',2,'桃花 C · 二层洗衣房',(26.091,-3.264,tc.FLOOR[1]+1.798),
        (26.10,-5.384,tc.FLOOR[1]+.846),9.6,[((26.1,-4.519,tc.FLOOR[1]+2.66),163,2.39,warm)])
    eye('PeachGate',1,'桃花 C · 桃花路入口',(-5.031,-24.926,2.031),(-.988,-9.311,5.671),17)
    INTERIOR.pop('WalkPeachGate')
    eye('PeachLobby',1,'桃花 C · 门厅',(1.946,-7.613,2.52),(-1.26,-2.29,2.153),16,
        [((.2,y,3.635),151,2.464,warm) for y in (-7.648,-4.044,-.565)])
    eye('PeachVanity',3,'桃花 C · 入户盥洗区',(-16.756,2.844,z+1.526),
        (-15.168,1.759,z+1.242),16,[((-16.157,1.915,z+2.683),73,1.2,cool)])
    eye('PeachStair',3,'桃花 C · 西梯',(-26.753,1.808,z+1.515),(-27,7.088,z+1.81),16,
        [((-27,y,z+2.756),105,1.64,cool) for y in (2.208,5.998)])
    from . import library_plan as lib
    cut,eye=building(lib.OWNER,*lib.ORIGIN,lib.ANGLE,lib.BASE)
    for level,label in zip(lib.LEVELS,('南翼基础','两侧花园与报告厅','入口层与书吧','门厅上空与阅览区',
               '工具书和北侧书库','采光中庭','密集书库','北翼屋面天窗','外文阅览区','九层接待','顶层平台与附属用房')):
        south=level in (-1,8,9,10)
        cut('YueLib'+('B' if level<0 else str(level)),level,'岳麓山图书馆 · '+label,
            (0,-16.78 if south else 0,lib.LEVELS[level]+1.286),39 if level==10 else 48 if level==9 else 87,
            -5 if south else -7,60 if south else 55,.602 if south else .713)
    eye('BookRoof',10,'岳麓山图书馆 · 从北侧看屋顶和两处天井',
        (48.1,69.52,65.41),(1.3,-3.36,26.62),27)
    INTERIOR.pop('WalkBookRoof')
    eye('BookLights',7,'岳麓山图书馆 · 天井和十五扇弧面采光窗',
        (-12.62,-6.624,37.946),(-6.18,9.359,23.142),18)
    INTERIOR.pop('WalkBookLights')
    def reading_lights(n,xs,ys,power=285):
        return [((x,y,lib.TOP[n]-.764),power,3.51,(1,.96,.883)) for x in xs for y in ys]
    eye('BookAerial',2,'岳麓山图书馆 · 云麓园上空',(5.664,-133.12,39.111),(0,-2.76,17.66),31)
    INTERIOR.pop('WalkBookAerial')
    eye('BookNorth',2,'岳麓山图书馆 · 山坡上的北门厅',(-4.44,49.738,6.184),(.318,25.14,10.113),19)
    INTERIOR.pop('WalkBookNorth')
    eye('BookDoors',2,'二层 · 从北门进入书吧前厅',(.13,29.686,6.132),(-.26,19.414,6.139),18,
        reading_lights(2,(-3,3),(22.421,15.746),335))
    eye('BookCourt',1,'首层 · 下沉阅读花园',(10.62,-6.851,1.021),(22.661,6.119,4.26),17,
        [((18,.7,12.4),4260,14.99,(.866,.94,1)),((14.1,-4.47,6.67),782,7.21,(1,.94,.84))])
    eye('BookReport',1,'首层 · 报告厅',(-2.296,-7.711,1.551),(.418,6.484,1.735),20,
        reading_lights(1,[-4.721,0,4.721],[-4.,1.37,7.22],370))
    eye('BookSteps',2,'岳麓山图书馆 · 大台阶',(-7.957,-45.784,.688),(.12,-19.574,9.377),18)
    INTERIOR.pop('WalkBookSteps')
    eye('BookHall',2,'二层 · 入口至服务大厅',(-1.15,-20.345,6.124),(.69,-5.534,6.872),16,
        reading_lights(2,[-3.,3.],[-16.1,-9.85,-3.25,3.21],199))
    eye('BookDesk',2,'二层 · 总服务台与中庭',(-3.748,-7.766,6.114),(3.683,1.873,7.697),18,
        reading_lights(2,[-5.,1.,6.59],[-6.704,1.384,8.64],394))
    eye('BookBar',2,'二层 · 书吧布置推定',(14.334,18.937,6.085),(32.571,18.865,5.951),21,
        reading_lights(2,[16.,21.,26.,31.,34.],[12.42,18.52,23.18],155))
    eye('BookWell',4,'四层 · 中庭回廊',(4.308,-6.999,14.801),(-1.076,5.176,16.271),16,
        [((x,y,b),353,4.106,(1,.955,.831)) for x in (-4.371,4.371) for y in (-4.75,6.58) for b in (8.14,16.77,24.90)])
    eye('BookRows',3,'三层 · 北侧书库',(-15.375,17.119,10.554),(-15.381,10.592,10.329),19,
        reading_lights(3,[-31.,-24.,-18.,-12.,-6.],[13.1,17.26,22.462],196))
    eye('BookForeign',8,'八层 · 南侧外文阅览室',(-10.911,-17.481,31.633),(1.103,-22.897,31.582),19,
        reading_lights(8,[-10.2,-5.,0,5.,10.2],[-18.659,-22.331],139))

    # Water hall, trained swimmer's view and dry gallery. All heights above the local pad.
    from . import arena_plan as ap
    cut,eye=building(ap.ANNEX,*ap.POOL,ap.SPEC['annex_degrees'],0)
    cut('Swim',1,'游泳馆 · 比赛池与训练池',(-1,0,1.13),104,58,61,.74)
    cut('Shuttle',2,'羽毛球馆 · 十四片场地',(0,0,9.32),112,57,59,.726)
    pool_light=[((x,y,5.43),491,6.2,(.81,.927,1.)) for x in (-13.5,.45,12.83)
                for y in (-27,-16,-5,6,17,28)]
    eye('Diving',1,'游泳馆 · 从出发台看比赛池',(6.27,20.855,2.07),(-5.69,-8.11,1.14),18,pool_light)
    eye('Lengths',1,'游泳馆 · 十泳道与池边看台',(-14.1,-33.418,2.181),(-3.2,8.533,2.182),19,pool_light)
    eye('Racing',1,'游泳馆 · 池畔与出发台',(-19.427,19.93,1.948),(-6.011,18.445,.933),22,pool_light)
    eye('Learners',1,'游泳馆 · 横置训练池',(8.47,33.525,2.06),(-8.714,21.174,1.496),19,pool_light)
    upper=[((x,y,17.43),1531,6.93,(1.,.96,.89)) for x in (-14,-2,10) for y in (-20,-6,8,22,32)]
    eye('Shuttles',2,'羽毛球馆 · 场地与网柱',(14.825,-22.65,8.614),(-6.412,8.4,10.14),18,upper)
    eye('Baseline',2,'羽毛球馆 · 向门廊看',(-2.168,-1.3,8.641),(-6.44,-28.,10.989),20,upper)
    eye('GlassWing',2,'游泳馆入口与羽毛球馆前廊',(25.365,-82.25,12.85),(0,-25.147,9.731),27)
    INTERIOR.pop('WalkGlassWing')
    cut,eye=building(ap.MAIN,*ap.CENTRE,0,0)
    for key,title,a,b,f in [
        ('Concourse','体育馆东南大阶梯',(97,-157,18.4),(14,-41,13),34),
        ('LinkDeck','两馆弧梯与广场',(-104,-66.5,2.06),(-60,13,8.1),27),
        ('StairEdge','从广场上二层平台',(-64,-37,2.27),(-58,-1.84,6.61),18),
        ('Front','体育馆南立面与看台入口',(-63.05,-146.27,42.53),(-23,-36.,12.43),22),
        ('NameWall','主馆西南转角与副馆前廊',(-91.8,-74.1,5.7),(-54,-38,6.7),21),
        ('Folded','从前坪看两馆折面屋盖',(-198.52,-144.51,86.2),(-32,15,8.92),33)]:
        eye(key,1,title,a,b,f)
        INTERIOR.pop('Walk'+key)
    cut('Stands',2,'体育馆 · 中层固定看台与环廊',(0,0,6.96),161,41,55,.82)
    cut('Practice',1,'体育馆 · 两片篮球练习场示意',(0,0,1.8),155,35,62,.83)
    cut('SideShuttle',3,'体育馆 · 收起高区看台后八片羽毛球场',(0,0,13.07),159,39,60,.83)
    match_lights=[((x,y,21.31),1648,7.36,(.898,.946,1.)) for x in (-25,-12,0,12,25)
                  for y in (-34,-20,-6,8,22,36)]
    match_lights+= [((x,y,19.271),819,6.7,(.817,.881,1.)) for x in (-39.7,39.7) for y in (-25,-8,8,25)]
    eye('Match',1,'体育馆 · 比赛场与四周看台',(-5.386,21.272,2.058),(.337,-18.432,6.514),16,match_lights)
    eye('Basketball',1,'体育馆 · 篮下看计时器',(4.581,-7.402,1.93),(-.312,-13.275,3.963),18,match_lights)
    eye('UpperRow',3,'体育馆 · 高区俯看比赛场',(38.933,17.529,15.096),(-6.665,-2.764,5.631),16,match_lights)
    eye('Bleachers',2,'体育馆 · 从中层看台看桁架',(-21.983,23.589,5.876),(9.977,-4.437,10.232),16,match_lights)
    eye('BasketDrill',1,'训练布置 · 篮球练习场',(15.88,31.219,2.117),(-3.128,3.576,6.7),18,match_lights)
    eye('VolleyDrill',1,'训练布置 · 四片排球场',(14.126,26.147,2.04),(2.884,-7.23,4.283),21,match_lights)
    eye('SideShuttle',3,'训练布置 · 三层侧台羽毛球',(36.439,-30.116,13.024),(39.386,-6.834,14.847),19,match_lights)
    eye('GymPress',1,'体育馆 · 新闻发布厅布置推定',(32.463,16.396,2.013),(40.337,16.06,2.036),16,
        [((x,y,5.96),177,3.67,(1,.921,.813)) for x in (34.9,39.34) for y in (12.42,16.37,20.43)])
    eye('Weights',1,'体育馆 · 健身房器材示意',(-33.957,13.362,2.019),(-37.604,17.49,1.777),15,
        [((x,y,5.96),161,3.17,(.945,.959,1.)) for x in (-34.91,-39.24) for y in (12.42,16.37,20.43)])
    from . import earth_views
    earth_views.register(building,INTERIOR)
    from . import chemical
    chemical.views(building)
    from . import mining_views
    mining_views.register(building,INTERIOR)
    from . import alumni_plan as history
    cut,eye=building(history.OWNER,*history.ORIGIN,history.ANGLE,history.BASE)
    for k,title,e,t,f in [
        ('CentreB','校史馆 · 东南转角与折片幕墙',(46.57,-43.79,.917),(26.3,-13.3,7.74),16),
        ('Mosaic','校史馆 · 架空柱廊与立字',(43.091,-.862,.924),(31.397,.181,2.012),19),
        ('ArchiveDoor','素教 B 栋 · 南侧低门厅与坡道',(-2.37,-34.027,.785),(-11.04,-25.3,.517),18),
        ('BArc','校史馆 · 东侧广场看柱廊',(55.78,-28.715,1.415),(25.16,-8.4,6.762),18),
        ('PavilionB','校友之家 · 庭院采光井',(2.015,4.815,20.37),(13.92,-2.846,20.469),19),
        ('CourtLight','校友之家 · 露台折墙',(22.437,-23.817,20.447),(15.35,-18.93,20.793),18),
        ('HighLight','校友之家 · 屋顶天窗与露台',(49,-57,63.34),(1.9,-1.17,15.043),33)]:
        eye(k,1,title,e,t,f)
        INTERIOR.pop('Walk'+k)
    cut('MuseumHall',1,'素教 B 栋 · 首层报告厅与架空层',(1,0,1.96),110,31,63,.813)
    cut('MuseumPass',2,'素教 B 栋 · 二层过厅示意',(-16,0,7.43),83,41,59,.828)
    cut('MuseumGallery',3,'校史馆 · 三层展陈布局推定',(0,0,12.05),111,30,62,.813)
    cut('Alumni',4,'校友之家 · 四层室内及露台',(0,0,19.79),107,30,61,.794)
    hall=[((x,y,3.182),263,3.84,(1,.92,.827)) for y in (-14.033,-8.925,-4.914)
          for x in (-22.,-17.25,-12.62,-8.638)]
    eye('TierRoom',1,'素教 B 栋 · 报告厅装修方案',(-23.89,-4.117,1.805),(-12.02,-11.66,.771),18,hall)
    eye('PanelB',1,'素教 B 栋 · 从主席台看分级座席',(-9.892,-14.054,1.086),(-19.51,-8.371,.231),18,hall)
    eye('Timeline',1,'校史馆 · 柱间时光长廊',(31.683,-.479,1.66),(.74,.24,2.509),20,
        [((x,y,7.79),694,6.418,(.878,.932,1)) for x in (5,14,23,31) for y in (-6,6)])
    eye('Mezzanine',2,'素教 B 栋 · 二层过厅推定',(-24.14,3.08,8.22),(-8.91,1.21,8.42),19,
        [((x,y,9.278),159,3.77,(1,.904,.785)) for x in (-21,-14,-7) for y in (-6,2,8)])
    foyer=[((x,y,14.717),102,2.561,(1,.873,.687)) for x in (6.195,10.179,13.711)
           for y in (6.52,10.063,13.712)]
    eye('Relief',3,'校史馆 · 序厅浮雕与赋文台',(4.012,10.37,11.594),(13.88,10.12,11.935),24,foyer)
    eye('Preface',3,'校史馆 · 序厅侧视',(6.312,6.086,11.578),(13.49,11.393,12.024),20,foyer)
    gallery=[((x,y,14.817),226,3.699,(1,.892,.761))
             for x in (15.84,21.154,26.312,30.447) for y in (-5,1,7,14,18.928,22.39)]
    eye('SandTable',3,'校史馆 · 和平楼与民主楼沙盘',(22.439,15.218,12.316),(23.35,20.457,11.474),20,gallery)
    eye('RailHistory',3,'校史馆 · 韶山铁路火车头',(23.71,-1.326,11.71),(29.64,1.122,11.962),20,gallery)
    eye('PassageB',3,'校史馆 · 楼梯中庭',(-22.511,2.218,11.67),(-8.831,-2.047,13.42),19,
        [((x,y,13.93),389,4.102,(1,.956,.838)) for x in (-21,-14,-7) for y in (-8,.2,7)])
    ceiling=[((x,y,21.793),140,3.438,(1,.904,.811)) for x in (17.31,22.37,26.568)
             for y in (10.019,14.44,18.437)]
    eye('CommonsB',4,'校友之家 · 阶梯讨论区方案',(25.83,10.249,20.26),(22.64,14.771,20.118),17,ceiling)
    eye('CouncilB',4,'校友之家 · 十二人会议室',(21.948,-16.509,20.21),(17.398,-18.182,20.132),15,
        [((x,y,21.52),119,2.441,(1,.94,.812)) for x in (16.86,19.947) for y in (-17.14,-19.34)])
    eye('FoldsB',4,'校友之家 · 文创长廊',(-20.401,-12.812,20.429),(-20.37,-1.371,20.471),20,
        [((x,y,21.718),157,3.5,(1,.91,.804)) for x in (-22.87,-18.48) for y in (-11,-6,-1,4,9)])
