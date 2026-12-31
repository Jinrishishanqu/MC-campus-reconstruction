"""Walk the exported GLB with the viewer's own movement and camera code."""
import argparse
import json
from pathlib import Path
import subprocess

from interiors import teaching_walk as walk, teaching_plan as p, fan_plan as f


def probes():
    result=[]
    def test(label,*points,blocked=False):
        result.append(dict(label=label,points=list(map(walk.point,points)),blocked=blocked))
    for k in p.OWNER:
        for n in range(1,len(p.FLOORS[k])-1):
            for i in range(len(p.STAIRS[k])):
                pts=walk.flight(k,i,n)
                test(f'{k}{n} stair {i} up',*pts)
                test(f'{k}{n} stair {i} down',*reversed(pts))
    for k in ('AB','BC','CD'):
        for i,q in enumerate(p.links(k)):
            test(f'{k} {i}',(q.x,q.north+.3,q.deck),(q.x,q.south-.3,q.deck))
            y=(q.north+q.south)/2
            test(f'{k} {i} rail',(q.x,y,q.deck),(q.x+q.width,y,q.deck),blocked=True)
    for room in walk.classrooms():
        test(room.code,room.back,room.middle,room.front)
        if room.hall:
            hall=f.HALLS[room.number-1]
            for side in (-1,1):
                u=side*(hall.width/2-1.51)
                test(room.code+' lateral door',*[hall.xyz(u,d,f.Z) for d in (-1.,0.,1.45)])
        else:
            bay=p.bays(room.wing)[room.number-1]
            z=room.front[2]
            for u in bay.doors:
                x=bay.x+bay.face*u
                test(room.code+' door',*[(x,bay.edge+bay.face*j,z) for j in (-.96,1.45)])
            for frac in (.28,.5,.72):
                x=bay.left+bay.width*frac
                y=bay.edge+bay.face*bay.depth
                test(room.code+' side wall',(x,y-bay.face*.83,z),(x,y+bay.face*1.44,z),blocked=True)
    return result


def check(path,all_routes=False):
    routes=walk.routes()
    payload=dict(journeys=routes,teaching={r.code:r.describe() for r in walk.classrooms()},
                 probes=probes(),full=all_routes)
    subprocess.run(['node',str(Path(__file__).with_suffix('.mjs')),str(path)],
                   input=json.dumps(payload).encode('utf8'),check=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('glb',type=Path)
    ap.add_argument('--all-routes',action='store_true',help='Also replay every full journey from the gate')
    args=ap.parse_args()
    check(args.glb,args.all_routes)
