"""Compile the measured campus openings to rotated GDPC blueprints, offline."""
from collections import Counter
from functools import lru_cache
import json
from math import atan2, floor, pi
from pathlib import Path
import struct
import sys

import numpy as np

# An isolated --target install can coexist with the Blender and vision environments.
sys.path.append(str(Path(__file__).resolve().parents[1]/'build/mc-gdpc'))
from gdpc import Block, Transform, geometry

FRONT = ((0, 1), (-1, 0), (0, -1), (1, 0))
SEATS = {'minechair': 'dark_oak', 'seat407': 'spruce', 'seat403': 'oak',
         'bowchair': 'spruce', 'alumnichair': 'dark_oak', 'geoseat': 'oak'}
PANES = {'dayglass', 'shadeglass', 'tinted', 'resglass', 'earthpane', 'iceglass'}


class Blueprint:
    """Implement GDPC's global placement sink. Retain runs instead of sending HTTP."""
    def __init__(self, rotation):
        self.transform = Transform(rotation=rotation)
        self.runs = []

    def placeBlockGlobal(self, positions, block, replace=None):
        if replace is not None or block.data:
            raise ValueError('Unsupported block entity or conditional placement')
        start = tuple(positions.begin)
        end = tuple(positions.end - 1)
        self.runs.append((self.op, start, end, block.id, block.states))

    def box(self, op, a, b, name, **states):
        self.op = op
        geometry.placeCuboid(self, a, b, Block(name, states))

    def column(self, op, x, y, top, z, name, **states):
        self.box(op, (x,y,z), (x,top,z), name, **states)


def template(key):
    family, rotation, *args = key
    t = Blueprint(rotation)
    if family == 'return_stair':
        from teaching import stair
        stair(t,*args)
    elif family in ('chalk','screen','chart'):
        from teaching import board
        board(t,family,*args)
    elif family == 'chair':
        t.column('chair', 0,0,0,0, args[0]+'_stairs', facing=args[1])
    elif family == 'desk':
        width,surface,seat,*back=args
        t.box('desktop',(0,1,0),(width-1,1,0),surface+'_slab')
        for x in (0,width-1):
            t.column('leg',x,0,0,0,'iron_bars')
            t.column('chair',x,0,0,1,seat+'_stairs',facing='south')
            if back:t.column('back',x,1,1,1,back[0]+'_trapdoor',facing='north',open='true')
    elif family == 'passage':
        # An open real leaf at player height, transom and frame at drawing
        # height. Only reclaim the aperture and the two adjacent cells.
        leaves,entrance,campus = args
        if campus=='XX':
            t.box('floor',(0,-1,-1),(leaves-1,-1,1),'polished_diorite')
        t.box('clear',(0,0,-1),(leaves-1,1,1),'air')
        for x in range(leaves):
            for y,half in enumerate(('lower','upper')):
                t.column('door',x,y,y,0,'oak_door',facing='north',half=half,
                         hinge='left' if x==0 else 'right',open='true')
        t.box('head',(0,2,0),(leaves-1,2,0),'iron_block' if entrance else 'spruce_planks')
        t.box('head',(0,3,0),(leaves-1,3,0),'light_gray_stained_glass')
    elif family == 'door':
        # +Z faces the street. Real doors take the lower two cells, with a transom above.
        top, foyer = args
        t.box('floor', (-1,-1,-1),(2,-1,1),'stone_bricks')
        t.box('clear', (0,0,-1),(1,2,1),'air')
        for x,hinge in [(0,'left'),(1,'right')]:
            for y,half in enumerate(('lower','upper')):
                t.column('door',x,y,y,0,'oak_door',facing='north',half=half,hinge=hinge,open='true')
        for x in (-1,2):
            t.column('jamb',x,0,top,0,'polished_andesite')
        t.box('head',(0,2,0),(1,2,0),'smooth_quartz')
        if top>2:
            t.box('pane',(0,3,0),(1,top,0),'light_gray_stained_glass_pane')
        if not foyer:t.box('tread',(-1,-1,2),(2,-1,2),'stone_brick_stairs',facing='north')
    else:
        h, offsets, pane, wall, stone, cornice = args
        w = len(offsets)
        # Treads in plan, never a corner-only pane connection. Split turns at a
        # solid mullion where a shallow facade can be snapped across a whole bay.
        columns = [(x,z) for x,z in enumerate(offsets)]
        for x in range(1,w):
            if offsets[x-1] != offsets[x]:
                columns.append((x,offsets[x-1]))
        for x,z in [(-1,offsets[0]), (w,offsets[-1])]:
            t.column('jamb',x,-1,h,z,wall)
        for x,z in columns:
            t.column('pane',x,0,h-1,z,pane)
            t.column('sill',x,-1,-1,z,stone+'_stairs',facing='north',half='top')
            t.column('head',x,h,h,z,wall)
            if cornice:
                t.column('lip',x,h,h,z+1,stone+'_slab',type='bottom')
    return t.runs


