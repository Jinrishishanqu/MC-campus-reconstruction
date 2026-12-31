"""A north-up classroom finder, derived strictly from the saved world and routes."""
from collections import Counter, defaultdict
from itertools import groupby
from math import atan2, degrees


def cell(text):
    return tuple(map(int,text.split(',')))


def corners(trail):
    """Keep every turn. Coalesce straight runs, without diagonal shortcuts."""
    points=[]
    for x,_,z in trail:
        if len(points)>1:
            a,b=points[-2]
            u,v=points[-1]
            if (u-a)*(x-u)+(v-b)*(z-v)>0:
                points.pop()
        points.append([x,z])
    return points


def build(base,spots,table):
    # A section includes its south bridge. The end of each span overlaps
    # the following plan. Select the closest elevation through a flight.
    layers={}
    floors=defaultdict(list)
    for wing,n,y,x,z,u,v in table(base,'teaching-levels',False):
        key=wing+n
        y,x,z,u,v=map(int,(y,x,z,u,v))
        floors[wing].append((key,y))
        layers[key]=dict(x=x,z=z,w=u-x,h=v-z,y=y,rows=[])
    for r in table(base,'teaching-sections'):
        layer=layers[r['wing']+r['level']]
        if (layer['y']!=int(r['feet']) or int(r['x'])!=layer['x'] or
             len(layer['rows'])+layer['z']!=int(r['z']) or len(r['cells'])!=layer['w']):
            raise ValueError('Section and model grid differ')
        layer['rows'].append(r['cells'])
    for key,s in layers.items():
        if len(s['rows'])!=s['h'] or all(not row.strip() for row in s['rows']):
            raise ValueError('Missing teaching section '+key)

    def wing_at(p):
        z=p[2]
        return 'A' if z<900 else 'B' if z<1080 else 'C' if z<1150 else 'D'

    def section(p):
        levels=floors[wing_at(p)]
        return min(levels,key=lambda v:abs(v[1]-p[1]))[0]

    door=[]
    for r in table(base,'footsteps'):
        if (r['from'],r['to']) in (('GateA','AThreshold'),('AThreshold','TeachLobby')):
            point=tuple(int(r[k]) for k in ('x','y','z'))
            if not door or door[-1]!=point:door.append(point)
    if door[0]!=tuple(spots['GateA'][:3]) or door[-1]!=tuple(spots['TeachLobby'][:3]):
        raise ValueError('Missing entrance walk')

    totals=Counter()
    checked=0
    rooms=[]
    cuts=table(base,'class-clearance')
    for room,walk,check in zip(table(base,'classrooms'),table(base,'class-paths'),cuts,strict=True):
        code=['wing','floor','bay']
        wing,n,bay=(room[k] for k in code)
        key=wing+n
        if not all(walk[k]==room[k]==check[k] for k in code):
            raise ValueError('Mismatched classroom route')
        path=[cell(a) for a in walk['path'].split()]
        length=len(path)-1
        checked+=length
        via=int(room['from_lobby'])
        if (path[0]!=door[-1] or path[via]!=cell(room['front']) or
            path[via+int(room['to_middle'])]!=cell(room['middle']) or
            path[-1]!=cell(room['back']) or length!=int(check['steps']) or
            length!=via+int(room['to_middle'])+int(room['to_back']) or
            any(int(room[k+'_rises']) for k in ('lobby','middle','back')) or
            float(check['clear_height_capped'])<1.8 or float(check['max_step'])>.6):
            raise ValueError('Unverified trip to '+key+'-'+bay)
        path=door[:-1]+path
        # Every wing past A must have been reached over the respective
        # bridges at the correct level, not by a shortcut across the lawns.
        parts=[]
        for name,points in groupby(path,key=section):
            trail=list(points)
            if parts:
                x,z=parts[-1][1][-1]
                trail.insert(0,(x,0,z))
            parts.append([name,corners(trail)])
        distance=sum(abs(x-u)+abs(z-v) for _,pts in parts for (x,z),(u,v) in zip(pts,pts[1:]))
        if distance!=len(path)-1 or any(not (layers[k]['x']<=x<layers[k]['x']+layers[k]['w']
                    and layers[k]['z']<=z<layers[k]['z']+layers[k]['h']) for k,pts in parts for x,z in pts):
            raise ValueError('Incomplete floor trace '+key+'-'+bay)
        passed={k for k,_ in parts}
        if parts[-1][0]!=key or not set(('A3','B3','C2')[:ord(wing)-ord('A')])<=passed:
            raise ValueError('Check bridges '+key+'-'+bay+' '+str([k for k,_ in parts]))
        x,y,z=path[-1]
        a,_,b=cell(room['front'])
        yaw=round(degrees(atan2(x-a,b-z)))
        command=f'/tp @s {x+.5} {y} {z+.5} {yaw} 2'
        rooms.append(dict(layer=key,bay=int(bay),xyz=[x,y,z],middle=list(cell(room['middle'])),
                          steps=len(path)-1,route=parts,command=command))
        totals[wing]+=1

    return (dict(layers=layers,rooms=rooms),
            dict(wings=dict(totals),rooms=len(rooms),sections=len(layers),transitions=checked,
                 height=min(float(r['clear_height_capped']) for r in cuts),
                 step=max(float(r['max_step']) for r in cuts)))
