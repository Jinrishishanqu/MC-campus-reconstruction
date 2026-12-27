"""Through openings around a surveyed outline and a set of fitted stairs."""
from math import pi,atan2,hypot

import numpy as np
import shapely as sh
from shapely.geometry import box

import craft
from .core import solid,room,panel,shift,item,turn_stair,stair_barrier,flight,LIBRARY
from .college_plan import FIRST,SECOND,THIRD
from . import academic


def window(l,k):
    mode,w,h,n,shade=k
    craft.sash(l,0,.118,0,w+.032,h+.019,n,1,trim='acwhite',pane='iceglass')
    top=h-.564
    l.block(0,.064,w,.048,top,top+.044,'sash')
    l.block(0,.082,w+.215,.495,-.084,.027,'pewter' if mode==1 else 'ivory')
    l.block(0,-.039,w+.192,.165,h-.012,h+.094,'brickblue' if mode==1 else 'ivory')
    for s in (-1,1):
        l.block(s*(w/2+.028),.041,.071,.176,.025,h+.083,'brickblue' if mode==1 else 'ivory')
    if shade:
        l.block(0,.41,w+.14,.028,.369,h-.091,'linen')
        for i in range(4):
            l.block(-.318*w+i*.206*w,.428,.026,.036,.368,h-.092,'alcove')


def split(l,k):
    craft.condenser(l,0,0,0,rich=bool(k))


LIBRARY.update(academicwindow=('教室窗及窗台',window),outdoorunit=('壁挂式空调外机',split))


def foundation(l,poly,plan,cap):
    z=plan.levels[0]
    solid(l,poly.buffer(.066,join_style=2),-.121,z-.041,'base')
    solid(l,poly.buffer(.218,join_style=2),cap-.192,cap,'coping','roof')
    if plan==THIRD:
        rim=poly.buffer(.071,join_style=2)
        void=poly.buffer(-.14,join_style=2)
        solid(l,rim-void,cap,cap+.55,'creambrick')
        solid(l,rim.buffer(.081,join_style=2)-void.buffer(-.071,join_style=2),
              cap+.549,cap+.632,'ivory')
        for x in (-19,19):
            l.block(x,4.67,4.32,6.89,cap,cap+.71,'base')
            l.block(x,4.67,4.65,7.16,cap+.715,cap+.864,'ivory')
    elif plan==FIRST:
        l.hip(-.16,8.07,106.58,20.72,cap+.074,2.95,'ridge')
        l.hip(.85,-26.16,33.64,18.51,cap+.03,2.62,'ridge')
        l.hip(.254,-9.83,21.3,11.33,cap+.09,1.83,'ridge',vertical=True)
        l.hip(-.88,16.78,14.31,8.32,cap+1.18,2.02,'ridge')
        l.block(-.88,19.47,12.81,1.11,cap-.08,cap+1.038,'brickblue')
    elif plan==SECOND:
        l.hip(.3,3.83,102.7,12.81,cap+.08,2.38,'ridge')
        l.hip(-.36,-1.15,77.66,20,cap+.015,3.072,'ridge')
        l.hip(.93,-9.1,14.1,10.85,cap+.115,1.72,'ridge')


def gate(l,d,w,z,plan):
    """Six-panel glazed portal. Central leaves folded into a free opening."""
    n=6
    span=w/n
    h=2.34 if plan==FIRST else 2.36
    for i in range(n):
        u=d-w*.5+span*(i+.5)
        craft.sash(l,u,.143,z+h,span,.632,1,1,trim='inox',pane='iceglass')
        side=-1 if i==2 else 1 if i==3 else 0
        if side:
            leaf=shift(l,u+side*span/2,.148,-side*1.436)
            c=-side*span/2
        else:
            leaf=shift(l,u,.148)
            c=0
        craft.sash(leaf,c,0,z+.012,span,h-.01,1,1,trim='inox',pane='iceglass',profile=.061)
        leaf.block(c,0,span-.091,.045,z+1.159,z+1.263,'blueband')
        for s in [-1,1]:
            a=c+(1 if i%2==0 else -1)*span*.34
            leaf.block(a,.069*s,.032,.037,z+.879,z+1.387,'inox')
            for t in [.914,1.337]:leaf.block(a,.048*s,.024,.089,z+t,z+t+.028,'inox')
    for s in (-1,1):
        l.block(d+s*(w/2+.17),-.143,.32,.72,z,z+3.222,'brickblue' if plan==FIRST else 'creambrick')
    l.block(d,-.313,w+.7,.92,z+2.993,z+3.372,'brickblue' if plan==FIRST else 'creambrick')
    if plan==FIRST:
        l.block(d,-2.136,15.69,4.46,z+2.954,z+3.637,'slate')
        l.block(d,-2.17,15.98,4.58,z+3.634,z+3.727,'pewter')
        for x in [-5.58,-3.13,3.13,5.58]:
            l.block(d+x,-3.184,.602,.602,z,z+2.971,'brickblue')
            l.block(d+x,-3.184,.692,.692,z,z+.662,'base')
        for x,t in ((3.133,'法学院'),(3.94,'人文学院')):
            l.block(d+x,-3.561,.578,.123,z+.31,z+2.961,'milk')
            l.sign(t,d+x,-3.628,z+1.68,.372,'graphite',vertical=True,spacing=1.21)
        landing,run,width,stairs=4.23,2.73,13.99,5
    elif plan==SECOND:
        l.block(d,-1.38,10.46,3.22,z+3.127,z+3.567,'ivory')
        l.sign('第二教学楼',d,-2.998,z+3.35,.358,'walnut',spacing=1.31)
        for s in [-1,1]:
            l.block(d+s*4.51,-2.148,.513,.513,z,z+3.181,'masonry')
        landing,run,width,stairs=2.43,1.78,10.51,4
    else:
        l.block(d+3.583,-.132,.642,.519,z,z+3.296,'creambrick')
        l.block(d+3.661,-.431,.589,.073,z+.417,z+3.027,'brass')
        l.sign('中南大学马克思主义学院',d+3.661,-.478,z+1.723,.207,'inkstone',vertical=True,spacing=1.19)
        landing,run,width,stairs=1.598,1.35,9.212,3
    l.block(d,-landing/2+.079,width,landing+.172,-.525,z,'paver')
    # The lower two thresholds abut a shallow grade. The first riser and
    # its footing extend into terrain, maintaining a continuous approach.
    b=0 if plan==FIRST else -.106 if plan==SECOND else -.091
    flight(l,d,-landing-run,b,width,run,z-b,stairs,'paver',sides=(),full=True)
    l.block(d,-landing-.5*run,width,run,-.747,b-.111,'base')


