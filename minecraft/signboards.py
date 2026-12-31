"""Read the original raised lettering from the GLB in each sign's own plane."""
from collections import Counter
from pathlib import Path
from functools import lru_cache
import json
from math import sin,cos

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

from landmarks import rectangles


def digit_at(first,number,u,h,size,material):
    # Single numerals are stored as triangles, not labels. These offsets
    # follow the same lettering baselines as wayfinding in teaching_rooms.
    a=first['angle']
    return dict(first,centre=np.array(first['centre'])+[u*cos(a),u*sin(a),h],
                text=str(number),size=size,material=material,spacing=1.)


def panels(node):
    e=node['extras']
    labels=json.loads(e.get('lettering','[]'))
    for j,mark in enumerate(labels):
        text=mark['text']
        if text=='综合教学楼' and mark['size']>=.30:
            # "A 座" and "D 座" have separate type sizes and finishes.
            name,wing,suffix=labels[j:j+3]
            assert wing['text'] in 'AD' and suffix['text']=='座'
            yield 'building',[name,wing,suffix]
        elif text in ('连廊','教室') and j>=3 and labels[j-1]['text']=='座':
            # The floor number shares the first letter's baseline and
            # pigment. It is in the mesh although numeric runs are untagged.
            current,dest,suffix,bay=labels[j-3:j+1]
            if current['text'] in 'ABCD' and dest['text'] in 'ABCD':
                digit=digit_at(current,e['storey'],.299,0,.386,'milk')
                yield 'link',[current,digit,dest,suffix,bay]
        elif text=='层' and j and labels[j-1]['text'] in ('A','B','C'):
            current=labels[j-1]
            lobby=current['size']>1.
            u,h,size=(.773,-.103,1.012) if lobby else (.352,0.,.419)
            digit=digit_at(current,e['storey'],u,h,size,'lampgold')
            yield 'floor',[current,digit,mark]
        elif text=='楼层索引' and e.get('parent_osm')=='way/382786880':
            grid=labels[j+1:j+15]
            assert ''.join(m['text'] for m in grid)=='ABCDABCDABCABC'
            group=[mark]
            for item in grid:
                level=round((item['centre'][2]-mark['centre'][2]+2.307-.662)/.376)+1
                number=digit_at(item,level,.163,0.,.192,'milk')
                accent=item['text']=='A' and level==e['storey']
                group.extend([dict(m,highlight=accent) for m in (item,number)])
            yield 'directory',group
        elif text=='阶梯教室' and e.get('theatre'):
            yield 'lecture',[mark]
        elif text=='阶梯教室' and j and labels[j-1]['text']=='D':
            current=labels[j-1]
            yield 'link',[current,digit_at(current,1,.409,0.,.533,'chalk'),mark]
        elif text=='出口' and e.get('parent_osm') in ('way/382786880','way/381902395'):
            yield 'exit',[mark]
        elif text=='中南大学' and e.get('theatre'):
            yield 'screen',[mark]
        elif text in ('法学院','人文学院','中南大学马克思主义学院','第二教学楼','桃花公寓C栋'):
            yield 'plaque',[mark]
        elif (mark['size']>=.64 and len(text)>1 and not text.isascii() and
              text not in ('采矿楼','综合教学楼')):
            yield 'name',[mark]


def finish(mark):
    key=mark['material']
    if key in ('light','boardlight','milk','ivory','limestone','white','chalk'):
        return 'smooth_quartz','gray_concrete'
    if key in ('lampgold','brass','gold','galgold'):return 'gold_block','gray_concrete'
    if key=='red':return 'red_concrete','smooth_quartz'
    if key=='signblue':return 'blue_concrete','smooth_quartz'
    if key in ('walnut','cocoa'):return 'dark_oak_planks','smooth_quartz'
    return 'black_concrete','smooth_quartz'


def raster(triangles,pitch):
    # The text has counters, so filling the silhouette or its convex hull
    # destroys characters such as 图. Use only the triangulated front faces.
    shape=sh.union_all(sh.polygons(triangles))
    lo=np.array(shape.bounds[:2])
    hi=np.array(shape.bounds[2:])
    nx,ny=np.maximum(1,np.ceil((hi-lo)/pitch).astype(int))
    scale=(hi-lo)/(nx,ny)
    sh.prepare(shape)
    samples=np.zeros((ny,nx),np.uint8)
    for y in (1/6,.5,5/6):
        for x in (1/6,.5,5/6):
            samples+=sh.contains_xy(shape,lo[0]+scale[0]*(np.arange(nx)+x),
                                    lo[1]+scale[1]*(np.arange(ny)[:,None]+y))
    mask=samples>=4
    for x,y,r,t in rectangles(mask):
        yield (*(lo+scale*[x,y]),*(lo+scale*[r,t]))


