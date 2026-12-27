"""Reusable furniture and teaching equipment. Each family has its own geometry.

The +v direction points towards the writing surface. Dimensions are fits, not
building measurements. Fold mirrored groups by rotation, never negative scale.
"""
from math import pi
import random

import numpy as np

from .core import LIBRARY,PALETTE,item,shift,pipe,lathe
from . import furnish

PALETTE.update(denim='33497a',cadet='7996ce',plasticsky='98c2ee',polar='dde8ee',
    pearl='f1f4f2',blackboard='1e333a',display='326087',indigo='143c64',tomato='b03932',
    projectorface='d8ddef',auditoriumwood='875332',linen='ebe9da',deskedge='d2a880',
    lectern='874127',plantfibre='c5ab89',cabinetoak='b99765',armchair='34302d',
    castor='1e2529',placard='6f1a1c',catalogue='b6bcbc',creambrick='dcceb6',
    concreteold='a69e8a',brickblue='8998a2',masonry='c68b6b',acwhite='dbddda',
    porcelain='d9e1e2',blueband='489acc',cove='5cb3dc',video='2c557b',
    chalk='f2f0e6',jacket='4c5557',inkstone='373632')


def periodicals(l,k):
    """One-sided periodical display or bookcase facing -v."""
    rng=random.Random(34+k)
    display=k>1
    key='bookcase' if display else 'catalogue'
    width,depth,height=(1.2,.39,1.85) if display else (.9,.35,2.)
    l.block(0,depth*.5-.016,width-.061,.032,0,height,key)
    for x in (-(width-.046)/2,(width-.046)/2):l.block(x,0,.046,depth,0,height,key)
    l.block(0,0,width,depth,height-.05,height,key)
    colors=['crimson','brass','inkblue','creambrick','chalkboard','tomato','tungsten','milk']
    n=4 if display else 6
    pitch=(height-.12)/n
    for j in range(n+1):
        z=.076+j*pitch
        l.block(0,0,width-.068,depth,z,z+.037,key)
        if j==n:break
        if display:
            for x in (-.39,-.13,.13,.39):
                v=-depth*.4
                l.beam((x,v,z+.04),(x,.045,z+pitch-.046),.246,'walnut',.027)
                l.beam((x,v-.02,z+.049),(x,.004,z+pitch-.08),.235,rng.choice(colors),.025)
                l.beam((x,-.044,z+pitch-.132),(x,-.036,z+pitch-.122),.168,'pearl',.012)
            l.block(0,-depth*.5+.013,width-.075,.025,z+.031,z+.103,'brass')
        else:
            x=-.393
            while x<.35:
                w=min(rng.uniform(.047,.14),.397-x)
                h=rng.uniform(.238,.312)
                l.block(x+w/2,0,w-.002,.243,z+.037,z+h,rng.choice(colors))
                l.block(x+w/2,-.124,w*.77,.009,z+.1,z+.126,'creamfloor')
                x+=w


def leather(l,k):
    key=('armchair','walnut','denim','crimson')[k%4]
    # Four or five rolling arms, pedestal, armrests and a padded head rail.
    lathe(l,0,0,[(.061,.055),(.348,.046),(.396,.123)],'chrome',8)
    for a in range(5):
        q=shift(l,angle=a*pi*.4)
        q.beam((0,0,.14),(0,.279,.071),.037,'inox')
        q.block(0,.281,.045,.059,.004,.066,'castor')
    for s in (-1,1):
        l.beam((s*.227,-.182,.323),(s*.303,.122,.652),.036,'chrome')
        l.block(s*.295,-.014,.066,.388,.643,.698,key)
        l.beam((s*.29,-.15,.648),(s*.238,-.246,.579),.041,'chrome')
    l.block(0,0,.538,.51,.392,.489,key)
    l.beam((0,-.212,.41),(0,-.323,1.171),.517,key,.099)
    for j in range(4):
        l.block(0,-.177-.021*j,.453,.079,.55+.142*j,.68+.142*j,key)
    l.block(0,-.305,.454,.097,1.082,1.193,key)


