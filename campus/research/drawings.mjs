// Verify selected local sheets. Decode only known map inserts and selected
// architectural dimensions. Neither the survey selections nor the full plans
// are part of the distributed model.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {checkAlumni} from './alumni.mjs';
import {checkTaohua} from './taohua.mjs';
import {master} from './master.mjs';

const inventory = readFileSync(new URL('drawings.csv',import.meta.url),'utf8')
    .trim().split(/\r?\n/).slice(1).map(line => line.split(','));
const keys = new Set(inventory.map(([key]) => key));
assert.equal(keys.size,inventory.length);
assert.equal(new Set(inventory.map(row=>row[3])).size,inventory.length,'duplicate DWG');
for (const row of inventory) {
    assert.equal(row.length,5);
    assert.match(row[0],/^[a-zA-Z][a-zA-Z0-9]*$/);
    assert.match(row[3],/^[a-f0-9]{64}$/);
}
const names = {lnMaster:'hythxfftggt',lnPlace:'ghyjt'};
const campus = process.argv.includes('--master');
const survey = process.argv.includes('--survey');
const library = process.argv.includes('--library');
const taohua = process.argv.includes('--taohua');
const alumni = process.argv.includes('--alumni');
const bFiles = [...keys].filter(k=>k.startsWith('alumni'));
const peachFiles = ['taohuaC','taohuaStructure','tcNote'];
const dorms = process.argv.includes('--dorms');
const residences = ['lnDorm5','lnDorm8'];
const folder = resolve('local/tri/trade');
const pkg = resolve('local/tri/cad/node_modules/@mlightcad/libredwg-web');
const extract = process.argv.includes('--extract');
const args = process.argv.slice(2).filter(k => !['--extract','--master','--survey','--dorms','--library','--taohua','--alumni'].includes(k));
const defaults = [...(campus ? ['xxDormSite'] : []), ...(survey ? Object.keys(names) : []),
                  ...(alumni ? bFiles : []), ...(taohua ? peachFiles : []), ...(dorms ? residences : []), ...(library ? ['ylLibrary'] : [])];
// Limit raw caches to explicitly selected local files. Do not expand the
// default inventory into a multi-gigabyte export when validating checksums.
if (extract) assert(args.length && !defaults.length,'use --extract <sheet> ...');
const selected = args.length ? args : defaults.length ? defaults : [...keys];
for (const key of selected) {
    assert(keys.has(key),key);
    const [,ref,format,hash] = inventory.find(([id]) => id===key);
    const data = readFileSync(resolve(folder,key+'.dwg'));
    assert.equal(data.subarray(0,6).toString('ascii'),format);
    assert.equal(createHash('sha256').update(data).digest('hex'),hash,key);
    console.info(key,ref,format,data.length);
    if (extract || defaults.includes(key)) await measure(key,hash,data);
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
        if (extract) {
            const types = new Set(['LINE','CIRCLE','TEXT','MTEXT','ARC','POLYLINE','LWPOLYLINE',
                'INSERT','POINT','DIMENSION','SPLINE','ELLIPSE','ATTDEF','ATTRIB','SOLID']);
            const entities = map.entities.filter(e=>types.has(e.type));
            const blocks = map.tables.BLOCK_RECORD.entries;
            assert(entities.length && blocks.length,key);
            writeFileSync(resolve(folder,key+'.json'),JSON.stringify(entities));
            writeFileSync(resolve(folder,key+'.blocks.json'),JSON.stringify(blocks));
            console.info(key,'entities',entities.length,'block records',blocks.length);
            return;
        }
        if (key==='xxDormSite') return master(map,key,hash,folder);
        if (bFiles.includes(key)) return checkAlumni(key,map);
        if (peachFiles.includes(key)) return checkTaohua(key,map);
        if (key==='ylLibrary') return checkLibrary(map.entities);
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

function checkLibrary(entities) {
    const byId = new Map(entities.map(e=>[e.handle,e]));
    const check = JSON.parse(readFileSync(new URL('../data/library.json',import.meta.url),'utf8'));
    const levels = ['17F2F','17E91','17E95','17E9D','17EA5','17EAD','17EB5','17EBD','17EC5','17EC9','17EE9','17EF0','18A90','18A97','18A9E'];
    assert.deepEqual(levels.map(id=>Number(byId.get(id).text)),[-6,4.5,9,13.2,17.4,21.6,25.8,30,34.2,
        40.8,40.8,40.8,44.4,44.4,46.3]);
    assert.deepEqual(['5F76','5F77','5F78','5F79','5F7A','5F3F'].map(id=>byId.get(id).text),
        ['屋顶平台','屋顶平台','电梯机房','电梯机房','水箱间','排烟机房']);
    // Each row is drawn as an outer rectangle, a smaller rectangle and
    // two diagonals. Only recognise the complete outer boundary once.
    for (const n of [3,4,5,6]) {
        const X=446460.94858+126150*(n-1), Y=354021.17199;
        const rows=[];
        let well=false;
        for (const e of entities) {
            if (e.type!=='LWPOLYLINE'||e.vertices.length!==4) continue;
            const xy=e.vertices.map(p=>[p.x-X,p.y-Y]);
            const x=xy.map(v=>v[0]),y=xy.map(v=>v[1]);
            if (Math.abs(x[0])>36000 || Math.abs(y[0])>25300) continue;
            const a=Math.min(...x),b=Math.min(...y),c=Math.max(...x),d=Math.max(...y);
            if (Math.abs(a+5468)<1 && Math.abs(b+5869)<1 && Math.abs(c-5500)<1 && Math.abs(d-10139)<1)
                well=true;
            if (Math.abs(c-a-600)>1 || d-b<5000 || d-b>7500) continue;
            rows.push([Math.round((a+c)/2),Math.round(b),Math.round(d)]);
        }
        assert(well,'atrium');
        rows.sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2]);
        const digest=createHash('sha256').update(JSON.stringify(rows)).digest('hex');
        assert.deepEqual([rows.length,digest],check.row_checks[n]);
        console.info('library',n,'atrium ok, stack rows',rows.length,digest.slice(0,10));
    }
}
