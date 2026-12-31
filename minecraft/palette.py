"""Match campus materials against measured colours in a local 26.3 client.

Only aggregate values leave memory. No game sprites are exported.
"""
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
from PIL import Image

# Tint multipliers, not final surface colours. Calibrated for the neutral
# grey top texture and for still water over a shallow andesite bed.
TINT = {'grass_color':'#adc88e', 'foliage_color':'#90b27d', 'water_color':'#568891'}
SKY = '#91aed3'

# Fixed families protect function (e.g. glass, lighting), the readability
# of key facades and recurring architectural details. Grey glass for shaded
# openings, lighter neutral glazing in daylight, cool glass only as an accent.
FIXED = {
    'grass_block': 'lawn field bank turf matchgrass grasslight lime fir2 fir3 fir4',
    'moss_block': 'grassdark fir0 fir1',
    'pale_moss_block': 'fir5',
    'dirt': 'soil gardensoil',
    'andesite': 'talus base retainer citygrey',
    'stone_bricks': 'paver edge',
    'smooth_stone': 'path stone plaza nonslip zinc arenafoil sidemesh',
    'polished_tuff': 'road parking slate roofgrey ylroof eavegrey',
    'gray_concrete': 'charcoal graphite dark iron netpost bchar frameblack ink denim',
    'white_concrete': 'lane markwhite white light ribs plaster roomwall sectionwall sash gallerywhite',
    'yellow_terracotta': 'cycleedge lemon netyellow ochre',
    'polished_diorite': 'lintel btile concrete',
    'quartz_bricks': 'tile',
    'bone_block': 'wall creambrick chalk',
    'smooth_quartz': 'ivory coping soffit pearl bmarble ceiltile bceiling ylstone',
    'bricks': 'minebrick brick terra clay sandbrick softbrick brickedge',
    'polished_andesite': 'gravel galv pewter metal framegrey steelframe bsteel roof',
    'polished_basalt': 'bslate darktile oiltile',
    'dark_prismarine': 'tealtile tealcap sportsblue',
    'prismarine': 'cobalt',
    'terracotta': 'redpath edgered capred ridgeclay running minetile',
    'red_terracotta': 'red redscreen theatre seatback minevelvet earthshade earthred',
    'cyan_terracotta': 'bslot busduct acrylic tarcourt jacket blueband',
    'gray_stained_glass': 'glass shadeglass smoke nightglass depthglass',
    'cyan_stained_glass': 'tinted bglass reflect toplight',
    'light_gray_stained_glass': 'resglass dayglass sheetglass bpane windscreen minecurtain',
    'glass': 'iceglass bclear displayglass earthpane earthclear',
    'iron_block': 'inox chrome aluminium windowbar',
    'sea_lantern': 'lit boardlight striplight projectorface houselight cove bshine lamp pendant geolight minelight',
    'ochre_froglight': 'lampgold tungsten',
    'oak_planks': 'courtwood warmoak oak teatable',
    'waxed_exposed_copper': 'brass oldbrass gold galgold',
    'birch_planks': 'paleoak mapleline laminate',
    'pale_oak_planks': 'flooring creamfloor linoleum',
    'spruce_planks': 'walnut bwalnut bwood bdesk deskveneer minedesk bdeck minetimber wood',
    'dark_oak_planks': 'bookcase booksteel',
    'bookshelf': 'geobook',
    'water': 'water pool poolwater',
    'smooth_sandstone': 'sand sandbed cream vanilla limestone',
    'warped_planks': 'poolline chalkboard blackboard',
    'light_gray_concrete': 'keypaint',
    'clay': 'spandrel duct shade poolwall poolbottom',
    'oak_log': 'bark vinewood',
    'spruce_log': 'willowbark',
    'bamboo_block': 'bamboo bamboostem',
    'oak_leaves': 'camphor hedge hedgerow fernleaf leaf3 clipped grape',
    'birch_leaves': 'limegreen shrub youngpad bamboogreen',
    'spruce_leaves': 'laurel laurelgreen thicket yew willow streamer',
    'flowering_azalea_leaves': 'flowering plumhedge rose',
    'green_terracotta': 'play volbase rubbergreen waterleaf nelumbo fern lotus',
    'pink_terracotta': 'lily bloom pinkbud petal',
    'black_concrete': 'tyre lineblack display',
}
LOCK = {k:b for b,keys in FIXED.items() for k in keys.split()}
LOCK.update(steelrod='waxed_exposed_copper', spheremetal='gold_block',
            booksteel='polished_andesite', mineral='stone', minedesk='birch_planks',
            minegranite='polished_diorite', steelframe='iron_block',
            minetile='bricks', capred='bricks', ridgeclay='bricks',
            oiltile='deepslate_tiles', darktile='deepslate_tiles',
            acwhite='smooth_quartz', windowrail='polished_andesite',
            resglass='gray_stained_glass', earthpane='gray_stained_glass',
            creambrick='quartz_bricks')

