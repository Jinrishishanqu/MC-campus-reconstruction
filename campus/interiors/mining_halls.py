"""Photographic studies of two stepped rooms whose wing is not identified.

Each has a private origin at the front, on the aisle. +Y points to the
dais. No assembly from this file is included in the georeferenced scene.
"""
from math import pi
import numpy as np
from buildings import Local
from geometry import Mesh
from .core import LIBRARY,room,item,panel,passage,shift,solid,box,lathe,pipe
from .earth_furnish import rostrum
from . import mining_plan as p

ROWS={'T301':10,'T302':11}
PITCH=.943
WIDTH=11.42
AISLE=1.121
SEATS=7
STEP=.175
FIRST=-1.409
FRONT=3.267
TOP=5.461
REFERENCES={
    'T301':'ZMINY / ZMINY-01 / ZMINY-03 / RM2074-04 / RM2301-01 / RM2301-03',
    'T302':'RM2047-01 / RM2030-04 / RM2040-04 / RM2006-01 / RM2006-07'}
CAUTION='独立照片拟合，未在地图落位。座席颜色及台口有实景依据，排数、踏级、跨度和净高均未实测。'


def arm(l,blue):
    main='linoleum' if blue else 'minevelvet'
    side='minestone' if blue else 'minedesk'
    for s in (-1,1):
        x=.277*s
        l.block(x,-.067,.063,.516,0,.046,'minejoint')
        l.block(x,-.059,.047,.399,.024,.603,side)
        l.block(x,-.015,.059,.51,.582,.648,'walnut')
        l.block(x,-.129,.067,.239,.642,.656,'minedark')
    l.block(0,-.023,.501,.48,.351,.458,main)
    l.block(0,.015,.504,.381,.443,.493,main)
    l.beam((0,-.186,.369),(0,-.272,.898),.481,main,.136)
    l.beam((0,-.249,.596),(0,-.293,.966),.496,'minejoint' if blue else 'minetimber',.087)
    key='deepseat' if blue else 'minevelvet'
    l.beam((0,-.267,.773),(0,-.293,.992),.516,key,.134)
    l.block(0,-.287,.446,.128,.978,1.018,key)
    if blue:
        for j in range(3):
            l.block(0,-.379,.142-j*.021,.009,.872+.028*j,.882+.028*j,'minegranite')
    l.block(0,-.348,.303,.032,.51,.725,'mineplinth' if blue else 'walnut')


LIBRARY.update(minearm=('采矿楼 · 报告厅折叠椅',arm))


def row(n):
    return FIRST-n*PITCH,n*STEP


def bowl(l,count,blue):
    back=FIRST-(count-.5)*PITCH
    first=FIRST+PITCH/2
    edge=back-1.64
    l.block(0,(first+FRONT)/2,WIDTH,FRONT-first,-.291,0,'woodfloor')
    for j in range(count):
        y,z=row(j)
        l.block(0,y,WIDTH,PITCH+.001,-.239,z-.036,'walnut')
        l.block(0,y,WIDTH,PITCH+.002,z-.039,z,'geooak' if blue else 'woodfloor')
        l.block(0,y+PITCH/2-.041,AISLE,.065,z,z+.006,'brass')
        for s in (-1,1):
            for i in range(SEATS):
                x=s*(AISLE/2+.324+i*.629)
                item(l,'minearm',x,y,z,0,int(blue),positions=1)
            if blue and j%2==1:
                l.block(5.09*s,y+PITCH/2-.131,.118,.076,z-.08,z-.036,'lampgold')
    l.block(0,(back+edge)/2,WIDTH,back-edge,-.133,STEP*(count-1),'woodfloor')
    return edge


def glazing(k,edge,blue):
    pane='earthclear'
    coords=np.linspace(edge+1.896,-.64,4)
    holes=[]
    rear=(ROWS['T302' if blue else 'T301']-1)*STEP
    for y in coords:
        z=max(0,(FIRST-y)*STEP/PITCH)
        holes.append((y,2.376,z+.734,4.632))
    holes.append((1.169,1.291,0,2.365))
    panel(k,edge,FRONT,0,0,TOP,'mineboard',holes,.215)
    for y,w,b,h in holes[:-1]:
        k.block(y,0,w,.019,b,h,pane)
        for s in (-1,0,1):
            k.block(y+s*(w/2-.042),0,.078,.14,b,h,'steelframe')
        for z in (b,h-.731,h):
            k.block(y,0,w,.14,z-.039,z+.039,'inox')
        k.block(y,.143,w+.16,.112,4.569,4.709,'minejoint')
        if blue:
            k.block(y,.157,w+.08,.037,3.785,4.611,'ceiltile')
        else:
            for s in (-1,1):
                for j in range(5):
                    k.block(y+s*(w/2-j*.056),.136+(j%2)*.074,.075,.09,b-.509,h,'minestone')
        k.block(y,.154,w+.11,.271,b-.065,b,'minegranite')
    for j,y in enumerate(np.linspace(edge+.626,FRONT-.625,5)):
        panel(k,y-.284,y+.284,.138,0,TOP,'deskveneer' if blue else 'roomwall',
              [(1.169,1.294,0,2.365)],.108)
        if j in (1,3):
            k.block(y,.338,.317,.266,4.048,4.787,'frameblack')
            k.block(y,.474,.254,.022,4.12,4.661,'console')
    passage(shift(k,1.169,0,pi),0,0,0,1.291,2.365,.218,'walnut',False)
    k.block(edge+.28,.127,.39,.118,rear,4.629,'minejoint')


