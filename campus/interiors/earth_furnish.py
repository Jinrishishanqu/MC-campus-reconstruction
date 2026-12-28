"""Human-scale insertions for the Earth Science building.
The avatar-facing side of chairs and presentation desks is local -Y.
"""
from math import cos,pi,sin
from random import Random
import numpy as np
from fixtures import LIBRARY,lathe
from .core import PALETTE,item,pipe,shift,solid,box

PALETTE.update(geochair='272934',geobook='265476',geogrey='8b8786',geooak='aa5b34',
               geoteal='77aca6',geofern='93bc42',geoblue='3065b0',geoscarlet='c54233',
               dropshadow='50352b',geogold='d7a32b',geolight='bca2a2',geobark='74392b',
               geoscreen='143354',geosky='538ad2',geogreen='45844a',geopurple='817ab0')


def armchair(l,x,y,z,body='geochair',outer='whiteseat',desk=False):
    """A curved shell, inset back, squab, two rests and a cast frame."""
    if desk:
        lathe(l,x,y,[(z+.08,.048),(z+.315,.033),(z+.407,.083)],'inox')
        for a in np.arange(5)*pi*.4:
            u,v=x+cos(a)*.275,y+sin(a)*.275
            l.beam((x,y,z+.156),(u,v,z+.076),.035,'inox')
            l.block(u,v,.068,.066,z,z+.074,'geochair')
    else:
        for side in (-1,1):
            u=x+side*.204
            l.block(u,y,.07,.336,z,z+.039,'grate')
            l.block(u,y+.043,.052,.082,z+.038,z+.399,'grate')
    l.block(x,y-.045,.403,.432,z+.374,z+.47,body)
    # Sweep softened strip corners and a slight lumbar curve up the back.
    sections=[(.273,.625,.203),(.287,.882,.226),(.306,.969,.213),(.309,.995,.175)]
    for (a,h,w),(b,t,v) in zip(sections,sections[1:]):
        for sign,key in ((1,outer),(-1,body)):
            l.face([(x-w,y+a-.07+sign*.054,z+h),(x+w,y+a-.07+sign*.054,z+h),
                    (x+v,y+b-.07+sign*.054,z+t),(x-v,y+b-.07+sign*.054,z+t)],key)
        for s in (-1,1):
            l.face([(x+s*w,y+a-.124,z+h),(x+s*w,y+a-.016,z+h),
                    (x+s*v,y+b-.016,z+t),(x+s*v,y+b-.124,z+t)],outer)
    l.block(x,y+.129,.411,.134,z+.428,z+.625,outer)
    l.block(x,y+.237,.356,.111,z+.964,z+.996,outer)
    l.block(x,y+.293,.367,.011,z+.616,z+.93,body)
    for side in (-1,1):
        k=x+.241*side
        l.block(k,y,.042,.314,z+.35,z+.606,outer)
        l.block(k,y,.061,.378,z+.604,z+.66,'walnut')


def row(l,k):
    for i in range(k):
        x=(i-(k-1)*.5)*.586
        armchair(l,x,0,0)
        l.block(x,.299,.334,.022,.49,.626,'grate')
        l.block(x,.312,.17,.012,.656,.692,'brass')


def stack(l,k):
    rng=Random(611+k)
    col=['geobark','creamfloor','geoteal','geobook','notecream','cocoa','geoscarlet']
    l.block(0,.154,.943,.054,.065,2.1,'wallpanel')
    for x in (-.457,.457):l.block(x,0,.034,.381,.001,2.1,'bookcase')
    for j in range(6):
        z=.073+j*.4
        l.block(0,0,.89,.39,z,z+.034,'paleoak')
        if j==5:continue
        for b in range(rng.randrange(3,9)):
            h=z+rng.uniform(.237,.355)
            x=(b-3.7)*.101
            l.block(x,-.018,.093,.274,z+.035,h,rng.choice(col))
            l.block(x,-.157,.078,.009,h-.052,h-.029,'notecream')


