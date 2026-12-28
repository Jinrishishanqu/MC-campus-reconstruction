"""Shared illuminated vitrines and individually identified museum plinths."""
from math import cos,sin,pi,tau
from random import Random
import numpy as np
from fixtures import LIBRARY,lathe
from .core import PALETTE,item,shift,pipe
from .geo_samples import dims,display,TABLE,mineral

PALETTE.update(displayglass='8598a2',rosecase='a0847f',casewhite='eed9bf',casebronze='836e59',paleamber='eed196',
    labelcrimson='b93137',labelpine='146651',labelnavy='306997',displayscreen='133268',
    amberwood='572e28',reddesk='803333',lilac='6753a9',mineralblue='2f7599',
    cobaltcase='2e6080',casechalk='e1ddcc',displaygray='524c51',
    skycase='75abc1',galleryceiling='faf5e9',mapleline='836d5c')


def label(l,x,y,b,key='casechalk',number=0,w=.249,h=.112):
    l.block(x,y,w,.014,b,b+h,key)
    if number:
        for j,c in enumerate(str(number)):
            d=(j-(len(str(number))-1)*.5)*h*.5
            l.sign(c,x+d,y-.008,b+h*.5,h*.728,'milk')
    else:
        for j in range(2):
            z=b+h*(.36+j*.282)
            l.block(x-w*j*.083,y-.008,w*(.763-.16*j),.003,z,z+.006,'casebronze')


def pedestal(l,k,x,y,b,a=0,h=.368,*,timber=False,hood=False):
    v=shift(l,x,y,a)
    total=int(TABLE[k]['标称总高cm'])
    width,depth,height=dims(k)
    if total:h=round(total*.01-height,4)
    w=max(width+.448,.974)
    d=max(depth+.396,.816)
    top=b+h
    key='amberwood' if timber else 'limestonegrey'
    v.block(0,0,w,d,b,b+.092,key)
    v.block(0,0,w-.08,d-.08,top-.105,top-.031,key)
    v.block(0,0,w,d,top-.032,top,'walnut' if timber else 'frameblack')
    for s in (-1,1):
        for t in (-1,1):
            v.block(s*(w/2-.122),t*(d/2-.107),.125,.128,b+.023,top-.057,key)
        if timber:
            for z in [b+.093,top-.123]:
                v.block(0,s*(d/2-.112),w-.281,.061,z-.037,z+.016,'oak')
    if not timber:v.block(0,0,w-.149,d-.125,b+.064,top-.082,'galleryedge')
    display(v,k,0,0,top)
    label(v,0,-d*.5-.009,top-.147,'labelpine',k,w=.327,h=.134)
    if hood:
        h=top+height+.169
        for s in (-1,1):
            v.block(s*(w/2-.039),0,.009,d-.07,top,h,'displayglass')
            v.block(0,s*(d/2-.036),w-.079,.009,top,h,'displayglass')
        v.block(0,0,w-.076,d-.066,h,h+.008,'displayglass')


def collection(l,k):
    """Small pieces form one linked tray. None count towards the numbered inventory."""
    rng=Random(239+k)
    colors=['speccalcite','specsalt','specdark','specmauve','specsilver','specbronze','speclava',
            'specmica','specsage','specgold','specsulfur','specamethyst','specquartz']
    for j in range(6):
        x=(j-2.5)*.36
        key=rng.choice(colors)
        lathe(l,x,0,[(0,.126),(.03,.127),(.042,.102)],'specdark',9)
        habit=(j+k)%5
        if habit==0:
            lathe(l,x,0,[(.035,.068),(.079,.118),(.126,.086),(.159,.049)],key,6)
        elif habit==1:
            v=shift(l,x,0,.21)
            for u in (-.071,0,.052):
                v.block(u,0,.086,.122,.031,.105+rng.uniform(.002,.12),key)
        else:
            n=[0,0,5,2,3][habit]
            for m in range(n):
                a=m*tau/n
                mineral(l,(x+.048*cos(a),.042*sin(a),.031),rng.uniform(.031,.067),
                        rng.uniform(.061,.193),.063 if habit==4 else .32,
                        (.266*cos(a),.247*sin(a)),4 if habit==4 else 6,key,j,.188)
        label(l,x,-.147,.002,w=.144,h=.073)


