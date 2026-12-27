"""Lightweight modular furniture. Arrays reference one mesh per variant."""
import random
from math import cos,sin,tau,pi
import numpy as np

from .core import shift,pipe,lathe,LIBRARY


def theatre_row(l,k):
    """Rows face +v. Round the sides and pitch the back of each seat."""
    count,pitch=k
    w=pitch*.39
    for i in range(count):
        x=(i-(count-1)/2)*pitch
        def cushion(p,depth,col,back=None):
            pts=[l.xyz(*a) for a in p]+[l.xyz(*(np.array(a)+depth)) for a in p]
            n=len(p)
            f=[tuple(reversed(range(n))),tuple(range(n,n*2))]
            f.extend((j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n))
            l.m.add(pts,f,col)
        p=[]
        for j in range(7):
            a=pi*j/6
            h=.807+.116*sin(a)
            p.append((x+w*cos(a),-.168-.146*(h-.37),h))
        p.extend([(x-w,-.167,.363),(x+w,-.167,.363)])
        cushion(p,[0,-.074,.006],'padred')
        cushion([(x-w,-.153,.369),(x+w,-.153,.369),(x+w,.166,.369),
                 (x+w-.033,.212,.369),(x-w+.033,.212,.369),(x-w,.166,.369)],
                [0,0,.106],'padred')
        l.block(x,-.257,.33,.023,.492,.616,'seatback')
        l.block(x,-.284,.074,.01,.692,.729,'tungsten')
        l.block(x,.014,pitch-.053,.058,.26,.318,'frameblack')
    for j in range(count+1):
        x=(j-count/2)*pitch
        l.block(x,-.005,.106,.324,.001,.039,'frameblack')
        l.beam((x,.035,.015),(x,-.056,.603),.049,'frameblack',.12)
        l.block(x,-.014,.054,.388,.574,.636,'walnut')


def shell(l,x,y,sign,key):
    """A moulded one-piece chair with a rolled front lip and curved back."""
    curve=[(-.206,.424,.15),(-.195,.46,.19),(-.107,.465,.213),
           (.091,.441,.208),(.15,.457,.205),(.181,.506,.193),(.19,.553,.177),
           (.224,.757,.194),(.23,.793,.17),(.228,.806,.121)]
    pts=[]
    faces=[]
    n=6
    for layer in range(2):
        for j,(v,z,w) in enumerate(curve):
            for i,u in enumerate(np.linspace(-1.,1.,n)):
                a=v-(.03*u*u if j>=4 else .0)+(.024*layer if j>=4 else .0)
                b=z+(.019*u*u if 1<=j<6 else -.008*u*u)-(.024*layer if j<6 else 0)
                pts.append(l.xyz(x+u*w,y+sign*a,b))
                t=len(pts)-1
                if i*j:
                    q=(t-n-1,t-n,t,t-1)
                    faces.append(q[::sign*(1 if not layer else -1)])
    h=len(pts)//2
    edge=list(range(n))+list(range(2*n-1,h,n))+list(range(h-2,h-n-1,-1))+list(range(h-2*n,0,-n))
    for p,q in zip(edge,edge[1:]+edge[:1]):faces.append((p,p+h,q+h,q)[::sign])
    l.m.add(pts,faces,key)


