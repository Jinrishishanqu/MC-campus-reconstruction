"""The teaching route uses the same zero, room bays and flights as the GLB."""
from math import floor,pi
import json
from interiors import teaching_plan as plan,fan_plan as fan


# Keep the pale timber in the original venues. The teaching-room floor
# is a continuous ivory finish. Floorboards are distracting over a long run.
FINISH={'creamfloor':'smooth_quartz','linoleum':'smooth_quartz',
        'inkblue':'cyan_terracotta','striplight':'ochre_froglight'}


def level(z):
    return 16+(z+plan.BASE)*2


def structures(model,ids,out):
    # North-up extent of each bar, including the bridge to the next one.
    with (out/'teaching-levels.tsv').open('w',encoding='utf8') as f:
        for kind,bounds in [('A',(-74,732,376,902)),('B',(-74,896,376,1084)),
                            ('C',(-74,1070,376,1154)),('D',(-92,1148,384,1436))]:
            for n,z in enumerate(plan.FLOORS[kind][:-1],1):
                print(kind,n,round(level(z)),*bounds,sep='\t',file=f)
    with (out/'trusses.tsv').open('w',encoding='utf8') as f:
        for pair in ('AB','BC','CD'):
            for span in plan.links(pair):
                print(pair,span.x*2,-span.north*2,-span.south*2,level(span.deck),
                      span.width,span.height*2,span.bays,sep='\t',file=f)
    with (out/'railings.tsv').open('w',encoding='utf8') as f:
        for i in ids:
            props=model.nodes[i]['extras']
            for a,b,z,c,d,t,h,pitch,glass in json.loads(props.get('gallery_rails','[]')):
                assert z==t and abs(props['base_m']-plan.BASE)<1e-4
                print('glass' if glass else 'iron',2*a,-2*b,2*c,-2*d,level(z),
                      h*2,pitch*2,sep='\t',file=f)
        for kind,n,(x,y,z),lower,upper in flights():
            print('stair',x,y,z,lower,upper,round(plan.RUN*2),sep='\t',file=f)


def ceiling(model,i,e):
    # Each room's ceiling belongs to its own storey. Reserve a distinct
    # full cell for the next floor even when the lamp has a thin side face.
    panels=[q for q in model.parts(i) if q.material=='ceiltile']
    if not panels:return None
    top=16+2*float(model.world(i,panels[0])[:,1].min())
    cap=floor(top-.5)
    for wing in 'ABC':
        if e['parent_osm']==f'way/{plan.OWNER[wing]}':
            next_floor=level(plan.FLOORS[wing][e['storey']])
            cap=min(cap,floor(next_floor+.5)-2)
    return cap


def board(t,style,narrow):
    """The writing surface faces +Z towards the rear desks."""
    half=3 if narrow else 4
    t.box('dais',(-half,0,0),(half-1,0,2),'oak_slab')
    t.box('board',(-5,1,0),(4,4,0),'warped_planks')
    if style!='chalk':
        t.box('board',(-3,1,0),(2,4,0),'smooth_quartz' if style=='screen' else 'cyan_terracotta')
    t.box('board',(-3,5,0),(2,5,0),'smooth_quartz_slab')
    # Keep the centre of the dais open for the teacher.
    t.box('board',(2,0,1),(3,1,1),'spruce_planks')
    t.box('board',(2,2,1),(3,2,1),'dark_oak_slab')


def apertures():
    for kind in 'ABC':
        for n,z in enumerate(plan.FLOORS[kind][:-1],1):
            for x,y,side,width in plan.room_doors(kind,n):
                yield kind,n,x,y,z,0 if side==1 else 2,width
    for hall in fan.HALLS:
        for x,y,a in hall.doors():
            yield 'D',1,x,y,fan.Z,round(-2*a/pi+2)%4,1.86
    for w in fan.WINGS:
        x,y,a=fan.outside(w)
        yield 'D',1,x,y,fan.THRESHOLD,round(-2*a/pi)%4,4.35


def flights():
    for kind,storeys in plan.FLOORS.items():
        for n,(z,t) in enumerate(zip(storeys,storeys[1:-1]),1):
            a,b,c=[floor(level(h)+.5) for h in (z,(z+t)/2,t)]
            for x,y in plan.STAIRS[kind]:
                yield kind,n,(round(2*x),a,round(-2*y)),b-a,c-b


