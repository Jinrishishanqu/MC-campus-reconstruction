"""Teaching precinct, east/north axes, metres above a common site pad.

T45 sets the sequence of wings. T46 gives the distribution of teaching bays,
open courts and cores, T47 the section. Detailed grids and repetitions are
a fit to the OSM outlines, not a room directory or a count of current seats.
No bpy imports here: use the same door centres for the model and the world.
"""
from dataclasses import dataclass
from math import ceil, pi
import shapely as sh
from shapely.geometry import box
from xiao_grade import TEACH as BASE

OWNER = {'A':382786880, 'B':382796822, 'C':382796818, 'D':381902395}
REFS = 'T45–47 / T20 / T23 / T26–31 / T35–41 / OFFICIAL25-45 / OFFICIAL25-46 / XXACWORK / CLT3813 / ZCOM'
NOTE = ('设计图定位楼翼、庭院及连廊，结合外观照片校核。开间、层高、楼梯、门位、家具和重复楼层按可用空间拟合。'
        '图中教室不指代特定房号，座位数仅描述模型。')
# The last entry is the underside datum for the roof slab, not an extra floor.
FLOORS = {'A':(.306,4.10,8.40,12.48,16.64),
          'B':(.19,4.32,8.40,12.97,17.20,21.43,26.22),
          'C':(.21,4.21,8.40,12.61,16.82,21.03,25.12),
          'D':(.15,4.21,11.7)}
COURTS = ((-8.,39.),(83.,155.))
WELL = box(54.72,-478.67,67.28,-469.18)
COURT_LEVELS = (2,4,6)
CORRIDOR_LIGHTS = {'A':(-403.52,), 'B':(-462.11,-481.81), 'C':(-545.04,)}
AB = ((4.5,-435.11,-450.88),(133.4,-431.84,-449.86))
BC = ((43.2,-496.,-540.37),(80.,-496.,-539.87))
CD = ((45.43,-555.06,-576.92),(78.89,-554.84,-576.92))
BRIDGE = 8.40
RUN = 5.08
LANDING = 1.57
STAIR_W = 5.20
DEPTH = RUN+LANDING
# Stair centres are on the edge from which a student starts climbing.
# Each first half flight goes south. West and east halves meet at the back.
STAIRS = {'A':((-8.65,-407.5),(50.,-405.95),(71.,-405.95),(143.,-409.3)),
          'B':((-12.9,-465.),(49.,-465.82),(73.,-465.82),(159.3,-465.)),
          'C':((-22.,-547.66),(54.,-548.70),(70.,-548.70),(151.,-547.10)),
          'D':((53.86,-583.25),(69.94,-583.25))}


@dataclass(frozen=True)
class Link:
    x:float
    north:float
    south:float
    deck:float
    width:float
    height:float
    outrigger:bool

    @property
    def bays(self):
        return round((self.north-self.south)/2.6)


def links(which):
    """Actual bridge ends extend a little inside both landings."""
    spans,a,b,z,w,h={
        'AB':(AB,.18,.18,BRIDGE,3.8,3.38),
        'BC':(BC,.20,.20,BRIDGE,3.97,3.54),
        'CD':(CD,.28,.18,FLOORS['D'][1],3.98,3.87),
    }[which]
    for x,north,south in spans:
        yield Link(x,north+a,south-b,z,w,h,which=='BC')


def stair(x,y):
    return box(x-STAIR_W/2,y-DEPTH,x+STAIR_W/2,y)


def plate(p,kind):
    if kind=='A':
        # Map polygons contain narrow tails corresponding to the two bridges.
        p=p.intersection(box(-60,-435.11,198,-380)).difference(box(129.,-438.,138.,-431.81))
        return p.difference(box(35.90,-393.30,84.05,-370))
    if kind=='B':
        holes=[box(a,-480,b,-464) for a,b in COURTS]
        return p.difference(sh.union_all([*holes,box(-12,-507,40,-493.74),box(83,-505,154,-491.6)]))
    return p.difference(sh.union_all([box(-28,-543.63,38,-526),box(85,-542.73,158,-526)]))


