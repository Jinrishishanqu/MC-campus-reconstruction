// CSU Student Activity Centre B. All drawing coordinates below are millimetres.
// Keep the three frames separate. The renovation plans contain many copies.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const p = JSON.parse(readFileSync(new URL('../data/alumni.json', import.meta.url), 'utf8'));
const close = (a,b,t=.01)=>assert(Math.abs(a-b)<t, a+' vs '+b);
const span=(points,k)=>Math.max(...points.map(q=>q[k]))-Math.min(...points.map(q=>q[k]));
const mid=(points,k)=>Math.min(...points.map(q=>q[k]))+span(points,k)/2;
const near=(q,x,y,w,h)=>Math.abs(q.x-x)<w && Math.abs(q.y-y)<h;
const mm=v=>Math.round(v*1000);
const hall=p.hall, top=p.top;

export function checkAlumni(key,{entities,tables}) {
    const get = id=>byId.get(id);
    const txt = id=>get(id).text.trim();
    const byId = new Map(entities.map(e=>[e.handle,e]));
    const height = (id,z)=>close(Number(txt(id)),z,.0001);
    const axes = (a,b)=> {
        const x=get(a),y=get(b);
        close(x.measurement,mm(p.axes[0]));
        close(y.measurement,mm(p.axes[1]));
        return [x.textPoint.x,y.textPoint.y];
    };
    switch (key) {
    case 'alumniText': {
        const lines=['10B30F','10B310','10B311','10B313','10B314'].map(txt).join('');
        for (const label of ['地上'+p.levels+'层','地下'+p.below+'层',p.height.toFixed(3)+'米',
            p.total+'平米',p.above+'平米',p.basement+'平米','第四层为钢结构'])
            assert(lines.includes(label),label);
        close(p.total,p.above+p.basement);
        break;
    }
    case 'alumniSteel': {
        const ids=['233E2','233E4','233E6','233E8','233EA','233FB'];
        assert.deepEqual(ids.map(i=>txt(i)),hall.steel_z.map(z=>'Hs+'+z.toFixed(3)));
        for (const i of ['2380B','2380D']) assert.equal(txt(i),txt('233FB'));
        assert.equal(txt('23508'),'报告厅阶梯平台钢结构布置图');
        break;
    }
    case 'alumni1': {
        const [ox,oy]=axes('27B8B','27BA9');
        height('28061',p.datum);
        height('27CB1',p.outside);
        height('2806B',p.south_entry);
        height('27D8B',hall.pit);
        height('27D8F',hall.stage);
        assert(txt('27F8B').includes(p.floor_one+'m2'));
        assert.equal(txt('2843C'),'轮椅席位');
        assert.equal(txt('2DBDF'),'报告厅('+hall.label+'人)');
        assert.match(txt('2D473'),/阶梯现场未实施/);
        // Repeated column on the furniture frame. The offset is not 144 m.
        const {x,y}=get('2BE19').insertionPoint;
        const cx=x-33000,cy=y-24800;
        close(cx-ox,144006.94,.1);
        close(cy,oy);
        const parts=entities.filter(e=>e.type==='INSERT' && near(e.insertionPoint,cx,cy,36000,28000));
        const cols=parts.filter(e=>e.layer==='COLUMN');
        const c=p.colonnade;
        assert.equal(cols.length,c.square+c.large+c.round);
        for (const [name,size,n] of [['_FZH',700,c.square],['_YZH',800,c.large],['_YZH',600,c.round]])
            assert.equal(cols.filter(e=>e.name===name && Math.round(e.xScale)===size).length,n);
        const decorative=parts.filter(e=>e.layer==='装饰柱' && e.name==='_YZH');
        assert.equal(decorative.length,1);
        const t=decorative[0].insertionPoint;
        close(t.x-cx,mm(c.decoration[0]),1);
        close(t.y-cy,mm(c.decoration[1]),1);
        const addresses=new Set(cols.map(e=>{
            const loc=(v,axis)=>axis.findIndex(a=>Math.abs(v-mm(a))<300);
            return loc(e.insertionPoint.x-cx,p.x_axes)+','+loc(e.insertionPoint.y-cy,p.y_axes);
        }));
        assert.equal(addresses.size,cols.length);
        for (let i=0;i<p.x_axes.length;i++)
            for (let j=0;j<p.y_axes.length;j++)
                assert.equal(addresses.has(i+','+j),!(i===4 && j===3));
        seats(parts.filter(e=>e.layer==='FURN-可移动家具'),tables.BLOCK_RECORD.entries,cx,cy);
        break;
    }
    case 'alumni3': {
        const [x,y]=axes('662C','6650');
        height('66A5',p.floor_z[2]);
        height('6952',p.half_landing);
        close(2*p.half_landing-p.floor_z[2],p.floor_z[1]);
        ['6BC9','6BCD','6BD1'].forEach((id,i)=>height(id,p.landings[i]));
        const cols=entities.filter(e=>e.type==='INSERT' && e.layer==='COLUMN' &&
                                  near(e.insertionPoint,x,y,36000,28000));
        assert.equal(cols.length,54);
        assert.equal(cols.filter(e=>e.name==='_YZH').length,4);
        assert.deepEqual(['68B3','68BD','68C0','68C1','68C2'].map(txt),
            ['贵宾室','陈列室','陈列厅','上空','上空']);
        break;
    }
    case 'alumni4': {
        const [x,y]=axes('D4B1','D4C5');
        height('D856',p.floor_z[3]);
        height('D802',p.deck);
        height('DBC2',p.coping);
        height('DC44',p.landings[3]);
        assert.equal(txt('11609'),top.tea.join('㎡/')+'人');
        assert.equal(txt('1160A'),top.salon.join('㎡/')+'人');
        assert.equal(txt('115BD'),top.conference[0]+'㎡');
        assert.equal(txt('11607'),top.conference[1]+'人');
        const widths={};
        for (const e of entities) {
            if (e.type!=='INSERT' || e.name!=='$TCHSYS$WIN2D' ||
                !near(e.insertionPoint,x,y,33000,26000)) continue;
            const w=Math.round(Math.abs(e.xScale));
            widths[w]=(widths[w] || 0)+1;
        }
        assert.deepEqual(widths,top.window_widths_mm);
        const wall=get('D67B');
        close(wall.startPoint.x-x,15500);
        close(wall.endPoint.x-wall.startPoint.x,mm(top.pitch)/2);
        close(wall.endPoint.y-y,17500+1000*top.tooth);
        break;
    }
    case 'alumniRoof': {
        const find=name=>tables.BLOCK_RECORD.entries.find(b=>b.name===name).entities;
        assert.equal(get('9CFAE').name,'dt');
        const base=find('dt');
        assert.equal(base.filter(e=>e.type==='TEXT' && e.text==='观景露台').length,5);
        assert.equal(base.filter(e=>e.type==='LINE' && e.layer==='WALL').length,717);
        const tiles=find('*U6325').filter(e=>e.type==='INSERT' && e.layer==='SY-铺装');
        assert.equal(tiles.length,1156);
        break;
    }
    case 'alumniBase': {
        for (const [id,size] of [['550',p.edge],['55D',p.parapet],['559',p.rail]]) {
            const pts=get(id).vertices;
            for (const [i,k] of ['x','y'].entries()) close(span(pts,k),mm(size[i]));
        }
        const edge=get('550').vertices, x=mid(edge,'x'), y=mid(edge,'y');
        assert.deepEqual(['11C','1DC','1DD'].map(txt),['屋面玻璃天窗','凸起式玻璃天窗','凹陷式玻璃天窗']);
        const lights=entities.filter(e=>e.type==='LWPOLYLINE' && e.layer==='批注'
            && near(e.vertices[0],x,y,36000,28000));
        assert.equal(lights.length,top.lights);
        const points=new Set();
        for (const {vertices:v} of lights) {
            const i=(mid(v,'x')-x-mm(top.first[0]))/mm(top.pitch);
            const j=(mid(v,'y')-y-mm(top.first[1]))/mm(top.pitch);
            close(i,Math.round(i),.01);
            // Two are cut off by the stair cores.
            close(j,Math.round(j),v.length===6 ? .1 : .01);
            close(span(v,'x'),mm(top.diagonal),50);
            points.add(Math.round(i)+','+Math.round(j));
        }
        assert.equal(points.size,lights.length);
        for (let i=0;i<7;i++) for (let j=0;j<5;j++)
            assert.equal(points.has(i+','+j),!top.missing.some(([u,v])=>u===i && v===j));
        break;
    }
    default: throw Error('unregistered drawing '+key);
    }
    console.info(key,'B measurements verified');
}

