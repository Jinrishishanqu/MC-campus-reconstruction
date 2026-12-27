// Local, optional input for gate_fit.py. Only decode the historical frame
// of this specific public parcel exhibit. Never write the original map here.
import {readFileSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve, dirname} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const path = resolve(process.argv[2] || 'local/tri/parcel.dwg');
const input = readFileSync(path);
const hash = createHash('sha256').update(input).digest('hex');
assert.equal(hash, 'f2a47ff6b003c9452ff1723d8ecbc0c2d9625eafc9d4d109349bef449fb11f53');
const pkg = resolve(dirname(path), 'cad/node_modules/@mlightcad/libredwg-web');
const conf = JSON.parse(readFileSync(resolve(pkg, 'package.json'), 'utf8'));
assert.equal(conf.version, '0.10.1');
const {Dwg_File_Type, LibreDwg} = await import(pathToFileURL(resolve(pkg, conf.module || conf.main)));
const core = await LibreDwg.create(resolve(pkg, 'wasm').replaceAll('\\', '/') + '/');
const raw = input.buffer.slice(input.byteOffset, input.byteOffset + input.byteLength);
const doc = core.dwg_read_data(raw, Dwg_File_Type.DWG);
try {
    const blocks = core.convert(doc).tables.BLOCK_RECORD.entries;
    const title = '中南大学交叉学科大楼项目现状地形图';
    const picked = blocks.filter(b => b.entities.some(e => e.layer === '地形图' && e.text === title));
    assert.equal(picked.length, 1);
    const entities = [];
    const handles = new Set(['5D7C','5D62','5D0F','5E4A','5E68','5D98','5E05','5E13','5CB3','5E9F']);
    for (const e of picked[0].entities) {
        if (e.layer !== '地形图') continue;
        const {handle, type, vertices, endPoint, text, elevation, boundaryPaths} = e;
        if (handles.has(handle)) entities.push({handle, type, vertices});
        if (type === 'TEXT' && (text === title || text.includes('2022年09月14日') ||
                /^(?::?\d+[.]\d+|\dF)$/.test(text))) {
            entities.push({handle, type, endPoint, text, elevation});
        }
        if (type === 'HATCH') {
            const e = boundaryPaths[0]?.edges?.[0];
            if (e && Math.abs(e.radius - .125) < 1e-5)
                entities.push({handle, type, boundaryPaths:[{edges:[{radius:e.radius, center:e.center}]}]});
        }
    }
    console.info('Selected records', entities.length);
    const data = {blocks:{historical:{entities}}};
    writeFileSync(path.replace(/\.dwg$/i, '.selection.json'), JSON.stringify(data), {flag:'wx'});
} finally {
    core.dwg_free(doc);
}
