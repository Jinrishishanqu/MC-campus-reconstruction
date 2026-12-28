"""Reusable millwork and seating for the mining building."""
from math import pi

import numpy as np
from shapely.geometry import box

from .core import item,shift,pipe,room,lathe,solid,PALETTE,LIBRARY
from .earth_furnish import armchair,workstation,stack,rostrum,poster
from . import mining_plan as p

PALETTE.update(mineseat='674744',minelight='bea893',minedesk='d9b17e',deskveneer='8f6451',
               mineral='687478',baffle='69665f',mossgreen='436750',minescreen='2d4966',
               minecurtain='79a5c6',minetimber='ad7655',charcoalchair='3e3030',
               minevelvet='a3213a',deepseat='224886',minedark='3c302b',mineboard='e3e1d9')


def chair(l,k):
    if k=='pupil':
        for x in (-.19,.19):
            for y in (-.201,.201):
                l.block(x,y,.031,.028,0,.454,'frameblack')
            l.beam((x,.201,.38),(x,.276,.876),.028,'frameblack')
        l.block(0,0,.444,.457,.422,.464,'charcoalchair')
        l.block(0,.25,.46,.043,.594,.893,'mineseat')
        l.block(0,.282,.119,.023,.8,.844,'mineboard')
        return
    body,outer={'light':('minelight','minestone'),'wood':('mineseat','walnut'),
                'dark':('charcoalchair','graphite')}[k]
    armchair(l,0,0,0,body,outer,k=='dark')


def desk(l,k):
    """Paired folding tables with an under-desk shelf, modesty panel and two seats."""
    width,colour=k
    for s in (-1,1):
        u=s*(width/2-.134)
        l.block(u,0,.048,.446,.008,.071,'galv')
        l.block(u,0,.047,.059,.054,.719,'galv')
        l.block(u,-.203,.067,.065,0,.062,'graphite')
        l.block(u,.203,.067,.065,0,.062,'graphite')
        l.block(u,0,.047,.484,.664,.719,'galv')
    l.block(0,.223,width-.132,.051,.296,.697,colour)
    l.block(0,0,width-.266,.419,.487,.509,'pewter')
    l.block(0,0,width,.567,.694,.759,colour)
    l.block(0,0,width+.012,.584,.75,.777,'minedesk' if colour=='laminate' else colour)
    for x in (-.237*width,.237*width):
        chair(shift(l,x,-.571,pi),'pupil')


def sample(l,k):
    """A long teaching rack, with raised shelves and specimen covers."""
    for x in (-1.287,1.287):
        for y in (-.389,.389):
            l.block(x,y,.052,.053,0,1.948,'galv')
        l.block(x,0,.068,.82,.067,.589,'base')
    l.block(0,0,2.56,.768,.091,.622,'mineplinth')
    for s in (-1,1):
        for x in (-.956,-.332,.332,.956):
            l.block(x,s*.398,.594,.036,.121,.604,'duct')
            l.block(x,s*.431,.181,.02,.495,.528,'graphite')
    for i in range(3):
        z=.672+i*.558
        l.block(0,0,2.724,.936,z-.063,z,'inox')
        l.block(0,0,2.515,.601,z,z+.278,'earthclear')
        for j in range(7):
            x=(j-3)*.351
            d=(k+j*3+i*5)%5
            lathe(l,x,0,[(z,.112),(z+.06,.149),(z+.114+.027*d,.064)],
                  ('geobark','mineral','silt','cocoa','graphite')[d],6)
            l.block(x,-.378,.224,.092,z+.004,z+.044,'projector')


LIBRARY.update(minechair=('采矿楼 · 木扶手座椅',chair),
               minepair=('采矿楼 · 双人桌与两把单椅',desk),
               minebench=('教学实验室 · 三层教学展架',sample),
               mineoffice=('采矿楼 · 办公桌与转椅',workstation),
               minecase=('采矿楼 · 书架',stack))


