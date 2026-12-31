"""One bay index shared by the model viewer and the game converter.

A bay is an ordinal in the reconstruction, never a campus room number.
The aisle remains in site coordinates. Only a viewer eye includes the pad.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass

from . import teaching_plan as plan, fan_plan as fan


@dataclass(frozen=True)
class Classroom:
    wing: str
    floor: int
    number: int
    front: tuple
    middle: tuple
    back: tuple
    board: tuple
    corners: tuple
    rows: int
    desks: tuple
    hall: str = ''

    @property
    def code(self):
        return f'Teach{self.wing}{self.floor}-{self.number:02}'

    def describe(self):
        # Corners are the two points on the teaching wall, then the rear
        # corners in reverse order. The curved halls use their radial sides.
        def point(p, offset=0):
            x,y,h=p
            return [round(x,4),round(y,4),round(plan.BASE+h+offset,4)]
        return dict(owner=plan.OWNER[self.wing],wing=self.wing,level=self.floor,bay=self.number,
                    hall=self.hall,rows=self.rows,seats=2*len(self.desks),
                    eye=point(self.back,1.62),aim=point(self.board),
                    corners=[[round(x,4),round(y,4)] for x,y in self.corners])


def classrooms():
    for k in 'ABC':
        for n,z in enumerate(plan.FLOORS[k][:-1],1):
            for j,b in enumerate(plan.bays(k),1):
                axis=b.edge+b.face*b.depth/2
                y=axis+b.face*(.67 if len(b.desk_axes())==3 else 0.)
                opposite=b.edge+b.face*b.depth
                rear=b.front+b.face*b.width
                corners=((b.front,b.edge),(b.front,opposite),(rear,opposite),(rear,b.edge))
                desks=tuple((b.front+b.face*d,axis+b.face*u,z)
                            for d in b.desk_rows() for u in b.desk_axes())
                yield Classroom(k,n,j,(b.front+b.face*2.45,y,z),(b.x,y,z),
                                (rear-b.face*1.34,y,z),(b.front+b.face*.29,axis,z+1.4),
                                corners,len(b.desk_rows()),desks)
    for j,h in enumerate(fan.HALLS,1):
        corners=tuple(h.pose(side*h.half(d),d)[:2] for side,d in (
            (-1,0),(1,0),(1,h.depth),(-1,h.depth)))
        desks=tuple((x,y,z) for i in range(h.count) for x,y,z,_ in h.pairs(i))
        yield Classroom('D',1,j,h.xyz(0,2.99,fan.Z),h.xyz(0,*h.row(h.count//2)),
                        h.xyz(0,*h.row(h.count-1)),h.xyz(0,.72,fan.Z+1.95),
                        corners,h.count,desks,h.name)


def index(nodes):
    """Reconcile every desk, dais and tier in the actual exported model."""
    rooms=list(classrooms())
    owners={'way/'+str(v):k for k,v in plan.OWNER.items()}
    # Coordinates from the GLB use float32. Match nearest neighbours in
    # each room bank and check uniqueness and millimetre agreement.
    from scipy.spatial import cKDTree
    expected=defaultdict(list)
    actual=defaultdict(list)
    count=Counter()
    for r in rooms:
        expected[r.wing,r.floor,r.hall].extend(r.desks)
        if not r.hall:
            x,y,z=r.board
            x+=.185 if r.back[0]<x else -.185
            expected[r.wing,r.floor,'board'].append((x,y,z-1.4))
    for node in nodes:
        e=node.get('extras',{})
        wing=owners.get(e.get('parent_osm'))
        if not wing:continue
        family=e.get('family')
        n=e.get('storey')
        if family not in ('deskbank','tierpair','teachdais'):continue
        x,h,v=node['translation']
        label='board' if family=='teachdais' else e.get('theatre','')
        actual[wing,n,label].append((x,-v,h-plan.BASE))
        if label!='board':count[wing]+=e['positions']
    if not actual:return {}
    assert actual.keys()==expected.keys()
    for group,coords in expected.items():
        d,i=cKDTree(actual[group]).query(coords)
        assert max(d)<.001 and len(coords)==len(set(i))==len(actual[group]),(group,max(d))
    result={r.code:r.describe() for r in rooms}
    for k in count:
        assert count[k]==sum(q['seats'] for q in result.values() if q['wing']==k)
    return result