def cafeteria(l,k):
    """Two pairs of chairs on a central steel frame, or four loose chairs."""
    wood=k>=4
    w=1.31 if wood else 1.25
    l.block(0,0,w,.761,.71,.75,'laminate' if wood else 'milk')
    l.block(0,0,w-.072,.68,.65,.71,'oak' if wood else 'inox')
    seat=['orangechair','aqua','orangechair','greychair','fabricgrey','velvetred'][k%6]
    for x in (-.316,.316):
        l.block(x,0,.074,.074,.029,.682,'graphite')
        l.block(x,0,.15,.714,.006,.052,'inox')
        if not wood:
            l.block(x,0,.067,1.31,.165,.226,'inox')
        for s in (-1,1):
            h=.703 if wood else .662
            l.block(x,s*h,.344,.314,.386,.418,'frameblack')
            if wood:
                l.block(x,s*h,.41,.396,.419,.466,seat)
                l.beam((x,s*(h+.168),.438),(x,s*(h+.231),.844),.395,seat,.045)
                for u in (-.16,.16):
                    for v in (-.16,.16):l.block(x+u,s*h+v,.037,.037,.016,.413,'walnut')
            else:
                shell(l,x,s*h,s,seat)
                l.block(x,s*(h-.021),.065,.072,.206,.409,'inox')
                for dx in (-.139,.139):
                    l.beam((x+dx,s*(h+.172),.4),(x+dx,s*(h+.22),.733),.028,'inox')
    if k%2:
        l.block(0,0,.094,.156,.75,.886,'graphite')
        l.block(0,0,.095,.119,.88,.934,'milk')
    if k==2:
        l.block(.305,-.151,.435,.283,.75,.772,'hearth')
        for x in [.183,.308]:
            l.block(x,-.246,.116,.099,.773,.802,'calendula')
        lathe(l,.37,.174,[(.753,.048),(.912,.056),(.933,.062)],'milk')
        lathe(l,-.3,.151,[(.753,.134),(.775,.148),(.789,.132)],'pewter')
        lathe(l,-.299,.15,[(.788,.116),(.823,.079),(.84,.03)],'rice')
        lathe(l,.232,-.131,[(.77,.057),(.833,.098),(.852,.096)],'rice')
        for x in (.443,.462):l.block(x,-.14,.009,.228,.774,.782,'walnut')


def teaching(l,k):
    """Two desk positions face +v. Varied lecture theatre and seminar types."""
    wide=k==2
    w=1.43 if wide else 1.25
    color=['paleoak','laminate','conference'][k]
    deep=.528 if wide else .427
    l.block(0,.188,w,deep,.706,.752,color)
    l.block(0,.168+deep/2,w-.08,.033,.299,.714,color)
    for x in (-w*.432,w*.432):
        l.block(x,.14,.048,.45,.024,.079,'graphite')
        l.block(x,.176,.047,.13,.058,.719,'graphite')
    l.block(0,.17,w-.103,.31,.542,.575,'walnut')
    for x in (-w*.246,w*.246):
        seat=('oak','fabricgrey','conferencechair')[k]
        l.block(x,-.199,.429,.397,.416,.464,seat)
        l.beam((x,-.338,.424),(x,-.419,.893 if wide else .819),.435,seat,.051)
        for dx in (-.157,.157):
            l.block(x+dx,-.211,.035,.346,.016,.054,'graphite')
            l.beam((x+dx,-.297,.031),(x+dx,-.188,.427),.038,'graphite')
            l.beam((x+dx,-.275,.363),(x+dx,-.407,.804),.019,'graphite')
        if wide:
            l.block(x,.16,.39,.16,.752,.794,'walnut')
            l.beam((x,.167,.782),(x,.218,.987),.361,'nightglass',.031)


def stack(l,k):
    """Double sided shelves. 2026 bid BG-01 and BG-03, nominal m."""
    levels,seed=k
    r=random.Random(9247+seed)
    w,d,h,clear={5:(1.28,.70,2.28,.4),6:(1.,.45,2.,.3)}[levels]
    for x in [-w/2+.018,w/2-.018]:
        l.block(x,0,.036,d,0,h,'bookcase')
        for y in (-d*.286,d*.286):
            l.block(x,y,.036,.052,.028,h-.021,'greychair')
    l.block(0,0,w-.052,.026,.057,h-.017,'walnut')
    l.block(0,0,w,d,.001,.076,'bookcase')
    colors=['seatback','chalkboard','milk','fabric','sky','crimson','tungsten','paleoak','nightglass']
    board=.02
    z0=h-levels*clear-(levels+1)*board
    for j in range(levels+1):
        z=z0+j*(clear+board)
        l.block(0,0,w-.066,d,z,z+board,'bookcase')
        if j==levels:continue
        for side in (-1,1):
            x=-w/2+.046
            while x<w/2-.089:
                width=min(w/2-.041-x,r.uniform(.042,.146))
                b=z+board
                depth=r.uniform(.71,.88)*d/2
                high=clear*r.uniform(.567,.913)
                l.block(x+width/2,side*(depth/2+.016),width-.002,depth,b,b+high,r.choice(colors))
                l.block(x+width/2,side*(depth+.019),.78*width,.007,b+.042,b+.061,'milk')
                x+=width+.001


LIBRARY.update(audience=('剧场排椅',theatre_row),meal=('餐桌与座椅',cafeteria),
               tables=('双人课桌与椅',teaching),shelf=('双面书架',stack))
