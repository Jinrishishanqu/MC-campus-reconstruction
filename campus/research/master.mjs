// The tender contains a full Xiaoxiang background AND a local dorm project.
// Use the named model space. Paper-space analysis sheets use other frames.
import assert from 'node:assert/strict';
import {existsSync,readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';

const big5=new TextDecoder('big5');
function label(s) {
    return s.replace(/\\M\+2([0-9a-f]{4})/gi,(_,hex)=>big5.decode(Buffer.from(hex,'hex')));
}

const ties='13BF 8943 7426 390 4576 4CF1 4CF3 4CF5 4CF9 4CFF 4D01 4D15 3B61 3B63 3B65 5020 6552 656D 6445'.split(' ');
const xy=pt=>[pt.x-44000,pt.y-95000];

export function master(map,key,hash,folder) {
    const entries=map.tables.BLOCK_RECORD.entries;
    const base=entries.find(b=>label(b.name)==='室外标高');
    const pin=base.entities.find(e=>e.type==='SOLID');
    for (const a of [base.basePoint,pin.corner3,pin.corner4])
        assert.equal(Math.hypot(a.x,a.y),0);
    const space=entries.find(b=>b.name==='*Model_Space');
    assert(space.entities.some(e=>e.text==='中南大学新校区总平面图 1:3000'));
    const control={}, grades=[], symbols=[], labels=[], avenues=[], retained=[];
    for (const e of space.entities) {
        if (ties.includes(e.handle)) control[e.handle]=e.vertices.map(xy);
        if (e.type==='INSERT') {
            const layer=label(e.layer);
            const a=xy(e.insertionPoint);
            if (label(e.name)==='室外标高') {
                assert.equal(e.attribs.length,1);
                const field=e.attribs[0];
                assert.equal(field.tag,'标高');
                assert.equal(field.ownerBlockRecordSoftId,e.handle);
                assert(Math.abs(e.xScale-10)<.001 && Math.abs(e.rotation)<.001);
                assert(/^\d{2}\.\d{1,2}(\(\d{2}\.\d{2}\))?$/.test(field.text.text));
                grades.push({id:e.handle,a,reading:field.text.text,layer});
            }
            if (layer==='绿化-行道树' && Math.max(Math.abs(a[0]),Math.abs(a[1]))<1800)
                avenues.push(a);
            if (layer==='绿化-保留树') retained.push(a);
        }
        if (e.layer==='高程点' && e.type==='HATCH') {
            const edges=e.boundaryPaths[0]?.edges;
            if (edges?.length===1 && Math.abs(edges[0].radius-.125)<1.e-5)
                symbols.push(xy(edges[0].center));
        }
        if (e.layer==='地貌注记' && e.type==='TEXT' && /^\d+\.\d+$/.test(e.text))
            labels.push({a:xy(e.endPoint),z:e.elevation,h:Number(e.text)});
    }
    const unambiguous=grades.filter(row=>!row.reading.includes('('));
    assert.deepEqual([Object.keys(control).length,grades.length,unambiguous.length,labels.length],
        [ties.length,332,315,1014]);
    assert.equal(retained.length,239);
    assert.equal(symbols.length,1030);
    console.info('XX',grades.length,'annotations,',symbols.length,'local spot symbols,',
        labels.length,'plain labels,',avenues.length,'tree inserts in overview');
    const data={key,hash,control,grades,symbols,labels,avenues,retained};
    const file=resolve(folder,key+'.survey.json');
    const result=JSON.stringify(data);
    if (existsSync(file)) assert(readFileSync(file,'utf8')===result,'existing survey differs');
    else writeFileSync(file,result,{flag:'wx'});
}
