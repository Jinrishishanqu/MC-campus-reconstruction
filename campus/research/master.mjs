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
    checkHalls(space.entities);
    checkEarth(space.entities);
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

// The inset has two frames. Use the main roof centre for both and rotate
// the axes before taking bounding boxes on the annex steps.
function checkHalls(entities) {
    const spec=JSON.parse(readFileSync(new URL('../data/arenas.json',import.meta.url),'utf8'));
    const ids=new Map(entities.map(e=>[e.handle,e]));
    assert.equal(ids.get('693').text,'体育馆主馆(已批已建)');
    assert.equal(ids.get('5187').text,'游泳馆(已批已建)');
    const roof=['6552','656D'].flatMap(id=>ids.get(id).vertices);
    const extent=vs=>[Math.min(...vs),Math.max(...vs)];
    const [[w,e],[s,n]]=['x','y'].map(k=>extent(roof.map(p=>p[k])));
    function compare(a,b) {
        assert.equal(a.length,b.length);
        a.forEach((v,i)=>assert(Math.abs(v-b[i])<.011,[v,b[i]]));
    }
    compare([e-w,n-s],spec.roof);
    const a=Math.PI*spec.annex_degrees/180;
    const point=p=>[p.x-(w+e)/2,p.y-(s+n)/2];
    const turn=([x,y])=>[x*Math.cos(a)+y*Math.sin(a),y*Math.cos(a)-x*Math.sin(a)];
    const front=ids.get('6445').vertices.map(point).map(turn);
    compare([front[3][0],front[2][0],front[2][1]],spec.annex_front);
    compare(ids.get('6484').vertices.map(p=>turn(point(p))[0]),spec.annex_roof);
    const segment=ids.get('6564');
    compare([...point(segment.center),segment.radius,segment.endAngle*180/Math.PI],spec.link_arc);
    const inlet=entities.filter(o=>o.layer?.includes('体育馆屋盖平面图+二层平面'));
    const steps=Array.from({length:5},()=>[]);
    const bands=[[],[]];
    for (const o of inlet) {
        if (o.type==='LWPOLYLINE' && o.layer.endsWith('$S_FLOOR')) {
            for (const p of o.vertices.map(point)) {
                if (Math.abs(p[0]+(e-w)/2)<.01) bands[0].push(p[1]);
                const [x,y]=turn(p);
                if (Math.abs(x-spec.annex_roof[0])<.01) bands[1].push(y);
            }
        }
        if (o.type!=='LINE' || !o.layer.endsWith('$STAIR')) continue;
        const v=[point(o.startPoint),point(o.endPoint)];
        const [x,y]=v[0].map((p,i)=>(p+v[1][i])*.5);
        const k=y<-60?0:x>0?1:y<0&&x>-60?2:x<-70?3:4;
        steps[k].push(...(k<3?v:v.map(turn)));
    }
    for (const [i,values] of [spec.main_folds,spec.annex_folds].entries())
        for (const value of values) assert(bands[i].some(y=>Math.abs(y-value)<.011),value);
    compare(steps.map(v=>v.length/2),[98,81,100,121,121]);
    steps.forEach((v,i)=>{
        const [[x0,x1],[y0,y1]]=[0,1].map(j=>extent(v.map(p=>p[j])));
        compare([x0,y0,x1,y1],spec.stairs[i]);
    });
    console.info('XX halls: roof edges, platform arc and five flights confirmed');
}

