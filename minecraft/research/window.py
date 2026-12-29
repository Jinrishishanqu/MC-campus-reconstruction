"""Isolated Java 26.3 window experiment. Never opens a player's world."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from zipfile import ZipFile

import numpy as np

MC = Path(__file__).resolve().parents[1]
ROOT = MC.parent
sys.path.insert(0, str(MC))
from convert import classpath
from palette import color, hexrgb, lab, linear, srgb, swatches
from scene import Model

BACKGROUNDS = ['303b43', 'd7d4c8', '89adc6']  # dark room, pale wall, outdoors


def compare_glass(jar, base):
    """Compare a single layer, before lighting. Use the pane's visible side."""
    bg = linear(np.array([color(x) for x in BACKGROUNDS]))
    target = lab(base[:3] * base[3] + bg * (1 - base[3]))
    sprites = {}
    with ZipFile(jar) as z:
        for path in z.namelist():
            if path.startswith('assets/minecraft/blockstates/') and path.endswith('glass_pane.json'):
                name = Path(path).stem
                model = json.loads(z.read(f'assets/minecraft/models/block/{name}_side.json'))
                ref = model['textures']['pane']
                if isinstance(ref, dict):
                    ref = ref['sprite']
                sprites[name] = ref.removeprefix('minecraft:block/')
    colors = swatches(jar, set(sprites.values()))
    result = {}
    for name, sprite in sprites.items():
        rgb, alpha, _ = colors[sprite]
        sample = lab(rgb * alpha + bg * (1 - alpha))
        de = np.linalg.norm(target - sample, axis=1)
        result[name] = dict(alpha=alpha, rgb=rgb.tolist(), errors=de.tolist(), mean=float(de.mean()))
    return dict(sorted(result.items(), key=lambda it: it[1]['mean']))


def write_windows(path, parts, palette, matrices):
    """Single-mesh subset of scene.py's stream, for the unmodified Campus reader."""
    def label(s):
        raw = s.encode('ascii')
        out.write(struct.pack('>H', len(raw)) + raw)

    with path.open('xb') as out:
        out.write(struct.pack('>ii', 1, len(parts)))
        for p in parts:
            label(p.material)
            label(palette[p.material])
            out.write(struct.pack('>i', len(p.positions)))
            out.write(p.positions.astype('>f4').tobytes())
            out.write(struct.pack('>i', len(p.indices)))
            out.write(p.indices.astype('>i4').tobytes())
        out.write(struct.pack('>i', len(matrices)))
        for mat in matrices:
            out.write(struct.pack('>i', 0))
            label('inside')
            label('mineframe')
            out.write(mat.astype('>f8').tobytes())


def trim_boxes(parts, out):
    """This window asset stores six frame and two guard cuboids, 24 vertices each."""
    lines = []
    for key, count, block in [('steelframe', 6, 'iron_block'), ('windowrail', 2, 'polished_andesite')]:
        vertices = parts[key].positions
        if len(vertices) != count * 24:
            raise ValueError(f'Unexpected {key} topology')
        for box in vertices.reshape(count, 24, 3):
            lo, hi = box.min(axis=0), box.max(axis=0)
            if len(np.unique(box, axis=0)) != 8 or not np.all((box == lo) | (box == hi)):
                raise ValueError(f'Non-box {key}')
            # Center the 4.8 x 4.82 block frame on a five-cell opening.
            # Move trim slightly forward to clear the pane, stagger rail depth.
            x, y = 3.5 + 2*lo[0], 2.09 + 2*lo[1]
            z = .57 if key == 'steelframe' else .78
            lines.append(' '.join([block, *(f'{v:.6f}' for v in [x, y, z, *2*(hi-lo)])]))
    (out/'trim.txt').write_text('\n'.join(lines), encoding='ascii')


