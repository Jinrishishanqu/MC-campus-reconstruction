"""Stepped VR laboratory. Views MVR-01/02 and MVP-01/02 give opposite directions."""
from math import pi
import numpy as np

from .core import LIBRARY,room,shift,item,pipe,flight,lathe
from .classroom import lobby_door,curtains
from .academic import speaker

REFS='MST / MVR-01 / MVR-02 / MVP-01 / MVP-02'


def chairs(l,kit):
    for i in range(4):
        x=(i-1.5)*.711
        l.block(x,0,.473,.393,.006,.051,'graphite')
        l.block(x,0,.094,.148,.023,.391,'pendant')
        l.block(x,0,.547,.506,.358,.491,'fabricgrey')
        l.beam((x,-.182,.346),(x,-.346,1.102),.532,'console',.126)
        l.beam((x,-.341,1.012),(x,-.361,1.136),.513,'fabricgrey',.122)
        for side in (-1,1):
            u=x+side*.236
            l.beam((u,-.194,.409),(u,-.359,1.083),.046,'greychair',.162)
            l.block(x+side*.303,0,.073,.48,.528,.623,'walnut')
            l.block(x+side*.303,0,.068,.048,.083,.587,'pendant')
        l.block(x+.112,.237,.54,.25,.655,.717,'vintagedesk')
        l.beam((x+.302,.102,.482),(x+.302,.209,.67),.027,'chrome')
        if kit and i==2:
            # An unused headset. Do not reproduce people or slide content.
            l.block(x+.099,.233,.202,.119,.716,.824,'milk')
            l.block(x+.099,.172,.171,.024,.726,.814,'console')
            pipe(l,[(x-.003,.238,.766),(x-.005,.362,.814),
                    (x+.207,.362,.814),(x+.203,.238,.766)],.019,'pearl')


LIBRARY['vrchairs']=('实训排椅及写字板',chairs)


def lab(l,n,z,t):
    d=17.076
    w=10.056
    note=('所在层取自采购交付地点，场景依据首次实验课与公开课照片。无图纸确认教室房号、'
          '朝向、与过刊室的相对方位。座位及台阶为模型拟合数，头显为示例。')
    def axis(q):return shift(q,-17.17,6.95,-pi/2)
    with room(l,n,'虚拟仿真实验室 · 阶梯教室',refs=REFS,evidence='采购楼层＋课堂照片拟合',notes=note) as r:
        lobby_door(r,-17.27,0,1.781,1,z,t,doors=[-16.119,-1.617])
        q=axis(r)
        q.block(0,d-.107,w,.148,z,t,'auditoriumwood')
        q.block(0,d-.236,8.844,.189,z+.44,z+2.94,'pendant')
        q.block(0,d-.338,8.673,.022,z+.51,z+2.865,'display')
        q.block(0,d-1.282,8.971,2.207,z,z+.171,'base')
        q.block(0,d-2.54,8.998,.334,z,z+.086,'alcove')
        for x in (-4.43,4.43):speaker(q,x,d-.283,z+2.691)
        # Nine broad stepped platforms. Keep a through aisle on the door side.
        for j in range(9):
            v=12.252-1.121*j
            b=z+.097*j
            q.block(-.676,v,8.572,1.121,z-.029,b,'alcove')
            q.block(-.676,v+.532,8.566,.023,b,b+.005,'nonslip')
            for k in (-1,1):
                item(q,'vrchairs',k*2.048,v,b,variant=int((j+k)%4==1))
            for x in (-.426,.426):
                q.block(x,v,.056,1.121,b,b+.009,'catalogue')
        q.block(-1.482,1.397,6.911,2.657,z,z+.776,'alcove')
        flight(shift(q,3.819,.929,pi/2),0,0,z,1.641,1.877,.776,5,'alcove',sides=(),full=True)
        # Narrow wood lining below the beam. Clear of the two doorways.
        q.block(w/2-.041,d*.5,.056,d-4.752,z,t,'auditoriumwood')
        for y in np.arange(2.71,d-2.55,.196):
            q.block(w/2-.092,y,.034,.011,z,t,'walnut')
        for y in (4.27,5.373,6.476):
            q.block(w/2-.238,y,.407,1.081,z,z+2.192,'console')
            for j in range(5):
                q.block(w/2-.448,y,.053,1.043,z+.128+.453*j,z+.161+.453*j,'inox')
                for u in (-.296,0,.296):
                    q.block(w/2-.462,y+u,.101,.177,z+.185+.453*j,z+.287+.453*j,'fabricgrey')
            q.block(w/2-.525,y,.019,1.053,z+.082,z+2.163,'sheetglass')
        for y in [.372,4.281,7.98,11.519,15.023]:curtains(q,-w/2+.368,y,y+1.553,z,t,'fabricgrey')
    with room(l,n,'虚拟仿真实验室 · 梁底和灯槽',refs=REFS,ceiling=True,notes=note) as r:
        q=axis(r)
        for y in (5.931,10.797):
            q.block(0,y,w,.421,t-.364,t+.044,'auditoriumwood')
        for s in [-1,1]:
            x=s*2.719
            q.block(x,d/2,.453,d,t-.247,t+.031,'ceiltile')
            q.block(x-s*.223,d/2,.041,d,t-.144,t-.039,'boardlight')
        for y in np.arange(.973,d-.25,1.816):
            for x in (-4.07,-1.58,0,1.58,4.07):
                lathe(q,x,y,[(t-.057,.086),(t-.031,.091)],'boardlight',8)
        for y in (2.481,8.391,14.595):q.block(0,y,5.3,.081,t-.061,t+.042,'striplight')
