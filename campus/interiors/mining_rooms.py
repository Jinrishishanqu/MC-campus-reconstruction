"""Mine building interiors. Reserve photographed rooms before infilling offices."""
from math import pi
import numpy as np

from . import mining_fitout as f, mining_plan as p
from .core import room,item,shift,lathe,solid,box,panel
from .earth_furnish import poster


def foyer(l):
    with room(l,1,'门厅 · 木雕屏、展柜与院史墙',refs='ZMINH-35 / ZMINH-38 / ZMINH-40',
              evidence='实景拟合') as a:
        a.block(0,-4.829,8.915,6.741,-.041,.008,'foyer')
        for s in (-1,1):
            a.block(s*3.692,-4.815,.187,6.702,.005,.016,'mineplinth')
            a.block(0,-4.815+s*2.699,7.57,.161,.007,.017,'mineplinth')
            a.block(s*4.412,-4.867,.129,6.708,0,.431,'granito')
            for y in (-7.002,-2.623):
                a.block(s*4.232,y,.466,.612,0,3.157,'minegranite')
            wall=shift(a,s*4.312,-4.716,-s*pi/2)
            if s==1:
                wall.block(0,0,3.548,.12,.72,2.687,'mineboard')
                for j in range(5):
                    x=(j-2)*.691
                    wall.block(x,0,.021,.176,.756,2.645,'minejoint')
                    for k in range(6):
                        z=.945+.244*k
                        wall.block(x+.197,-.07,.363,.029,z,z+.118,'ceiltile' if k%3 else 'geobark')
                for j in range(3):
                    v=j*.841-.841
                    wall.block(v,-.278,.537,.194,0,.634,'walnut')
                    wall.block(v,-.278,.698,.379,.61,.666,'walnut')
                    wall.block(v,-.278,.473,.17,.665,1.044,'oldbrass')
                    wall.block(v,-.37,.427,.032,.72,.993,'mineboard')
            else:
                wall.block(0,-.161,3.778,.605,0,.87,'walnut')
                wall.block(0,-.133,3.71,.563,.823,2.187,'earthclear')
                poster(wall,0,-.049,.923,3.51,1.154,15)
                wall.block(0,-.164,3.784,.619,2.198,2.328,'walnut')
                for j in range(4):
                    wall.block(j*1.202-1.803,-.449,.055,.061,.869,2.207,'geobark')
        a.block(0,-2.052,8.869,.344,2.966,3.44,'minegranite')
        # Light-filled carved screen on freestanding feet. A clear route
        # remains on each side and along the full east-west passage.
        y=-2.726
        for x in (-1.521,1.521):
            a.block(x,y,.184,.587,.007,.209,'minedark')
            a.block(x,y,.173,.173,.159,2.673,'walnut')
            a.block(x,y,.216,.233,2.676,2.796,'minedark')
            lathe(a,x,y,[(2.76,.03),(2.798,.084),(2.884,.023)],'oldbrass')
        for x in (-1.369,1.369):
            a.block(x,y,.123,.163,.362,2.468,'minedark')
        for h in (.236,.64,.717,2.444,2.584):
            a.block(0,y,3.164,.186,h,h+.083,'minedark')
        for v in np.arange(-1.226,1.303,.196):
            a.beam((v-.129,y,.303),(v+.103,y,.648),.035,'walnut')
            a.beam((v+.103,y,.303),(v-.129,y,.648),.035,'walnut')
        a.block(0,y,2.703,.091,.751,2.426,'minestone')
        # Carved pattern, no unverified inscription transcribed.
        poster(a,0,y-.098,.852,2.411,1.473,10)
        for x in (-2.831,2.831):
            item(a,'geoplant',x,-2.781,.011,scale=1.174)
    with room(l,1,'门厅 · 梁角跌级与嵌灯',refs='ZMINH-38 / ZMINH-40',ceiling=True) as k:
        for j in range(3):
            rim=box(-4.461,-8.153,4.461,-1.111).buffer(-j*.432,join_style=2)
            solid(k,rim.difference(rim.buffer(-.463,join_style=2)),3.135+.171*j,3.722,'milk')
        for x in np.arange(-3.622,3.801,1.206):
            for y in (-7.39,-2.053):
                lathe(k,x,y,[(3.121,.093),(3.216,.071),(3.57,.061)],'striplight',9)
        for y in (-6.592,-4.917,-3.424):
            k.block(0,y,2.076,.205,3.481,3.722,'striplight')