def axes(matrix):
    dx, dz = matrix[0,0], matrix[2,0]
    r = round(atan2(dz,dx)*2/pi)%4
    nx,nz = FRONT[r]
    return r,np.array([nz,0,-nx]),np.array([nx,0,nz])


def nearest(x):
    return floor(x+.5)


def south_hall(model,i):
    """The fitted ramp, six open pairs and the bridge now share one landing."""
    import teaching
    a,b=model.bounds[i]
    for x,y,z in teaching.fan.south_doors():
        top=z+teaching.plan.BASE
        if not (a[0]<x<b[0] and a[2]<-y<b[2] and abs(a[1]-top)<.01):
            raise ValueError('Check the model of the south lobby')
        yield nearest(2*x)-1,nearest(teaching.level(z)),floor(-2*y)


def write_blueprints(model, indices, palette, out):
    templates, records = {}, []
    counts, bypass = Counter(), Counter()
    replaced = set()

    @lru_cache(None)
    def boxes(mesh):
        result = []
        for part in model.meshes[mesh]:
            if part.material not in PANES:
                continue
            # The compiler exports the sheet of each storey as a separate cuboid.
            if len(part.positions)%24:
                return ()
            for box in part.positions.reshape(-1,24,3):
                lo,hi = box.min(axis=0),box.max(axis=0)
                if not np.all((box == lo) | (box == hi)) or hi[2]-lo[2]>.06:
                    return ()
                result.append((lo,hi,part.material))
        return sorted(result, key=lambda b: b[0][1])

    def add(key, position, level):
        template_id = templates.setdefault(key,len(templates))
        records.append((template_id, *position, level, e['campus'], e.get('parent_osm','-')))
        counts[key[0]] += 1

    for i in indices:
        n = model.nodes[i]
        e,mesh = n['extras'],n['mesh']
        family = e.get('family')
        if family=='south_gate':
            for xyz in south_hall(model,i):
                add(('door',0,5,True),xyz,1)
            replaced.add(i)
            continue
        if family not in ('window','mineframe','academicwindow','vestibule','minepair','deskbank',
                          'tierpair','teachdais') and family not in SEATS:
            continue
        if e.get('bay_type') in ('loggia','open','sunroom'):
            bypass[e['bay_type']] += 1
            continue
        m = 2*model.linear[i]
        p = 2*model.offset[i] + [0,16,0]
        r,tangent,normal = axes(m)
        storey = e.get('storey',0)
        if family=='teachdais':
            parts={q.material:q for q in model.parts(i)}
            style='chart' if 'cadet' in parts else 'screen' if 'milk' in parts else 'chalk'
            narrow=np.ptp(parts['base'].positions[:,0])<4.4
            # The anchor lies between the two central columns.
            u,v=np.floor((p+.81*normal+.5*tangent)[[0,2]]).astype(int)
            add((style,r,narrow),(u,nearest(p[1]),v),storey)
            replaced.add(i)
            continue
        if family=='tierpair':
            # Turn each pair, not the whole arc. Two cells keep the inner
            # and outer radii from sharing the same staircase or chair.
            materials={q.material for q in model.parts(i)}
            wood='oak' if 'seatback' in materials else 'birch'
            seat='mangrove' if 'seatback' in materials else 'warped'
            pos=p+m@[0,0,-.335]
            u,v=np.floor((pos-.5*tangent)[[0,2]]).astype(int)
            add(('desk',r,2,wood,seat,seat),(u,nearest(p[1]),v),storey)
            replaced.add(i)
            continue
        if family in ('deskbank','minepair'):
            styles = {'vintagedesk': ('oak','oak'), 'pearl': ('smooth_quartz','birch'),
                      'conference': ('spruce','dark_oak'), 'lectern': ('spruce','spruce'),
                      'minedesk': ('birch','spruce'), 'walnut': ('dark_oak','dark_oak')}
            parts = {part.material: part for part in model.meshes[mesh]}
            material = next((k for k in styles if k in parts),None)
            if material is None:
                continue
            # Keep the measured table axes and fit each end separately to avoid row drift.
            radius = np.ptp(parts[material].positions[:,0]) * (m[:,0]@tangent) * .5
            pos = p+m@[0,0,-.16 if family=='deskbank' else 0]
            start = nearest(pos@tangent-radius)
            width = max(2,nearest(pos@tangent+radius)-start)
            xyz = np.floor((start+.5)*tangent + (pos@normal)*normal).astype(int)
            finish=styles[material]
            if e.get('parent_osm') in ('way/382786880','way/382796822','way/382796818'):
                finish={'lectern':('spruce','mangrove','mangrove'),
                        'pearl':('smooth_quartz','pale_oak','pale_oak'),
                        'conference':('spruce','warped','warped')}[material]
            add(('desk',r,width,*finish),(xyz[0],nearest(pos[1]),xyz[2]),storey)
            replaced.add(i)
            continue
        if family in SEATS:
            # Only replace single, floor-local chairs, not tables or linked seating.
            a,b = model.bounds[i]
            if np.max((b-a)[[0,2]])>1.22 or abs(a[1]-model.offset[i,1])>.12 or b[1]-a[1]>1.2:
                continue
            high = np.vstack([part.positions for part in model.meshes[mesh]])
            back = high[high[:,1] > high[:,1].max()-.12,2].mean()
            add(('chair',r,SEATS[family],'south' if back>=0 else 'north'),
                (floor(p[0]),nearest(p[1]),floor(p[2])),storey)
            replaced.add(i)
            continue
        if family == 'vestibule':
            pos = p+m@[0,.43,-.042]
            xy = np.floor(pos-.5*tangent).astype(int)
            add(('door',r,max(3,nearest(2.40*m[1,1])-1),False),(xy[0],nearest(pos[1]),xy[2]),1)
            continue
        panels = boxes(mesh)
        if not panels or len(panels)!=e.get('levels',1):
            bypass[family] += 1
            continue
        generic = family=='window'
        mode = e.get('bay_type','')
        wall = palette[model.meshes[mesh][0].material] if generic else (
            'bricks' if family=='mineframe' else 'smooth_quartz')
        stone = 'polished_diorite' if family=='mineframe' else (
            'polished_andesite' if mode=='service' else 'smooth_quartz')
        for j,(lo,hi,mat) in enumerate(panels):
            pos = p + m@((hi+lo)/2)
            span = m[:,0] @ tangent
            width = max(2,nearest((hi[0]-lo[0])*span))
            height = max(2,nearest((hi[1]-lo[1])*m[1,1]))
            anchor = np.floor(pos-(width-1)*.5*tangent).astype(int)
            y = nearest(pos[1]-height*.5)
            slope = (m[:,0] @ normal)/span
            if abs(slope)*(width-1)<=1.4:
                offsets = (0,)*width
            else:
                offsets = tuple(nearest((x-(width-1)*.5)*slope) for x in range(width))
            # Keep a facade consistent even where the GLB cycles a different tint per floor.
            pane = ('gray_stained_glass_pane' if family=='mineframe' or mode in ('service','historic')
                    else 'glass_pane' if family=='academicwindow' else 'light_gray_stained_glass_pane')
            lip = family=='mineframe' or mode in ('studio','historic')
            add((family,r,height,offsets,pane,wall,stone,lip),
                (anchor[0],y,anchor[2]), storey if not generic else j+1)
        replaced.add(i)

    # Reserve doorways before any desk or seat is fitted. Keep this order
    # deterministic when templates are reused across several storeys.
    from access import entrances
    access=[]
    for owner,level,xyz,r,leaves,tag in entrances(model,indices,out):
        site='XX' if tag.startswith(('ClassDoor','LobbyDoor')) else 'YL'
        key=('passage',r,leaves,tag=='MinePortal' or tag.startswith('LobbyDoor'),site)
        access.append((templates.setdefault(key,len(templates)),*xyz,level,site,owner))
    counts['passage']=len(access)
    import teaching
    for kind,n,xyz,first,second in teaching.flights():
        key=('return_stair',0,first,second,n==len(teaching.plan.FLOORS[kind])-2)
        owner=f'way/{teaching.plan.OWNER[kind]}'
        access.append((templates.setdefault(key,len(templates)),*xyz,n,'XX',owner))
        counts['return_stair']+=1
    records=access+records
    with (out/'fittings.bin').open('xb') as f:
        def label(text):
            raw = text.encode('ascii')
            f.write(struct.pack('>H',len(raw))+raw)

        f.write(struct.pack('>ii',1,len(templates)))
        for key in templates:
            label(key[0])
            runs = template(key)
            f.write(struct.pack('>ii',key[1],len(runs)))
            for op,a,b,block,props in runs:
                label(op)
                f.write(struct.pack('>6i',*a,*b))
                label(block)
                label(','.join(f'{k}={v}' for k,v in sorted(props.items())))
        f.write(struct.pack('>i',len(records)))
        for tpl,x,y,z,level,site,owner in records:
            f.write(struct.pack('>5i',tpl,x,y,z,level))
            label(site)
            label(owner)
    meta = dict(templates=len(templates),instances=counts,retained=bypass,
                campuses=Counter(rec[-2] for rec in records))
    print('GDPC',meta,flush=True)
    (out/'fittings.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
    return replaced