def platform(l,blue):
    tone='walnut' if blue else 'minedesk'
    front=FRONT-.183
    l.block(0,front,WIDTH,.317,0,TOP,'deskveneer' if blue else 'minetimber')
    for x in np.arange(-5.022,5.381,.812):
        l.block(x,front-.173,.012,.013,0,TOP,'minejoint')
    if not blue:
        for j in range(64):
            x=(j-31.5)*.107
            l.block(x,2.837-(j%2)*.021,.109,.152,.034,4.964,'minevelvet' if j%3 else 'crimson')
    else:
        l.block(0,2.774,6.4,.123,.081,4.974,'minedark')
    w=5.845 if blue else 4.454
    l.block(0,2.658,w+.164,.099,1.628,4.622,'frameblack')
    l.block(0,2.592,w,.045,1.728,4.527,'minescreen' if blue else 'mineboard')
    l.block(0,2.538,w+.239,.105,1.604,1.697,'inox')
    l.sign('资源与安全工程学院',0,2.528,3.326,.326,'milk' if blue else 'geoscreen',
           spacing=1.043,relief=.014)
    l.block(0,2.515,3.215,.023,2.915,2.944,'oldbrass')
    l.block(0,1.741,9.546,2.174,0,.184,'woodfloor')
    for i in range(5):
        x=(i-2)*1.333
        item(l,'minechair',x,1.999,.184,0,'dark',positions=1)
        l.block(x,1.267,1.323,.684,.886,.959,tone)
        l.block(x,.962,1.279,.121,.187,.905,tone)
        l.block(x,.885,1.118,.043,.297,.761,'deskveneer' if blue else 'wallpanel')
        l.block(x,1.204,.373,.283,.959,.972,'paper')
        l.block(x+.382,1.137,.168,.178,.96,1.014,'graphite')
        pipe(l,[(x+.384,1.131,1.01),(x+.386,1.181,1.279),
                (x+.206,1.303,1.36)],.012,'graphite',6)
    rostrum(l,4.096,1.271,.184,turn=0)
    l.sign('CSU',4.096,.973,.839,.132,'oldbrass')
    for s in (-1,1):
        x=s*2.762
        l.block(x,-.652,4.301,.507,.716,.783,tone)
        l.block(x,-.43,4.204,.096,.026,.771,tone)
        for j in (-1,0,1):
            l.block(x+j*1.991,-.668,.084,.433,0,.723,tone)


def overhead(k,edge,blue):
    d,y=FRONT-edge,(FRONT+edge)/2
    k.block(0,y,WIDTH,d,TOP,TOP+.171,'ceiltile')
    if blue:
        rim=box(-WIDTH/2,edge,WIDTH/2,FRONT)
        cut=rim.buffer(-1.031,join_style=2)
        solid(k,rim.difference(cut),TOP-.334,TOP,'roomwall')
        solid(k,cut.difference(cut.buffer(-.113,join_style=2)),TOP-.196,TOP-.154,'boardlight')
        for x in (-2.86,0.,2.86):
            for u in np.arange(edge+1.942,1.96,2.249):
                k.block(x,u,.624,.615,TOP-.091,TOP,'striplight')
                for j in range(4):
                    k.block(x+.123*(j-1.5),u,.019,.619,TOP-.119,TOP-.084,'galv')
    else:
        for u in np.arange(edge+.584,FRONT,1.909):
            k.block(0,u,WIDTH,.277,TOP-.273,TOP,'mineboard')
            for x in (-3.227,0,3.227):
                k.block(x,u,1.641,.131,TOP-.293,TOP-.256,'striplight')
    k.block(0,-3.226,.098,.098,4.693,TOP,'minejoint')
    k.block(0,-3.226,.558,.422,4.588,4.798,'mineplinth')
    k.block(-.086,-2.985,.152,.075,4.627,4.758,'graphite')
    for s in (-1,1):
        for u in np.arange(edge+.7,FRONT,1.465):
            lathe(k,5.032*s,u,[(5.041,.084),(5.11,.096),(5.127,.084)],'striplight',10)


def build():
    for key,count in ROWS.items():
        blue=key=='T302'
        # The dummy local parent is metadata only, never emitted as a mesh.
        src=Mesh('', '采矿楼',osm='way/'+str(p.OWNER),campus='YL',base_m=0,refs=REFERENCES[key])
        root=Local(src,0,0,0)
        with room(root,key,'蓝座报告厅' if blue else '红座报告厅',
                  evidence='多角度照片拟合，独立场景',notes=CAUTION) as k:
            k.m.props.update(seat_count=SEATS*2*count+5,rows=count,aisle=AISLE)
            edge=bowl(k,count,blue)
            platform(k,blue)
            for s in (-1,1):
                # +Y of each rotated wall points inward.
                if s<0:
                    a=shift(k,-WIDTH/2,0,-pi/2)
                    # Reflect the already measured side panel about X.
                    start=len(a.m.v)
                    face=len(a.m.f)
                    glazing(shift(k,WIDTH/2,0,pi/2),edge,blue)
                    for i in range(start,len(a.m.v)):
                        x,y,z=a.m.v[i]
                        a.m.v[i]=-x,y,z
                    for i in range(face,len(a.m.f)):
                        a.m.f[i]=a.m.f[i][::-1]
                else:
                    glazing(shift(k,WIDTH/2,0,pi/2),edge,blue)
            back=(count-1)*STEP
            panel(k,-WIDTH/2,WIDTH/2,edge,back,TOP,'mineboard',
                  [(-3.66,1.417,back,back+2.359)],.215)
            passage(k,-3.66,edge,back,1.417,2.359,.215,'walnut',False)
        with room(root,key,'投影机、灯具与吊顶',ceiling=True,notes=CAUTION) as k:
            overhead(k,edge,blue)
