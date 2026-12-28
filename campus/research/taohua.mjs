// Two sheets use different drawing origins. Work in local millimetres.
// Do not count the duplicated pre-repair plan or the enlarged detail.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';

const plan = JSON.parse(readFileSync(new URL('../data/taohua.json',import.meta.url),'utf8'));
const close = (v,w,t=.1) => assert(Math.abs(v-w)<t,v+' vs '+w);

export function checkTaohua(key,map) {
    const {entities}=map;
    if (key==='tcNote') return checkBackground(map);
    const byId = new Map(entities.map(e=>[e.handle,e]));
    const txt = id=>byId.get(id).text.trim();
    if (key==='taohuaStructure') {
        assert.match(txt('2DAE'),/鉴定报告实测/);
        assert.equal(Number(txt('2BBF')),plan.assessment_height);
        assert.equal(Number(txt('2B93')),plan.year);
        assert.equal(parseFloat(txt('2BBB')),plan.area);
        const walls=entities.filter(e=>e.type==='LINE' && e.layer==='建-墙体');
        const titles=['6C','1A0','1AB','1B6','19AE','1FBE'];
        assert.equal(walls.length,375*plan.levels);
        for (const [index,id] of titles.entries()) {
            assert.match(txt(id),/板修缮平面图/);
            const y=-1330928.85-index*51500.74725;
            const row=walls.filter(e=>Math.abs(e.startPoint.y-y)<14000);
            assert.equal(row.length,375);
            const points=row.flatMap(e=>[e.startPoint,e.endPoint]);
            const xx=points.map(p=>p.x+1318607.405);
            const yy=points.map(p=>p.y-y);
            close(Math.max(...xx)-Math.min(...xx),1000*(plan.spans[0]+plan.thickness),1);
            // Outer linework includes a 5 mm nib on both balcony edges.
            close(Math.max(...yy)-Math.min(...yy),1000*(plan.spans[1]+plan.thickness),12);
            for (const axis of [-9450,-4650,-1950,150,2850,7650,9450])
                for (const d of [-120,120]) assert(yy.some(v=>Math.abs(v-axis-d)<2),axis);
        }
        console.info('taohuaStructure',walls.length,'lines, assessed height',plan.assessment_height);
        return;
    }
    for (const [id,value] of Object.entries({'6937':plan.area,'6939':plan.base_area,
            '693A':plan.levels,'693C':plan.fire_height,'693D':plan.lower_grade_to_parapet}))
        assert.equal(Number(txt(id)),value);
    assert.match(txt('6439'),/室外地面最低处至女儿墙/);
    assert.match(txt('643E'),/绝对标高63\.50/);
    assert.equal(Number(txt('643E').match(/绝对标高([\d.]+)/)[1]),plan.declared_zero);
    const drops=[...txt('6526').matchAll(/H-([0-9.]+)/g)].map(m=>Number(m[1]));
    assert.deepEqual(drops.slice(0,2),[plan.balcony_drop,plan.shower_drop]);
    const xy=id=>byId.get(id).insertionPoint;
    const [w,h]=plan.spans.map(i=>1000*i);
    const pitch=plan.pitch*1000;
    close(xy('3288').x-xy('324C').x,w);
    close(xy('304A').y-xy('2FBF').y,h);
    for (const [id,mm] of [['14B7',w],['309B',h],['328C',pitch],['313E',pitch/2]])
        close(byId.get(id).measurement,mm);
    const x0=xy('324C').x+w/2, y0=xy('2FBF').y+h/2;
    const titles=['6F3C','6F3D','6F3E','6F3F','6F40'];
    assert.deepEqual(titles.map(txt),['一层','二层','三~五层','六层','屋面'].map(n=>n+'修缮平面图'));
    const counts=[];
    for (const [floor,index] of [0,1,2,2,2,3].entries()) {
        const y=y0+byId.get(titles[index]).startPoint.y-byId.get('6F3E').startPoint.y;
        const within=p=>Math.abs(p.x-x0)<w/2 && Math.abs(p.y-y)<h/2;
        const cohort=entities.filter(e=>e.type==='TEXT' && within(e.startPoint));
        const wash=cohort.filter(e=>e.text==='盥洗间');
        counts.push(wash.length);
        for (const side of ['north','south']) {
            // Left-justified, three glyphs at height 500 and scale .8.
            const bays=wash.filter(e=>(e.startPoint.y>y)===(side==='north'))
                .map(e=>Math.floor((e.startPoint.x-x0+1.5*e.textHeight*e.xScale)/pitch))
                .sort((a,b)=>a-b);
            assert.deepEqual(bays,plan.wash_bays[side].filter(i=>floor>0 || side==='north'
                || !plan.wash_bays.omit_first_south.includes(i)));
        }
        assert.equal(cohort.filter(e=>e.text==='门厅').length,+(floor===0));
        const units=entities.filter(e=>e.type==='INSERT' && e.name==='JB-XiYiJi-600x600'
            && within(e.insertionPoint));
        assert.equal(units.length,floor+1===plan.laundry_floor ? plan.laundry_machines : 0);
        assert(units.every(e=>e.insertionPoint.x-x0>21600 && e.insertionPoint.y<y));
    }
    assert.equal(counts.reduce((a,b)=>a+b),plan.showers);
    console.info('taohuaC',counts.join('/'),'wash bays, total',plan.showers);
}

