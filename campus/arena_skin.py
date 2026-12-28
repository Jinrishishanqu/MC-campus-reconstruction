"""Splayed metal panels, clerestories and re-entrant glazing of the two halls."""
from math import cos,pi,sin
import numpy as np
from interiors import arena_plan as p
from interiors.arena_parts import window
from interiors.core import panel,passage,shift,rail
from craft import part


def roofs(l,annex=False):
    """Ruled metal panels. Heights and the widths of raised glazing are inferred.
    End strips in the drawing do not share the central 8.4 m rhythm.
    """
    if annex:
        b=shift(l,-2,-p.V)
        edges=p.SPEC['annex_folds'][1:]
        half=(p.SPEC['annex_roof'][1]-p.SPEC['annex_roof'][0])/2
        spring,peak=21.185,p.SPEC['heights'][1]-.127
        b.block(0,edges[0]-.48,38.8,.96,20.73,spring,'ribs')
        shape=[12.9]*8
    else:
        b=l
        half=p.SPEC['roof'][0]/2
        spring,peak=27.06,p.SPEC['heights'][0]-.127
        edges=p.SPEC['main_folds']
        shape=[0,0,26.6,27.6,28.1,28.9,28.4,27.4,25.8,22.1,20.6,19,18,0,0]
    def beam(a,c,w=.115):b.beam(a,c,w,'ribs')
    for i,(start,end,k) in enumerate(zip(edges[::2],edges[1::2],shape)):
        for sign in (-1,1):
            # The front surfaces and corner cheeks meet along the same inclined edge.
            a=sign*half
            b.face([(a,start,spring),(a,end,peak),(a,end,spring-.44),
                    (a,start,spring-.44)],'sidemesh')
            beam((a,start,spring),(a,end,peak),.146)
        if k:
            v=end-(2.18 if annex else 2.32 if i<9 else 1.9)
            corn=(-half,start,spring),(half,start,spring),(half,end,peak),(-half,end,peak)
            left=(-k,v,peak)
            right=(k,v,peak)
            b.face([corn[0],corn[1],right,left],'arenafoil')
            b.face([corn[3],corn[0],left],'zinc')
            b.face([corn[1],corn[2],right],'zinc')
            # Inset light panels, visible between solid sloping webs.
            b.face([left,right,corn[2],corn[3]],'toplight')
            for edge,fold in zip((corn[0],corn[1]),(left,right)):beam(edge,fold)
            beam(left,right)
            for x in np.linspace(-k,k,round(k*.85)+1):
                beam((x,v,peak),(x,end,peak),.097)
        else:
            b.face([(-half,start,spring),(half,start,spring),(half,end,peak),(-half,end,peak)],'arenafoil')
        beam((-half,end,peak),(half,end,peak))
        b.face([(-half,end,spring-.17),(-half,end,peak),(half,end,peak),
                (half,end,spring-.17)],'sidemesh')
        if i+1<len(shape):
            end2=edges[i*2+2]
            b.block(0,(end+end2)/2,half*2,end2-end,spring-.243,spring,'arenaedge')
            beam((-half,end,spring),(half,end,spring),.103)
        for sign in (-1,1):
            b.block(sign*(half-.121),(start+end)/2,.255,end-start,spring-.541,spring,'ribs')
    b.block(0,edges[0],half*2,.231,spring-.515,spring,'ribs')


def portico(l,x0,x1,y,z,h,doors,*,w=2.67,bars=(),top=3.1):
    last=x0
    for u in (*doors,x1+w/2):
        window(l,last,u-w/2,y,z+.183,h,bars=bars)
        if u>=x1:break
        passage(l,u,y,z,w,top,depth=.205,leaf=None)
        window(l,u-w/2,u+w/2,y,z+top,h,bars=[b for b in bars if b>z+top],sill=0)
        last=u+w/2


