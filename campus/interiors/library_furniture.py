"""Reusable library furnishings. Plan lengths are measured, heights are fitted."""
from math import pi,cos,sin
from random import Random
from .core import shift,lathe,LIBRARY

BOOKS=('libred','ylindigo','readgreen','fabricgrey','parchment','libraryblue',
       'walnut','ylalu','ylbase','paleoak','chalkboard','leather','timber')


def book_run(l,length,bottom,levels,bays,seed,depth=.6):
    r=Random(113+seed)
    pitch=.323
    top=bottom+levels*pitch
    l.block(0,0,depth-.009,length,.001,bottom,'booksteel')
    l.block(0,0,.028,length,bottom,top,'ylbase')
    for j in range(levels+1):
        z=bottom+j*pitch
        l.block(0,0,depth-.021,length,z,z+.022,'ylalu')
    bay=(length-.082)/bays
    for j in range(bays+1):
        y=-length/2+.041+j*bay
        l.block(0,y,depth-.018,.035,bottom,top+.035,'booksteel')
        for s in (-1,1):
            l.block((depth/2-.027)*s,y,.031,.044,bottom,top+.034,'ylbase')
    for s in (-1,1):
        y=s*(length/2-.022)
        l.block(0,y,depth,.044,.012,top+.043,'bookcase')
        l.block(0,y+s*.024,depth*.68,.007,top-.341,top-.107,'libraryblue')
        for j in range(3):
            h=top-.302+j*.064
            l.block(0,y+s*.03,depth*(.43-j*.074),.006,h,h+.023,'milk')
    # Each shelf has a solid block of pages and irregular individual spines.
    # Only facing surfaces vary. All instances share the same shelf geometry.
    for side in (-1,1):
        k=shift(l,angle=pi if side<0 else 0)
        for j in range(levels):
            z=bottom+pitch*j+.022
            for i in range(bays):
                y=-length/2+.064+bay*i
                end=y+bay-r.uniform(.047,.175)
                w=(depth/2-.062)
                k.block(.023+w/2,(y+end)/2,w,end-y,z,z+.211,'paperedge')
                while y<end-.021:
                    c=r.choice(BOOKS)
                    b=min(end,y+r.uniform(.038,.119))
                    x=depth/2-r.uniform(.023,.035)
                    h=z+r.uniform(.199,.273)
                    k.face([(x,y,z),(x,b,z),(x,b,h),(x,y,h)],c)
                    if r.random()<.36:
                        k.face([(x+.002,y+.002,z+.041),(x+.002,b-.002,z+.041),
                                (x+.002,b-.002,z+.067),(x+.002,y+.002,z+.067)],'parchment')
                    y=b+.002
    return top


def stacks(l,k):
    size,compact=k
    length=size/1000
    book_run(l,length,.146,6,round(length/.932),size%23)
    if compact:
        # Mobile storage wheels and the paired rolling tracks sit under
        # the bookcase. Their presence follows the compact storage label.
        for s in (-1,1):
            l.block(0,s*(length/2-.297),.6,.045,0,.029,'inox')
        k=shift(l,0,-length/2)
        for j in range(3):
            a=2*pi*j/3
            b=(.096*cos(a),-.069,1.111+.096*sin(a))
            k.beam((0,-.041,1.111),b,.023,'ylindigo')
            k.block(b[0],-.082,.031,.094,b[2]-.018,b[2]+.018,'graphite')


def low(l,k):
    book_run(l,2.26,.094,3,3,k,.55)
    l.block(0,0,.594,2.31,1.098,1.142,'paleoak')
    for j in range(3):
        x=.081*(-1)**j
        l.block(x,.62*(j-1),.223,.278,1.142,1.165,'libred' if not j else 'readgreen')
        l.block(x,.62*(j-1),.196,.267,1.165,1.182,'parchment')


def chair(l):
    for s in (-1,1):
        for v in (-1,1):
            l.beam((s*.212,v*.221,.007),(s*.168,v*.148,.449),.038,'leather')
        l.beam((s*.188,-.18,.416),(s*.193,-.258,.837),.034,'leather')
    l.block(0,0,.451,.422,.418,.464,'ylbase')
    l.block(0,-.235,.462,.057,.659,.816,'warmoak')
    l.block(0,-.264,.452,.034,.821,.859,'leather')


