"""164-person lecture room. Furniture-plan counts and steel detail are distinct."""
from math import pi,sin
from fixtures import LIBRARY,lathe
from . import alumni_plan as p
from .core import flight,item,room,shift
from .museum_levels import glass,wall


def chair(l,kind):
    """Seated facing local -y. In plan a folded chair is about 0.61 m deep."""
    if kind=='audience':
        l.block(0,.06,.207,.325,0,.04,'bchar')
        l.block(0,.087,.088,.147,.026,.33,'bslate')
        l.block(0,.05,.456,.411,.306,.369,'bwalnut')
        l.block(0,-.037,.444,.446,.366,.448,'bseat')
        l.beam((0,.12,.304),(0,.247,.954),.446,'bseat',.115)
        l.beam((0,.20,.525),(0,.293,.941),.414,'bwalnut',.052)
        for s in (-1,1):
            l.block(s*.239,.024,.049,.345,.322,.62,'bseat')
            l.block(s*.237,-.011,.053,.397,.61,.658,'bdesk')
            l.block(s*.233,-.142,.035,.044,.225,.402,'bslate')
    else:
        for x in (-.195,.195):
            for y in (-.182,.177):l.block(x,y,.041,.043,0,.456,'walnut')
        l.block(0,0,.50,.47,.394,.478,'bpanel' if kind=='meeting' else 'bslate')
        l.beam((0,.182,.365),(0,.249,.965),.486,'bpanel' if kind=='meeting' else 'bslate',.108)
        for s in (-1,1):
            l.block(.252*s,0,.047,.436,.638,.679,'bwalnut')
            l.block(.252*s,-.134,.041,.042,.391,.664,'bwalnut')


LIBRARY['alumnichair']=('素教 B 栋 · 座椅',chair)


def room_table(l,x,y,z,length,n,angle=0):
    u=shift(l,x,y,angle)
    for s in (-1,1):
        u.block(0,.394*s,length,.752,z+.698,z+.777,'bdesk')
        for j in (-1,1):
            u.block(j*(length/2-.29),s*.37,.069,.623,z,z+.72,'walnut')
        k=n//2
        for i in range(k):
            a=(i+.5-k/2)*(length-.20)/k
            item(u,'alumnichair',a,s*1.17,z,0 if s>0 else pi,'meeting',purpose='meeting')
            if not i%2:
                u.block(a,s*.405,.26,.29,z+.776,z+.791,'bsign')
                u.block(a+.128,s*.398,.016,.23,z+.794,z+.812,'bslate')
    u.block(0,0,length-.05,.07,z+.715,z+.75,'bchar')
    u.block(0,0,length*.812,.091,z+2.688,z+2.805,'bwood')
    u.block(0,0,length*.772,.071,z+2.669,z+2.694,'striplight')
    for k in (-1,1):u.block(k*length*.37,0,.03,.031,z+2.804,z+3.234,'pendant')


def levels():
    """Start/end edges are not halfway between the rows at the cross aisle."""
    rows=[x for x,_,_ in p.H['rows']]
    for j,x in enumerate(rows):
        a=-25.01 if not j else (rows[j-1]+x)/2
        b=-13.87 if j==8 else (x+rows[j+1])/2
        if j==5:b=-16.76
        if j==6:a=-16.76
        yield a,b,-.15*j


def tiers(l):
    pit=p.PIT
    for k,(a,b,z) in enumerate(levels()):
        for x in (a+.112,b-.097):
            if z-pit>.20:
                for y in (-16.6,-13.5,-10.5,-7.5,-3.2):
                    l.block(x,y,.098,.101,pit-.019,z-.079,'bmetal')
                l.block(x,-9.94,.065,14.64,z-.124,z-.017,'bslate')
        if z>pit:
            l.block((a+b)/2,-9.943,b-a+.002,14.849,z-.091,z,'bslate')
            l.block(b-.02,-9.943,.043,14.815,z-.18,z-.008,'nonslip')
        for y in (-16.4,-3.50):
            for dx in (.051,.105,.159):
                l.block(b-dx,y,.021,1.54,z-.012,z+.005,'inox')
        if k==8:
            l.block(b-.53,-13.53,1.06,.94,pit-.012,pit+.006,'bboard')
            for dx in (-.98,-.07):
                l.block(b+dx,-13.53,.021,.947,pit+.005,pit+.012,'bfold')
    for k,j,x,y,z in p.audience():
        item(l,'alumnichair',x,y,z,pi/2,'audience',positions=1,seat_row=k+1,seat_number=j+1,
             purpose='audience',name='报告厅 · 观众区')
    l.m.props.update(seat_count=p.H['chairs']+len(p.H['panel']),audience_count=p.H['chairs'],
                     stage_count=len(p.H['panel']),plan_label=p.H['label'])
    for y in (-16.52,-3.416):
        for x in (-21.4,-18.88,-15.32):
            l.block(x,y,.189,.06,pit-.028,pit+.013,'bshine')