def fin(l,x,y0,y1,b,t,out,count,flare=0):
    """Folded tilted skin, with recessed joints and two levels of seams."""
    for i in range(count):
        a=y0+(y1-y0)*i/count
        c=y0+(y1-y0)*(i+1)/count
        p0=(x,a,b)
        p1=(x,c,b)
        top_a=a+flare*(1-i/count)
        top_c=c+flare*(1-(i+1)/count)
        p2=(x+out,top_c,t)
        p3=(x+out,top_a,t)
        l.face([p0,p1,p2,p3],'sidemesh' if i%3==0 else 'arenafoil')
        l.beam(p0,p3,.148,'charcoal',.207)
        if i:l.beam((x+out*.124/count,a+.218,b),(x+out,top_a+.218,t),.232,'ribs',.347)
        for q in (.25,.5,.75):
            l.beam((x,a+(c-a)*q,b),(x+out,top_a+(top_c-top_a)*q,t),.042,'ribs')
        for r in np.arange(b+1,t,1.0):
            u=x+out*(r-b)/(t-b)
            f=(r-b)/(t-b)
            l.beam((u,a+(top_a-a)*f,r),(u,c+(top_c-c)*f,r),.047,'arenaedge',.042)
    l.beam(p1,p2,.195,'ribs')
    l.beam((x,y0,b),(x,y1,b),.328,'ribs')