@lru_cache(None)
def outlines():
    return json.loads((Path(__file__).resolve().parents[1]/'campus/data/lettering.json').read_bytes())


def glyph_vertices(mark):
    # Adjacent lettering often shares a finish and may have overlapping
    # bounding rectangles. Match contour vertices, including vertical type.
    text=mark['text']
    vertical=mark['vertical']
    vertices=[]
    for path in outlines()[text]:
        xy=np.concatenate(path).astype(float)/200
        k=round(xy[:,0].mean()+(len(text)-1)*.5)-(len(text)-1)*.5
        xy[:,0]-=k
        xy[:,int(vertical)]+=(-1 if vertical else 1)*k*mark['spacing']
        vertices.extend(xy)
    return 2*mark['size']*np.array(vertices)


def separate(model,i,mark,hidden):
    # glTF and the game use east / up / south. The unrotated sign's
    # normal is +Z and its text runs along +X even at the reverse gate.
    a=mark['angle']
    x,y,z=mark['centre']
    origin=2*np.array([x,z+model.offset[i,1],-y])+[0,16,0]
    basis=np.array([[cos(a),0,-sin(a)],[0,1,0],[sin(a),0,cos(a)]])
    assert np.allclose(model.linear[i],np.eye(3))
    mesh=model.mesh_ids[i]
    j,= [k for k,p in enumerate(model.meshes[mesh]) if p.material==mark['material']]
    part=model.meshes[mesh][j]
    local=(2*model.world(i,part)+[0,16,0]-origin)@basis.T
    depth=local[:,2]
    flat=abs(depth)<.001
    inside=cKDTree(glyph_vertices(mark)).query(local[:,:2],distance_upper_bound=.001)[0]<.001
    face=(inside & flat)[part.indices].all(axis=1)
    retain=inside & (depth>=-2*mark['relief']-.001) & (depth<.001)
    cut=retain[part.indices].all(axis=1)
    if not face.any():raise ValueError((i,mark['text'],'No front faces'))
    omit=hidden.setdefault((mesh,j),np.zeros(len(part.indices),bool))
    if (omit & cut).any():raise ValueError((i,mark['text'],'Overlapping letters'))
    omit|=cut
    return origin,basis,local[part.indices[face],:2]


def write(model,indices,out):
    hidden={}
    uses=Counter(model.mesh_ids[indices])
    counts=Counter()
    with (out/'inscriptions.tsv').open('w',encoding='utf8') as f:
        def put(*fields):
            print(*(round(float(x),6) if isinstance(x,(float,np.floating)) else x for x in fields),
                  sep='\t',file=f)
        for i in indices:
            node=model.nodes[i]
            for kind,group in panels(node):
                assert uses[model.mesh_ids[i]]==1
                caption=group[0]['text'] if kind=='directory' else ''.join(mark['text'] for mark in group)
                strokes=[]
                for m,mark in enumerate(group):
                    centre,basis,tri=separate(model,i,mark,hidden)
                    if not m:origin=centre
                    tri+=((centre-origin)@basis.T)[:2]
                    pixels={'floor':18,'link':20,'screen':24,'lecture':19,'directory':13 if m else 21}.get(kind,29)
                    pigment='gold_block' if mark.get('highlight') else finish(mark)[0]
                    for bar in raster(tri,2*mark['size']/pixels):
                        strokes.append((pigment,*bar))
                boxes=np.asarray([s[1:] for s in strokes])
                lo=boxes[:,:2].min(axis=0)
                hi=boxes[:,2:].max(axis=0)
                size=2*group[0]['size']
                middle=(lo+hi)*.5
                anchor=origin+middle@basis[:2]
                w,h=hi-lo
                put('sign',node['extras']['campus'],i,kind,caption,*anchor,group[0]['angle'],
                    w,h,size,finish(group[0])[1],len(strokes))
                for color,x,y,r,t in strokes:
                    put(color,(x+r)*.5-middle[0],(y+t)*.5-middle[1],r-x,t-y)
                counts[kind]+=1
                counts['strokes']+=len(strokes)
    print('Lettering',dict(counts),flush=True)
    return hidden
