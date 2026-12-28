"""Building shells and landmark parts. See parameters.csv for confidence levels."""
from geometry import *
import csv
CORE='03 | 教学组团'
LIB='04 | 图书馆'
CAMP='05 | 各院楼及配套'
SPORT='06 | 场馆'
assets=[]
def register(i,name,group,levels,h,basis,refs,note='',geom=None):
    p=G[i] if geom is None else geom
    h=round(h,2)
    props=dict(osm=source[i],height_m=float(h),floors=str(levels),basis=basis,refs=refs,notes=note)
    assets.append([source[i],name,levels,h,round(p.area,1),round(p.centroid.x,1),round(p.centroid.y,1),basis,refs,note])
    return Mesh(group,name,**props)

def write_register(out):
    with (out/'parameters.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['OSM 编号','对象','层数或构成','控制高 m','参考轮廓面积 m²','中心东 m','中心北 m','依据','资料编号','备注'])
        w.writerows(assets)

def facade(m,p,levels,h,*,wall='tile',style='campus',raised=0,top='roof',pitch=4.3):
    # Exterior loops and courtyard loops both carry windows. The local exterior
    # of each CCW/inner-CW loop is to the right of its tangent.
    p=p.simplify(.19,preserve_topology=True)
    story=(h-raised)/levels
    m.prism(p,raised,h-.4,wall,top)
    m.prism(p.buffer(.28,join_style=2),h-.4,h,'coping',top)
    m.prism(ring(p,.33),h,h+.42,'coping')
    if raised:
        m.prism(p.buffer(.32,join_style=2),raised-.52,raised,'wall')
        # Inner cores leave a real open perimeter on the pilotis floor.
        cores=p.buffer(-4.9,join_style=2)
        m.prism(cores,0,raised-.5,'shade')
    else:
        m.prism(p.buffer(.26,join_style=2),-.02,.64,'base')
    for x,y,a,d in dirside(p):
        if d<3: continue
        n=max(1,round(d/pitch)); step=d/n
        def part(t,r,w,depth,b,z,key):
            m.block(*rot(x,y,a,t,r),w,depth,b,z,key,a)
        if raised:
            for k in range(0,n+1,2):
                part(max(.55,min(d-.55,k*step)),.68,.77,.77,0,raised,'wall')
        if d<5 or (d<9 and style=='aux'):continue
        for k in range(levels):
            bottom=raised+story*k
            z=bottom+story*(.18 if style=='glass' else .23)
            head=bottom+story*.83
            for j in range(n):
                width=step*(.9 if style=='glass' else .72 if style!='brick' else .58)
                t=(j+.5)*step
                tone='sky' if (k+2*j)%7==1 and style!='brick' else 'glass' if (k+j)%4 else 'blue'
                # A single quad per window avoids tens of thousands of small solid boxes.
                p1,p2=[rot(x,y,a,t+q*width/2,-.064) for q in (-1,1)]
                m.face([(*p1,z),(*p2,z),(*p2,head),(*p1,head)],tone)
                if style in ['edu','library','glass']:
                    part(t,-.085,.115,.14,z,head,'metal')
            if style in ['edu','library','glass','brick']:
                part(d/2,-.11,d,.4,head+.04,head+.24,'coping' if style!='brick' else 'cream')
        if style in ['edu','library','glass'] and d>=8:
            for j in range(0,n+1,2 if style!='library' else 1):
                part(min(d-.2,max(.2,j*step)),-.24,.44 if style!='edu' else .64,.68,raised,h-.16,'plaster' if wall!='tile' else 'tile')
        if style in ['campus','brick','glass'] and d>31:
            part(step*.5,-.12,step*.81,.38,1,h-.82,'shade')
            part(step*.5,-.3,step,.75,3.6,4.0,'light')
    if style in ('aux','campus','brick','glass') and p.area>930:
        r=p.buffer(-5.8)
        if not r.is_empty:
            c=r.representative_point()
            m.block(c.x,c.y,8.5,5.4,h,h+2.4,'wall')
            m.block(c.x,c.y,9.1,5.8,h+2.4,h+2.7,'coping')

def walkway(m,x,y,u,v,z,w=4.2,h=3.45):
    a=math.atan2(v-y,u-x);d=hypot(u-x,v-y)
    m.block((x+u)/2,(y+v)/2,d,w+.5,z-.42,z,'metal',a)
    m.block((x+u)/2,(y+v)/2,d,w,z,z+h,'glass',a)
    m.block((x+u)/2,(y+v)/2,d,w+.45,z+h,z+h+.28,'charcoal',a)
    n=max(1,round(d/3.35))
    for side in [-1,1]:
        for j in range(n):
            p=rot(x,y,a,j*d/n,side*(w/2+.075));q=rot(x,y,a,(j+1)*d/n,side*(w/2+.075))
            b,e=(z,z+h) if j%2==0 else (z+h,z)
            m.beam((*p,b),(*q,e),.18,'charcoal')
            m.beam((*p,z),(*p,z+h),.12,'charcoal')

def teaching():
    for i,b,levels,h in [(382786880,'A',4,19.4),(382796822,'B',6,26.8),(382796818,'C',6,25.7)]:
        p=G[i]; note='层数参考地图，架空层、窗格与高度估算'
        if b=='B':
            p=p.difference(union_all([box(-8,-480,39,-464),box(83,-480,155,-465)]))
            note='依据平面增开两处纵深约 15 m 的内院，位置按轮廓拟合'
        if b=='A':
            # Narrow stubs in the map are bridges on the upper floor.
            p=p.intersection(box(-60,-437,198,-380))
        m=register(i,'综合教学楼 '+b+' 座',CORE,levels,h,'图纸拟合','T45–47 / P7-05',note)
        facade(m,p,levels-1,h,raised=4.25,style='edu',pitch=3.85,wall='wall',top='zinc')
        if b=='B':
            for start,end in [(-8,39),(83,155)]:
                for x in np.arange(start+4,end-1,6.9):
                    m.block(x,-472,.52,17,h-.6,h+.1,'coping')
            for x in [44,78]:
                m.block(x,-494,5.6,4,0,h+1,'shade')
                m.block(x,-494,6,4.7,h+1,h+1.42,'light')
        if b=='C':
            m.block(62,-547,24,21,0,h+.6,'wall')
            m.block(62,-557.7,17,1.0,4,h-.75,'glass')
            for x in range(54,72,3):m.block(x,-558.35,.32,.4,4,h,'tile')
            m.block(62,-547,25,22,h+.5,h+1.3,'coping')
        m.finish()
    m=Mesh(CORE,'A–B | 庭院跨廊',refs='T45–46',basis='图纸拟合')
    for x in (4.7,133.4):walkway(m,x,-431,x,-453,8.4,3.8)
    m.finish()
    for i,x in [(1253896187,43.2),(1253896188,80.0)]:
        m=register(i,'B–C | '+('西' if x<60 else '东')+'玻璃桁架连廊',CORE,'架空',12.5,'图纸拟合','T35–39 / T46','桥面标高估算')
        walkway(m,x,-493,x,-542,8.45,4,3.6)
        for y in [-500,-535]:
            for dx in [-1.75,1.75]:m.block(x+dx,y,.5,.75,0,8.45,'charcoal')
        m.finish()
    # Two nested rows of halls. The shorter western sector starts further south.
    # These centres and chords are editable controls fit to T45 / T46 / P7-05.
    m=register(381902395,'综合教学楼 D 座 | 中轴门厅',CORE,'阶梯教室群',13.6,'图纸拟合','T02 / T45–47 / P7-05','双扇形代替原实心轮廓，弧心和檐高按图估算')
    for x in [45.4,78.8]:
        walkway(m,x,-553,x,-611,4.7,4.1)
        for y in [-562,-579,-597]:m.block(x,y,.6,.8,0,4.7,'wall')
    for j,(y,d,h) in enumerate([(-582,17,11.7),(-605,21,13.6),(-631,22,11.5),(-656,20,9.8),(-670,9,6.7)]):
        m.block(62,y,25,d,0,h-.7,'shade')
        m.block(62,y,26,d+.4,h-.7,h,'zinc')
        for x in [47,77]:
            m.block(x,y,3.6,d,0,h-2.3,'tile')
            m.block(x,y,4,d+.2,h-2.3,h-2,'light')
            for delta in np.arange(-d*.5+1,d*.5,3):
                m.block(x+(-1 if x<62 else 1)*1.85,y+delta,.25,2.5,1.5,h-3.5,'glass')
        if j>0:m.block(62,y+d/2+2,12,6,0,6,'dark')
    for x in (51,73):
        m.block(x,-669,.7,13,.1,9.8,'wall')
    m.finish()
    for tag,cx,cy,inner,n,l,r in [('西',36,-606,24,5,180,270),('东',87,-578,45,7,270,360)]:
        m=Mesh(CORE,'D 座 | '+tag+'扇区 · 阶梯教室及放射肋',refs='T46 / P7-05',basis='图纸拟合')
        span=65 if tag=='西' else 92
        # Annular core with an actual gap between the two silver roof arcs.
        for a0,a1,h in [(inner,inner+15,11.35),(span-17,span,8.25)]:
            p=sector(cx,cy,a0,a1,l,r,48)
            roof=sector(cx,cy,a0-.7,a1+.9,l,r,48)
            # Recesses alternate with the lecture bays along the outer perimeter.
            if a1==span:
                gaps=union_all([sector(cx,cy,a1-7.7,a1+2,t-2.8,t+2.8,5)
                                for t in np.linspace(l,r,n+1)[1:-1]])
                p=p.difference(gaps); roof=roof.difference(gaps)
            m.prism(p,0,h-.9,'glass')
            m.prism(roof,h-.9,h,'wall','ribs')
            for j,t in enumerate(np.linspace(l,r,n*6+1)):
                angle=radians(t)
                def at(radius):return (cx+radius*cos(angle),cy+radius*sin(angle))
                m.block(*at(a1+.16),.6,.6,0,h-.65,'plaster',angle)
                if j%3==0:m.block(*at((a1+a0)/2),a1-a0+1,.135,h,h+.12,'zinc',angle)
                if j%6==0:
                    m.block(*at(a1-.35),5.3,2.35,0,h+.08,'base',angle)
                    m.block(*at(a1-.35),5.55,2.68,h+.08,h+.36,'light',angle)
        for t in np.linspace(l,r,n*5+1):
            a=radians(t)
            def pt(radius,z):return (cx+radius*cos(a),cy+radius*sin(a),z)
            m.beam(pt(inner+14,10.8),pt(span-16,7.65),.65,'metal',.65)
            if round((t-l)/90*n*5)%5==0:
                m.beam(pt(inner+15,.8),pt(span-16,.8),3.1,'gravel',.8)
        x0,x1=((36,49) if tag=='西' else (76,87))
        for rr,h in [(inner+7,11.35),(span-8,8.25)]:
            m.block((x0+x1)/2,cy-rr,x1-x0,15.4,0,h-.4,'glass')
            m.block((x0+x1)/2,cy-rr,x1-x0,16,h-.4,h,'ribs')
        # Terraced lawn skirts the outside, leaving four radial access gaps.
        for k in range(4):
            start=l+k*22.5+1;end=l+(k+1)*22.5-1
            for j in range(6):
                m.prism(sector(cx,cy,span+.55+j*1.35,span+.55+(j+1)*1.35,start,end,12),.02,3.05-.49*j,'bank','field')
        m.finish()

def library():
    i=272333087
    # The centre is seven floors. The two wings have distinct heights.
    for name,y0,y1,levels,h in [('北翼 · 办公',-459,-410,4,17.8),('主馆',-532,-459,7,34.3),('南翼 · 报告厅',-586,-532,3,13.7)]:
        poly=G[i].intersection(box(295,y0,395,y1))
        m=register(i,'图书馆 | '+name,LIB,levels,h,'分段拟合','L / P6-02–04 / P7-09','层数参考施工资料，绝对高度与分界线为估算',poly)
        facade(m,poly,levels,h,style='library',pitch=4.1)
        if levels==7:
            for x in (320,377):
                m.block(x,-497,7.2,76,0,h+.94,'tile')
            m.block(349,-496,52,75.8,.2,h-1.6,'shade')
            for y in [-533.7,-458.4]:
                m.block(348.5,y,55,1.9,h-3.6,h+.57,'coping')
                m.block(348.5,y,56,2.1,3.2,4.2,'wall')
                for x in range(324,374,3):
                    m.block(x,y,.24,1.4,4,h-3,'metal')
                for z in np.arange(7,h-3,4.4):m.block(348.5,y,51,1.4,z,z+.3,'zinc')
            m.block(363,-535,20,5,3.7,28,'wall')
            for x in np.arange(354,373,3.25):
                for z in np.arange(5,28,4):
                    m.block(x,-537.6,2.36,.38,z,z+2.55,'glass')
            # Glass stair tower on the forecourt and a deep west entrance recess.
            m.block(312.5,-508,10,9,.1,37.5,'tile')
            m.block(307.4,-508,.55,7.8,1,36.5,'blue')
            for z in np.arange(4,36,3.9):m.block(307.05,-508,.25,8,z,z+.24,'metal')
            m.block(314.5,-519,3,15,1.4,29.4,'shade')
            for z in np.arange(5.5,29.2,4.25):
                m.block(312.9,-519,.24,15,z,z+.27,'metal')
            for y in np.arange(-526,-511,2.15):
                m.block(312.9,y,.28,.17,1.4,29,'metal')
            m.block(312,-519,8.3,17.65,28.8,33.95,'light')
            m.block(307.76,-519,.25,17.2,29.6,32.74,'glass')
            for y in np.arange(-527,-510,1.75):
                m.block(307.5,y,.4,.19,29.45,33.1,'tile')
            m.block(314.55,-529,6,4.1,0,34.3,'tile')
            for y in np.arange(-509,-485,3.3):
                m.block(312,y,3.9,1.12,.1,4.5,'base')
            m.block(310.65,-498,6,23.2,4.31,4.95,'wall')
            m.block(349,-493,28,37,h,h+1.5,'base')
            for x in [341,347,353,359]:m.block(x,-493,4.8,34,h+1.5,h+1.9,'zinc')
            for j in range(7):
                m.block(300+j*1.25,-515,1.34,28,.08,.22+j*.18,'paver')
        elif levels==3:
            for y in range(-575,-531,5):m.block(325,y,3.8,1.1,.1,h-.6,'tile')
            m.block(350,-555,35,30,h,h+.26,'base')
            for x in range(337,366,6):m.block(x,-555,4,28,h+.25,h+.45,'zinc')
        else:
            for y in np.arange(-463,-441,4):
                m.block(304.7,y,2,1.35,0,17,'tile')
        m.finish()

def museum():
    # Align the roof sawteeth to the long edge of the mapped rectangle.
    i=983566665
    p=G[i]
    x,y=p.centroid.coords[0]
    _,_,a,w=max(dirside(p),key=lambda edge:edge[-1])
    a=a%pi
    d=p.area/w
    m=register(i,'学生素质教育中心 B 栋 | 校史馆所在楼',CAMP,3,16.8,'照片拟合',
        'HIST / build6-14 / P2-01 / P6-06','地图名为村落研究中心。室外列柱和屋顶天窗据航拍估算')
    def pt(u,v):return rot(x,y,a,u,v)
    def unit(u,v,l,b,z0,z1,c):
        m.block(*pt(u,v),l,b,z0,z1,c,a)
    unit(0,0,w+4,d+5,.08,.55,'plaza')
    unit(0,0,w-19,d-13,.55,6.1,'glass')
    unit(0,0,w,d,6.1,16.8,'zinc')
    unit(0,0,w+.5,d+.5,6.08,6.4,'base')
    unit(0,0,w+.25,d+.45,16.8,17.15,'light')
    for u in np.linspace(-w/2+3,w/2-3,9):
        for v in np.linspace(-d/2+2,d/2-2,7):
            if abs(u)>w/2-9 or abs(v)>d/2-8:
                unit(u,v,.64,.64,.52,6.11,'wood')
    for s in (-1,1):
        for z in np.arange(6.6,16.75,.48):
            unit(0,s*(d*.5+.045),w,.16,z,z+.13,'ribs')
            unit(s*(w*.5+.045),0,.16,d,z,z+.13,'ribs')
    for u in [-21,-7,7,21]:
        for v in (-13,0,13):
            unit(u,v,12.1,9.6,17.14,17.7,'roof')
            m.face([(*pt(u-6,v-4.8),17.66),(*pt(u+6,v-4.8),17.66),
                    (*pt(u+6,v+4.8),19.8),(*pt(u-6,v+4.8),19.8)],'ribs')
            unit(u,v+4.72,12,.21,17.65,19.8,'sky')
            for s in (-1,1):
                m.face([(*pt(u+6*s,v-4.8),17.66),(*pt(u+6*s,v+4.8),17.66),
                        (*pt(u+6*s,v+4.8),19.8)],'tile')
    for j in range(5):unit(w/2+5-j*.76,0,.8,18,.04,.14+j*.083,'tile')
    unit(-28,-19,6.2,5.6,17,21.5,'glass')
    m.finish()

def others(revisions=None,builders=None,museum_builder=None):
    (museum_builder or museum)()
    # Height values are independent of the estimate of storey count.
    known={
      381902397:('综合实验楼',4,17.8),382786879:('外语网络楼',6,24.9),
      1546451604:('潇湘校区一食堂',5,23.8),
      382863604:('轻合金研究院',4,18.4),382873103:('西区实验楼轮廓',3,15),
      601681750:('毓秀楼',4,17.4),660915679:('金贵楼',6,24.6),
      660915680:('地信楼',5,21.7),1029393708:('西北院楼附体',5,21.7),
      1029393709:('西北院楼连体',3,12),1029393717:('兵卿楼',5,20.7),
      1029393718:('盖亚楼',5,20.7),1257104114:('东侧院楼 · 低区',3,13.7),
      1257104115:('东侧院楼 · 高区',9,36.7),21214696:('生命科学学院',5,21.4),
      382863583:('建筑与艺术学院',5,21.8),382873097:('化学化工学院',6,24.4),
      382863581:('物理学院',5,21.6),1026484199:('数学与统计学院',5,21.3),
      1051625137:('自动化学院',6,24.5),1051625138:('计算机学院',6,24.5),
      381902403:('机电工程学院',5,21.8),1051625135:('工程训练中心 B 栋',3,13.6),
      1051625136:('工程训练中心 A 栋',4,18.6),382873118:('校区配套',2,8.4)
    }
    exclude={272333087,381902395,382786880,382796822,382796818,1253896187,1253896188,
             983556518,1253865410,1253865411,17880215,1304083515,983566665}
    for i,t in tags.items():
        if 'building' not in t or i in exclude:continue
        p=G[i];area=p.area
        default=2 if t.get('layer')=='1' or i in (1029410057,1029410058,1051625130,1051625131,1051625132) else 1 if area<150 else 2 if area<600 else 4
        name,n,h=known.get(i,(t.get('name',f'配套体量 {i}'),default,default*4.1+.6))
        if i==1257104114:p=p.difference(G[1257104115])
        style='aux' if area<880 else 'campus'
        wall='wall' if i%2 else 'tile'
        if p.centroid.y>390 or i in (381902403,1051625135,1051625136,21214696,382873097):
            style='brick';wall='brick' if i%2 else 'terra'
        if i in [382786879,381902397]:style='edu'
        if i==1546451604:style='glass'
        basis='轮廓＋估高';refs='OSM'
        if i==1546451604:basis='核对层数';refs='MEAL / meal-01'
        elif t.get('building:levels'):basis='地图层数＋估高'
        elif i in [601681750,660915680,660915679]:refs='OSM / build6-10–13'
        note='立面为示意' + ('，地图仍标为建设中' if t['building']=='construction' else '')
        if revisions and i in revisions:
            name,n,h,basis,refs,note=revisions[i]
        m=register(i,name,CAMP,n,h,basis,refs,note,p)
        if builders and i in builders:
            builders[i](m,p,n,h)
            m.finish()
            continue
        if t.get('layer')=='1' or i in (1029410057,1029410058,1051625130,1051625131,1051625132):
            m.prism(p,4.75,max(h,8.5),'glass','roof')
        else:facade(m,p,n,h,wall=wall,style=style,pitch=4.45 if i!=1546451604 else 3.3)
        if i==1546451604:
            for x in range(-120,-68,8):m.block(x,-542,1.5,2,.05,10,'plaster')
            m.block(-96,-542,52,6,4.5,5,'tile')
            for j in range(5):m.block(-96,-535-j*.85,31,.9,.04,.2+j*.19,'tile')
        m.finish()