# Restrict the search by use. For instance a blackboard and a green roof
# can be close in colour but horizontal board seams don't belong on glass.
MASONRY = """white_concrete polished_diorite smooth_quartz quartz_bricks calcite bone_block
white_terracotta light_gray_terracotta clay smooth_stone polished_andesite stone
light_gray_concrete gray_concrete polished_basalt polished_tuff tuff_bricks tuff
deepslate_tiles polished_deepslate cyan_terracotta pale_moss_block smooth_sandstone
smooth_red_sandstone terracotta bricks mud_bricks packed_mud red_terracotta""".split()
WOOD = [k+'_planks' for k in 'pale_oak oak spruce dark_oak birch jungle mangrove cherry acacia'.split()]
TEXTILE = [c+'_'+k for c in 'red orange yellow green blue cyan light_blue pink purple brown gray white black'.split()
           for k in ('wool','terracotta','concrete')]
DECOR = MASONRY+WOOD+TEXTILE+['dark_prismarine','waxed_weathered_cut_copper',
                              'waxed_oxidized_cut_copper','waxed_cut_copper','iron_block']
SLABS = ['oak_slab','spruce_slab','birch_slab','pale_oak_slab','dark_oak_slab','smooth_quartz_slab']

# Representative face. For axis-aligned logs use the side, for a lawn the top.
SPRITE = {'smooth_quartz':'quartz_block_side','smooth_sandstone':'sandstone_top',
          'smooth_red_sandstone':'red_sandstone_top','snow_block':'snow',
          'polished_basalt':'polished_basalt_side','bone_block':'bone_block_side',
          'ochre_froglight':'ochre_froglight_side','water':'water_still','grass_block':'grass_block_top',
          'bamboo_block':'bamboo_block','smooth_quartz_slab':'quartz_block_side'}
for wood in SLABS[:-1]:
    SPRITE[wood]=wood.removesuffix('slab')+'planks'
for name,full in {'stone_brick':'stone_bricks','brick':'bricks','deepslate_tile':'deepslate_tiles',
                  'dark_prismarine':'dark_prismarine','polished_tuff':'polished_tuff',
                  'polished_diorite':'polished_diorite','polished_andesite':'polished_andesite',
                  'smooth_quartz':'smooth_quartz','stone':'stone','andesite':'andesite',
                  'smooth_stone':'smooth_stone',
                  'oak':'oak_planks','spruce':'spruce_planks','dark_oak':'dark_oak_planks','jungle':'jungle_planks',
                  'birch':'birch_planks','pale_oak':'pale_oak_planks',
                  'warped':'warped_planks','mangrove':'mangrove_planks'}.items():
    for suffix in ('stairs','slab'):
        if name=='smooth_stone' and suffix=='stairs':
            continue
        SPRITE[name+'_'+suffix]=SPRITE.get(full,full)
for b in ['glass','gray_stained_glass','light_gray_stained_glass']:
    SPRITE[b+'_pane']=b
SPRITE['oak_door']='oak_door_bottom'


def linear(c):
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)


def srgb(c):
    return np.where(c<=.0031308,12.92*c,1.055*np.maximum(c,0)**(1/2.4)-.055)


def lab(rgb):
    """Linear sRGB to Oklab, D65. Last axis always holds the 3 channels."""
    lms = rgb @ np.array([[.4122214708,.5363325363,.0514459929],
                          [.2119034982,.6806995451,.1073969566],
                          [.0883024619,.2817188376,.6299787005]]).T
    return np.cbrt(lms) @ np.array([[.2104542553,.7936177850,-.0040720468],
                                    [1.9779984951,-2.4285922050,.4505937099],
                                    [.0259040371,.7827717662,-.8086757660]]).T


def hexrgb(c):
    return bytes(np.clip(np.rint(c*255),0,255).astype('uint8')).hex()


def color(s):
    return np.array(list(bytes.fromhex(s.lstrip('#'))))/255.


def pixels(raw):
    with Image.open(BytesIO(raw)) as img:
        return np.asarray(img.convert('RGBA'),dtype=np.float32)/255.


def tints():
    return {'grass_block':TINT['grass_color'],'water':TINT['water_color'],
            'oak_leaves':TINT['foliage_color'],'birch_leaves':'80a755','spruce_leaves':'619961'}