def stage(l):
    pit,top=p.PIT,p.STAGE
    l.block(-8.66,-9.91,2.97,9.877,pit-.01,top,'bwalnut')
    l.block(-8.72,-9.91,3.04,9.935,top-.039,top+.0018,'bslate')
    for i in (-1,1):
        step=shift(l,-9.3,-9.91+i*6.13,pi if i>0 else 0)
        flight(step,0,0,pit,1.667,1.188,top-pit,4,material='bmarble',sides=(),full=True)
        for j in range(4):
            for k in range(2):
                z=pit+.15*(j+1)
                step.block(0,.103+.051*k+.297*j,1.57,.017,z-.006,z+.006,'bslate')
    l.block(-7.31,-9.91,.411,9.48,top,3.608,'roomwall')
    l.block(-7.58,-9.91,.196,8.33,.04,3.275,'bchar')
    l.block(-7.694,-9.91,.062,8.13,.12,3.20,'bboard')
    l.sign('中南大学',-7.742,-9.91,1.869,.662,'bsign',turn=-pi/2,spacing=1.25)
    l.sign('CENTRAL SOUTH UNIVERSITY',-7.742,-9.91,1.186,.162,'bsign',turn=-pi/2)
    for s in (-1,1):
        l.block(-7.84,-9.91+s*4.483,.31,.31,1.65,2.932,'bchar')
        for h in (1.978,2.505):
            l.block(-8.017,-9.91+s*4.483,.05,.206,h,h+.226,'bslate')
    for j,y in enumerate(p.H['panel']):
        item(l,'alumnichair',-8.174,y,top,-pi/2,'panel',positions=1,purpose='panel',
             name='报告厅 · 主席台')
        if j%2==0:
            l.beam((-8.742,y,top+.77),(-8.93,y,top+1.04),.023,'bchar')
            l.block(-8.92,y,.12,.059,top+1.026,top+1.075,'bchar')
    l.block(-8.77,-9.965,.617,5.21,top+.689,top+.765,'bdesk')
    l.block(-9.016,-9.965,.093,5.15,top+.091,top+.741,'bwood')
    for y in (-12.351,-10.816,-9.122,-7.55):l.block(-8.77,y,.544,.066,top,top+.719,'bwalnut')
    l.block(-8.494,-14.18,.575,.726,top,top+1.127,'bwalnut')
    l.block(-8.494,-14.18,.674,.791,top+1.079,top+1.162,'bdesk')
    l.beam((-8.623,-14.24,top+1.152),(-8.38,-14.24,top+1.405),.023,'bchar')
    l.m.props['lecterns']=1