// Use the long south wall as a local axis. The campus-wide registration
// includes a scale correction that must not enter these metre dimensions.
function checkEarth(entities) {
    const spec=JSON.parse(readFileSync(new URL('../data/geoscience.json',import.meta.url),'utf8'));
    const ids=new Map(entities.map(e=>[e.handle,e]));
    for(const [id,name] of Object.entries({
        1284:'地信楼(已批已建)',1278:'1F',1279:'5F/1D','127A':'5F','127B':'5F',
        '47C3':'H='+spec.main.drawing_height+'m','6348':'1F','634F':'2F',
        '634E':'H='+spec.east_height+'m',6350:'H='+spec.centre_height+'m'
    })) assert.equal(label(ids.get(id).text),name);
    const wall=ids.get('147B').vertices;
    const p=wall[15], q=wall[10];
    const a=Math.atan2(q.y-p.y,q.x-p.x);
    const xy=v=>[(v.x-p.x)*Math.cos(a)+(v.y-p.y)*Math.sin(a),
                 (v.y-p.y)*Math.cos(a)-(v.x-p.x)*Math.sin(a)];
    const shape=id=>ids.get(id).vertices.map(xy);
    function bounds(points) {
        const x=points.map(t=>t[0]), y=points.map(t=>t[1]);
        return [Math.min(...x),Math.min(...y),Math.max(...x),Math.max(...y)];
    }
    function match(raw,model) {
        assert.equal(raw.length,model.length);
        raw.forEach((v,i)=>assert(Math.abs(v-model[i])<.011,[v,model[i]]));
    }
    match([p.x-44000,p.y-95000],spec.drawing.anchor);
    assert(Math.abs(a*180/Math.PI-spec.drawing.degrees)<.0001);
    match(bounds(shape('147B')),spec.south);
    match(bounds(shape('1483')),spec.lightwell);
    match(bounds(shape('121B')),spec.forecourt);
    const trace=shape('1481');
    for(const [i,x] of spec.south_profiles.entries())
        match([...trace[4*i+1],...trace[4*i+2]],[x-1.3,-1.17,x+1.3,-1.17]);
    match(bounds(shape('147C')),spec.north);
    const east=shape('147D'),west=shape('147E');
    match(bounds([...east.slice(1,5),...west.slice(1,5)]),spec.west);
    match([west[0][0],east[0][0]],spec.bridges);
    match(bounds(shape('1480')),spec.centre);
    match(shape('147F').flat(),spec.east_inner.flat());
    match(shape('1489').flat(),spec.east_outer.flat());
    for(const [i,id] of ['1478','1479','147A'].entries())
        match(bounds(shape(id)),spec.front_marks[i]);
    for(const [id,z] of Object.entries(spec.site)) {
        const mark=ids.get(id);
        assert.equal(label(mark.name),'室外标高');
        assert.equal(Number(mark.attribs[0].text.text),z);
    }
    const line=id=>[ids.get(id).startPoint,ids.get(id).endPoint].map(xy);
    const next=(key,n=1)=>(parseInt(key,16)+n).toString(16).toUpperCase();
    for (const {tag,leader,point,zero} of spec.floors) {
        assert.equal(ids.get(leader).layer,'DIM_ELEV');
        match(line(leader)[0],point);
        match(line(next(leader))[0],point);
        const h=[0,1,2,3].map(n=>label(ids.get(next(tag,n)).text)).join('');
        assert.equal(h,zero+'(±0.000)');
    }
    const garage=ids.get('14EF');
    assert.equal(label(garage.layer),'易建通地下室轮廓线');
    assert(garage.flag & 512);
    assert.equal(label(ids.get('121B').layer),'地下车库出入口');
    assert.equal(label(ids.get('12A8').text),'车库出入口');
    match(shape('14EF').flat(),spec.basement.flatMap(v=>v.slice(0,2)));
    for(const [i,v] of garage.vertices.entries())
        assert(Math.abs(v.bulge-(spec.basement[i][2]||0))<1e-6);
    match(['1492','1491','1490'].map(id=>line(id)[0][0]),spec.west_steps);
    match(shape('BEC8').flat(),spec.upper_terrace.flat());
    match(shape('BEC9').flat(),spec.lower_terrace.flat());
    for(const [key,ends] of Object.entries(spec.road))match(line(key).flat(),ends.flat());
    const turn=ids.get('1296');
    match([...xy(turn.center),turn.radius],spec.turn);
    for(const [key,[grade,length]] of Object.entries(spec.gradients)) {
        assert.equal(ids.get(key).text,'i='+grade+'%%%');
        assert.equal(ids.get(next(key)).text,'L='+length+'m');
    }
    console.info('Geoscience: ten nearby marks plus SW junction, zeroes, basement arcs and road slopes verified');
}