def prepare(src, baseline, jar, out):
    m = Model(src)
    report = json.loads((baseline/'manifest.json').read_bytes())
    if m.digest != report['source']:
        raise ValueError('The GLB does not match the conversion baseline')
    ids = m.doc['scenes'][m.doc.get('scene', 0)]['nodes']
    extras = {i: m.nodes[i]['extras'] for i in ids}
    windows = {i: m.nodes[i]['mesh'] for i, e in extras.items()
               if e.get('family') in ('mineframe', 'academicwindow', 'window')}
    mine = {i: mid for i, mid in windows.items()
            if extras[i].get('family') == 'mineframe' and extras[i].get('parent_osm') == 'way/218454589'}
    mid, count = Counter(mine.values()).most_common(1)[0]
    group = [i for i in mine if mine[i] == mid]
    parts = m.meshes[mid]
    named = {p.material: p for p in parts}
    frame = np.ptp(named['steelframe'].positions, axis=0)
    if not np.allclose(frame[:2], [2.4, 2.41], atol=.001):
        raise ValueError('This test is calibrated for the 2.40 x 2.41 m steel frame')
    if not np.allclose(np.linalg.norm(m.linear[group], axis=1), 1.):
        raise ValueError('Non-unit scale')
    trim_boxes(named, out)
    transforms = [np.column_stack((m.linear[i], m.offset[i])) for i in group]
    write_windows(out/'placed.bin', parts, report['materials'], transforms)
    # World-space points through the middle of each aperture. Keep the true
    # rotation and phase for the connectivity check before straightening A-D.
    centers = np.array([a @ np.array([0, frame[1]/2, 0, 1]) for a in transforms])
    np.savetxt(out/'centers.txt', centers, fmt='%.8f')
    # Center on grid cell (3, 2, 0), removing the azimuth and world phase.
    local = np.column_stack((np.eye(3), [1.75, -7., .25]))
    write_windows(out/'sample.bin', parts, report['materials'], [local])
    mat = next(a for a in m.materials if a['name'] == 'earthpane')['pbrMetallicRoughness']
    if 'baseColorTexture' in mat:
        raise ValueError('Recheck glass UVs and opacity')
    base = np.array(mat['baseColorFactor'])
    ranking = compare_glass(jar, base)
    blocks = {k: int(v) for k, v in (row.split() for row in
              (baseline/'blocks.tsv').read_text(encoding='utf8').splitlines()[1:])}
    used = {p.material for mesh_id in {m.nodes[i]['mesh'] for i in ids} for p in m.meshes[mesh_id]}
    result = dict(glb=m.digest, material_count=len(used),
                  mapped_types=len({report['materials'][k] for k in used}),
                  block_types=len(blocks), non_air=sum(blocks.values()),
                  counts={suffix: sum(n for key, n in blocks.items() if key.endswith(suffix))
                          for suffix in ('glass', '_pane', '_door', '_stairs', '_slab', 'iron_bars')},
                  window_nodes=len(windows), window_meshes=len(set(windows.values())),
                  sample_mesh=mid, placements=count, storeys=Counter(extras[i]['storey'] for i in group),
                  glass_metres=np.ptp(named['earthpane'].positions, axis=0).tolist(),
                  frame_metres=frame.tolist(), source_rgba_linear=base.tolist(),
                  backgrounds=BACKGROUNDS, pane_scores=ranking)
    (out/'materials.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    return next(iter(ranking))


def page(out, jar):
    data = json.loads((out/'materials.json').read_bytes())
    data['blocks'] = [line.split() for line in (out/'front.txt').read_text().splitlines()]
    data['trim'] = [line.split() for line in (out/'trim.txt').read_text().splitlines()]
    data['colors'] = {key: hexrgb(srgb(mean)) for key, (mean, _, _) in
                      swatches(jar, {'bricks', 'iron_block', 'polished_andesite', 'polished_diorite'}).items()}
    template = Path(__file__).with_name('windows.html').read_text(encoding='utf8')
    (out/'index.html').write_text(template.replace('__STUDY__', json.dumps(data)), encoding='utf8')


def run(args):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    inst = args.instance.resolve()
    cp = classpath(inst)
    best = prepare(args.glb, args.baseline, inst/(inst.name+'.jar'), out)
    jdk = args.jdk.resolve()/'bin'
    sources = [*sorted(MC.glob('*.java')), Path(__file__).with_name('WindowStudy.java').resolve()]
    subprocess.run([jdk/'javac', '-encoding', 'UTF-8', '-cp', cp, '-d', '.', *sources],
                   check=True, cwd=out)
    subprocess.run([jdk/'java', '-Xmx1G', '-cp', '.'+os.pathsep+cp, 'WindowStudy', best],
                   check=True, cwd=out)
    pack = out/'datapacks/CSU-window-study-26.3.zip'
    with ZipFile(pack) as z:
        if z.testzip() or z.read('data/csu_lab/structure/windows.nbt') != (out/'windows.nbt').read_bytes():
            raise ValueError('Bad pack')
    page(out, inst/(inst.name+'.jar'))
    print(pack, out/'index.html', sep='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--instance', type=Path, required=True)
    parser.add_argument('--jdk', type=Path, required=True)
    parser.add_argument('--glb', type=Path, default=ROOT/'output/campus/CSU.glb')
    parser.add_argument('--baseline', type=Path, default=ROOT/'output/minecraft/26.3-Natural')
    parser.add_argument('--out', type=Path, required=True)
    run(parser.parse_args())