// Only the architectural underlay has the complete furniture inserts and
// room titles. Read occupancy from the inserts, not from plumbing counts.
function checkBackground({entities,tables}) {
    const byId=new Map(entities.map(e=>[e.handle,e]));
    const text=id=>byId.get(id).text;
    assert.equal(text('DEC1'),'上人平屋面');
    for (const [id,v] of [['D211',plan.floor_z[1]],['D218',plan.floor_z[2]],['DA33',plan.floor_z[5]],
            ['C1A0',plan.outside_z],['C1C1',plan.platform_z],['DEC5',plan.roof_z],['DF29',plan.parapet_z]])
        close(Number(text(id)),v,.0001);
    close(plan.roof_z-plan.outside_z,plan.fire_height,.001);
    close(plan.parapet_z-plan.outside_z,plan.lower_grade_to_parapet,.001);
    const symbol='$plan$00002357';
    const bed=tables.BLOCK_RECORD.entries.find(b=>b.name===symbol);
    const points=bed.entities.flatMap(e=>e.type==='LINE' ? [e.startPoint,e.endPoint] :
        e.type==='LWPOLYLINE' ? e.vertices : []);
    const span=k=>Math.max(...points.map(p=>p[k]))-Math.min(...points.map(p=>p[k]));
    close(span('x'),plan.bed_size[1]*1000,1);
    close(span('y'),plan.bed_size[0]*1000,1);
    let rooms=0, places=0, duty=0;
    const pitch=plan.pitch*1000;
    for (const [floor,index] of [0,1,2,2,2,3].entries()) {
        const width=byId.get(['4E5C','572A','5FC9','685C'][index]);
        const depth=byId.get(['4B90','548D','5D2D','65CB'][index]);
        const x=width.definitionPoint.x+width.measurement/2;
        const y=depth.definitionPoint.y+depth.measurement/2;
        const inside=p=>Math.abs(p.x-x)<width.measurement/2 && Math.abs(p.y-y)<depth.measurement/2+350;
        const labels=entities.filter(e=>e.type==='TEXT' && e.layer==='底图' && inside(e.startPoint));
        const fittings=entities.filter(e=>e.type==='INSERT' && inside(e.insertionPoint));
        const title=t=>labels.filter(r=>r.text===t);
        const type=s=>fittings.filter(e=>e.name===s);
        const beds=type(symbol);
        assert.equal(beds.length,floor ? 104 : 98);
        assert.equal(title('宿舍').length,floor ? 22 : 20);
        assert.equal(title('淋浴间').length,1);
        assert.equal(title('活动室').length,+(floor>=2));
        assert.equal(title('夹层工具间').length,+(floor===1));
        assert.equal(title('洗衣房').length,+(floor===1));
        assert.equal(title('值班室').length,+(floor===0));
        const sliders=type('$DorLib2D$00000131');
        assert.equal(sliders.length,floor ? 21 : 20);
        for (const d of sliders) close(Math.abs(d.xScale),plan.balcony_slider*1000);
        const win=type('$TCHSYS$WIN2D');
        assert(win.filter(e=>Math.abs(Math.abs(e.xScale)-plan.balcony_window*1000)<1).length>=10);
        assert(type('$DorLib2D$00000001').filter(e=>Math.abs(Math.abs(e.xScale)-plan.room_door*1000)<1).length>=20);
        const bay=p=>Math.floor((p.x-x)/pitch);
        const inset=sliders.filter(e=>Math.abs(e.insertionPoint.y-y-7650)<1);
        assert.deepEqual(inset.map(e=>bay(e.insertionPoint)).sort((a,b)=>a-b),plan.inset_north);
        for (const room of [...title('宿舍'),...title('值班室')]) {
            const north=room.startPoint.y>y;
            const n=bay(room.startPoint);
            const count=beds.filter(e=>bay(e.insertionPoint)===n && (e.insertionPoint.y>y)===north).length;
            if (room.text==='值班室') {
                assert(!north && n===plan.first_duty_south && count===2);
                duty+=count;
            } else {
                assert.equal(count,north && plan.deep_bays_north.includes(n) ? 6 : 4);
                rooms++;
                places+=count;
            }
        }
    }
    assert.deepEqual([rooms,places,duty],[130,plan.dorm_beds,2]);
    console.info('taohua underlay',rooms,'rooms, student beds',places,'duty',duty,
        'procurement difference',places-plan.procurement_places);
}
