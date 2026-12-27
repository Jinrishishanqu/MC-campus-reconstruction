"""Solid window reveals and repeated structural bays for the secondary buildings.

Full-height linked sections keep an editable building at the scale of a campus.
The grammar is an estimate by type. Individual openings are not observations.
Positive local Y goes into the building, Z starts on the finished terrace.
"""
from math import sin,cos,pi
import numpy as np
from geometry import dirside,rot,ring
from fixtures import LIBRARY,place
import craft as c
import residence

H=3.26
W=3.6
DEPTH=.454


def section(l,kit):
    n,wall,mode=kit
    old=wall in ('clay','brick')
    trim='plaster' if old else 'galv' if mode in ('stair','studio') else 'tileline'
    for floor in range(n):
        z=H*floor
        sill=z+(.811 if mode!='stair' else .61)
        top=z+(2.736 if mode!='stair' else 2.965)
        pane=('resglass','dayglass','shadeglass','tinted')[(floor+len(mode))%4]
        if mode in ('open','sunroom'):
            # A real 1.3 m balcony with a return wall, drain and guard.
            l.block(0,-.495,W,1.307,z-.017,z+.154,'coping')
            l.block(0,-1.157,W,.073,z+.051,z+.188,'base')
            l.block(0,-1.001,W,.152,z+.154,z+.69,wall)
            for x in (-1.721,1.721):
                l.block(x,-.431,.151,1.403,z-.024,z+H,wall)
            for x in (-1.679,-.564,.564,1.679):
                l.block(x,-1.034,.054,.054,z+.67,z+1.27,'galv')
            for h in (.815,1.012,1.237):
                l.block(0,-1.034,W,.055,z+h,z+h+.049,'galv')
            if mode=='sunroom':
                c.sash(l,0,-.931,z+.692,W-.285,2.397,4,1,trim='aluminium',pane='tinted')
            l.block(-.97,.214,1.07,.358,z+.141,z+2.568,'resglass')
            l.block(-1.635,.171,.298,.395,z,z+H,wall)
            l.block(-.363,.177,.179,.426,z,z+H,wall)
            l.block(.697,.201,2.19,.412,z,sill,wall)
            l.block(1.596,.195,.362,.427,sill,top,wall)
            l.block(0,.188,W,.433,top,z+H,wall)
            l.block(-.986,.18,1.118,.419,z+2.55,top,wall)
            c.sash(l,.569,.183,sill,1.684,top-sill,2,2,trim=trim,pane=pane)
            for u in (-1.453,-.51):
                l.block(u,-.046,.061,.157,z+.199,z+2.587,'sash')
            l.block(-.977,-.043,.969,.15,z+1.11,z+1.244,trim)
            if mode=='open' and floor%2==0:c.condenser(l,1.161,.02,z+.209,False)
            continue
        stair=mode=='stair'
        width=1.11 if stair else 2.61 if mode=='studio' else 1.96 if old else 2.22
        # Do not fake shadows with rectangles. Four solids form each opening.
        for s in (-1,1):
            l.block(s*(W+width)/4,.232,(W-width)/2,.464,z,z+H,wall)
        l.block(0,.232,width,.464,z,sill,wall)
        l.block(0,.232,width,.464,top,z+H,wall)
        glass=.189 if not old else .222
        c.sash(l,0,glass,sill,width,top-sill,2 if stair or mode=='plain' else 3,
               1,trim=trim,pane=pane,profile=.071)
        l.block(0,glass-.046,width-.102,.093,top-.501,top-.442,trim)
        l.block(0,.017,width+.179,.368,sill-.092,sill+.009,'tile')
        l.block(0,-.137,width+.185,.083,sill-.065,sill+.018,'coping')
        if old or mode=='studio':
            l.block(0,-.033,width+.242,.17,top,top+.123,'plaster' if old else 'tile')
        if mode=='service':
            if floor%3!=1:c.condenser(l,.658,-.067,z+.099,False)
            else:
                for x in (-1.183,1.183):
                    l.block(x,-.326,.051,.532,sill+.576,sill+.632,'metal')
                l.block(0,-.566,2.478,.036,sill+.58,sill+.637,'galv')
        if stair:
            l.block(0,-.066,W,.162,z+.06,z+.253,'base')
            for x in (-.729,.729):
                l.block(x,-.073,.161,.251,z,z+H,'tile')
    if mode=='service':
        l.block(-1.51,-.078,.106,.106,0,n*H,'duct')
        for j in range(n):
            l.block(-1.51,-.088,.166,.134,.221+j*H,.264+j*H,'galv')


LIBRARY['window']=('窗墙与阳台',section)