def mouths(kind,n):
    """Full-height openings. Includes the separate north screen and open galleries."""
    cuts=[]
    if kind=='A':
        cuts.append(box(35.95,-393.81,84.01,-392.74))
        if n==1: cuts.append(box(58.95,-407.65,63.55,-405.93))
        if n==3:
            cuts.extend(box(x-1.68,y-.62,x+1.68,y+.71) for x,y,_ in AB)
    elif kind=='B':
        for a,b in COURTS:
            for y in (-464.,-480.):
                cuts.append(box(a+.03,y-.53,b-.03,y+.53))
        if n==1:
            cuts.extend([box(59.,-461.,63.,-459.5),box(59.,-489.64,63.,-488.14)])
        if n==3:
            cuts.extend(box(x-1.68,y-.75,x+1.68,y+.6) for x,_,y in AB)
            cuts.extend(box(x-1.91,y-2.1,x+1.91,y+5.8) for x,y,_ in BC)
        if n<6:
            for x,y in [(7.,-493.74),(33.,-493.74),(90.,-491.60),(134.,-491.60)]:
                cuts.append(box(x-1.41,y-.67,x+1.41,y+.72))
    else:
        if n<6:
            for a,b,y in [(-28.,38.,-543.63),(85.,158.,-542.73)]:
                cuts.append(box(a+.02,y-.71,b-.02,y+.71))
        if n==1:cuts.extend([box(59.,-541,65.,-538.9),box(59.,-559.3,65.,-557.5)])
        if n==3:cuts.extend(box(x-1.8,y-1.,x+1.8,y+.86) for x,_,y in BC)
        if n==2:cuts.extend(box(x-1.82,y-.98,x+1.82,y+1.06) for x,y,_ in CD)
    return sh.union_all(cuts)


@dataclass(frozen=True)
class Bay:
    left:float
    right:float
    edge:float
    depth:float
    face:int
    # Where a second gallery separates the room from the external skin.
    gallery_from:int=0

    def on_gallery(self,storey):
        return 0<self.gallery_from<=storey

    @property
    def width(self):
        return self.right-self.left

    @property
    def x(self):
        return (self.left+self.right)*.5

    @property
    def angle(self):
        return 0. if self.face>0 else pi

    @property
    def doors(self):
        return (-self.width/2+1.24,self.width/2-1.24)

    @property
    def front(self):
        return self.left if self.face>0 else self.right

    def desk_axes(self):
        # Distinct aisles remain between bays. Snap the pitch, not the site.
        return (-2.91,-1.41,1.41,2.91) if self.depth>=8.0 else (-2.12,-.62,1.94)

    def desk_rows(self):
        front, back=3.38,self.width-2.14
        count=max(2,1+int((back-front+.03)/1.18))
        return [front+(back-front)*i/(count-1) for i in range(count)]


def bays(kind):
    """Long axis parallels the corridor. Door and board clearances are on both ends."""
    def bank(x,y,d,s,gallery_from=0):
        return [Bay(i,j,y,d,s,gallery_from) for i,j in zip(x,x[1:])]
    if kind=='A':
        return [*bank((1.,12.6,24.2,35.8),-401.58,9.76,1),
                *bank((36.52,50.66),-401.58,7.89,1,4),
                *bank((69.15,83.42),-401.58,7.89,1,4),
                *bank((84.44,98.18,112.5,126.78),-401.58,10.89,1),
                *bank((1.44,12.8,24.16,35.52,46.88),-405.62,7.79,-1),
                *bank((74.36,87.72),-405.62,7.11,-1),
                *bank((98.4,112.5,126.6),-405.62,9.48,-1,1),
                *bank((98.4,113.3,128.24),-420.13,11.34,-1),
                *bank((137.27,154.91),-420.13,11.26,-1),
                *bank((-15.94,-4.88),-424.12,11.41,-1)]
    if kind=='B':
        return [*bank((8.02,18.07),-460.33,10.12,1),
                *bank((24.3,38.17),-460.33,9.37,1),
                *bank((83.38,95.84),-460.33,10.05,1),
                *bank((100.14,115.32,130.44),-460.33,11.39,1),
                *bank((137.11,154.07),-460.33,9.89,1),
                *bank((-7.37,5.15),-483.54,9.71,-1),
                *bank((8.85,20.,31.15),-483.54,9.71,-1),
                *bank((92.1,105.4,118.7,132.1),-483.54,7.55,-1),
                *bank((135.88,153.75),-483.54,7.55,-1)]
    if kind=='C':
        return [*bank((-18.47,-5.27,7.93,21.13,34.33),-546.93,7.71,-1),
                *bank((85.53,97.92,110.31,122.7,135.09,147.48),-546.31,8.01,-1)]
    return []


def room_doors(kind,n):
    for bay in bays(kind):
        for u in bay.doors:
            yield bay.x+bay.face*u,bay.edge,bay.face,1.58
    if n!=1:return
    if kind=='A':
        for u in (-4.85,-1.75,1.75,4.85):
            yield 60.-u,-393.306,-1,1.83 if abs(u)>3 else 3.06
        yield 61.25,-406.96,-1,3.46
    if kind=='B':
        yield 61.,-460.28,-1,3.89
        yield 61.,-488.9,1,3.89
    if kind=='C':
        yield 62.,-540.07,-1,5.80
        yield 62.,-558.43,1,5.80


def route(nodes,pitch=.21):
    for p,q in zip(nodes,nodes[1:]):
        count=max(1,ceil(max(abs(a-b) for a,b in zip(q,p))/pitch))
        for i in range(count):
            yield tuple(a+(b-a)*i/count for a,b in zip(p,q))
    yield nodes[-1]
