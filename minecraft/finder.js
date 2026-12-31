// The raster keeps exactly one pixel per block. Icons and routes share its
// world-coordinate viewBox, with X east and Z south on every floor.
function classroomFinder(){
  const {layers,rooms}=atlas,stats=r.classrooms,cache=new Map();
  const colors={' ':'#eff2ec','·':'#fffdf5','#':'#4d6362',G:'#6ab2c9',
    D:'#eb9b19',F:'#c6a684',S:'#998571',R:'#77878c'};
  const titles={'#':'墙及其他方块',G:'玻璃',D:'门',F:'桌椅',S:'踏步和半砖',R:'栏杆'};
  const onFloor=k=>rooms.filter(p=>p.layer===k);
  const name=k=>k[0]+' 座 '+k.slice(1)+' 层';
  const describe=p=>name(p.layer)+' · 开间 '+two(p.bay);
  const at=([x,y,z])=>[x,z];
  const distance=(x,z,p)=>Math.hypot(x-p.middle[0],z-p.middle[2]);
  const nearest=(list,x,z)=>list.reduce((a,b)=>distance(x,z,a)<distance(x,z,b)?a:b);
  let room,leg;
  $('atlasCount').textContent=stats.sections+' 张存档水平切片  ·  '+stats.rooms+' 间模型教室  ·  每米两格';
  $('floorNote').textContent='选教室圆点或开间，按分段按钮查看走法。线路来自存档中的方块，经过教室前排和中段，停在后排过道。'
    +'门厅至各教室累计检查 '+fmt(stats.transitions)+' 次跨格，最小净高 '+stats.height+' 格，最大单步高差 '+stats.step+' 格。切片以各层入口标高为准，阶梯座席、楼梯和坡道会跨出平面。';
  for(const [symbol,label] of Object.entries(titles)){
    const item=node('span','',$('legend'));
    node('i','',item).style.background=colors[symbol];item.append(label);
  }
  function paint(k,canvas,overlay){
    const s=layers[k],{x,z,w,h}=s;
    if(!cache.has(k)){
      const picture=document.createElement('canvas');picture.width=w;picture.height=h;
      const ctx=picture.getContext('2d');
      for(const [j,row] of s.rows.entries()){
        for(const run of row.matchAll(/(.)\1*/gu)){
          ctx.fillStyle=colors[run[0][0]];ctx.fillRect(run.index,j,run[0].length,1);
        }
      }
      cache.set(k,picture);
    }
    canvas.width=w;canvas.height=h;
    canvas.getContext('2d').drawImage(cache.get(k),0,0);
    overlay.replaceChildren();
    overlay.setAttribute('viewBox',[x-.5,z-.5,w,h].join(' '));
  }
  function mark(parent,point,radius,fill,stroke,width){
    return svg('circle',{cx:point[0],cy:point[1],r:radius,fill,stroke,'stroke-width':width},parent);
  }
  function center(){
    const box=$('scrollFloor'),s=layers[room.route[leg][0]];
    const [x,z]=room.route[leg][1].at(-1);
    box.scrollLeft=(x-s.x+.5)/s.w*$('sheet').clientWidth-box.clientWidth/2;
    box.scrollTop=(z-s.z+.5)/s.h*$('sheet').clientHeight-box.clientHeight/2;
  }
  function draw(i){
    leg=i;
    const [key,points]=room.route[i],next=room.route[i+1]?.[0],svgEl=$('walkLine');
    $('floorTitle').textContent=name(key)+' · 第 '+(i+1)+' / '+room.route.length+' 段';
    $('floorY').textContent='Y '+layers[key].y;
    $('backLeg').disabled=$('goBegin').disabled=i===0;
    $('nextLeg').disabled=!next;
    const verb=next&&(next[0]!==key[0]?'过连廊到':next[1]>key[1]?'上楼到':'下楼到');
    const from=i===0?'从 A 座北门进入。':'';
    $('instructions').textContent=from+(next?'沿红线走到方形标记，'+verb+name(next)+'。':
      '进教室后，沿过道走到后排。传送落点朝向讲台。');
    [...$('legs').children].forEach((b,j)=>setPressed(b,i===j));
    paint(key,$('floorImage'),svgEl);
    const trail={points:points.map(pt=>pt.join(',')).join(' '),fill:'none',
      'stroke-linecap':'round','stroke-linejoin':'round'};
    svg('polyline',{...trail,stroke:'#fffefa','stroke-width':3.35},svgEl);
    svg('polyline',{...trail,stroke:'#b23c22','stroke-width':1.85},svgEl);
    for(const p of onFloor(key)){
      const active=p===room;
      const g=svg('g',{tabindex:0,role:'button','data-bay':p.bay,
        'aria-label':describe(p),'aria-pressed':active},svgEl);
      svg('title',{},g).textContent=describe(p);
      mark(g,at(p.middle),8,'transparent','none',0);
      mark(g,at(p.middle),active?4.1:3.1,active?'#b23c22':'#10645d','#fffefa',1.1)
        .setAttribute('class','pinMark');
      g.onclick=()=>choose(p);
      g.onkeydown=e=>{
        if(e.key==='Enter'||e.key===' '){
          e.preventDefault();choose(p);
          svgEl.querySelector('[data-bay="'+p.bay+'"]').focus({preventScroll:true});
        }
      };
    }
    mark(svgEl,points[0],3.65,'#fffefa','#b23c22',1.75);
    const [x,z]=points.at(-1);
    svg('rect',{x:x-3.9,y:z-3.9,width:7.8,height:7.8,rx:1,fill:'#b23c22',
      stroke:'#fffefa','stroke-width':1.3},svgEl);
    center();
  }
  function choose(p,showLayer=p.layer){
    room=p;
    const wing=p.layer[0];
    for(const b of $('wings').children)setPressed(b,b.dataset.wing===wing);
    const keys=[...new Set(rooms.map(q=>q.layer).filter(k=>k[0]===wing))];
    $('level').replaceChildren(...keys.map(k=>new Option(k.slice(1)+' 层',k)));
    $('level').value=p.layer;
    $('bay').replaceChildren(...onFloor(p.layer).map(q=>new Option(
      two(q.bay)+(wing==='D'?' · 阶梯教室':' · 普通教室'),q.bay)));
    $('bay').value=String(p.bay);
    $('roomTitle').textContent=describe(p)+' · 后排';
    $('roomCmd').textContent=p.command;
    const site='https://jinrishishanqu.github.io/MC-campus-reconstruction/#';
    const id='Teach'+p.layer+'-'+two(p.bay);
    $('roomSlice').href=site+'c/'+id;
    $('roomTrip').href=site+'g/'+id;
    $('length').textContent=fmt(p.steps)+' 格步行  ·  '+p.route.length+' 个楼层分段';
    $('legs').replaceChildren();
    p.route.forEach(([k],j)=>{
      const b=node('button',k,$('legs'));b.dataset.layer=k;
      b.setAttribute('aria-label','第 '+(j+1)+' 段，'+name(k));b.onclick=()=>draw(j);
    });
    draw(p.route.findIndex(([k])=>k===showLayer));
  }
  for(const wing of Object.keys(stats.wings)){
    const b=node('button',wing+' 座',$('wings'));b.dataset.wing=wing;
    b.onclick=()=>choose(onFloor(wing+'1')[0]);
  }
  $('level').onchange=()=>choose(onFloor($('level').value).find(p=>p.bay===room.bay));
  $('bay').onchange=()=>choose(onFloor($('level').value).find(p=>String(p.bay)===$('bay').value));
  $('copyRoom').onclick=()=>copy($('roomCmd'));
  $('backLeg').onclick=()=>draw(leg-1);
  $('nextLeg').onclick=()=>draw(leg+1);
  $('goBegin').onclick=()=>draw(0);
  $('expandFloor').onclick=()=>{
    const large=$('scrollFloor').classList.toggle('large');
    setPressed($('expandFloor'),large);
    $('expandFloor').textContent=large?'全层':'放大';center();
  };
  function locate(s){
    const [x,y,z,yaw]=s.spot||r.spawn,wing=s.group[0];
    const keys=Object.keys(layers).filter(k=>k[0]===wing);
    const k=keys.reduce((a,b)=>Math.abs(layers[a].y-y)<=Math.abs(layers[b].y-y)?a:b);
    const g=$('miniLine'),title=s.spot?'传送点及朝向':'A 座北门出生点及朝向';
    $('locTitle').textContent=name(k)+' · 位置';
    $('locStatus').textContent=title+'　·　Y '+y;
    paint(k,$('miniImage'),g);
    const pointer=svg('g',{transform:'translate('+x+' '+z+') rotate('+yaw+')'},g);
    svg('path',{d:'M0 21L-10 -4L0 0L10 -4Z',fill:'#a4311a',stroke:'#fffefa','stroke-width':2},pointer);
    mark(g,[x,z],6,'#ac3920','#fffefa',2);
    const eligible=onFloor(k).length?onFloor(k):rooms.filter(p=>p.route.some(([floor])=>floor===k));
    const destination=nearest(eligible,x,z);
    $('locate').onclick=()=>choose(destination,k);
  }
  choose(nearest(onFloor('D1'),...at(scenes.find(s=>s.key==='TeachEast').spot)));
  return {locate};
}
