// Verify a local sheet against the public exhibit catalogue. Decode only the
// two named map inserts used in lunan_fit.py. Other drawings are checked for
// identity only. The original files and selection output stay outside Git.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const inventory = readFileSync(new URL('drawings.csv',import.meta.url),'utf8')
    .trim().split(/\r?\n/).slice(1).map(line => line.split(','));
const keys = new Set(inventory.map(([key]) => key));
assert.equal(keys.size,inventory.length);
const names = {lnMaster:'hythxfftggt',lnPlace:'ghyjt'};
const survey = process.argv.includes('--survey');
const folder = resolve('local/tri/trade');
const pkg = resolve('local/tri/cad/node_modules/@mlightcad/libredwg-web');
const args = process.argv.slice(2).filter(k => k !== '--survey');
const selected = args.length ? args : survey ? Object.keys(names) : [...keys];
for (const key of selected) {
    assert(keys.has(key),key);
    const [,ref,format,hash] = inventory.find(([id]) => id===key);
    const data = readFileSync(resolve(folder,key+'.dwg'));
    assert.equal(data.subarray(0,6).toString('ascii'),format);
    assert.equal(createHash('sha256').update(data).digest('hex'),hash,key);
    console.info(key,ref,format,data.length);
    if (survey && names[key]) await measure(key,hash,data);
}

async function measure(key,hash,input) {
    const conf = JSON.parse(readFileSync(resolve(pkg,'package.json'),'utf8'));
    assert.equal(conf.version,'0.10.1');
    const api = await import(pathToFileURL(resolve(pkg,conf.module || conf.main)));
    const core = await api.LibreDwg.create(resolve(pkg,'wasm').replaceAll('\\','/')+'/');
    const raw = input.buffer.slice(input.byteOffset,input.byteOffset+input.byteLength);
    const doc = core.dwg_read_data(raw,api.Dwg_File_Type.DWG);
    try {
        const map = core.convert(doc);
        const name = names[key];
        const instances = map.entities.filter(e => e.type==='INSERT' && e.name===name);
        assert.equal(instances.length,1);
        const {insertionPoint:p,xScale,yScale,rotation} = instances[0];
        assert(Math.hypot(p.x,p.y)<.001 && rotation===0 && xScale===1 && yScale===1);
        const blocks = map.tables.BLOCK_RECORD.entries.filter(b => b.name===name);
        assert.equal(blocks.length,1);
        const {basePoint:base,entities} = blocks[0];
        assert.equal(Math.hypot(base.x,base.y),0);
        const symbols = [], labels = [], control = {};
        const xy = v => [v.x-44000,v.y-95000];
        for (const e of entities) {
            if (e.layer==='高程点' && e.type==='HATCH') {
                const edges = e.boundaryPaths[0]?.edges;
                if (edges?.length===1 && Math.abs(edges[0].radius-.125)<1e-5)
                    symbols.push(xy(edges[0].center));
            }
            if (e.layer==='地貌注记' && e.type==='TEXT' && /^\d+\.\d+$/.test(e.text))
                labels.push({a:xy(e.startPoint),b:xy(e.endPoint),z:e.elevation,h:Number(e.text)});
            if (e.layer==='房屋面' && e.vertices && e.vertices.length>=3)
                control[e.handle] = e.vertices.map(xy);
        }
        // Two public hall hatches have no edge records. Keep only
        // complete circular marks. A text string alone is insufficient.
        assert.equal(symbols.length,key==='lnMaster'?411:213);
        assert.equal(labels.length,key==='lnMaster'?413:212);
        console.info('symbols',symbols.length,'labels',labels.length);
        const result = JSON.stringify({key,hash,symbols,labels,control});
        writeFileSync(resolve(folder,key+'.survey.json'),result,{flag:'wx'});
    } finally {
        core.dwg_free(doc);
    }
}