def museum(l,z,t):
    # Rooms named in two posts, not identified as either end of one room.
    for name,a,b,refs in [('懿德馆',-39.4,-25.8,'RM2011 / RM2011-01'),
                           ('模型室',15.6,29.2,'RM2031-01 / RM2031-02')]:
        with room(l,1,name+' · 位置拟合',refs=refs,evidence='活动实景，所在层及开间未核') as k:
            axis=shift(k,b,4.167,pi/2)
            d=b-a
            if name=='懿德馆':
                axis.block(0,d-.234,5.462,.158,z,t,'walnut')
                for j in range(6):
                    x=(j-2.5)*.862
                    axis.block(x,d-.34,.79,.104,z+.918,z+2.351,'deskveneer')
                    axis.block(x,d-.41,.67,.096,z+1.053,z+2.283,'minestone')
                    for i in range(3):
                        axis.block(x-.151+i*.156,d-.471,.128,.055,z+1.293,z+1.714+i*.158,'oldbrass')
                for x in (-1.927,1.927):
                    axis.beam((x*.719,d-.528,z+2.828),(x,d-.528,z+1.888),.128,'minetimber')
                axis.sign(name,0,d-.506,z+2.719,.455,'mineboard',spacing=1.401,relief=.042)
                for x in (-2.227,2.227):
                    for j in range(3):
                        y=3.81+j*2.693
                        axis.block(x,y,.687,1.919,z,z+.433,'minedark')
                        axis.block(x,y,.642,1.818,z+.432,z+1.431,'earthclear')
                        lathe(axis,x,y,[(z+.427,.368),(z+.847,.219),(z+1.117,.058)],'oldbrass')
                item(k,'geoplant',a+1.04,6.055,z,scale=1.347)
            else:
                panel(axis,-2.693,2.693,d*.656,z,t,'deskveneer',[(0,3.743,z,z+2.66)],.2)
                for x in (-1.875,1.875):
                    axis.block(x,d*.656,.136,.286,z,z+2.788,'frameblack')
                axis.block(0,d*.656,3.9,.306,z+2.646,z+2.787,'frameblack')
                axis.block(0,d-.237,5.318,.172,z,t,'wallpanel')
                poster(axis,0,d-.464,z+.824,3.327,1.701,6)
                for y in (4.317,10.949):
                    axis.block(0,y,1.885,3.843,z+.694,z+.787,'mineboard')
                    for s in (-1,1):
                        axis.block(0,y+s*1.435,1.658,.155,z,z+.707,'frameblack')
                        for j in range(4):
                            f.seat(axis,s*1.344,y+(j-1.5)*.827,z,-s*pi/2,'light')
            f.curtains(k,1,z,t,a,b,1,'linoleum')
        with room(l,1,name+' · 格栅天花',refs=refs,ceiling=True) as k:
            for y in np.arange(1.521,7,.186):
                k.block((a+b)/2,y,b-a-.244,.069,t-.394,t-.115,'baffle')
            for x in np.arange(a+1.581,b,2.733):
                k.block(x,4.165,.138,2.165,t-.424,t-.303,'striplight')


def lab(l,n,a,b,side,z):
    caption='夹层教学实验室' if n<0 else '教学空间 · 长跨展架'
    with room(l,n,caption,refs='MINCAD / ZMINH-45 / ZMINH-47 / ZMINH-48',
              evidence='教学用房及实景展架，数量与开间推定') as k:
        xs=np.arange(a+2.311,b-1.55,2.791)
        for j,x in enumerate(xs):
            item(k,'minebench',x,4.678*side,z,variant=j%3)
        for x in np.arange(a+3.447,b-1.95,4.125):
            item(k,'mineoffice',x,5.946*side,z,0 if side>0 else pi,1)
        # One continuous walkway along the wall with the two doors.
        for x in (a+.687,b-.714):
            item(k,'minecase',x,5.714*side,z,pi/2 if x<b-1 else -pi/2,2)
        for x,w in p.wing(n):
            if a<x<b:
                for s in (-1,1):
                    k.block(x+s*(w/2-.116),side*6.839,.288,.119,z+.446,z+2.876,'minecurtain')


