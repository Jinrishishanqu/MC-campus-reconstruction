// Verify selected local sheets. Decode only known map inserts and selected
// architectural dimensions. Neither the survey selections nor the full plans
// are part of the distributed model.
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
const dorms = process.argv.includes('--dorms');
const residences = ['lnDorm5','lnDorm8'];
const folder = resolve('local/tri/trade');
const pkg = resolve('local/tri/cad/node_modules/@mlightcad/libredwg-web');
const args = process.argv.slice(2).filter(k => !['--survey','--dorms'].includes(k));
const defaults = [...(survey ? Object.keys(names) : []), ...(dorms ? residences : [])];
const selected = args.length ? args : defaults.length ? defaults : [...keys];
for (const key of selected) {
    assert(keys.has(key),key);
    const [,ref,format,hash] = inventory.find(([id]) => id===key);
    const data = readFileSync(resolve(folder,key+'.dwg'));
    assert.equal(data.subarray(0,6).toString('ascii'),format);
    assert.equal(createHash('sha256').update(data).digest('hex'),hash,key);
    console.info(key,ref,format,data.length);
    if ((survey && names[key]) || (dorms && residences.includes(key))) await measure(key,hash,data);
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
        if (residences.includes(key)) return checkResidence(key,map.entities);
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


function checkResidence(key,entities) {
    // Model-space drawing sheets. The map inset uses metres, these grids
    // are in millimetres. The two north arrows run in opposite directions.
    const five = key === 'lnDorm5';
    const byId = new Map(entities.map(e => [e.handle,e]));
    const note = id => byId.get(id).text;
    const arrow = byId.get(five?'C79F':'954D');
    const [a,b] = arrow.vertices;
    assert.equal(note(five?'C7A0':'954E'),'北');
    assert(a.startWidth>0 && a.endWidth===0 && Math.abs(a.x-b.x)<.01);
    assert.equal(Math.sign(b.y-a.y),five?1:-1);
    // Exclude the intermediate centre line between Eight's two wings.
    const ids = five ? ['4B0',...range(0x4B3,0x4C6)] :
        ['1E',...range(0x25,0x2C),'322',...range(0x2D,0x36),'24'];
    function range(first,last) {
        return Array.from({length:last-first+1},(_,i)=>(first+i).toString(16).toUpperCase());
    }
    const axes = ids.map(id => {
        const e=byId.get(id);
        assert(e.type==='LINE' && Math.abs(e.endPoint.x-e.startPoint.x)<.01,id);
        return e.startPoint.x;
    });
    const dx = axes.slice(1).map((x,i)=>Math.round(x-axes[i]));
    assert.equal(dx.length,20);
    assert.equal(dx.indexOf(300),five?11:6);
    assert.equal(dx.filter(n=>n===(five?3800:3600)).length,19);
    const corridor = five ? ['4C9','4CA'] : ['3B','3B8'];
    const y = corridor.map(id=>byId.get(id).startPoint.y);
    assert.equal(Math.round(y[1]-y[0]),2100);
    const floors = five ? [[7,82,-174,-151],[110,188,-178,-149],[215,295,-178,-149]] :
                          [[369,442,179,205],[369,442,137,163]];
    const counts = floors.map(([x0,x1,y0,y1]) => entities.filter(e=>{
        if (e.type!=='TEXT' || e.text!=='（四人间）') return false;
        const {x,y}=e.startPoint;
        return x0*1000<x && x<x1*1000 && y0*1000<y && y<y1*1000;
    }).length);
    assert.deepEqual(counts,five?[31,31,31]:[25,26]);
    const levels = five ? {BF05:-.75,ECA3:3.2,D7F8:-.3,'1004F':-.7,ECC6:22.4,ECD5:26} :
        {'9322':-.92,'922E':3.4,A074:-.47,A094:-.6,B3D5:-.6,'9459':21.3,'946B':22.71};
    for (const [id,z] of Object.entries(levels)) assert.equal(Number(note(id)),z,id);
    if (!five) {
        const material = byId.get('34F2').patternName;
        assert.equal(note('B177'),'朱红色面砖');
        for (const id of ['26C4','2916','2918','2919','2998','2A14'])
            assert.equal(byId.get(id).patternName,material);
    }
    console.info(key,'north',Math.sign(b.y-a.y),'width',Math.round(axes.at(-1)-axes[0]),
                 'corridor',Math.round(y[1]-y[0]),'four-bed labels',counts);
}