def face(l,plan,n,p,q,z,t):
    x,y=p
    u,v=q
    length=hypot(u-x,v-y)
    a=atan2(v-y,u-x)
    zone=shift(l,x,y,a)
    mode=(FIRST,SECOND,THIRD).index(plan)+1
    finish=['brickblue','masonry','creambrick'][mode-1]
    front=(mode==1 and y>19.5 and v>19.5 and length>11 or
           mode==2 and y<-13 and v<-13 and length>12 or
           mode==3 and y<-12 and v<-12 and length>48)
    fillings=[]
    if front:
        w=[6.66,5.944,5.868][mode-1]
        if not n:
            fillings.append((length/2,w,z,z+2.991))
            gate(zone,length/2,w,z,plan)
        else:
            w=[7.33,6.92,5.884][mode-1]
            fillings.append((length/2,w,z+.854,z+2.879))
            item(zone,'academicwindow',length/2,0,z+.849,variant=(mode,w,2.03,8,False))
            for s in (-1,1):
                if mode==1:item(zone,'outdoorunit',length/2+s*2.11,0,z+.183,variant=1)
                zone.block(length/2+s*(w/2+.61),-.089,.432,.356,z-.118,t,'pewter' if mode==1 else 'ivory')
    if length>3 and (not front or mode==3):
        count=round(length/(3.55 if mode==1 else 3.7))
        spacing=(length-.49)/count
        width=round(spacing*.8 if mode==1 else spacing*.693,3)
        for j in range(count):
            d=.245+(j+.5)*spacing
            if front and abs(d-length/2)<4.83+width/2:continue
            h=1.823 if mode==1 else 2.014
            fillings.append((d,width,z+.889,z+.889+h))
            item(zone,'academicwindow',d,0,z+.88,
                 variant=(mode,width,h+.021,4 if width>2.6 else 3,(n*17+j*7+int(length))%17==0))
            if (j*7+3*n+2*mode)%9<(5 if mode==1 else 2) and length>7:
                item(zone,'outdoorunit',d if mode!=1 else d+.481,0,z+.194,variant=int(length>20 and not n))
            if j and (j%2==0 or mode==1) and (not front or abs(d-length/2)>7.5):
                zone.block(d-spacing/2,-.062,.265,.227,z-.091,t-.038,'pewter' if mode==1 else finish)
    panel(zone,-.024,length+.024,.165,z-.119,t-.066,finish,fillings,.34)
    if length>4:
        zone.block(length/2,-.048,length+.097,.127,t-.223,t-.108,'brickblue' if mode==1 else 'ivory')
        if length>9:
            for d in (.239,length-.239):
                zone.block(d,-.051,.251,.236,z-.152,t-.039,finish)
                if d<1 and not n:craft.downpipe(zone,d,-.207,plan.levels[-1]+3.723,z-.122)
    else:
        zone.block(.032,.122,.234,.269,z-.105,t-.159,finish)


def shell(l,poly,plan,k,cap):
    z=plan.levels[k]
    top=k==len(plan.levels)-1
    t=cap if top else plan.levels[k+1]
    cut=plan.cuts()
    with room(l,k+1,'外墙、楼板与转折楼梯',evidence='地图轮廓＋层高、门窗与楼梯拟合') as r:
        solid(r,poly-cut if k else poly,z-.193,z,'sectionwall','creamfloor')
        path=list(sh.orient_polygons(poly).exterior.coords)
        for p,q in zip(path,path[1:]):face(r,plan,k,p,q,z,t)
        for x,y,d in plan.wells:
            a=pi if d<0 else 0
            if not top:turn_stair(r,x,y,z,t-z,plan.sw,plan.run,a)
            stair_barrier(shift(r,x,y,a),0,0,z,plan.sw,plan.run,entry=k==0,top=top)
    with room(l,k+1,'吊顶基面',ceiling=True) as r:
        solid(r,(poly if top else poly-cut).buffer(-.076),t-.289,t-.166,'ceiltile')
    return z,t-.322