def washroom(k,a,b,side,z):
    for j in range(max(1,int((b-a-.25)/1.024))):
        x=a+.809+1.015*j
        if x+.431>b-.127:
            break
        k.block(x,5.994*side,.824,1.61,z,z+.129,'tile')
        k.block(x+.443,5.935*side,.063,1.756,z+.123,z+2.062,'linoleum')
        k.block(x+.197,5.056*side,.468,.058,z+.231,z+2.04,'linoleum')
        lathe(k,x,6.076*side,[(z+.128,.148),(z+.366,.225),(z+.433,.204)],'milk',10)
    k.block(a+.631,3.813*side,.832,1.923,z+.734,z+.87,'minegranite')
    for d in (-.47,.47):
        y=(3.814+d)*side
        lathe(k,a+.631,y,[(z+.871,.168),(z+.927,.262)],'milk')
        k.block(a+.297,y,.06,.045,z+.872,z+1.064,'inox')


def ordinary(l,n,z,t):
    with room(l,n,'教研室、资料架与盥洗间' if n!=5 else '闷顶 · 桁架、检修间与吊杆',
              refs='MINCAD / ZMINH-41 / RM2048',evidence='结构开间，家具与轻隔墙推定') as k:
        if n==5:
            for x in (-7.97,-5.229,-2.454,0,2.454,5.229,7.97):
                k.block(x,0,.135,16.471,t-.75,t-.543,'graphite')
                for y in np.arange(-7,8,2.4):
                    k.beam((x,y,t-.571),(x,y+1.214,t+.138),.047,'galv')
                    k.beam((x,y+1.214,t+.138),(x,y+2.431,t-.571),.047,'galv')
            for x in (-6.391,6.391):
                k.block(x,-6.284,1.986,1.126,z,z+1.013,'grate')
                k.block(x,-6.284,1.724,.915,z+1.012,z+1.886,'galv')
            return
        for s in (-1,1):
            edges=[29.2 if n<0 else -46.4,*p.partitions(n,s),46.4]
            for j,(a,b) in enumerate(zip(edges,edges[1:])):
                if a==-4.6 and s>0 or a==4.6 and s>0:
                    continue
                if s<0 and (a>=42.8 or a<-40):
                    continue
                if n==1 and (s,a) in ((-1,-39.52),(-1,-4.6),(1,-39.4),(1,15.6)):
                    continue
                if n==2 and (s,a) in f.SUITES or n<0 and s<0:
                    continue
                if s>0 and (a<-40 or a>=42.8) and n>0:
                    washroom(k,a,b,s,z)
                    continue
                if n>=1 and s>0 and a==-8.6:
                    k.block(-6.588,6.527,2.587,.884,z,z+.873,'geogrey')
                    k.block(-5.936,6.529,.866,.557,z+.873,z+1.771,'inox')
                    k.block(-5.936,6.191,.741,.165,z+1.048,z+1.676,'graphite')
                    k.sign('开水间',-6.234,.969,z+1.717,.158,'grate')
                    continue
                w=b-a
                for x in np.linspace(a+1.611,b-1.611,max(1,round(w/3.55))):
                    item(k,'mineoffice',x,4.535*s,z,0 if s>0 else pi,int((j+n)%5==0))
                item(k,'minecase',b-.521,s*5.556,z,-pi/2,(j+n)%3)
                if w>5.287:
                    item(k,'minecase',b-.521,s*4.508,z,-pi/2,j%3)
                    if j%2==0:
                        item(k,'geoplant',a+.852,6.167*s,z,scale=1.146)


def arrange(l,n,z,t):
    if n==1:
        foyer(l)
        museum(l,z,t)
        lab(l,1,-39.52,-12.2,-1,z)
    if n<0:
        lab(l,-1,29.2,42.8,-1,z)
    if n==2:
        for (side,a),(name,b,refs) in f.SUITES.items():
            f.meeting(l,side,name,a,b,z,t,refs)
    ordinary(l,n,z,t)