def cove(k,n,z,h,w,d,kind):
    with room(k,n,kind+' · 吊顶及灯带',ceiling=True) as l:
        h-=.092
        l.block(0,d/2,w-.32,d-.255,h,h+.093,'ceiltile')
        plain=box(-w/2+.182,.167,w/2-.182,d-.167)
        if kind=='223':
            from shapely.geometry import Point
            recess=Point(0,d*.505).buffer(1.745,quad_segs=30)
            solid(l,plain.difference(recess),h-.163,h,'milk')
            solid(l,recess.difference(recess.buffer(-.094)),h-.113,h-.068,'lampgold')
            lathe(l,0,d*.505,[(h-.237,.143),(h-.17,.302),(h-.137,.312),(h-.13,.072),(h,.045)],
                  'boardlight',24)
        else:
            pad=plain.buffer(-.632,join_style=2)
            solid(l,plain.difference(pad),h-.219,h,'milk')
            solid(l,pad.difference(pad.buffer(-.081,join_style=2)),h-.103,h-.062,'lampgold')
        for v in np.linspace(1.175,d-1.174,max(3,round(d/1.493))):
            for s in (-1,1):
                lathe(l,s*(w/2-.522),v,[(h-.234,.075),(h-.203,.097),(h-.179,.076)],'striplight',10)
        for y in np.linspace(2.501,d-2.488,3):
            if kind=='223':
                for s in (-1,1):
                    l.block(s*1.982,y,.361,.817,h-.189,h-.143,'boardlight')
            else:
                l.block(0,y,1.871,.846,h-.062,h,'boardlight')
        if kind in ('224','227','接待室'):
            at=d-.384*d
            l.block(0,at,.068,.065,h-.51,h,'graphite')
            l.block(0,at,.442,.364,h-.671,h-.498,'mineplinth')
            l.block(-.124,at+.191,.113,.069,h-.627,h-.536,'grate')
            l.block(-.124,at+.234,.064,.023,h-.617,h-.556,'sky')


def screen(l,name,d,w,z,h):
    # Local +Y always points towards the screen.
    tone={'222':'deskveneer','224':'minescreen','227':'walnut',
          '218':'roomwall','223':'minetimber','217':'paleoak','接待室':'minetimber'}[name]
    front=d-.246
    narrow=name in ('224','227')
    span=3.37 if narrow else w-.312
    l.block(0,front,span,.119,z,h-.082,tone)
    for x in np.arange(-span/2+.887,span/2,.89):
        l.block(x,front-.063,.012,.012,z,h-.15,'minejoint')
    slide='creamfloor' if narrow or name=='接待室' else 'minescreen'
    sw=2.971 if narrow else 2.807
    l.block(0,front-.073,sw+.133,.087,z+.926,z+2.646,'frameblack')
    l.block(0,front-.131,sw,.046,z+.989,z+2.576,slide)
    if narrow:
        l.block(0,front-.113,sw+.256,.185,z+2.576,z+2.719,'mineboard')
    # An original elevation diagram, not a photograph of a meeting slide.
    for j,colour in enumerate(('geogold','geolight','geoteal','geosky')):
        a=-1.118
        for i in range(12):
            pos=a+i*.192
            b=z+1.277+.133*j+.121*np.sin(i*.87+.32*j)+.019*i
            c=z+1.277+.133*j+.121*np.sin((i+1)*.87+.32*j)+.019*(i+1)
            l.beam((pos,front-.176,b),(pos+.192,front-.176,c),.023,colour)
    for s in (-1,1):
        x=s*(w/2-.62)
        l.block(x,front-.212,.274,.261,h-.931,h-.538,'grate')
        l.block(x,front-.355,.219,.028,h-.877,h-.581,'console')


def curtains(k,n,z,h,a,b,side,tone):
    for x,width in p.wing(n):
        if x<=a+.18 or x>=b-.18:
            continue
        y=7.006*side
        k.block(x,y,width+.391,.142,h-.525,h-.441,'mineboard')
        for s in (-1,1):
            for j in range(5):
                u=x+s*(width/2+.073-j*.066)
                k.block(u,y-(.153+.048*(j%2))*side,.071,.115,z+.356,h-.492,tone)


def seat(k,x,y,z,orientation,kind):
    item(k,'minechair',x,y,z,orientation,kind,positions=1)


