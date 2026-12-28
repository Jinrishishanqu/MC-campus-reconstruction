"""GREG sets meeting-room capacities, not floor coordinates.
Meetings use fitted table lengths. Unidentified bays are generic work spaces.
"""
from math import pi
import numpy as np
from .core import item,room,shift,solid,box,panel,passage
from .earth_furnish import poster,rostrum,table
from . import earth_plan as p

# Numbers 424 and 422 are alternate references to one room. 217 appears
# in a separate visit report. The meeting list also covers a different site.
ROOMS={
    ('N',1,1):('112',25),('N',1,5):('124',30),
    ('N',2,2):('214',32),('N',2,4):('216',30),('N',2,5):('217',22),
    ('S',3,2):('324',24),('S',3,6):('338',34),('S',3,8):('341',20),
    ('N',4,4):('424',50),('N',5,1):('507',20)}
# Facing the courtyard from the far side of the main passage.
BAYS={'N':[0,10.6,20.63,32.38,39.97,52.73,62.6,72.2],
      'S':[0,7.1,13.3,23.1,32.,40.36,52.7,66.02,74.13,84.41,92.5]}


def partition(l,a,b,y,z,t,door=1.163):
    # Main passage at +Y. A short vision panel is set opposite the hinge.
    x=b-1.293
    panel(l,a,b,y,z,t,'roomwall',[(x,door,z,z+2.329)],.149)
    passage(shift(l,x,y,pi),0,0,z,door,2.329,.149,'oak')


def office(k,a,b,y0,y1,z,variant):
    w=b-a
    if w<3.96:return
    run=2 if w>6.35 else 1
    for j in range(run):
        u=a+2.04+j*3.08
        item(k,'geotable',u,y0+2.6,z,pi if variant%3 else 0,variant=1 if variant%4==0 else 0)
    item(k,'geostack',a+.352,y1-1.037,z,pi/2,variant=variant%3)
    if variant%3==0 and w>5.31:
        item(k,'geotable',a+w*.545,y1-2.161,z,variant=1)
    elif w>6.55:
        item(k,'geostack',a+.352,y1-2.009,z,pi/2,variant=(variant+1)%3)
    if variant%4==2:poster(shift(k,b-.132,y0+3.33,-pi/2),0,0,z+1.239,1.52,.91,variant)