def lining(l):
    z=p.PIT
    for y,s in [(-2.525,-1),(-17.36,1)]:
        wall(l,(-25,y),(-7,y),z,3.66,[(12.41,1.445,2.41)] if s==1 else (),key='bwood')
        for i in range(24):
            x=-24.53+i*.731
            if s==1 and -13.56<x<-11.55:continue
            l.block(x,y+.088*s,.023,.042,z,3.603,'walnut')
        for j in range(5):
            u=shift(l,-21.225+j*1.895,y+.159*s,.167*s)
            u.block(0,.08*s,1.842,.076,z,3.62,'bwood')
            u.block(.92,.08*s,.033,.092,z,3.62,'wallpanel')
    wall(l,(-25,-2.45),(-25,-17.26),-.018,3.644,[(1.62,1.403,2.43),(13.368,1.46,2.43)],
         key='bwood')
    for i in range(22):l.block(-24.891,-14.61+i*.431,.046,.022,.047,3.52,'walnut')
    for s in (-1,1):
        l.block(-8.592,-9.91+s*5.037,3.05,.179,p.PIT,3.66,'bpanel')
        l.block(-17,-10+s*5,.866,.866,p.PIT,3.671,'bpanel')
    wall(l,(-25,-19.98),(-15,-19.98),p.PIT,3.33,[(2.54,1.22,2.21),(6.10,1.271,2.21)])
    for x in (-25,-20.35,-16.9):
        wall(l,(x,-25),(x,-20),p.PIT,3.34)
    for x in (-23.89,-22.72,-21.56,-19.3,-18.17):
        l.block(x,-23.972,.595,.863,p.PIT,p.PIT+.462,'ribs')
        l.block(x,-24.358,.566,.17,p.PIT+.43,p.PIT+.918,'bpanel')
        l.block(x-.545,-23.938,.063,1.579,p.PIT,p.PIT+1.976,'bmarble')
    wall(l,(-7,-15),(-7,-25),z,4.4,[(2.0,1.33,2.4),(7.9,1.512,2.42)])
    flight(shift(l,-22.59,-18.66,pi/2),0,0,z,1.85,2.42,-z,8,sides=(1,),material='btile',full=True)
    # Low lobby connects the audience and the reception suite.
    # In xxp2-01 the lower door sits in stone, below a continuous band of
    # blue-green glass. The ramp meets the door, not the glazed upper sill.
    wall(l,(-25,-25),(1,-25),z,1.75,[(13.59,2.776,2.45)],'bmarble',.19,None)
    l.block(1,-20,.192,10,z,1.75,'bmarble')
    for x in (-23.68,-21.95,-20.22,-18.49,-16.76,-15.03,-8.23,-6.5,-4.77,-3.04,-1.31):
        l.block(x,-25.119,.024,.039,z,1.74,'bpanel')
    for x in (-22.85,-19.44,-6.61,-3.57,-.62):
        l.block(x,-25.143,.943,.085,.247,1.25,'bchar')
        for j in range(8):l.block(x,-25.197,.906,.057,.28+j*.115,.321+j*.115,'bmetal')
    glass(l,(-25,-25),(1,-25),1.75,6.51,key='bglass')
    glass(l,(1,-25),(1,-15),1.75,6.51,key='bglass')
    wall(l,(-7,-15),(1,-15),z,4.48,key='bwood')
    l.sign('报告厅',-12.54,-17.50,1.692,.353,'walnut')
    l.sign('接待室',-7.107,-21.33,.33,.223,'bwalnut',turn=-pi/2)
    room_table(l,-2.82,-20.02,z,5.588,10,pi/2)
    l.block(-2.94,-15.257,3.58,.19,z+.98,z+3.09,'bblue')
    l.block(-2.94,-15.38,3.17,.128,z+1.07,z+2.946,'bchar')


def ceiling(l):
    l.block(-16.05,-9.938,18.178,15.036,3.602,3.802,'bceiling')
    l.block(-12.05,-21.333,26.179,7.579,3.547,3.692,'ceiltile')
    for k in range(6):
        x=-23.724+2.59*k
        l.block(x,-9.939,.274,14.54,3.521,3.628,'bslate')
        l.block(x,-9.939,.163,14.52,3.482,3.529,'striplight')
        l.block(x+.692,-9.939,.197,14.54,3.503,3.607,'bchar')
        for y in range(-16,-3,2):
            lathe(l,x+.692,y,[(3.452,.054),(3.521,.077)],'striplight',10)
    for y in (-18.39,-22.784):
        for x in (-23.1,-20.,-17.,-14.,-11.,-8.,-5.,-2.):
            l.block(x,y,.49,.66,3.506,3.58,'striplight')


def draw(base):
    with room(base,1,'报告厅、低门厅与接待室',evidence='一层家具平面和钢架剖面',
              notes='按装修方案。图名 164 人，观众椅 156、主席台椅 7，讲台另计。台阶前缘、设备和接待桌位置为拟合。') as l:
        tiers(l)
        stage(l)
        lining(l)
    with room(base,1,'报告厅线灯与顶棚',ceiling=True,evidence='材料册和展开立面拟合') as l:ceiling(l)