def board(l,name,z,w,d):
    light=name in ('222','218','接待室')
    tone='minedesk' if light else 'walnut'
    free='light' if light else 'dark'
    if name=='218':
        for s in (-1,1):
            for y in np.linspace(1.94,d-1.94,4):
                item(l,'minepair',1.237*s,y,z,pi*s/2,(1.524,'laminate'),positions=2)
        item(l,'minepair',0,1.6,z,0,(1.611,'laminate'),positions=2)
        return 18
    radius=.753 if name=='接待室' else .079
    length=d-4.582
    w0=1.218 if name in ('223','接待室') else 1.075
    top=box(-w0+radius,2.291+radius,w0-radius,d-2.291-radius).buffer(radius,quad_segs=9)
    solid(l,top,z+.714,z+.802,tone)
    solid(l,top.buffer(-.21),z+.656,z+.724,'geobark')
    for y in np.linspace(2.718,d-2.718,3):
        l.block(0,y,1.568,.215,z+.021,z+.704,tone)
        l.block(0,y,1.712,.276,z,z+.076,'grate')
    if name=='222':
        l.block(0,d/2,.25,length-.372,z+.802,z+.812,'deskveneer')
    m=max(3,round(length/.842))
    for j,y in enumerate(np.linspace(2.707,d-2.707,m)):
        for s in (-1,1):
            seat(l,s*(w0+.455),y,z,-s*pi/2,free)
            l.block(s*(w0-.352),y,.406,.541,z+.802,z+.814,'mineplinth' if light else 'mossgreen')
            l.block(s*(w0-.342),y,.268,.341,z+.817,z+.825,'paper')
            lathe(l,s*.425,y+.213,[(z+.802,.05),(z+.926,.049),(z+.949,.031),(z+.974,.031)],
                  'creamfloor',9)
        if name=='223' and j%2==0:
            item(l,'geoplant',0,y,z+.807,scale=.411)
    if name=='222':
        rostrum(l,w/2-1.024,d-1.05,z,turn=0)
    return m*2


def lecture(l,name,z,w,d):
    dark=name=='227'
    n=8 if dark else 11
    width=1.756
    for j,y in enumerate(np.linspace(2.145,d-3.09,n)):
        for s in (-1,1):
            x=s*1.395
            item(l,'minepair',x,y,z,0,(width,'walnut' if dark else 'laminate'),positions=2)
            if not dark and j%3==1:
                l.block(x-.235,y,.339,.24,z+.777,z+.789,'paper')
    l.block(0,d-1.126,4.515,1.371,z,z+.118,'woodfloor')
    rostrum(l,1.295,d-1.323,z+.119,turn=0)
    return n*4


# Room origins are fitted to pairs of doors. Number and use are attested,
# but the available photographs do not place the rooms on the plan.
SUITES={
    (-1,-36.):('218',-25.8,'RM2173 / RM2173-01'),
    (-1,-25.8):('224',-8.6,'RM2024-01 / RM2004-01 / RM2004-03'),
    (-1,-4.6):('222',8.6,'RM2043-01 / RM2043-02 / RM2036-01 / RM2036-03'),
    (-1,29.2):('227',42.8,'RM2469-01 / RM2469-03'),
    (1,-39.4):('217',-29.2,'RM2116-01'),
    (1,-19.):('223',-8.6,'RM2217-01 / RM2217-02'),
    (1,22.4):('接待室',29.2,'RM2627-01')}


def meeting(l,side,name,a,b,z,t,refs):
    far=8.215 if a==-4.6 else 7.015
    w=far-1.32
    with room(l,2,name+{'218':' 活动室','224':' 教学空间','227':' 投影室',
                         '接待室':''}.get(name,' 会议室'),refs=refs,evidence='房号与实景对应，所在开间拟合',
              notes='房号、用途及陈设参考学院照片，不能据此确定朝向、平面位置、面积或容量。') as k:
        axis=shift(k,b,side*(1.32+w/2),pi/2)
        d=b-a
        screen(axis,name,d,w,z,t)
        cove(axis,2,z,t,w,d,name)
        curtains(k,2,z,t,a,b,side,'minecurtain' if name in ('224','218') else 'linoleum')
        count=(lecture if name in ('224','227') else board)(axis,name,z,w,d)
        k.m.props.update(number=name,seat_count=count,siting='拟合')
        if name=='223':
            poster(shift(k,(a+b)/2,1.416,pi),0,0,z+1.044,3.8,1.36)
        if name in ('222','217','223'):
            item(k,'geoplant',a+.996,side*(far-.854),z,scale=1.196)
        u=next(x for x,w in p.passage(2,side)[0] if a<x<b)
        x=u+1.098 if u+1.39<b else u-1.054
        k.block(x,1.016*side,.684,.094,z+1.427,z+1.728,'grate')
        k.sign(name,x,.958*side,z+1.581,.147,'lampgold',turn=0 if side>0 else pi)