def four(l,k):
    for s in (-1,1):
        for v in (-1,1):
            l.beam((s*.831,v*.482,.013),(s*.78,v*.42,.736),.058,'ylindigo')
            chair(shift(l,s*.444,v*.744,pi if v>0 else 0))
        l.block(s*.784,0,.066,.947,.638,.694,'ylindigo')
        # Two inserts per tabletop, as in the 2019 renovation description.
        l.block(s*.57,0,.152,.136,.752,.771,'inox')
        for u in (-.034,.034):
            l.block(s*.57+u,0,.048,.063,.77,.776,'frameblack')
    l.block(0,0,1.736,.057,.618,.708,'ylindigo')
    l.block(0,0,1.824,1.074,.698,.718,'leather')
    l.block(0,0,1.836,1.089,.718,.754,'paleoak')
    if k%3:
        x=.318 if k%2 else -.433
        l.block(x,-.278,.273,.198,.754,.774,'libraryblue')
        l.block(x,-.278,.266,.188,.774,.796,'parchment')
        l.block(x,-.278,.008,.192,.796,.798,'paperedge')
        l.block(-x,.29,.229,.295,.754,.776,'libred')
    if k==2:
        l.block(.32,.285,.326,.222,.754,.776,'ylalu')
        l.beam((.32,.174,.77),(.32,.125,.967),.326,'ylindigo',.021)
        l.beam((.32,.188,.779),(.32,.142,.959),.297,'ylteal',.01)


def foliage(l,k):
    if not k:
        lathe(l,0,0,[(0,.156),(.053,.176),(.386,.208),(.43,.224),(.474,.216)],'ylbase')
    a=.442 if not k else 0.
    for i in range(13):
        r=shift(l,angle=i*2.399)
        h=.43+.072*(i%6) if not k else .635+.142*(i%5)
        t=.135+(i%3)*.051
        r.beam((0,0,a),(t,0,h+a),.017,'velvet')
        for j in range(3):
            q=shift(r,t*(1-j*.173),0,j*2.45)
            b=h+a-j*.085
            end=(.242,0,b-.055)
            for s in (-1,1):
                q.face([(0,0,b),(.093,s*.087,b+.055),end,(.113,0,b+.101)],
                       ('moss','velvet','sunleaf','hedgerow')[(j+i)%4])


def light(l,k):
    for s in (-1,1):
        l.block(.571*s,0,.022,.02,-.296,0,'inox')
    l.block(0,0,1.576,.193,-.345,-.262,'ylalu')
    l.block(0,0,1.511,.162,-.361,-.344,'striplight')
    for j in range(9):
        l.block((j-4)*.158,0,.012,.166,-.372,-.35,'ylalu')


def catalogue(l,variant):
    stance=shift(l,angle=pi if variant else 0)
    stance.block(0,0,.649,.546,.019,.122,'ylindigo')
    stance.block(0,.054,.493,.37,.118,1.532,'milk')
    stance.block(0,-.094,.766,.661,.867,.954,'ylalu')
    stance.block(0,-.13,.293,.019,.477,.767,'ylbase')
    stance.block(0,-.165,.749,.12,1.137,1.639,'ylindigo')
    stance.block(0,-.229,.681,.023,1.182,1.583,'aqua')
    for j in range(3):
        stance.block(.111,-.245,.322,.011,1.267+j*.09,1.299+j*.09,'parchment')
    stance.block(-.182,-.245,.201,.012,1.228,1.52,'libraryblue')
    stance.block(0,-.281,.361,.186,.952,.984,'graphite')
    stance.block(0,.061,.552,.305,1.687,1.779,'ylindigo')
    stance.block(0,-.098,.499,.024,1.706,1.758,'boardlight')


LIBRARY.update(librow=('馆藏书架',stacks),liblow=('新书展示架',low),libdesk=('带插座的阅览桌椅',four),
               libplant=('阅览区绿植',foliage),liblamp=('阅览区吊灯',light),libcheck=('自助借还机',catalogue))