def aquatics(l):
    h,d=p.TOP,p.DEPTH
    a=102.37-p.V
    # South stone sign panel beside the glazed pool and badminton lobby.
    with part(l,'两层玻璃入口与开敞门廊') as b:
        portico(b,-19.89,21.42,-d+.48,p.GROUND,h-.38,[11.88,16.36],bars=(3.62,5.54))
        for x in np.linspace(-20.1,21.52,7):
            b.block(x,-d+.471,.569,.59,p.GROUND,h,'ribs')
            b.beam((x,-d+.489,h),(x,-d+.11,15.011),1.038,'ribs',1.05)
        for x in np.linspace(-20.1,21.52,16):
            b.block(x,-32.504,.317,10.227,15.033,15.74,'ribs')
            b.block(x,-32.504,.111,10.218,15.74,15.972,'metal')
        b.block(.72,-d+.314,42.42,1.036,14.566,16.216,'light')
        for x in np.arange(-19.29,21.41,1.606):
            b.block(x,-d-.208,.031,.026,14.632,16.147,'arenaedge')
        for z in (15.115,15.663):
            b.block(.72,-d-.209,42.463,.014,z,z+.022,'arenaedge')
        rail(b,(-21.37,-d+.19,h),(2.04,-d+.19,h),light=True,pitch=1.62)
        b.block(-1.98,-27.16,39.44,.328,20.64,21.28,'ribs')
        for x in (-21.33,17.26):
            b.block(x,-27.21,.821,.412,10.4,20.78,'ribs')
    # Ground-level return walls and deck fascias.
    l.block(-22.36,-d+.35,4.208,1.101,-.275,16.216,'white')
    l.block(22.92,-d+.4,2.98,.8,-.265,h,'white')
    l.block(0,-d+.046,48.8,.297,h-.53,h,'ribs')
    l.block(-2,d-.26,38.8,.532,-.313,1.529,'white')
    window(l,-21.2,17.19,d-.253,1.51,h-.371,panes=15,bars=(4.35,))
    window(l,-21.2,17.19,d-.262,h,20.677,panes=19,bars=(10.74,14.5,17.87))
    for x in np.linspace(-21.28,17.28,7):
        l.block(x,d-.32,.62,.67,-.105,21.1,'white')
    l.block(-2,d-.33,38.76,.76,20.492,21.181,'white')
    for s in [-1,1]:
        x=24.2*s
        b=shift(l,x,0,pi/2)
        end=a if s>0 else 4.12
        b.block((end-d)*.5,0,end+d,.443,-.17,1.511,'white')
        if s<0:
            b.block((end-d)/2,0,end+d,.391,1.457,5.77,'white')
            b.block((end+d)/2,-2.81,d-end,.512,-.123,1.562,'white')
            window(b,end,d,-2.81,1.55,h-.45,bars=(4.92,))
        else:
            for v in (-29.73,-13.51,2.61,18.68):
                b.block(v,0,7.8,.39,1.45,h-.25,'ribs')
            for u,v in [(-25.83,-17.41),(-9.61,-1.29),(6.51,14.78)]:
                window(b,u,v,0,1.465,5.75,panes=4,bars=(4.45,))
            for u,v in [(-d,-33.63),(22.58,a)]:
                b.block((u+v)*.5,0,v-u,.39,1.45,h,'white')
            portico(b,-d+.42,a,0,h,11.01,[-19.98,-6.32,12.76],bars=(10.25,))
            b.block((a-d)*.5,0,a+d,.385,10.99,15.985,'white')
            window(b,-31.6,20.69,-.234,12.11,13.78,bars=(13.201,))
        b.block((end-d)*.5,0,end+d,.412,5.71,h,'white')
        for y in np.arange(-36.82,end,4.09):b.block(y,0,.401,.58,0,6.517,'white')
    # The narrower north bay continues past the end of the east changing wing.
    side=shift(l,17.234,0,pi/2)
    side.block((a+d)/2,0,d-a,.285,-.136,1.57,'ribs')
    window(side,a,d,0,1.56,h-.47,panes=6,bars=(4.75,))
    # Close the return gallery where the north outline narrows. In the
    # north-west aerial view xx5-05 the windows run below the metal sidewall.
    for edge,lo in [(-21.23,4.12),(17.23,a)]:
        wall=shift(l,edge,0,pi/2)
        wall.block((lo+d)/2,0,d-lo,.317,h-.54,h+.887,'ribs')
        window(wall,lo,d,0,h+.867,10.67,bars=(8.362,9.917))
        l.block(edge+(.673 if edge<0 else -.681),(lo+d)/2,1.81,d-lo,10.658,10.91,'ribs')
        wall.block((lo+d)/2,0,d-lo,.327,10.62,11.12,'white')
    for x,w,lo,hi in [(-22.92,3.,-d,4.23),(20.81,7.,-d,a)]:
        l.block(x,(lo+hi)*.5,w,hi-lo,15.48,15.985,'white')
        inside=x+w/2 if x<0 else x-w/2
        l.block(inside,(lo+hi)*.5,.26,hi-lo,10.881,15.86,'ribs')
        l.block(x,hi-.08,w,.222,-.238,15.885,'ribs')
    # The upper court returns align with the narrow metal roof.
    l.block(-24.283,-16.76,.463,41.96,h,16.216,'white')
    l.block(-24.517,-16.76,.038,41.923,h+.123,h+.27,'pewter')
    for z in (14.61,15.24,15.85):
        l.block(-24.52,-16.76,.042,41.911,z,z+.028,'arenaedge')
    l.block(-21.955,-33.42,1.08,8.8,-.17,15.963,'white')
    l.block(-22.9,4.12,3,.46,-.26,16.12,'white')
    l.block(20.82,-27.13,7.16,.442,h,15.91,'white')
    l.block(22.926,-32.593,3.05,10.47,15.36,15.986,'white')
    l.block(-19.736,-13.037,.292,27.93,10.568,10.927,'ribs')
    with part(l,'折面屋盖、斜肋与馆名') as b:
        for s in (-1,1):
            fin(b,-2+17.752*s,-27.2,d,10.87,21.079,s*1.637,8)
        roofs(b,True)
        b.sign('游泳馆',-24.571,-20.23,13.211,1.328,'inkblue',turn=-pi/2,spacing=1.18)
        b.sign('羽毛球馆',-24.571,-26.217,13.211,1.328,'inkblue',turn=-pi/2,spacing=1.18)
        b.block(-24.566,-22.743,.182,.264,13.135,13.394,'inkblue')
        for x,title in [(-2.303,'游泳馆'),(2.46,'羽毛球馆')]:
            b.sign(title,x,-d-.238,15.349,.844,'brass',spacing=1.241)