def aisles():
    """Front and rear of each usable aisle, in model coordinates.

    The index is a bay in the drawing, independent of any room number.
    """
    for kind in 'ABC':
        for n,z in enumerate(plan.FLOORS[kind][:-1],1):
            for j,bay in enumerate(plan.bays(kind),1):
                middle=.67 if len(bay.desk_axes())==3 else 0.
                y=bay.edge+bay.face*(bay.depth/2+middle)
                yield kind,n,j,(bay.front+bay.face*2.45,y,z),(bay.x,y,z),(
                    bay.front+bay.face*(bay.width-1.34),y,z)
    for j,hall in enumerate(fan.HALLS,1):
        yield 'D',1,j,hall.xyz(0,2.99,fan.Z),hall.xyz(0,*hall.row(hall.count//2)),(
            hall.xyz(0,*hall.row(hall.count-1)))


def stair(t,lower,upper,top):
    # Reuse the five-metre run, not one game block per real 16 cm riser.
    # Two three-wide flights are separated by the original centre handrails.
    run=round(plan.RUN*2)
    material='polished_diorite'
    def tread(u,v,d,h,rise,heading):
        u,v=u-1,v+1
        t.box('clear',(u,h,d),(v,h+3,d),'air')
        t.box('floor',(u,h-2,d),(v,h-2,d),material)
        if rise:t.box('floor',(u,h-1,d),(v,h-1,d),material+'_stairs',facing=heading)
        else:t.box('floor',(u,h-1,d),(v,h-1,d),material)
        for k in (u,v):t.column('guard',k,h,h+1,d,'iron_bars')
    for j in range(run):
        for offset,rise,start,step,heading in [(0,lower,1,j,'south'),(lower,upper,-4,run-j-1,'north')]:
            y=round((j+1)*rise/run)
            tread(start,start+2,step,offset+y,y>round(j*rise/run),heading)
    end=run+round(plan.LANDING*2)
    for d in range(run,end):tread(-4,3,d,lower,False,'south')
    t.box('guard',(-5,lower,end-1),(4,lower+1,end-1),'iron_bars')
    # Three sides of the upper void. At the last storey the continuing
    # flight has ended, so close only that half of the head of the stair.
    h=lower+upper
    for k in (-6,5):t.box('guard',(k,h,0),(k,h+1,end),'iron_bars')
    t.box('guard',(-6,h,end),(5,h+1,end),'iron_bars')
    if top:t.box('guard',(0,h,-1),(5,h+1,-1),'iron_bars')


def stops():
    def at(kind,n):
        return plan.FLOORS[kind][n-1]
    for kind,n,idx in [('A',1,2),('A',2,2),('C',2,2),('D',1,1)]:
        x,y=plan.STAIRS[kind][idx]
        z,t=at(kind,n),at(kind,n+1)
        yield 'Up'+kind+str(n),x+1.3,y+.81,z
        yield 'Turn'+kind+str(n),x,y-plan.RUN-.78,(z+t)/2
        yield 'Top'+kind+str(n),x-1.3,y+.81,t
    bridge=plan.BRIDGE
    yield 'AThreshold',58.25,-389.22,at('A',1)
    yield 'A3Cross',133.4,-403.52,bridge
    yield 'B3East',133.4,-462.06,bridge
    yield 'B3Main',80.,-462.06,bridge
    yield 'B3South',80.,-481.78,bridge
    yield 'C3North',80.,-545.06,bridge
    yield 'C2South',78.89,-545.06,at('C',2)
    yield 'D2North',78.89,-580.08,fan.UP
    yield 'D1North',76.35,-580.08,fan.Z
    yield 'D1Axis',76.35,-638.21,fan.Z
    yield 'D1South',76.35,-659.60,fan.Z
    yield 'D1Landing',62.91,-670.47,fan.SOUTH_Z
    w=fan.WINGS[0]
    yield 'D1East',w.x,fan.opening(w,True,False),fan.Z
    # Approach the fourth hall by the side door beside the teaching wall.
    # The screen on the radial axis separates the corridor from the dais.
    for n,theta in enumerate((15,30,45,56,69)):
        yield 'D1Bend'+str(n),*w.xy(theta,fan.lane(w,True,False)),fan.Z
    for name,key in [('D1Board','东外弧段 3'),('D1Podium','东外弧段 4')]:
        room=next(h for h in fan.HALLS if h.name==key)
        if name=='D1Podium':
            yield 'D1Front',*room.xyz(1.51-room.width/2,1.53,fan.Z)
        yield name,*room.xyz(0,2.99,fan.Z)