def sprite_id(name):
    return SPRITE.get(name,name.removeprefix('waxed_'))


def swatches(jar, names, original=False):
    """Compute a linear-light mean, opacity and luminance spread for each candidate."""
    with ZipFile(jar) as z:
        def sprite(path):
            return pixels(z.read('assets/minecraft/textures/'+path+'.png'))
        factors={k:color(v) for k,v in tints().items()}
        if original:
            for key,block in (('grass','grass_block'),('foliage','oak_leaves')):
                factors[block]=sprite('colormap/'+key)[191,127,:3]
            factors['water']=color('3f76e4')
        results={}
        for name in sorted(names):
            path=sprite_id(name)
            tex=sprite('block/'+path).reshape(-1,4)
            rgb=linear(tex[:,:3]*factors.get(name,1.))
            mean=np.average(rgb,axis=0,weights=tex[:,3])
            luma=rgb @ [.2126,.7152,.0722]
            std=np.sqrt(np.average((luma-mean@[.2126,.7152,.0722])**2,weights=tex[:,3]))
            results[name]=(mean,float(tex[:,3].mean()),float(std))
        return results


def material_color(model, m, cache):
    p=m['pbrMetallicRoughness']
    factor=np.array(p.get('baseColorFactor',[1,1,1])[:3])
    if 'baseColorTexture' not in p:
        return factor
    doc=model.doc
    k=doc['textures'][p['baseColorTexture']['index']]['source']
    if k not in cache:
        v=doc['bufferViews'][doc['images'][k]['bufferView']]
        start=v.get('byteOffset',0)
        tex=pixels(bytes(model.data[start:start+v['byteLength']])).reshape(-1,4)
        cache[k]=np.average(linear(tex[:,:3]),axis=0,weights=tex[:,3])
    return factor*cache[k]


def category(name):
    if any(w in name for w in ['brick','wall','plaster','panel','stone','grout','cement','tile','marble','granite','base','joint']):
        return 'masonry',MASONRY
    if any(w in name for w in ['oak','wood','timber','walnut','desk','veneer','lectern','laminate']):
        return 'wood',WOOD
    if any(w in name for w in ['chair','seat','fabric','velvet','carpet','cushion']):
        return 'textile',TEXTILE
    return 'detail',DECOR


def target(rgb):
    # Compress chroma more strongly for already colourful surfaces. Keep
    # lightness and hue, so near-neutrals don't acquire a competing cast.
    t=lab(rgb)
    c=np.linalg.norm(t[1:])
    t[1:]*=.88/(1+1.9*c)
    return t


def assign(model, jar, out):
    names=set(DECOR+SLABS+list(FIXED)+['iron_bars','stone','gray_stained_glass','oak_door'])
    names.update(LOCK.values())
    names.update(k for k in SPRITE if k.endswith(('_pane','_stairs','_slab')))
    names.update(wood+'_trapdoor' for wood in ('mangrove','pale_oak','warped'))
    sw=swatches(jar,names)
    cache,blocks,report={},{},{}
    values={k:lab(v[0]) for k,v in sw.items()}
    for m in model.materials:
        key=m['name']
        rgb=material_color(model,m,cache)
        t=target(rgb)
        if key in LOCK:
            role,b='fixed',LOCK[key]
        else:
            role,allowed=category(key)
            v=np.array([values[k] for k in allowed])
            err=np.sum(((v-t)*[1.,1.32,1.32])**2,axis=1)
            excess=np.maximum(0,np.linalg.norm(v[:,1:],axis=1)-np.linalg.norm(t[1:])-.008)
            rough=np.array([sw[k][2] for k in allowed])
            b=allowed[np.argmin(err+1.8*excess**2+.016*rough**2)]
        blocks[key]=b
        report[key]={'source':hexrgb(srgb(rgb)), 'match':hexrgb(srgb(sw[b][0])),
                     'block':b,'rule':role,'source_texture':'baseColorTexture' in m['pbrMetallicRoughness']}
    (out/'materials.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    colors(out,sw)
    return blocks


def colors(out,sw):
    # Face names only. The preview samples the installed client's resource
    # stream in memory. No tile images accompany the scene or the save.
    lines=[]
    tint=tints()
    for b,(rgb,opacity,_) in sw.items():
        transparent=b.endswith(('glass','_pane')) or b=='water'
        factor=tint.get(b,'ffffff').lstrip('#')
        lines.append(f'{b} {hexrgb(srgb(rgb))} {opacity if transparent else 1.:.4f} {sprite_id(b)} {factor}\n')
    (out/'colors.txt').write_text(''.join(lines),encoding='ascii')