def desk_bank(l,k):
    """Three distinct, paired positions. Old connected bench, folding or mesh back."""
    w=1.26
    wood=k==0
    top=['vintagedesk','conference','pearl','lectern'][k]
    leg=['jacket','walnut','inox','inkstone'][k]
    l.block(0,.161,w,.427,.71,.756,top)
    if wood:
        l.block(0,.128,w-.071,.314,.521,.55,'deskedge')
        l.block(0,.342,w-.07,.033,.522,.721,top)
        l.block(0,-.179,w-.069,.347,.419,.465,top)
        for x in (-.49,.49):
            l.block(x,.03,.053,.702,.001,.05,leg)
            for y in (-.188,.151):l.block(x,y,.044,.081,.026,.452 if y<0 else .72,leg)
            l.beam((x,-.334,.427),(x,-.393,.789),.032,leg)
        l.beam((0,-.362,.598),(0,-.397,.813),w-.093,top,.051)
        return
    l.block(0,.337,w-.093,.039,.229 if k==1 else .351,.71,top)
    for x in (-.538,.538):
        l.block(x,.14,.038,.363,.001,.04,leg)
        l.block(x,.185,.046,.066,.038,.712,leg)
    for x in (-.304,.304):
        plastic=k==2
        seat=['walnut','denim','plasticsky','crimson'][k]
        frame='pearl' if plastic else 'walnut'
        l.block(x,-.208,.464,.388,.406,.471,seat)
        l.beam((x,-.365,.432),(x,-.44,.878),.447,frame,.057)
        l.beam((x,-.419,.533),(x,-.477,.848),.384,'polar' if plastic else seat,.051)
        if plastic:
            for j in range(7):
                l.block(x-.135+.045*j,-.479,.012,.018,.652,.817,'greychair')
        for sign in (-1,1):
            a=x+sign*.176
            for b in (-.332,-.064):
                l.beam((a,b,.01),(a-.04*sign,b,.428),.027,leg)
            l.block(a+.045*sign,-.175,.044,.256,.629,.659,frame)
            l.beam((a,-.291,.388),(a+.045*sign,-.185,.641),.024,leg)


def conference_table(l,w,d,z,*,n=6,palette=0):
    """One table with recessed central writing pad, cable race and apron."""
    w=min(w,2.54)
    panel='conference' if palette!=1 else 'lectern'
    color='walnut' if palette==1 else 'armchair'
    for x in (-.33*w,.33*w):
        for y in np.linspace(-d/2+.48,d/2-.48,3):
            l.block(x,y,.104,.306,z,z+.702,panel)
        l.block(x,0,.067,d-.63,z+.213,z+.715,panel)
    l.block(0,0,w-.02,d-.05,z+.695,z+.771,panel)
    l.block(0,0,.368*w,d-.728,z+.769,z+.782,color if palette!=1 else 'plantfibre')
    for y in np.linspace(-d/2+.959,d/2-.959,3):
        l.block(0,y,.163,.314,z+.782,z+.791,'brass')
        l.block(0,y,.103,.263,z+.791,z+.796,'castor')
    for s in (-1,1):
        for j,y in enumerate(np.linspace(-d/2+.523,d/2-.523,n)):
            item(l,'council',s*(w/2+.406),y,z,angle=s*pi/2,variant=palette)
            x=s*(w/2-.277)
            l.block(x,y,.305,.452,z+.771,z+.779,color)
            if (j+int(s))%3==1:
                l.block(x+.006*s,y,.21,.306,z+.778,z+.795,'milk')
                l.block(x,y+.179,.144,.013,z+.781,z+.795,'graphite')
    for s in [-1,1]:item(l,'council',0,s*(d/2+.445),z,angle=pi if s==1 else 0,variant=palette)


def projector(l,x,y,z):
    l.block(x,y,.059,.055,z-.297,z,'pendant')
    l.block(x,y,.527,.358,z-.439,z-.289,'projector')
    l.block(x+.139,y+.18,.107,.078,z-.407,z-.307,'frameblack')
    l.block(x+.139,y+.224,.078,.017,z-.392,z-.321,'sky')
    for u in np.arange(-.212,.012,.031):
        l.block(x+u,y+.18,.012,.011,z-.41,z-.318,'pendant')


def speaker(l,x,y,z):
    l.block(x,y,.328,.242,z,z+.528,'console')
    for j in range(9):l.block(x,y-.127,.278,.019,z+.042+.054*j,z+.069+.054*j,'frameblack')
    l.block(x,y-.139,.072,.008,z+.021,z+.055,'brass')


def lectern(l,x,y,z,material='lectern'):
    l.block(x,y,.785,.531,z,z+.111,'walnut')
    l.block(x,y,.624,.426,z+.11,z+1.1,material)
    l.block(x,y-.214,.518,.035,z+.213,z+.926,'walnut')
    l.block(x,y,.827,.544,z+1.086,z+1.143,material)
    l.block(x,y+.25,.805,.042,z+1.141,z+1.184,'walnut')
    for u in [x-.21,x+.21]:
        pipe(l,[(u,y-.13,z+1.13),(u,y-.09,z+1.419),(u,y+.053,z+1.51)],.009,'graphite',6)
        l.beam((u,y+.042,z+1.507),(u,y+.122,z+1.56),.026,'console')


def display(l,x,y,z,w,h,face='display'):
    l.block(x,y,w+.092,.107,z-.049,z+h+.049,'console')
    l.block(x,y-.059,w,.019,z,z+h,face)
    l.block(x+w*.45,y-.06,.037,.014,z-.037,z-.026,'cobalt')


def fan(l,x,y,z):
    lathe(l,x,y,[(z-.431,.118),(z-.319,.144),(z-.278,.052),(z,.052)],'pearl',10)
    for i in range(3):
        q=shift(l,x,y,2*pi*i/3+.2)
        q.block(.37,0,.572,.132,z-.369,z-.348,'milk')


LIBRARY.update(singleshelf=('单面书架',periodicals),periodical=('期刊架',periodicals),
    council=('会议椅',leather),deskbank=('连排双人桌椅',desk_bank))