def workstation(l,k):
    for x in (-.814,.814):l.block(x,0,.055,.674,0,.71,'citygrey')
    l.block(0,.257,1.62,.06,.229,.681,'wallpanel')
    l.block(0,0,1.76,.748,.696,.748,'paleoak')
    if k==1:
        l.block(0,0,1.769,.757,.748,.778,'graphite')
        for x in (-.48,-.137,.34,.53):
            lathe(l,x,.18,[(.778,.064),(.927,.06),(.949,.034),(.992,.029)],'geoteal')
        l.block(-.52,-.136,.44,.252,.778,.886,'whiteseat')
        l.block(.415,-.126,.378,.257,.774,.844,'geobook')
    else:
        l.block(.147,.154,.256,.229,.749,.772,'grate')
        l.block(.147,.177,.053,.053,.771,.976,'inox')
        l.block(.147,.129,.625,.041,.886,1.264,'grate')
        l.block(.147,.103,.593,.016,.907,1.24,'geoscreen')
        l.block(.147,-.168,.432,.16,.749,.778,'grate')
        l.block(-.565,.054,.312,.358,.748,.792,'geobook')
        l.block(-.565,.054,.294,.347,.793,.812,'milk')
    armchair(shift(l,0,-.71,pi),0,0,0,'geochair','geogrey',True)


def conference(l,k):
    body,outer=('geogrey','whiteseat') if k==1 else ('geobark','walnut')
    armchair(l,0,0,0,body,outer,k==1)


def pouf(l,key):
    solid(l,box(-.388,-.334,.388,.334).buffer(.051),.081,.433,key)
    l.block(0,0,.666,.596,.018,.082,'grate')
    for s in (-1,1):l.block(s*.31,0,.044,.524,0,.043,'inox')


def fern(l,k):
    lathe(l,0,0,[(0,.155),(.043,.16),(.392,.245),(.428,.245)],'milk',14)
    lathe(l,0,0,[(.425,.217),(.446,.215)],'dropshadow')
    for j in range(14):
        a=j*2.399
        h=1.04+.32*sin(j*4.7)
        r=.28+.13*cos(j*3.7)
        def pt(d,w,z):
            return (cos(a)*r*d-sin(a)*w,sin(a)*r*d+cos(a)*w,z)
        l.beam((0,0,.445),pt(.29,0,h-.21),.012,'geogreen')
        for s in (-1,1):
            l.face([pt(.29,0,h-.21),pt(.721,.046*s,h-.036),pt(1,0,h-.089),
                    pt(.737,0,h)],'geogreen' if j%3 else 'hedgerow')


LIBRARY.update(geo127=('报告厅 · 深色软包白壳排座',row),geodiscuss=('会议室 · 扶手椅',conference),
               geotable=('地科楼 · 学习和工作台',workstation),geostack=('地科楼 · 分格木书架',stack),
               geoseat=('地科楼 · 组合座凳',pouf),geoplant=('文化空间 · 盆栽',fern))


def rostrum(l,x,y,z,turn=pi):
    k=shift(l,x,y,turn)
    k.block(0,0,.817,.57,z,z+.089,'walnut')
    k.block(0,0,.683,.474,z+.089,z+.921,'geobark')
    k.block(0,-.247,.586,.029,z+.242,z+.829,'walnut')
    k.block(0,0,.886,.618,z+.919,z+1.08,'walnut')
    k.block(0,-.304,.863,.036,z+1.063,z+1.161,'geobark')
    for sign in (-1,1):
        u=.246*sign
        pipe(k,[(u,0,z+1.08),(u,0,z+1.16),(.11*sign,.103,z+1.363)],.011,'grate',6)
        k.block(.11*sign,.11,.049,.07,z+1.337,z+1.38,'geochair')


def table(l,x,y,z,r=.46):
    lathe(l,x,y,[(z,.248),(z+.031,.257),(z+.065,.039),(z+.69,.036)],'inox',16)
    lathe(l,x,y,[(z+.68,r*.96),(z+.695,r),(z+.731,r)],'milk',24)


def poster(l,x,y,z,w,h,kind=0):
    # Original topography and section diagrams, without borrowing an image.
    l.block(x,y,w,.055,z,z+h,'paleoak')
    l.block(x,y-.036,w-.048,.028,z+.026,z+h-.026,'notecream')
    for j,color in enumerate(('geobook','geoteal','silt','geogold','geobark')):
        a=np.linspace(-.424,.424,11)
        b=z+h*(.16+.138*j+.068*np.sin(a*7.02+kind*.8)+.134*a)
        for p,q,i,t in zip(a,a[1:],b,b[1:]):
            l.face([(x+p*w,y-.057,i),(x+q*w,y-.057,t),(x+q*w,y-.057,t+.124*h),
                    (x+p*w,y-.057,i+.124*h)],color)
