"""Check Centre B against the exported geometry at all four floor levels."""
from collections import Counter
from math import cos,sin

import numpy as np
from model import enu
from . import alumni_plan as p
from .audit import Faces


def stair_points():
    for n in (1,2,3):
        for hole,b,t,count in p.returns(n):
            for x,y,z,end,_,d,direction,r in p.folded_runs(hole,b,t,count):
                for i in range(r):
                    yield p.at(x+direction*(i+.5)*d/r,y,z+(end-z)*(i+1)/r)
        if n==1:continue
        for x,y,z,a,_,d,r,t in p.promenade(n):
            for i in range(t):
                u=(i+.5)*d/t
                yield p.at(x-sin(a)*u,y+cos(a)*u,z+r*(i+1)/t)


def turnings():
    for n in (1,2,3):
        for hole,b,t,count in p.returns(n):
            a,y,c,d=hole.bounds
            for x,v,z,end,_,run,sign,r in p.folded_runs(hole,b,t,count):
                u=x+sign*(run+.726)
                for j in range(7):
                    yield p.at(u,v+(d+y-2*v)*j/6,end)
    for i in range(8):
        yield p.at(-22.59-(i+.5)*2.42/8,-18.66,-1.2+.15*(i+1))
    for s in (-1,1):
        for j in range(4):
            yield p.at(-9.30,-9.91+s*(6.13-(j+.5)*.297),-1.2+.15*(j+1))


def walks():
    """Link every public level, including the turns through the atrium rails."""
    yield -.15,[(34.423,7.8),(31.17,7.8),(31.17,2.763),(1.118,2.763)]
    yield 0,[(1.083,2.763),(-32.91,2.763)]
    yield 0,[(-26.21,-22.62),(-26.21,22.62)]
    yield -1.2,[(-11.59,-26.7),(-11.59,-18.32),(-22.30,-18.32)]
    yield -1.2,[(-12.49,-18.32),(-12.49,-3.26)]
    for s in (-1,1):
        yield 0,[(-26.21,22.62*s),(-26.77,22.62*s),(-26.77,22.62*s-1.061)]
        yield 6.6,[(-26.77,21.59*s),(-26.77,23.72*s)]
        yield 6.6,[(-26.77,22.62*s),(-23.199,22.62*s)]
        yield 9.9,[(-26.77,22.62*s+1.061),(-26.77,22.62*s),(-23.199,22.62*s),
                   (-23.199,13.6*s),(-5.59,13.6*s),(-5.59,10.21*s)]
    yield 6.6,[(-23.199,-22.62),(-23.199,22.62)]
    yield 6.6,[(-23.199,1),(-11,1),(-11,-8.1),(-8.75,-8.1),(-8.75,-7.34)]
    yield 8.25,[(-8.75,-1.25),(-8.75,.631)]
    yield 9.9,[(-23.199,-13.6),(-23.199,13.6)]
    yield 9.9,[(-24.78,2),(-17.7,2)]
    yield 9.9,[(-8.75,6.923),(-8.75,9.07),(-5.59,9.07),(-5.59,10.21),(11.456,10.21)]
    yield 9.9,[(5.27,10.21),(5.27,19),(16.065,19),(16.065,13.67),(26.52,13.67),
               (26.52,-19.81),(14.636,-19.81),(14.636,-13.69),(4.65,-13.69),
               (4.65,-10.12),(-5.59,-10.12),(-5.59,-9.15),(-8.76,-9.15),(-8.76,-7.68)]
    yield 9.9,[(14,16.54),(14.24,22.47)]
    yield 9.9,[(4.65,-19.81),(4.65,-13.69)]
    yield 11.87,[(-8.76,-3.58),(-8.76,-1.94)]
    yield 13.85,[(-8.76,2.19),(-8.76,3.81)]
    yield 15.83,[(-8.76,7.94),(-8.76,9.53),(-10.034,9.53)]
    yield 17.315,[(-14.05,9.53),(-15.48,9.53),(-15.48,7.985)]
    yield 18.8,[(-15.48,4.683),(-15.48,3.53),(-20.16,3.53)]
    yield 18.8,[(18.1,-14.916),(-20.16,-14.916),(-20.16,13.46),(-6.42,13.46),
                (-6.42,14.916),(18.1,14.916)]