def meeting(k,n,room_id,seats,a,b,y0,y1,z,t):
    # Place both photos and capacity in metadata. Only 338's south wing
    # is explicit. The table in 217 is reconstructed from the room photo.
    refs={'216':'G216 / G216-04','217':'GCON / GCON-01','338':'G338 / G338-01'}.get(room_id)
    cap='会议室' if room_id in ('338','341','217') else '活动室'
    with room(k,n,room_id+' '+cap,refs=('GREG / '+refs if refs else 'GREG') if room_id!='217' else refs,
              evidence='房号与用途＋照片拟合' if refs else '房号及规模＋布置推定',
              notes=('同表 424 与 422 合并。' if room_id=='424' else '')+
                    ('南楼已确认。' if room_id=='338' else '楼翼位置未核。')+
                    '桌椅和房间边界按可用楼板拟合。') as r:
        r.m.props.update(seat_count=seats,number=room_id)
        m=shift(r,a,(y0+y1)/2,-pi/2)
        w,h=b-a,y1-y0
        front=.219
        m.block(0,front,h-.17,.068,z,t,'roomwall' if room_id in ('216','338','217') else 'geooak')
        if room_id!='216':
            m.block(0,.292,3.61,.11,z+.845,z+2.915,'frameblack')
            m.block(0,.357,3.513,.035,z+.901,z+2.859,'geoscreen' if room_id=='338' else 'milk')
        else:
            m.block(0,.268,3.64,.028,z+.88,z+2.827,'earthbeige')
        for s in (-1,1):m.block(2.62*s,.4,.248,.238,z+2.36,z+2.725,'grate')
        # A wall-mounted booking plaque belongs to the passage, not the video wall.
        r.block(b-2.258,y1+.096,.514,.061,z+1.368,z+1.636,'grate')
        r.sign(room_id,b-2.258,y1+.13,z+1.502,.145,'milk',turn=pi)
        if room_id=='424':
            # Seminar layout, central aisle rather than an implausible 50-seat board table.
            for row in range(5):
                for col in range(10):
                    x=(col-4.5)*.569+(-.24 if col<5 else .24)
                    y=2.594+row*1.74
                    item(m,'geodiscuss',x,y,z,positions=1)
                    m.block(x,y-.57,.566,.435,z+.725,z+.768,'paleoak')
                    m.block(x,y-.57,.046,.382,z,z+.725,'framegrey')
            rostrum(m,-2.46,.919,z)
            return
        # Front row and a row against either side wall as in both chair photographs.
        span=min(w-3.597,8.16)
        ctr=w/2-.09
        timber='walnut' if room_id!='338' else 'geogrey'
        for s in (-1,1):
            m.block(.836*s,ctr,.744,span,z+.717,z+.775,timber)
            m.block(.513*s,ctr,.06,span,z+.053,z+.716,timber)
            m.block(.83*s,ctr+span/2-.122,.659,.064,z,z+.714,timber)
            m.block(.83*s,ctr-span/2+.122,.659,.064,z,z+.714,timber)
        if room_id!='338':
            for s in (-1,1):
                m.block(0,ctr+s*(span/2-.329),.94,.653,z+.717,z+.775,timber)
            if room_id=='217':
                for x in (-1.45,-.71,.18,.92,1.55):
                    item(m,'geoplant',x,.676,z)
        else:
            m.block(0,ctr,.937,span,z+.685,z+.767,'geogrey')
            m.block(0,ctr,.16,span-.069,z+.767,z+.777,'frameblack')
        count=min(int((span+.024)/.708),seats//2)
        for side in (-1,1):
            for j in range(count):
                v=ctr+span*((j+.5)/count-.5)
                item(m,'geodiscuss',side*1.653,v,z,-side*pi/2,
                     variant=int(room_id=='338'),positions=1)
                if room_id=='338':
                    m.block(side*.42,v,.17,.104,z+.775,z+.834,'grate')
                    m.beam((.42*side,v,z+.812),(.754*side,v,z+1.08),.024,'grate')
        for side,num in enumerate([(seats-count*2)//2,(seats-count*2+1)//2]):
            s=side*2-1
            for j in range(num):
                v=ctr+(j-(num-1)/2)*.728
                item(m,'geodiscuss',(h*.5-.582)*s,v,z,-s*pi/2,positions=1)
        if room_id=='216':
            u=shift(m,-h/2+.181,ctr,pi/2)
            for j in range(4):poster(u,(j-1.5)*1.186,0,z+1.336,1.069,1.097,j)
            rostrum(m,-2.61,1.238,z)
            m.block(0,3.971,.069,.067,t-.495,t,'grate')
            m.block(0,3.968,.529,.416,t-.682,t-.483,'projector')
            m.block(-.14,3.741,.121,.057,t-.623,t-.521,'grate')
            for y in np.arange(1.34,w-.313,2.82):
                m.block(0,y,h-.21,.244,t-.218,t,'roomwall')
            for x in (-2.53,.31,2.53):m.block(x,w/2,.251,w-.264,t-.214,t,'roomwall')
        elif room_id=='338':
            for j in range(5):item(m,'geostack',-h/2+.342,1.9+j*.969,z,pi/2,j%3)
            for y in (.397,3.8,7.22,10.62):
                for j in range(15):
                    m.block(h/2-.592+.079*(j%2),y+j*.121,.156,.133,z+.191,t-.149,'geogrey')
            m.block(h/2-.647,w/2,.139,w-.57,t-.228,t-.064,'citygrey')
            m.block(0,.385,3.493,.031,z+.908,z+2.867,'crimson')


def passage_side(l,n,wing,z,t):
    # The south edge of each corridor has an opening onto the west bridge.
    a,b=(0.,8.978) if wing=='S' else (53.4,60.536)
    run=BAYS[wing]
    for j,(u,v) in enumerate(zip(run,run[1:])):
        if u:l.block(u,(a+b)/2,.154,b-a,z,t,'roomwall')
        if (wing=='N' and j==0) or (wing=='S' and j in (1,5)):
            if j==5 and n!=1:
                partition(l,u,v,b,z,t)
                office(l,u,v,a,b,z,n*3+j)
            elif wing=='N':
                partition(l,.25,6.5,b,z,t)
                l.block(6.5,(a+b)/2,.149,b-a,z,t,'roomwall')
                office(l,.25,6.5,a,b,z,j+n)
            continue
        partition(l,u,v,b,z,t)
        if (wing,n,j) in ROOMS:meeting(l,n,*ROOMS[wing,n,j],u,v,a,b,z,t)
        else:office(l,u,v,a,b,z,j+3*n)


def other_side(l,n,wing,z,t):
    north=wing=='N'
    a,b=(63.432,70.5) if north else (11.902,20.8)
    spans=([0,7.1,13.3,19.93,26.4,33.89,39.945,52.7,61.47,67.69,72.2] if north
           else [0,6.5,10.6,19.32,26.4,33.7,40.3,52.7,60.4,67.6,74.9,80.,86.4,92.5])
    # Reflecting the floor through a half-turn keeps doors opening inward.
    rev=shift(l,0,a+b,pi)
    for j,(u,v) in enumerate(zip(spans,spans[1:])):
        if u:l.block(u,(a+b)/2,.146,b-a,z,t,'roomwall')
        if any(u<x<v for x,y in p.STAIRS if (y>50)==north):continue
        if not north and (u==6.5 or u==86.4):continue
        if north and ((u==7.1 and n==1) or (u==39.945 and n==1)):continue
        if not north and u==40.3 and n<=4:continue
        partition(rev,-v,-u,b,z,t)
        office(rev,-v,-u,a,b,z,n+j)


def exchange(l,n,north,z,t):
    ref='GOPEN-0'+str(2 if north else n+2)
    label=('北楼' if north else '南楼')+' · 交流互动文化空间'
    with room(l,n,label,refs='GEO / '+ref,evidence='楼层与照片＋室内定位拟合',
              notes='学院对应表给出楼翼和楼层。图中的门窗、饰面、桌椅按比例拟合，开间位置推定。') as k:
        k.m.props['lounge']=ref
        if north:
            k.block(7.256,66.959,.116,6.94,z,t,'milk')
            k.block(7.357,67.59,.096,2.611,z,t,'creamfloor')
            for j,y in enumerate((64.6,65.587,69.511)):
                item(k,'geostack',7.639,y,z,pi/2,j)
            for i,words in enumerate(('知行合一','经世致用')):
                k.sign(words,7.42,67.71-i*.72,z+1.725,.391,'grate',vertical=True,turn=pi/2,spacing=1.161)
            for x,y in ((9.597,65.78),(10.443,68.25)):
                table(k,x,y,z,.66)
                for sign in (-1,1):
                    item(k,'geoseat',x+sign*.976,y,z,variant='wallpanel')
            item(k,'geoplant',8.231,68.851,z)
            return
        # The open bays face the north side of the courtyard.
        for j in range(79):
            k.block(40.493,12.844+j*.095,.089,.059,z,t,'geooak')
        dark=n!=4
        if n==1:
            k.block(40.604,15.571,.17,2.14,z+1.02,z+2.303,'grate')
            k.block(40.71,15.571,.042,2.03,z+1.081,z+2.241,'geoscreen')
            k.sign('交流空间',40.555,15.571,z+2.752,.214,'grate',turn=pi/2,spacing=1.63)
            for j in range(3):item(k,'geostack',40.748,17.874+.97*j,z,pi/2,j)
            for y in (14.32,16.963,19.32):
                for side in (-1,1):
                    solid(k,box(44.34,y+.467*side-.27,46.05,y+.467*side+.27).buffer(.269),
                          z+.048,z+.423,'whiteseat')
                    solid(k,box(44.34,y+.58*side-.161,46.05,y+.58*side+.161).buffer(.264),
                          z+.414,z+.459,'geooak')
                table(k,45.17,y,z,.511)
        else:
            k.block(40.61,16.1,.267,6.426,z+.12,t-.094,'geochair')
            k.block(40.761,16.1,.049,6.32,z+.475,t-.216,'geoscreen' if dark else 'geosky')
            color=['geofern','geogold','geoscarlet'][n-2]
            # Corner seats, contrasting backrests and flower boxes vary by level.
            for j in range(5):
                near=(color if j==0 else 'geogrey' if dark else 'geoblue')
                far=color if n!=3 else 'geogrey'
                item(k,'geoseat',44.7+j*.856,14.15,z,variant=near)
                item(k,'geoseat',45.1+j*.856,18.91,z,variant=far)
                if j==0 or j==4 or n==3 and j>1:
                    k.block(44.7+j*.856,13.835,.857,.167,z+.37,z+.697,near)
                k.block(45.1+j*.856,19.216,.846,.16,z+.371,z+.727,far)
            if n==3:
                for j in range(3):
                    item(k,'geoseat',48.17,14.972+j*.836,z,pi/2,'notecream' if j==0 else 'geogrey')
            if n==2:
                for j in range(3):
                    item(k,'geoseat',45.438+j*1.38,17.983,z,variant='geofern')
            for x in (44.28,48.63):
                k.block(x,14.15,.15,.773,z+.21,z+.769,color)
                k.block(x,14.18,.156,.78,z+.1,z+.21,'framegrey')
            for x in (44.8,47.82):table(k,x,16.537,z)
            if n==3:
                k.block(40.825,16.1,.17,6.595,z+.24,z+1.084,'grate')
                k.block(41.263,16.1,.727,5.963,z,z+.483,'paleoak')
                for j in range(9):
                    k.block(41.223,13.481+j*.65,.313,.636,z+.483,z+.692,'hedgerow')
                    for a in range(5):
                        k.beam((41.24,13.481+j*.65,z+.613),
                               (41.24+.24*np.sin(a*2.14),13.481+j*.65+.229*np.cos(a*2.14),z+.791+.094*(a%2)),
                               .061,'geogreen')
        for x in (43.2,50.5):
            k.block(x,20.155,1.873,.41,z+.996,z+1.047,'walnut')
            for s in (-1,1):k.block(x+s*.819,20.154,.068,.283,z,z+1.013,'inox')
        item(k,'geoplant',51.83,19.49,z)


def arrange(base,n,z,t):
    for wing in ('S','N'):
        lift=p.NORTH if wing=='N' else 0
        b,h=z+lift,t+lift
        with room(base,n,('南楼' if wing=='S' else '北楼')+' · 走廊与工作间',
                  refs='XDCAD / GEO / GREG',evidence='功能和开间推定',
                  notes='走道宽、墙线和普通工作间的用途与数量均未知。有图会议室另分件。') as k:
            passage_side(k,n,wing,b,h)
            other_side(k,n,wing,b,h)
        if (wing=='S' and n<=4) or (wing=='N' and n==1):exchange(base,n,wing=='N',b,h)
        with room(base,n,('南楼' if wing=='S' else '北楼')+' · 天花与工作灯',
                  ceiling=True,refs='GEO / G216 / G338') as r:
            center,span,width=(61.95,17.1,72.2) if wing=='N' else (10.4,20.8,92.5)
            for y in (center-5.53,center,center+5.53):
                for x in np.arange(2.16,width-.8,4.14):
                    if any(abs(u-x)<2.24 and v<y<v+p.SD for u,v in p.STAIRS):continue
                    r.block(x,y,1.111,.338,h-.109,h-.052,'pewter')
                    r.block(x,y,1.036,.288,h-.124,h-.107,'striplight')
            if wing=='S' and n<=4:
                for y in np.arange(12.11,20.61,.318 if n==1 else 1.222):
                    r.block(46.49,y,12.11,.16 if n==1 else .026,h-.083,h,'geooak' if n==1 else 'citygrey')