def section_kind(m,p,a,d,k,nb,flat,wall):
    apt=m.props['style']=='shenghua-flat'
    i=int(m.props['osm'].split('/')[1])
    if d>=17 and cos(a)<-.59 and i in (476828020,476828024):return 'sunroom'
    if apt and d>22:
        if i in residence.SOLAR and (k%2 or k==nb-1):return 'plain'
        if abs(cos(a))>.45 and (cos(a)>0 or k%6 in (1,2,3)):
            return 'open'
        return 'service'
    if flat and d>18 and nb>4 and (k==nb//2 or (k==nb//4 and d>69)):return 'stair'
    if flat:
        if d>18 and k%3==2:return 'service'
        return 'plain'
    return 'studio' if wall not in ('clay','brick') else 'historic'


def exterior(m,p,n,h,wall,*,step=3.6,flat=False,elevation=0):
    from buildings import Local
    p=p.simplify(.16,preserve_topology=True)
    core=p.buffer(-DEPTH,join_style=2,mitre_limit=2)
    if core.is_empty:
        m.prism(p,0,h,'base','roof')
        return
    m.prism(core,.043,h-.212,wall)
    rim=p.buffer(.273,join_style=2,mitre_limit=2)
    m.prism(rim,h-.26,h,'ivory','roof')
    m.prism(ring(rim,.122),h-.31,h-.206,'coping')
    if flat and int(m.props['osm'].split('/')[1]) not in residence.GABLES:
        m.prism(ring(p,.224),h,h+.435,'tile')
        m.prism(ring(p.buffer(.037,join_style=2),.302),h+.434,h+.51,'coping')
    m.prism(p.buffer(.072,join_style=2),-.07,.386,'base')
    dy=(h-.246)/n
    sides=list(dirside(p))
    ident=m.props['osm']
    i=int(ident.split('/')[1])
    front=max(sides,key=lambda t:t[-1]) if sides else None
    if i in (381465644,381465645,381465648,381465652,381465678,381465654,382796820):
        front=max(sides,key=lambda t:t[3]*(1+.536*cos(t[2])))
    for edge in sides:
        x,y,a,d=edge
        l=Local(m,x,y,a)
        if d<2.58:
            l.block(d/2,.231,d+.02,.463,.167,h-.19,wall)
            continue
        # Deep corner returns permit real insets at oblique angles.
        gap=min(.176,d*.044)
        for u in (gap/2,d-gap/2):
            l.block(u,.228,gap,.47,.186,h-.23,wall)
        bays=max(1,round((d-2*gap)/step))
        span=(d-2*gap)/bays
        entry=(edge==front and d>13.7 and n>=2 and m.props['style'] not in ('red','office','dining','tiered'))
        for k in range(bays):
            u=gap+(k+.5)*span
            mode=section_kind(m,p,a,d,k,bays,flat,wall)
            if d<=15 and m.props['style']=='shenghua-flat' and bays>2 and k!=bays//2:
                l.block(u,.201,span,.528,.246,h-.18,wall)
                continue
            door=entry and k==bays//2
            adjacent=entry and i in residence.ENTRANCES and abs(k-bays//2)==1
            if adjacent:
                l.block(u,.223,span,.454,.311,dy,'tile')
                low=.858
                l.block(u,-.008,span-.36,.121,low,dy-.384,'tinted')
                l.block(u,-.094,.089,.123,low,dy-.384,'galv')
            high=n-int(door or adjacent)
            if door:
                mode='stair'
                l.block(u,.189,span,.438,dy-.415,dy,wall)
                inner=min(span-.644,2.377)
                for s in (-1,1):
                    l.block(u+s*(span+inner)*.25,.226,(span-inner)/2,.461,.329,dy-.41,wall)
                if i not in (382796820,*residence.ENTRANCES):
                    place(m.props['campus'],'vestibule',l.xyz(u,0,m.props['base_m']+elevation),a,
                          (inner/2.28,1.,dy/H),0,'fitting',parent_osm=ident,group=m.group)
                else:
                    l.block(u,.239,inner,.181,.235,dy-.392,'nightglass')
            if high:
                base=float(m.props['base_m'])+elevation+(dy if door or adjacent else 0)
                place(m.props['campus'],'window',l.xyz(u,0,base),a,(span/W,1.,dy/H),
                      (high,wall,mode),'fenestration',parent_osm=ident,group=m.group,
                      levels=high,bay_type=mode)
        if i in residence.ENTRANCES and edge==front:
            with c.part(l,'入口 · 挑檐与竖格栅') as q:
                residence.portico(Local(q.m,*l.xyz(gap+span*(bays//2+.5),0,0)[:2],a),
                                   residence.ENTRANCES[i])
        if d>10 and not flat:
            for j in range(1,n):
                l.block(d/2,-.048,d,.157,dy*j-.117,dy*j+.079,'ivory')
        if d>10 and flat:
            l.block(d/2,-.022,d,.082,h-.681,h-.613,'concrete')


def vestibule(l,k):
    """Street steps and inset double doors, one family for unmeasured entries."""
    for j in range(3):l.block(0,-1.668+.374*j,3.194,.397,-1.23,.145*(j+1),'stone')
    l.block(0,-.368,3.23,.799,-1.23,.434,'paver')
    c.door(l,0,.042,.43,2.203,2.453)
    l.block(0,-.63,3.68,1.774,2.825,3.035,'base')
    l.block(0,-.639,3.82,1.822,3.02,3.148,'tile')
    for s in (-1,1):
        l.block(1.51*s,-1.31,.116,.165,.31,2.855,'metal')
        l.block(1.59*s,-1.28,.137,1.1,-.34,.53,'stone')


LIBRARY['vestibule']=('门扇、雨棚与踏步',vestibule)