def passages():
    # Sample every 40 mm to catch open doors, mullions and handrails.
    # These three tracks cannot exclude obstacles between samples.
    for z,path in walks():
        for a,b in zip(path,path[1:]):
            u,v=np.array(a),np.array(b)
            length=np.linalg.norm(v-u)
            d=np.array([v[1]-u[1],u[0]-v[0]])*.30/length
            line=np.linspace(u,v,int(np.ceil(length/.04))+1)
            for k in (-1,0,1):
                for x,y in line+d*k:yield p.at(x,y,z)


def entry():
    for i in range(5):
        h=-.9+.15*(i+1)
        for s in (-1,1):yield p.at(38.49-(i+.5)*.8,s*7.8,h)
        yield p.at(26.09,-26.1+(i+.5)*.8,h)


def inspect(g,props):
    owner='way/'+str(p.OWNER)
    ids=[i for i,e in enumerate(props) if e.get('parent_osm',e.get('osm'))==owner]
    structural=[i for i in ids if 'family' not in props[i]]
    assert {props[i].get('storey') for i in structural}=={None,1,2,3,4}
    assert all(abs(props[i]['base_m']-p.BASE)<.001 for i in structural)
    count=Counter(props[i].get('family') for i in ids)
    assert count['historyfold']==64 and count['alumnifence']==93
    assert count['alumnistation']==21 and count['alumnicase']==4
    assert count['alumnichair']==211 and count['historycase']==12
    def total(key):return sum(props[i].get(key,0) for i in structural)
    assert total('gallery_groups')==16 and total('casements')==43
    # Match the actual seat frames to each row, including the two skipped
    # positions in the final row. Leave the capacity label separate.
    chairs={(props[i]['seat_row'],props[i]['seat_number']):i
            for i in ids if props[i].get('purpose')=='audience'}
    assert len(chairs)==156==total('audience_count')
    for k,j,x,y,z in p.audience():
        i=chairs.pop((k+1,j+1))
        assert np.linalg.norm(enu(g.offset[i])-p.at(x,y,z))<.001
    stage=[i for i in ids if props[i].get('purpose')=='panel']
    assert len(stage)==7==total('stage_count') and total('lecterns')==1
    assert total('seat_count')==163 and total('plan_label')==164
    stage_pos=sorted(p.local(*q[:2])[1] for q in enu(g.offset[stage]))
    assert np.max(abs(np.array(stage_pos)-sorted(p.H['panel'])))<.001
    lights=[i for i in structural if props[i].get('roof_lights')]
    assert len(lights)==1 and total('roof_lights')==30
    # Sample through a pane away from mullions at both roof elevations.
    panes=[p.at(x+.31,y-.42,23.788 if (i+j)%2 else 22.132) for i,j,x,y in p.lights()]
    assert len(panes)==30
    errors=[Faces(g,lights).inspect(panes,1.92)]
    items=[i for i in ids if props[i].get('family') and props[i]['family']!='historyfold']
    errors.append(Faces(g,structural).inspect(enu(g.offset[items]),1.07))
    surface=Faces(g,structural+items)
    checks={}
    for name,stream in [('stairs',stair_points()),('turns_and_hall',turnings()),
                        ('passage',passages()),('entry',entry())]:
        points=list(stream)
        checks[name]=len(points)
        try:errors.append(surface.inspect(points,clearance=1.92))
        except AssertionError as exc:raise AssertionError((name,*exc.args)) from None
    assert checks['stairs']==342
    return dict(audience=156,panel=7,lectern=1,plan_label=164,lights=len(panes),
                windows=total('casements'),fixtures=len(items),checks=checks,
                max_support_delta_m=round(max(errors),6))


def site(surface):
    # East and west entries differ by 750 mm. The low door apron is
    # below both. Probe just outside the paved polygons, on terrain.
    pts=[(38.63,y,-.75) for y in np.linspace(-19.32,19.8,84)]
    pts.extend((x,-26.27,-.75) for x in np.linspace(15.83,34.32,43))
    pts.extend((x,-29.85,-1.2) for x in np.linspace(-18.89,-6.37,22))
    pts.extend([(-34.46,2.44,0.),(9.51,-28.38,0.)])
    z=surface.query(np.asarray([p.at(x,y)[:2] for x,y,_ in pts]),['site'])
    delta=float(np.max(abs(z-np.asarray(pts)[:,2])))
    assert delta<.028,(z,delta)
    return dict(feet=len(pts),max_delta_m=round(delta,5))
