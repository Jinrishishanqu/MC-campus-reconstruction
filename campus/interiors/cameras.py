"""Shared local coordinates for eye-level and exploded floor views.

No Blender import here. The offline viewer uses exactly the same eye points.
"""
from math import cos,sin,radians

CUTS={}
LIGHTS={}
INTERIOR={}


def presets(views,streets):
    def building(owner,x,y,angle,base):
        a=radians(angle)
        def point(p):
            u,v,z=p
            return tuple(round(t,4) for t in (x+cos(a)*u-sin(a)*v,y+sin(a)*u+cos(a)*v,base+z))
        def cut(key,storey,title,target,width,azimuth,elevation,ratio=.66):
            views[key]=(point(target),width,angle+azimuth,elevation,ratio)
            CUTS[key]=(owner,storey)
            INTERIOR[key]=(owner,storey,title)
        def eye(key,storey,title,p,q,lens,lights=()):
            streets[key]=(title,point(p),point(q),lens)
            name='Walk'+key
            INTERIOR[name]=(owner,storey,title)
            if lights:
                LIGHTS[name]=[(point(loc),power,size,color) for loc,power,size,color in lights]
        return cut,eye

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
