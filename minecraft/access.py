"""Use the same drawing coordinates for GLB doors, game doors and checks."""
from math import floor, pi
from interiors import mining_plan as mine, taohua_plan as peach
import teaching


def game(point):
    x,north,height=point
    return 2*x,16+2*height,-2*north


def portals():
    # Only door-sized cuts from the measured wall pairs. Large breaks in
    # these same lists lead to flights and lobbies and must stay open.
    for n,h in zip((-1,1,2,3,4),(mine.LAB,*mine.LEVELS)):
        for side in (-1,1):
            for u,width in mine.passage(n,side)[0]:
                if .893<=width<1.51:
                    tag='Mine223' if n==2 and side>0 and -19<u<-8.6 else 'Mine'
                    yield mine,n,u,side*1.2,h,side,width,tag
    # North entry. The porch and the main wall belong to different nodes.
    yield mine,1,0.,-8.6,0.,1,1.81,'MinePortal'
    for n,h in enumerate(peach.FLOOR,1):
        if n>=2:
            for u in peach.LOUNGE_DOORS:
                yield peach,n,u,peach.LOUNGE_WALL,h,-1,1.,'PeachLounge' if n==3 else 'Peach'


def entrances(model,indices,out):
    flags={name:i for i in indices for name in ('mine_sculpture','mine_portico')
           if model.nodes[i]['extras'].get(name)}
    if len(flags)!=2:
        raise ValueError('North entrance metadata missing. Use the matching v41+ campus export.')
    # A stale GLB can have a perfectly valid hash of its own. Bind the two
    # independent plan transforms to actual mesh bounds before clearing cells.
    ball=model.bounds[flags['mine_sculpture']].mean(axis=0)
    x,_,z=game(mine.at(*mine.MONUMENT))
    if max(abs(2*ball[0]-x),abs(2*ball[2]-z))>.1 or ball[2]>=-1425:
        raise ValueError('Sculpture and building axes disagree')
    owners={(model.nodes[i]['extras']['parent_osm'],model.nodes[i]['extras']['storey'])
            for i in indices if model.nodes[i]['extras']['role']=='inside'}
    with (out/'portals.tsv').open('w',encoding='ascii') as log:
        for plan,n,u,v,h,side,width,tag in portals():
            owner=f'way/{plan.OWNER}'
            if (owner,n) not in owners:
                raise ValueError((owner,n))
            rotation=(round(-2*plan.A/pi)+(2 if side<0 else 0))%4
            x,y,z=game(plan.at(u,v,h))
            leaves=2 if width>=1.2 else 1
            dx,dz=((1,0),(0,1),(-1,0),(0,-1))[rotation]
            xyz=floor(x-.5*(leaves-1)*dx),floor(y+.5),floor(z-.5*(leaves-1)*dz)
            print(tag,owner,n,*xyz,rotation,leaves,sep='\t',file=log)
            yield owner,n,xyz,rotation,leaves,tag
        for kind,n,u,v,h,r,width in teaching.apertures():
            owner=f'way/{teaching.plan.OWNER[kind]}'
            if (owner,n) not in owners:raise ValueError(('Missing teaching floor',owner,n))
            x,y,z=game((u,v,h+teaching.plan.BASE))
            dx,dz=((1,0),(0,1),(-1,0),(0,-1))[r]
            xyz=floor(x-.5*dx),floor(y+.5),floor(z-.5*dz)
            tag='ClassDoor'+kind if width<2 else 'LobbyDoor'+kind
            print(tag,owner,n,*xyz,r,2,sep='\t',file=log)
            yield owner,n,xyz,r,2,tag


def waypoints(data,out,model):
    # SampleNN are magnified mineral exhibits, T301/T302 are detached studies.
    # The library lecture hall only has a cutaway camera. Sample its actual
    # rear aisle, middle aisle and stage as defined by campus/lecture.py.
    lecture,=[n['extras'] for n in model.nodes
              if n['extras'].get('parent_osm')=='way/272333087' and n['extras']['role']=='inside']
    hall=[('LectureRear',343.25,-543.4,1.382),('LectureAisle',343.25,-553.84,.896),
          ('LectureStage',352.,-572.,1.38)]
    buildings={272333087}
    with (out/'rooms.tsv').open('w',encoding='ascii') as f:
        for name,(owner,level,_) in data['rooms'].items():
            key=name.removeprefix('Walk')
            if name.startswith('Walk') and isinstance(level,int) and not key.startswith('Sample'):
                assert key in data['street']
                buildings.add(owner)
                print(owner,level,key,sep='\t',file=f)
        for key,*_ in hall:
            print(272333087,1,key,sep='\t',file=f)
    assert {'way/'+str(i) for i in buildings}=={
        unit['parent'] for unit in data['levels'] if isinstance(unit['storey'],int)}
    # Make a detour up a side stair insufficient for the main stair test.
    with (out/'via.tsv').open('w',encoding='ascii') as f:
        for name,u,v,h in [('MineLanding',0.,6.91,mine.LEVELS[1]/2),
                            ('MineUpper',-3.36,.42,mine.LEVELS[1])]:
            print(name,*game(mine.at(u,v,h)),sep='\t',file=f)
        for key,x,y,h in hall:
            print(key,*game((x,y,h+lecture['base_m'])),sep='\t',file=f)
        for name,x,y,z in teaching.stops():
            print(name,*game((x,y,z+teaching.plan.BASE)),sep='\t',file=f)
    with (out/'aisles.tsv').open('w',encoding='ascii') as f:
        for kind,n,j,*points in teaching.aisles():
            row=[k for x,y,z in points for k in game((x,y,z+teaching.plan.BASE))]
            print(kind,n,j,*row,sep='\t',file=f)