// Some rows are mirrored. The insertion point lies outside the seat.
// Use the centre of the symbol in the local frame before rotation.
function seats(parts,blocks,cx,cy) {
    function positions(name) {
        const pts=blocks.find(b=>b.name===name).entities.flatMap(e=>
            e.type==='LINE' ? [e.startPoint,e.endPoint] : e.type==='LWPOLYLINE' ? e.vertices : []);
        const u=mid(pts,'x'), v=mid(pts,'y');
        return parts.filter(e=>e.name===name).map(e=>{
            const {x,y}=e.insertionPoint, c=Math.cos(e.rotation),s=Math.sin(e.rotation);
            return [x-cx+c*u*e.xScale-s*v*e.yScale,y-cy+s*u*e.xScale+c*v*e.yScale];
        }).filter(([x,y])=>x>-26000 && x<-5000 && y>-18430 && y<-1430);
    }
    const audience=positions('A$C7E284254');
    assert.equal(audience.length,hall.chairs);
    const {row,after,pitches}=hall.gap;
    let sum=0;
    for (const [k,[x,count,y]] of hall.rows.entries()) {
        const group=audience.filter(([u])=>Math.abs(x*1000-u)<1).map(([,v])=>v).sort((a,b)=>a-b);
        assert.equal(group.length,count);
        sum+=count;
        for (const [i,v] of group.entries()) {
            const skipped=k+1===row && i>=after ? pitches : 0;
            close(v,mm(y+(i+skipped)*hall.pitch),1);
        }
    }
    assert.equal(sum,audience.length);
    const panel=positions('A$C08523E3D').map(([,v])=>v).sort((a,b)=>b-a);
    assert.equal(panel.length,hall.panel.length);
    panel.forEach((v,i)=>close(v,mm(hall.panel[i]),1.5));
    assert.equal(positions('A$C5d19f767').length,hall.lecterns);
    console.info(sum,'audience seats,',panel.length,'stage chairs,',hall.lecterns,'lectern');
}
