"""Convert the main scene to a compact instance stream. No game files needed."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'campus'))
from model import Model


# Use the function of a material before falling back to its base colour.
# No gravity blocks, ticking plants, block entities or resource-pack textures.
GROUPS = {
    'grass_block': 'lawn field bank turf matchgrass grasslight',
    'moss_block': 'lime grassdark fir1 fir2 fir4',
    'green_terracotta': 'fir0 fir3 fir5',
    'dirt': 'soil gardensoil',
    'andesite': 'talus base retainer citygrey',
    'stone_bricks': 'paver edge',
    'smooth_stone': 'path stone concrete plaza nonslip',
    'gray_concrete': 'road parking charcoal graphite dark iron netpost bchar',
    'white_concrete': 'lane markwhite white light ribs plaster ceiling roomwall sectionwall sash gallerywhite',
    'yellow_concrete': 'cycleedge lemon netyellow',
    'polished_andesite': 'gravel galv pewter metal framegrey steelframe bsteel',
    'light_gray_concrete': 'spandrel zinc arenafoil sidemesh duct',
    'polished_diorite': 'wall lintel btile',
    'quartz_bricks': 'tile',
    'smooth_quartz': 'ivory coping soffit pearl bmarble ceiltile bceiling',
    'smooth_sandstone': 'vanilla cream limestone ylstone creambrick chalk',
    'bricks': 'minebrick brick terra clay redpath sandbrick softbrick brickedge',
    'deepslate_tiles': 'roof slate roofgrey ylroof bslate darktile eavegrey oiltile',
    'prismarine_bricks': 'tealtile tealcap',
    'red_terracotta': 'red edgered capred earthshade ridgeclay',
    'red_concrete': 'running redscreen theatre seatback minevelvet',
    'cyan_terracotta': 'shade bslot busduct',
    'gray_stained_glass': 'shadeglass smoke nightglass depthglass',
    'cyan_stained_glass': 'tinted bglass resglass reflect minecurtain',
    'light_blue_stained_glass': 'glass dayglass sheetglass bpane windscreen toplight',
    'glass': 'iceglass bclear displayglass earthpane earthclear',
    'iron_block': 'inox chrome aluminium windowbar',
    'sea_lantern': 'lit boardlight striplight projectorface houselight cove bshine lamp pendant geolight minelight',
    'ochre_froglight': 'lampgold tungsten',
    'gold_block': 'gold brass oldbrass galgold',
    'oak_planks': 'wood flooring courtwood woodfloor warmoak oak teatable',
    'birch_planks': 'paleoak mapleline lightwood creamfloor linoleum',
    'spruce_planks': 'walnut bwalnut bwood bdesk deskveneer minedesk bdeck',
    'dark_oak_planks': 'bookcase booksteel minetimber',
    'bookshelf': 'geobook jacket',
    'water': 'water pool poolwater',
    'sandstone': 'sand sandbed',
    'green_concrete': 'play volbase rubbergreen tarcourt',
    'blue_concrete': 'sportsblue acrylic poolline',
    'light_blue_concrete': 'poolwall poolbottom keypaint',
    'oak_log': 'bark vinewood',
    'spruce_log': 'willowbark',
    'bamboo_block': 'bamboo bamboostem',
    'oak_leaves': 'camphor hedge hedgerow fernleaf leaf3 clipped grape',
    'birch_leaves': 'limegreen shrub youngpad bamboogreen',
    'spruce_leaves': 'laurel laurelgreen thicket yew willow streamer',
    'flowering_azalea_leaves': 'flowering plumhedge rose',
    'green_wool': 'waterleaf nelumbo fern lotus',
    'pink_wool': 'lily bloom pinkbud petal',
    'black_concrete': 'tyre ink lineblack chalkboard blackboard display',
}
BY_NAME = {k: b for b, keys in GROUPS.items() for k in keys.split()}

# Approximate sRGB swatches used for the less common decorative materials.
SWATCHES = {
    'white_concrete':'cfd5d6', 'smooth_quartz':'ede6df', 'snow_block':'f9fefe',
    'light_gray_concrete':'7d7d73', 'polished_andesite':'848683', 'smooth_stone':'9e9e9e',
    'iron_block':'dcdcdc', 'polished_diorite':'c0c0c1', 'tuff':'6d6e67',
    'gray_concrete':'36393d', 'black_concrete':'090b10','black_terracotta':'251610',
    'deepslate_tiles':'36363e','cyan_terracotta':'565b5b','gray_terracotta':'392a23',
    'brown_concrete':'603c20','brown_terracotta':'4d3324','terracotta':'986047',
    'light_gray_terracotta':'876b62', 'white_terracotta':'d1b2a1','smooth_sandstone':'e0d6aa',
    'cut_sandstone':'dacc9d','birch_planks':'c3b37b','oak_planks':'a2824e',
    'spruce_planks':'735532','dark_oak_planks':'422b14','mangrove_planks':'773632',
    'orange_terracotta':'a15325', 'orange_concrete':'e06100','yellow_concrete':'f0af15',
    'yellow_terracotta':'ba8524','yellow_wool':'f9c62b','waxed_cut_copper':'bf6b50',
    'red_concrete':'8e2121','red_terracotta':'8f3d2f','red_wool':'a12722',
    'pink_terracotta':'a14e4e', 'pink_concrete':'d5658e','pink_wool':'ed8dac',
    'magenta_terracotta':'95576c','purple_concrete':'651f9c','purpur_block':'a779a7',
    'blue_terracotta':'4a3b5b','light_blue_terracotta':'716c89','blue_concrete':'2c2e8f',
    'light_blue_concrete':'2489c7','light_blue_wool':'3aaed5','lapis_block':'204397',
    'blue_wool':'35399d','warped_planks':'2b6863','cyan_concrete':'157788',
    'dark_prismarine':'335b4b','prismarine':'63a899','prismarine_bricks':'63ab9e',
    'waxed_oxidized_cut_copper':'529979','green_concrete':'495b24','moss_block':'596e2d',
    'green_terracotta':'4c532a','lime_terracotta':'687635','lime_concrete':'5ea918',
    'green_wool':'546d1b', 'end_stone_bricks':'dbe1a2', 'bone_block':'e5e1cf',
}
RGB = np.array([list(bytes.fromhex(c)) for c in SWATCHES.values()])


def block(m):
    name = m['name']
    if name in BY_NAME:
        return BY_NAME[name]
    rgb = np.array(m['pbrMetallicRoughness'].get('baseColorFactor', [1]*3)[:3])
    dist = ((255*np.power(rgb, 1/2.2) - RGB)**2) @ [0.3, 0.5, 0.2]
    return list(SWATCHES)[np.argmin(dist)]


def write_scene(src, out, views):
    model = Model(src)
    doc = model.doc
    ids = doc['scenes'][doc.get('scene', 0)]['nodes']
    nodes = [model.nodes[i] for i in ids]
    assert not any(n['extras'].get('study') for n in nodes)
    data = json.loads(views.read_bytes())
    assert data['sha256'] == model.digest
    materials = {m['name']:block(m) for m in model.materials}
    roles = Counter(n['extras']['role'] for n in nodes)
    units = {(n['extras']['parent_osm'], n['extras']['storey']) for n in nodes
             if n['extras']['role']=='inside'}
    assert len(units) == len([u for u in data['levels'] if isinstance(u['storey'], int)])
    manifest = dict(source=model.digest, roles=roles, nodes=len(ids), floors=len(units),
                    triangles=int(model.triangles[model.mesh_ids[ids]].sum()), materials=materials)
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf8')
    colors = dict(SWATCHES, water='467bd5', stone='7e7e7e', dirt='855a40', andesite='858585',
        grass_block='79b445', oak_leaves='608736', spruce_leaves='3a7349', birch_leaves='84a34a',
        flowering_azalea_leaves='86994b', oak_log='685332', spruce_log='53391d',
        sea_lantern='c3fff5', quartz_bricks='eae6df', light_blue_stained_glass='75bcd5',
        cyan_stained_glass='3c8fa9', gray_stained_glass='4b6375', gold_block='f9d14b',
        stone_bricks='828282', bricks='a25743', glass='b9e3f4', ochre_froglight='f8e6bb',
        bookshelf='976c3e', sandstone='e0d6aa', bamboo_block='82983f', iron_bars='858588')
    (out/'colors.txt').write_text(''.join(k+' '+v+'\n' for k,v in colors.items()),encoding='ascii')
    print({k:v for k,v in manifest.items() if k != 'materials'}, flush=True)
    # Only the instance transforms repeat. Vertex and index buffers are unique.
    with (out/'scene.bin').open('wb') as f:
        def number(n):
            f.write(struct.pack('>i', n))
        def label(s):
            b = s.encode('ascii')
            f.write(struct.pack('>H', len(b)) + b)
        number(len(model.meshes))
        for mesh in model.meshes:
            number(len(mesh))
            for part in mesh:
                label(part.material)
                label(materials[part.material])
                number(len(part.positions))
                f.write(part.positions.astype('>f4').tobytes())
                number(len(part.indices))
                f.write(part.indices.astype('>i4').tobytes())
        number(len(ids))
        for i,n in zip(ids,nodes):
            e = n['extras']
            number(n['mesh'])
            role = e['role']
            if role=='ridge' and '林冠' in n['name']:
                role='canopy'
            label(role)
            label(e.get('family',''))
            f.write(np.column_stack((model.linear[i], model.offset[i])).astype('>f8').tobytes())
    with (out/'views.tsv').open('w', encoding='ascii') as f:
        for key, (_,eye,target,_) in data['street'].items():
            if not key.startswith(('MineT30','Sample')):
                print(key,*eye,*target,sep='\t',file=f)
    with (out/'routes.tsv').open('w', encoding='ascii') as f:
        for route in data['routes']:
            for _,x,y,z in route['points']:
                print(route['key'],x,y,z,sep='\t',file=f)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('--glb',type=Path,default=ROOT/'output/campus/CSU.glb')
    parser.add_argument('--views',type=Path,default=ROOT/'docs/assets/views.json')
    args=parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    write_scene(args.glb, args.out, args.views)