LIBRARY['mineraltray']=('标本托盘 · 背景展陈',collection)
SCHEMES={
    'fossil':('skycase','galblue','labelpine','labelnavy'),
    'ore':('orehall','rosecase','labelcrimson','rosecase'),
    'gem':('frameblack','casebronze','galgold','casebronze'),
    'rock':('conference','walnut','specimenwall','casebronze'),
    'blue':('skycase','galblue','labelnavy','displayscreen')}


def illustration(l,x,y,b,d,h,ink,seed):
    """Insets with separate shade rails, folded strata and section lines."""
    v=shift(l,x,y)
    rng=Random(seed)
    v.block(0,0,d,.036,b,b+h,ink)
    v.block(0,-.021,d*.925,.028,b+.27*h,b+.795*h,'casechalk')
    for j in range(3):
        v.block(d*(-.061 if j==2 else 0),-.026,d*(.714 if j==0 else .881-.137*(j-1)),
                .02,b+(.866 if j==0 else .168-j*.043)*h,b+(.891 if j==0 else .177-j*.043)*h,'paleamber')
    u=np.linspace(-d*.462,d*.462,9)
    amp=rng.uniform(.054,.115)
    for j,key in enumerate(['galleryedge','specsage','mineralblue','specrose','speccalcite']):
        z=b+(.31+j*.079)*h
        points=[(a,-.041-j*.001,z+amp*sin(a*4+j*.384)+rng.uniform(-.022,.022)) for a in u]
        for (a,c,t),(e,g,r) in zip(points,points[1:]):
            v.face([(a,c,t),(e,g,r),(e,g,r+h*.074),(a,c,t+h*.074)],key)


def cabinet(l,x,y,b,angle,w,style,seed,*,feature=0):
    """Wall at v=0, cases project 1.10 m towards a visitor at negative v."""
    v=shift(l,x,y,angle)
    key,back,card,ink=SCHEMES[style]
    v.block(0,-.52,w,1.04,b,b+.608,key)
    v.block(0,-.555,w,1.102,b+.598,b+.68,'casewhite')
    v.block(0,-.534,w,1.08,b+3.17,b+3.433,key)
    v.block(0,-.541,w-.368,.847,b+3.154,b+3.17,'boardlight')
    v.block(0,-.041,w,.097,b+.41,b+3.249,back)
    for side in (-1,1):
        v.block(side*(w/2-.066),-.532,.131,1.083,b+.024,b+3.193,key)
        v.block(side*(w/2-.144),-.534,.025,.99,b+.68,b+3.178,'casewhite')
        v.block(0,-.591+side*.476,w-.26,.022,b+3.119,b+3.178,'specdark')
        v.block(side*(w/2-.371),-1.09,.136,.016,b+.35,b+.521,'brass')
        v.block(side*(w/2-.368),-1.104,.075,.016,b+.386,b+.484,'inox')
    for x in np.linspace(-w/2+.144,w/2-.144,4)[1:-1]:
        v.block(x,-1.067,.011,.011,b+.644,b+3.169,'inox')
    v.face([(-w/2+.136,-1.063,b+.675),(w/2-.136,-1.063,b+.675),
            (w/2-.136,-1.063,b+3.153),(-w/2+.136,-1.063,b+3.153)],'displayglass')
    for d in (-1,0,1):
        if style=='gem':
            a=shift(v,d*w*.235,-.12)
            ring=[(cos(j*pi/3+.524)*.512,0,b+2.268+sin(j*pi/3+.524)*.512) for j in range(7)]
            pipe(a,ring,.042,'paleamber',6)
        else:illustration(v,d*w*.282,-.112,b+1.608,w*.252,1.377,ink,100*seed+d)
    if feature:
        v.block(0,-.565,w-.32,.929,b+.669,b+.886,'casewhite')
        v.block(0,-.55,w*.57,.653,b+.873,b+1.044,'galleryedge')
        display(v,feature,0,-.551,b+1.044)
        label(v,0,-.911,b+.909,card,feature,w=.288,h=.124)
    else:
        for j in range(3):
            h=b+.698+j*.213
            v.block(0,-.523+j*.139,w-.329,1.011-j*.279,b+.669,h,'casewhite')
            item(v,'mineraltray',0,-.841+j*.312,h,variant=(seed+j)%5,scale=((w-.49)/2.142,.781,1.))
        for j in range(4):
            v.block((j-1.5)*w*.223,-1.006,w*.214,.077,b+.666,b+.738,card)