def screen(l):
    """Inclined glazed baffle in front of the main curtain wall, xxp3-03."""
    left,right=-45.1,24.4
    low,high=10.908,22.215
    def at(x,t,d=0):
        return x,-58.083-4.208*t+d,low+(high-low)*t
    cols=np.linspace(left,right,57)
    rows=np.linspace(0,1,9)
    for j,(a,b) in enumerate(zip(cols,cols[1:])):
        for i,(u,v) in enumerate(zip(rows,rows[1:])):
            blind=(3<=i<6 and (j<18 or j>=53))
            key='midnight' if blind else 'sheetglass' if i<=2 or j%5 else 'iceglass'
            l.face([at(a,u),at(b,u),at(b,v),at(a,v)],key)
        if j%2==0 and j not in (0,54):
            # Top-hung opening lights behind the low transom.
            for x in (a+.06,b-.06):
                l.beam(at(x,.129,-.124),at(x,.253),.054,'midnight')
            l.beam(at(a,.129,-.121),at(b,.129,-.121),.081,'midnight')
    for i,x in enumerate(cols):
        l.beam(at(x,0),at(x,1),.106,'charcoal',.177)
        if not i%7:
            for t in (.07,.57,1.):
                q=at(x,t,.082)
                l.beam(q,(x,-56.59,q[2]),.155,'pewter')
        if i in (0,56):
            l.beam(at(x,0),at(x,1),.34,'arenaedge',.433)
    for t in rows:l.beam(at(left,t),at(right,t),.103,'charcoal',.122)
    l.block(-10.356,-59.427,69.981,5.723,high,high+.191,'arenaedge')
    l.block(-10.356,-62.273,70.11,.238,high-.081,high+.213,'ribs')
    for x in np.arange(-43,23,5.12):
        l.block(x,-61.96,.189,.328,high+.18,high+.241,'lanelight')
    # Short metal skirt, interrupted at the exposed eastern glazing.
    l.block(-10.785,-57.303,71.344,1.65,9.534,low,'ribs')
    for x in np.arange(-44.924,24.1,1.565):
        l.block(x,-58.14,.043,.047,9.536,low,'arenaedge')


def daylight(l):
    # Paired strips visible near the middle of GXSINA-07.
    for j in (6,8):
        edge=p.SPEC['main_folds'][2*j+1]
        for x in np.arange(-10.74,11.14,2.17):
            y=edge-1.06
            l.block(x,y,2.11,1.738,29.022,29.084,'ribs')
            l.block(x,y,1.94,1.585,29.081,29.132,'glass')
            l.block(x,y,.059,1.648,29.129,29.15,'ribs')


def arena(l):
    """The main roof projects past the recessed curtain wall at both ends."""
    h=p.TOP
    with part(l,'主馆南侧外倾玻璃屏') as b:screen(b)
    with part(l,'运动大厅两端幕墙') as b:
        for sign in (-1,1):
            y=sign*56.454
            portico(b,-44.326,44.326,y,p.GROUND,h-.31,
                    [-39.4,-19.07,-10.66,3.44,10.66,19.07,39.4],bars=(3.97,5.3))
            b.block(0,y,89.,1.4,h-.43,h,'light')
            portico(b,-44.286,44.286,y,h,10.623,
                    [-39.4,-32.8,-25.7,-10.9,-3.55,3.55,10.9,25.7,32.8,39.4],w=3.16,bars=(10.279,),top=2.665)
            b.block(0,y,89.,.8,10.594,11.447,'ribs')
            window(b,-44.326,44.326,y,11.44,26.48,bars=(14.76,18.274,21.786,25.26))
            for i,x in enumerate(np.linspace(-44,44,13)):
                b.block(x,y,.448,.881,-.1,26.52,'arenaedge')
                if sign>0:
                    b.block(x,y+1.087,.61,2.68,h,26.51,'sidemesh')
            b.block(0,sign*59.86,92.74,7.163,26.45,26.662,'sidemesh')
            b.block(0,sign*63.185,93.81,.428,25.894,27.1,'ribs')
            if sign>0:
                b.block(0,61.17,89.91,.46,10.38,11.317,'white')
                b.block(0,58.838,90.15,4.791,10.596,10.94,'sidemesh')
            else:
                b.block(34.54,-56.598,20.712,.721,9.862,10.958,'ribs')
            for u in (-1,1):
                toe,bottom=(61.15,10.45) if sign>0 else (58.18,9.534)
                for v in (46.82,45.08):
                    b.face([(u*v,y,bottom),(u*v,sign*toe,bottom),
                            (u*v,sign*63.37,26.66),(u*v,y,26.66)],'ribs')
                b.face([(u*46.82,sign*toe,bottom),(u*45.08,sign*toe,bottom),
                        (u*45.08,sign*63.37,26.66),(u*46.82,sign*63.37,26.66)],'ribs')
                b.block(u*45.04,sign*56.431,2.135,.35,10.46,26.69,'sidemesh')
    for s in (-1,1):
        b=shift(l,s*44.29,0,pi/2)
        portico(b,-56.486,56.486,0,p.GROUND,h-.37,[-49,-31.3,-5.56,9.8,30.46,45.22],
                bars=(3.77,5.37))
        b.block(0,0,113,.466,h-.4,h,'light')
        doors=([-4.3,8.411,22.72] if s<0 else [-49,-23.69,3.648,23.74])
        portico(b,-56.48,56.48,0,h,10.812,doors,bars=(10.32,),top=2.625)
        for v in np.arange(-54.28,55.4,4.2):
            if min(abs(v-u) for u in doors)>1.622:b.block(v,-s*.207,.478,.716,h-.228,11.56,'white')
        b.block(0,0,113,1.383,10.631,11.206,'ribs')
        # The north service panel remains solid beside the ribbed skin.
        b.block(44.81,-s*.14,23.43,.542,10.814,26.73,'white')
    with part(l,'外倾竖肋及东西侧开敞平台') as b:
        for s in (-1,1):
            fin(b,s*45.04,-58.18,33.75,9.534,26.824,s*1.796,11,flare=-5.19)
            b.block(s*44.405,-10.782,1.41,94.721,9.538,10.74,'ribs')
            b.block(s*45.667,47.143,2.44,26.89,10.724,26.738,'ribs')
            for y in np.linspace(34,60.43,9):
                b.block(s*46.917,y,.049,.049,11.071,26.505,'arenaedge')
            for z in (16.86,22.337):b.block(s*46.917,47.145,.064,26.88,z,z+.092,'arenaedge')
            b.sign('中南大学体育馆',s*47.062,46.671,22.97,1.231,'inkblue',turn=s*pi/2,spacing=1.347)
        # Three breaks in the ground-level side screens.
        for y,n in [(-49,4),(-20,3),(3,3),(24.5,3)]:
            for j in range(n):
                u=y+3.432*(j-(n-1)/2)
                b.face([(44.814,u-1.699,.1),(44.814,u+1.698,.1),
                        (49.114,u+1.698,h-.43),(49.114,u-1.699,h-.43)],'sidemesh')
                b.beam((44.814,u-1.699,.1),(49.114,u-1.699,h-.43),.099,'charcoal')
        for y in [-50,-34,40,50]:
            for x,sgn in [(44.19,1),(-44.19,-1)]:
                b.block(x,y,.701,.843,.05,h-.33,'white')
    # Glass returns at the ends of the concourse are standing on a slab.
    l.block(0,58.85,89.01,4.93,h-.52,h,'ribs')
    rail(l,(-44.4,61.19,h),(44.4,61.19,h),light=True,pitch=1.7)
    for s in (-1,1):
        rail(l,(44.4*s,56.498,h),(44.4*s,61.19,h),light=True)
    with part(l,'变节距折面屋盖与天窗') as b:
        roofs(b)
        daylight(b)
