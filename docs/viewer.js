import * as T from './assets/three.js';
import {OrbitControls} from './assets/orbit.js';
import {loadScene,unitKey,vec} from './scene.js';

import {guide} from './classrooms.js';
import {walking,starts as allStarts} from './walking.js';
let starts={};
let classes,walker,previous='a/Trio',sampled=0;
const lastEye=new T.Vector3(),lastLook=new T.Quaternion();
let exposure=0;
const $=id=>document.getElementById(id);
const names={XX:'潇湘',LN:'麓南',YL:'岳麓山',LINK:'跨校区'};
const campus={Trio:'全景',Campus:'潇湘',Lunan:'麓南',Yuelu:'岳麓山'};
const scene=new T.Scene(),mobile=matchMedia('(max-width:720px)');
const rad=T.MathUtils.degToRad;
const north=new T.Vector3(0,0,-1),vertical=new T.Vector3(0,1,0);
const state={current:'',mode:'scene',cut:null,indoor:null,host:null,selected:null};
const t=new T.Vector3(),tmp=new T.Vector3();
const river=new T.Group();
const anchors=[],levels=new Map(),hosts=new Map(),targets=new Map();
let renderer,camera,controls,model,cfg,sun,ambient,focus,resizeCamera;
let scheduled=false,route=null,marker,eyeMode=false,lastRoom,lastRoute,sequence=0;

const lessonKeys=['GateA','TeachLobby','TeachStair','TeachRoom','TeachAisle','TeachAB',
  'TeachCourt','TeachBoard','TeachWell','TeachBC','TeachSouth','TeachSouthRoom','TeachCD',
  'TeachHall','TeachArcade','TeachLecture','TeachEast','TeachStage','TeachRadial','TeachWest',
  'TeachExit','Zhizhi'];
function prepareTour(){
  const picker=$('lessonStop');
  const available=lessonKeys.every(id=>cfg.street[id]);
  if(!available)return;
  $('teaching').hidden=false;
  for(const [i,id] of lessonKeys.entries()){
    const label=cfg.street[id][0].replace(/^潇湘(?:综合教学楼)?(?: · | )/,'');
    picker.add(new Option((i+1)+'/'+lessonKeys.length+' · '+label,id));
  }
  const show=i=>openView('s/'+lessonKeys[i]);
  $('teaching').onclick=()=>show(0);
  $('prevStop').onclick=()=>show(picker.selectedIndex-1);
  $('nextStop').onclick=()=>show(picker.selectedIndex+1);
  $('walkHere').onclick=()=>openView('p/'+picker.value);
  $('leaveTour').onclick=()=>{$('lesson').hidden=true};
  picker.onchange=()=>show(picker.selectedIndex);
}
function showStop(id){
  const i=lessonKeys.indexOf(id);
  $('lesson').hidden=i<0||$('teaching').hidden;
  if(i<0)return;
  $('lessonStop').value=id;
  $('prevStop').disabled=i===0;
  $('nextStop').disabled=i===lessonKeys.length-1;
}
function titleOf(e,name){
  const p=names[e.campus];
  return !p||name.startsWith(p)?name:p+' · '+name;
}
const shortName=u=>u.name.replace('麓南 · 麓南校区','麓南 · ').replace('（文法楼位置）',' · 文法楼').replace(/（马克思主义学院）$/,'');
const label=({storey:n,parent})=>typeof n==='string'?n:
  parent==='way/218454589'&&n===-1?'夹层':parent==='way/218454589'&&n===5?'闷顶':
  n<0?'B'+(-n):n+'F';
const floorKey=unit=>'f/'+unit.parent.replace(/^way\//,'')+'/'+unit.storey;
const floorFor=(id,n)=>levels.get(unitKey(id,n));
const aliasFor=key=>(key.startsWith('s/')||key.startsWith('c/'))?'Walk'+key.slice(2):key.slice(2);
function roomFor(key){
  const pair=cfg.rooms[aliasFor(key)];
  return pair?floorFor('way/'+pair[0],pair[1]):null;
}
function button(text,fn,active=false){
  const b=document.createElement('button');
  b.textContent=text;
  b.classList.toggle('active',active);
  b.onclick=fn;
  return b;
}
function link(text,url){
  const a=document.createElement('a');
  a.textContent=text;
  a.href=url;
  if(!url.startsWith('#')){a.target='_blank';a.rel='noopener noreferrer'}
  return a;
}
function menu(show){
  $('panel').hidden=!show;
  $('menu').textContent=show?'收起':'浏览';
  $('menu').setAttribute('aria-expanded',String(show));
  $('caption').hidden=show;
}
function panel(mode){
  for(const m of ['scene','room','route'])$(m+'Panel').hidden=m!==mode;
  for(const b of $('modes').children)b.classList.toggle('active',b.dataset.mode===mode);
  for(const id of ['tree','works','ridge'])$(id).parentElement.hidden=!!state.cut;
  for(const b of $('tabs').children)b.classList.toggle('active',state.current==='a/'+b.dataset.id);
}
function note(title,text='',basis=[]){
  const strong=document.createElement('strong');
  strong.textContent=title;
  $('caption').textContent=title;
  $('note').replaceChildren(strong,document.createTextNode(text));
  const refs=new Map();
  for(const ref of basis){
    for(const k of (ref||'').split(' / ')){
      for(const [url,desc] of cfg.links[k]||[]){
        if(!refs.has(url))refs.set(url,k+' · '+desc);
      }
    }
  }
  const pane=$('refs');
  pane.hidden=!refs.size;
  pane.open=false;
  pane.querySelector('summary').textContent='建模依据 · '+refs.size+' 个来源';
  $('sources').replaceChildren(...Array.from(refs,([u,x])=>link(x+' ↗',u)));
}
function displayRoom(unit,key){
  const {parent,storey,parts}=unit;
  $('host').value=parent;
  const floorBtns=hosts.get(parent).map(u=>button(label(u),()=>openView(floorKey(u)),u===unit));
  $('floors').replaceChildren(...floorBtns);
  const select=$('inside');
  select.replaceChildren(new Option('本层剖面',floorKey(unit)));
  for(const a of anchors.filter(v=>v.room===unit&&(v.key.startsWith('s/')||cfg.sports?.[aliasFor(v.key)]))){
    select.add(new Option(a.caption,a.key));
  }
  const bay=classes.at(key.slice(2));
  if(bay)select.add(new Option(bay.title,key));
  select.value=(key.startsWith('s/')||state.sport||bay)?key:floorKey(unit);
  $('parts').textContent=[...new Set(parts.filter(p=>!p.includes('推定')))].join('、');
  $('floorOnly').disabled=!!state.cut&&!bay;
  $('floorOnly').onclick=()=>openView(floorKey(unit));
  $('outside').onclick=()=>openView('b/'+targets.get(parent));
  const title=bay?bay.title:state.cut?(state.sport?cfg.aerial[key.slice(2)][0]:shortName(unit)+' · '+label(unit)):cfg.street[key.slice(2)][0];
  const evidence=unit.basis.filter(s=>/照片|采购/.test(s));
  let text=(evidence.length?'按照片或采购资料拟合。':'按功能和可用空间拟合。')+'室内分隔、门位和布置含推定。';
  if([382786880,382796822,382796818,381902395].some(id=>parent==='way/'+id)){
    text=parent==='way/381902395'?'中轴教室两侧通往内外弧廊，二层经双桥到 C 座。排距、席位与室内台阶依据空间拟合。':
      '北楼与南楼三层相通。B 座庭院短桥位于二、四、六层，C 座二层通往 D 座。室内分隔、座位和导向标识为推定。';
  }
  if(parent==='way/660915680'){
    text=storey===-1?'总图有地下室外缘和车库口。地下标高、柱位、楼梯及车道布局推定。':
      '南北两翼室内零点分别为 37.15 和 37.75 米。连廊如何接续、楼层净高和房间所在开间为推定。';
    if(storey===3)text+=' 338 会议室确认在南楼。';
    if(storey===4)text+=' 424 与 422 是同一间活动室。';
  }
  if(parent==='way/218454589'){
    text=typeof storey==='string'?'独立室内模型。照片可辨认座席、台口和开窗，尚不能确定所在楼翼。排数与尺寸为估计。':
      storey===-1?'东侧夹层只在有窗的四个开间布置教学用房。西梯的 −2.08 米与夹层地坪分开处理，东侧标高推定。':
      '墙柱与楼梯参照维修图，西梯和电梯展示设计方案。房号落位、轻隔墙、位置和陈设含推定。';
  }
  if(parent==='way/1029393709'){
    text='总图标一层、高 5.30 米。学院清单列 127 报告厅 180 人。所在连体、排数和舞台位置据照片与尺寸拟合。';
  }
  if(parent==='way/1029393708'){
    const specimen=cfg.inventory?.[key.slice(2)];
    text=specimen||(storey===1?'校方馆介确认两层七厅。入口、骨架和楼梯参考实景，厅位、展柜和座席推定。':
      '二楼有矿物岩石厅。回廊与其他展区按总图和照片拟合，未取得展陈施工图。');
    if(!specimen&&cfg.inventory)text+='搜索标本名称或编号可看近景和尺寸。';
  }
  if(parent==='way/983566665'){
    text=[
      '一层按原状平面和装修方案。图名标 164 人，图中有 156 把观众椅、7 把台上椅及 1 座讲台。',
      '二层过厅未取得完整平面。标高和分隔据楼梯平台、柱网及上下层关系推定。',
      '校史馆三层陈列厅按正式馆介分 16 个展陈单元。展墙和参观顺序据照片推定。',
      '四层校友之家按装修方案。露台、天窗及房间依据工程图，屋面坡度与部分家具推定。'
    ][storey-1];
  }
  if(parent==='way/476828024'){
    text='修缮图有 130 间宿舍、616 个学生床位。采购文件列 604 人位，实际入住数待核。';
  }
  if(parent==='way/983556518'&&cfg.sports){
    text=state.sport?'红、蓝活动看台已收起。练习场和移动器材位置按可用空间拟合。':'采用开馆时的看台总数，分区排布为推定。切换到训练视角可收起红、蓝看台。';
  }
  if(bay){
    text='开间按模型编号，位置和席位为推定。'+(bay.hall?'每排沿中心过道逐级升高。':'前后门分列在过道两端。');
  }
  if(state.cut)text+=typeof storey==='string'?'已移开顶棚。':'已移开屋顶和其余楼层。';
  else text+='移动为自由观察，不含碰撞限制。';
  note(title,text,cfg.inventory?.[key.slice(2)]?['GSAM / GRESULT / GSTART',...unit.refs]:unit.refs);
}
function clean(x){
  return x.normalize('NFKC').toLowerCase()
    .replace(/麓南校区|南校区|南校(?=[一二三四五六七八九第礼])/g,'麓南')
    .replace(/校本部|本部|岳麓山校区/g,'岳麓山').replace(/新校区|潇湘校区/g,'潇湘')
    .replace(/第?([一二三])教(?:学楼)?/g,'$1教').replace(/马克思主义学院|马院/g,'马院')
    .replace(/(?:学生)?素质教育中心|素教(?:中心)?/g,'素教').replace(/素教\s*b\s*(?:栋|座)?/g,'素教b')
    .replace(/地球科学楼|地信楼/g,'地科楼').replace(/地科楼422/g,'地科楼424')
    .replace(/标本\s*0?(\d+)$/g,(_,n)=>'标本'+n.padStart(2,'0'))
    .replace(/桃花学生公寓/g,'桃花公寓').replace(/桃(?:花)?(?:公寓)?\s*c(?:栋)?(?:公寓)?/g,'桃花公寓c')
    .replace(/第?二食堂|升华餐饮楼/g,'二食堂').replace(/荷花塘/g,'荷花池')
    .replace(/[。，·\s/\-（）()|、]/g,'');
}
function search(){
  const hits=$('hits');
  hits.replaceChildren();
  const q=clean($('search').value);
  if(!q)return;
  const candidates=[];
  function add(key,text,haystack,bias,unit){
    let words=clean(haystack);
    const roomNumber=q.match(/\d{3}$/)?.[0];
    const campusId={潇湘:'XX',麓南:'LN',岳麓山:'YL'};
    let query=q;
    for(const [name,c] of Object.entries(campusId)){
      if(query.startsWith(name)&&c===unit?.campus)query=query.slice(name.length);
    }
    if(!words.includes(query)&&!(roomNumber&&words.includes(roomNumber)&&words.includes(query.slice(0,-3))))return;
    const score=clean(text)===q?-10:clean(text).includes(q)?bias:bias+2;
    candidates.push([score,key,text]);
  }
  classes.find(q,add);
  for(const a of anchors){
    const u=a.room;
    const extra=u?shortName(u)+' '+a.caption+(u.parent==='way/1029393709'?' 127报告厅 地科楼127':''):'';
    if(u&&/^\d{3}$/.test(q)&&!a.caption.includes(q))continue;
    add(a.key,a.caption,a.caption+' '+extra,a.key.startsWith('s/')?1:3,u);
  }
  for(const u of levels.values()){
    const h=shortName(u);
    add(floorKey(u),h+' · '+label(u)+' 剖面',h+' '+label(u)+' '+u.parts.join(' ')+
      (u.parent==='way/660915680'&&u.storey===4?' 422活动室':''),5,u);
  }
  model.buildings.forEach(({e,name},i)=>{
    const text=titleOf(e,name);
    add('b/'+i,text,text,0,e);
  });
  const unique=new Set();
  for(const [,key,text] of candidates.sort((a,b)=>a[0]-b[0])){
    if(unique.has(text))continue;
    unique.add(text);
    hits.append(button(text,()=>{hits.replaceChildren();$('search').value='';openView(key)}));
    if(unique.size>=40)break;
  }
  if(!unique.size)hits.textContent='未收录该名称。可以试试旧校区名或更短的楼名。';
}
function populate(){
  for(const [id,title] of Object.entries(campus)){
    const b=button(title,()=>openView('a/'+id));b.dataset.id=id;$('tabs').append(b);
  }
  for(const [key,[name,old,point]] of Object.entries({
    Yuelu:['岳麓山校区','原校本部',[-1009,1716,66]],
    Lunan:['麓南校区','原南校区',[-516,630,49]],
    Campus:['潇湘校区','原新校区',[276,-519,56]]
  })){
    const el=button(name,()=>openView('a/'+key));
    const sub=document.createElement('small');
    sub.textContent=old;
    el.append(sub);
    el.campusPoint=vec(point);
    $('places').append(el);
  }
  for(const [i,v] of model.buildings.entries())targets.set(v.id,i);
  for(const u of cfg.levels){
    levels.set(unitKey(u.parent,u.storey),u);
    if(!hosts.has(u.parent))hosts.set(u.parent,[]);
    hosts.get(u.parent).push(u);
  }
  for(const [id,items] of hosts){
    items.sort((a,b)=>typeof a.storey===typeof b.storey?
      (typeof a.storey==='string'?a.storey.localeCompare(b.storey):a.storey-b.storey):
      (typeof a.storey==='string'?1:-1));
    $('host').add(new Option(shortName(items[0]),id));
  }
  for(const [id,mode,items] of [['sky','a',cfg.aerial],['walk','s',cfg.street]]){
    const el=$(id);
    el.add(new Option('选择视角…',''));
    for(const [name,[caption]] of Object.entries(items)){
      if(classes.at(name))continue;
      const key=mode+'/'+name;
      const room=roomFor(key);
      anchors.push({key,caption,room});
      if(!room)el.add(new Option(caption,name));
    }
    el.onchange=()=>{if(el.value)openView(mode+'/'+el.value)};
  }
  for(const trip of cfg.routes)$('line').add(new Option(trip.title,trip.key));
  lastRoom=roomFor('a/ThirdFloor')||cfg.levels[0];
  lastRoute=cfg.routes[0].key;
}

function clearProfile(){
  for(const o of [...river.children]){
    o.geometry.dispose();
    o.material.dispose();
    river.remove(o);
  }
  route=null;
  marker=null;
}
function sectionKey(key){return 'r/'+key}
function atDistance(j){
  if(!route||!marker)return;
  const points=route.points;
  j=T.MathUtils.clamp(Math.round(j),0,points.length-1);
  const [s,x,y,z]=points[j];
  $('chain').value=j;
  marker.position.set(x,z+1.115,-y);
  const a=points[Math.max(0,j-Math.round(5/route.step))],b=points[Math.min(points.length-1,j+Math.round(5/route.step))];
  $('grade').textContent='里程 '+s.toFixed(1)+' m　相对高 '+z.toFixed(2)+' m　坡度 '+(100*(b[3]-a[3])/(b[0]-a[0])).toFixed(1)+'%';
  const q=route.x(s),h=route.y(z);
  $('ruler').setAttribute('x1',q);$('ruler').setAttribute('x2',q);
  $('tick').setAttribute('cx',q);$('tick').setAttribute('cy',h);
  draw();
}
// Frame the stair from its lower landing so the header and projecting roof
// don't hide the entire section. A narrow walk needs a smaller marker too.
const closeProfiles={
  CentreSteps:[25,142,56], CentreRamp:[35,35,49], PeachSteps:[22,-13,61],
};
function profile(key){
  route=cfg.routes.find(j=>j.key===key)||cfg.routes[0];
  lastRoute=route.key;
  const {points,low_m:low,high_m:high}=route;
  const n=points.length;
  const rise=Math.max(high-low,.5);
  route.step=route.length_m/(n-1);
  route.x=s=>12+286*s/route.length_m;
  route.y=z=>82-58*(z-low)/rise;
  $('line').value=route.key;
  const p=points.map(([s,x,y,h])=>route.x(s).toFixed(2)+','+route.y(h).toFixed(2));
  const graph=$('profile');
  graph.setAttribute('aria-label',route.title+'，地形断面，纵向单独缩放');
  graph.replaceChildren();
  function shape(name,attrs,caption){
    const g=document.createElementNS('http://www.w3.org/2000/svg',name);
    for(const [k,v] of Object.entries(attrs))g.setAttribute(k,v);
    if(caption)g.textContent=caption;
    graph.append(g);
  }
  const txt={fill:'#526d65','font-size':11};
  shape('text',{...txt,x:10,y:13},'净升降 '+route.change_m.toFixed(2)+' m');
  shape('text',{...txt,x:298,y:13,'text-anchor':'end'},'纵向单独缩放');
  shape('polygon',{points:'12,89 '+p.join(' ')+' 298,89',fill:'#d9e9df'});
  shape('polyline',{points:p.join(' '),fill:'none',stroke:'#245849','stroke-width':2});
  shape('line',{id:'ruler',y1:21,y2:89,stroke:'#ca633a','stroke-width':1});
  shape('circle',{id:'tick',r:4.2,fill:'#d74c2b',stroke:'#fff'});
  shape('text',{...txt,x:10,y:103},'0 m');
  shape('text',{...txt,x:298,y:103,'text-anchor':'end'},route.length_m.toFixed(1)+' m');
  $('stops').replaceChildren(...route.labels.map(o=>button(o.label,()=>atDistance(o.sample))));
  $('chain').max=n-1;
  const vertices=points.map(([s,x,y,h])=>new T.Vector3(x,h+.27,-y));
  const box=new T.Box3().setFromPoints(vertices);
  const span=closeProfiles[route.key]?.[0]??T.MathUtils.clamp(box.getSize(tmp).length()*1.51,70,1580);
  const pipe=new T.TubeGeometry(new T.CatmullRomCurve3(vertices),Math.max(n-1,20),span/816,6,false);
  const line=new T.Mesh(pipe,new T.MeshBasicMaterial({color:0xc45429,depthTest:false,transparent:true,opacity:.91}));
  line.renderOrder=40;
  marker=new T.Mesh(new T.SphereGeometry(Math.max(.29,span/84),20,14),
    new T.MeshBasicMaterial({color:0xfaad39,depthTest:false,transparent:true}));
  marker.renderOrder=42;
  river.add(line,marker);
  atDistance(Math.floor(n/2));
  const refs=key.startsWith('Centre')?['ALCAD','XDCAD','XHHUM-01']:
    ['EarthCourt','EarthSlope','Yuxiu','Loop'].includes(key)?['XDCAD','JJWP1107','GOPEN-01','JJWP1107-01']:
    ['EightRoad','EightParking','DormRoad','DormSteps'].includes(key)?['S58CAD','HH2726']:
    key==='Cycle'?['HH5651-03','BT1453','QPLAZA']:
    ['MineYard','MineGate'].includes(key)?['MINCAD','ZMINH-04','ZMINH-08']:
    key==='Pocket'?['POCKET','JJWP1113','CLH2']:
    ['WestRoad','WestReturn'].includes(key)?['JJWP1113','JJWP1113-03','PY19','POCKET']:
    key.startsWith('Peach')?['TCCAD']:key.startsWith('Book')?['YRCAD']:[];
  note(route.title,route.note+' 高度以模型基准 '+cfg.datum+' m 为零。坡度取前后约 5 米的平均，跨踏步时包含级差。',[...refs,'TERRAIN','OSM']);
  return {center:box.getCenter(new T.Vector3()),span};
}

function walkLight(jump){
  // Follow the route through open courts, bridges and rooms. Keep a
  // fixed light direction and reuse the shadow map over each small area.
  const covered=Number(walker.covered());
  exposure=jump?covered:exposure+.32*(covered-exposure);
  ambient.intensity=1.59+.645*exposure;
  sun.intensity=2.046-1.736*exposure;
  if(jump||sun.target.position.distanceToSquared(camera.position)>24*24){
    lightFrame(camera.position,65);
  }
}
function draw(){
  if(scheduled||!camera)return;
  scheduled=true;
  requestAnimationFrame(()=>{
    scheduled=false;
    try{
      const span=camera.isPerspectiveCamera?0:(camera.right-camera.left)/camera.zoom;
      const jump=walker?.active&&lastEye.distanceToSquared(camera.position)>1;
      if(!walker?.active||jump||Math.abs(lastLook.dot(camera.quaternion))<.999||performance.now()-sampled>150){
        sampled=performance.now();
        if(walker?.active)walkLight(jump);
        lastEye.copy(camera.position);lastLook.copy(camera.quaternion);
        model.update(camera,{...state,tree:$('tree').checked,white:$('clay').checked,
        works:$('works').checked,ridge:$('ridge').checked,eye:eyeMode?camera.position:controls.target,span});
      }
      renderer.render(scene,camera);
      classes.project(camera);
      const names=$('places');
      names.hidden=!['a/Trio','a/Atlas'].includes(state.current);
      if(!names.hidden){
        for(const b of names.children){
          const q=b.campusPoint.clone().project(camera);
          b.style.left=((1+q.x)*50)+'%';
          b.style.top=((1-q.y)*50)+'%';
        }
      }
      $('needle').style.transform='rotate('+Math.round(-T.MathUtils.radToDeg(
        Math.atan2(camera.matrixWorld.elements[8],camera.matrixWorld.elements[10])))+'deg)';
      $('splash').hidden=true;
      document.body.dataset.ready=String(++sequence);
    }catch(error){fail(error)}
  });
}

function resize(){
  if(!camera)return;
  renderer.setSize(innerWidth,innerHeight);
  resizeCamera(innerWidth/innerHeight);
  camera.updateProjectionMatrix();
  draw();
}
function disposeFocus(){
  if(!focus)return;
  scene.remove(focus);
  focus.geometry.dispose();focus.material.dispose();
  focus=null;
}
function setCamera(center,span,azimuth,incline,ratio,position,lens){
  controls?.dispose();
  controls=null;
  t.copy(center);
  eyeMode=!!position;
  if(eyeMode){
    camera=new T.PerspectiveCamera(55,1,.059,9000);
    camera.position.copy(position);
    camera.rotation.order='YXZ';
    camera.lookAt(t);
    resizeCamera=a=>{
      camera.aspect=a;
      camera.fov=T.MathUtils.radToDeg(2*Math.atan(18/lens/Math.max(a,1.075)));
      if(walker?.active)camera.fov=60;
      camera.clearViewOffset();
      const side=panelWidth();
      if(side)camera.setViewOffset(innerWidth,innerHeight,-side/2,0,innerWidth,innerHeight);
    };
  }else{
    camera=new T.OrthographicCamera(-1,1,1,-1,.1,12500);
    camera.position.setFromSphericalCoords(5050,rad(90-incline),rad(azimuth)).add(t);
    resizeCamera=a=>{
      const side=panelWidth(), width=span*Math.max(innerWidth/(innerWidth-side),a*ratio)*.531;
      camera.left=-width;camera.right=width;camera.top=width/a;camera.bottom=-width/a;
      camera.clearViewOffset();
      if(side)camera.setViewOffset(innerWidth,innerHeight,-side/2,0,innerWidth,innerHeight);
    };
    controls=new OrbitControls(camera,renderer.domElement);
    controls.target.copy(t);
    controls.maxPolarAngle=Math.PI*.49998;
    controls.zoomToCursor=true;
    controls.minZoom=.11;
    controls.maxZoom=Math.max(15,span/3);
    controls.update();
    controls.addEventListener('change',draw);
  }
  const indoor=!!state.indoor;
  exposure=Number(indoor);
  ambient.intensity=eyeMode&&indoor?2.235:state.cut?1.76:1.59;
  sun.intensity=indoor&&eyeMode ? .31 : 2.046;
  const radius=eyeMode?(indoor?26:90):Math.max(span*.685,43);
  renderer.shadowMap.enabled=eyeMode||span<380;
  lightFrame(t,radius);
  scene.background=eyeMode?new T.Color(0xd6e6ec):null;
}
function lightFrame(t,radius){
  renderer.shadowMap.needsUpdate=true;
  sun.target.position.copy(t);
  sun.position.set(-460,843,411).add(t);
  sun.shadow.normalBias=radius/1680;
  Object.assign(sun.shadow.camera,{left:-radius,right:radius,top:radius,bottom:-radius,near:1,far:2110});
  sun.shadow.camera.updateProjectionMatrix();
}
function panelWidth(){
  return !$('panel').hidden&&!mobile.matches?Math.min(innerWidth*.41,$('panel').getBoundingClientRect().right+10):0;
}
function openView(key,collapse=true){
  if(typeof key!=='string')key='';
  const goal=key.startsWith('g/')&&Object.hasOwn(cfg.journeys?.targets||{},key.slice(2))?key.slice(2):null;
  const spawn=goal?'GateA':key.startsWith('p/')?key.slice(2):null;
  if(spawn&&(Object.hasOwn(starts,spawn)||classes.at(spawn))){
    if(!walker.active)previous=state.current||(goal?'s/'+goal:'a/Trio');
    openView('s/'+spawn);
    menu(false);
    state.current=key;
    state.indoor=null;
    document.body.dataset.view=key;
    history.replaceState(null,'','#'+key);
    $('spawn').querySelector('[data-room]')?.remove();
    const room=classes.at(spawn);
    if(room){
      const option=new Option(room.title,spawn);option.dataset.room=spawn;$('spawn').add(option);
    }
    walker.start(camera,spawn,goal);
    sampled=0;
    resize();
    return;
  }
  if(walker?.active){walker.stop();menu(!mobile.matches)}
  const [mode,id,number]=key.split('/');
  const active=roomFor(key);
  const unit=mode==='f'?floorFor('way/'+id,number):active;
  const cut=unit&&mode!=='s'?unit:null;
  const selected=mode==='b'?model.buildings[Number(id)]:null;
  const isA=mode==='a'&&Object.hasOwn(cfg.aerial,id);
  const isS=mode==='s'&&Object.hasOwn(cfg.street,id);
  const isRoute=mode==='r'&&cfg.routes.some(o=>o.key===id);
  const bay=mode==='c'&&unit&&classes.at(id);
  if(!isA&&!isS&&!isRoute&&!selected&&!bay&&!(mode==='f'&&unit))return openView('a/Trio');
  renderer.clippingPlanes=[];
  disposeFocus();
  clearProfile();
  const category=isRoute?'route':unit?'room':'scene';
  Object.assign(state,{current:key,mode:category,cut,indoor:unit,selected,sport:cfg.sports?.[aliasFor(key)]||null});
  let center,span=0,az=15,tilt=38,ratio=.63,position,lens,title;
  $('sky').value=isA&&!unit?id:'';
  $('walk').value=isS&&!unit?id:'';
  $('ridge').checked=!unit&&(isS||['Mountain','Ridge','Steps'].includes(id));
  $('stepIn').hidden=true;
  if(unit){
    lastRoom=unit;
    displayRoom(unit,key);
  }
  classes.present(unit,key);
  if(bay){
    const slice=classes.section(id);
    renderer.clippingPlanes=slice.planes;
    ({center,az,tilt,span,ratio}=slice);
  }else if(isS){
    let xyz,at;
    [title,xyz,at,lens]=cfg.street[id];
    center=vec(at);position=vec(xyz);
  }else if(isA){
    let xyz;
    [title,xyz,span,az,tilt,ratio]=cfg.aerial[id];
    center=vec(xyz);
  }else if(cut){
    const box=model.floors.get(unitKey(unit.parent,unit.storey));
    center=box.getCenter(new T.Vector3());
    const size=box.getSize(tmp);
    span=Math.max(15,Math.hypot(size.x,size.z)*1.134);
    az=-6;tilt=66;
    ratio=Math.max(.35,(size.z+.13*size.x)/span);
  }else if(selected){
    const {e,name}=selected;
    const box=selected.box;
    center=box.getCenter(new T.Vector3());
    span=Math.max(33,box.getSize(tmp).length()*1.376);
    tilt=32;az=13;
    focus=new T.Box3Helper(box,0xa4462e);
    scene.add(focus);
    const details=[e.floors&&'楼层 '+e.floors,e.height_m&&'控制高 '+e.height_m+' m',e.basis].filter(Boolean);
    note(titleOf(e,name),details.join(' · ')+'。'+(e.notes||''),[e.refs]);
    const rooms=hosts.get(selected.id);
    if(rooms){
      $('stepIn').hidden=false;
      $('stepIn').textContent='查看室内 · '+rooms.length+' 层';
      $('stepIn').onclick=()=>openView(floorKey(rooms.find(x=>x.storey===1)||rooms[0]),false);
    }
  }else if(isRoute){
    ({center,span}=profile(id));
    [,az,tilt]=closeProfiles[id]||[span,-18,55];
    ratio=.826;
  }
  if(!unit&&(isA||isS)){
    const extra=Object.hasOwn(campus,id)?'可切换校区、搜索建筑，或在楼层页查看室内。':'';
    note(title,extra+'地形与建筑按多时期公开资料拟合。点选楼体查看依据。');
  }
  showStop(isS?id:null);
  panel(category);
  if(collapse&&(mobile.matches||(!$('lesson').hidden||!$('classBar').hidden)&&innerWidth<=920))menu(false);
  setCamera(center,span,az,tilt,ratio,position,lens);
  if(location.hash.slice(1)!==key)history.replaceState(null,'','#'+key);
  document.body.dataset.view=key;
  resize();
}

function move(side,forward){
  const direction=camera.getWorldDirection(tmp);
  direction.y=0;
  if(direction.lengthSq()<1e-7)return;
  direction.normalize();
  camera.position.addScaledVector(direction,forward);
  camera.position.addScaledVector(direction.cross(vertical),side);
  draw();
}
function zoom(factor){
  if(walker.active)return walker.zoom(factor);
  camera.zoom=T.MathUtils.clamp(camera.zoom*factor,eyeMode ? .42 : controls.minZoom,eyeMode?5:controls.maxZoom);
  camera.updateProjectionMatrix();
  draw();
}
function snapNorth(){
  if(walker.active)return walker.north();
  if(eyeMode)camera.lookAt(tmp.copy(camera.position).add(north));
  else{
    const delta=tmp.copy(camera.position).sub(controls.target);
    delta.z=Math.max(.08,Math.hypot(delta.x,delta.z));
    delta.x=0;
    camera.position.copy(controls.target).add(delta);
    controls.update();
  }
  draw();
}
function interact(){
  const canvas=renderer.domElement;
  const drag=new Map();
  let first=null;
  canvas.addEventListener('pointerdown',e=>{
    if(e.button!==0)return;
    canvas.setPointerCapture(e.pointerId);
    if(drag.size===0)first=[e.clientX,e.clientY];
    else first=null;
    drag.set(e.pointerId,[e.clientX,e.clientY]);
  });
  canvas.addEventListener('pointermove',e=>{
    if(!drag.has(e.pointerId))return;
    const [a,b]=drag.get(e.pointerId);
    if(first&&Math.hypot(first[0]-e.clientX,first[1]-e.clientY)>5)first=null;
    drag.set(e.pointerId,[e.clientX,e.clientY]);
    if(!eyeMode)return;
    if(drag.size>1){
      const [u,v]=[...drag.entries()].find(([k])=>k!==e.pointerId)[1];
      const last=Math.hypot(u-a,v-b);
      if(last>3)zoom(Math.hypot(u-e.clientX,v-e.clientY)/last);
      return;
    }
    if(walker.active)return walker.aim(e.clientX-a,e.clientY-b);
    camera.rotation.y+=(e.clientX-a)*.0038;
    camera.rotation.x=T.MathUtils.clamp(camera.rotation.x+(e.clientY-b)*.0038,-1.48,1.48);
    draw();
  });
  canvas.addEventListener('pointerup',e=>{
    drag.delete(e.pointerId);
    if(walker.active||!first||e.button!==0)return;
    first=null;
    const v=model.pick(new T.Vector2(2*e.clientX/innerWidth-1,1-2*e.clientY/innerHeight),camera);
    if(!v)return;
    if(state.indoor){
      const e=v.e;
      const host=state.indoor;
      note(e.part||v.name,[e.basis,e.notes].filter(Boolean).join('。')||'楼层构件，数量和位置见该层资料。',e.refs?[e.refs]:host.refs);
      if(mobile.matches){menu(true);resize()}
    }else if(targets.has(v.id)){
      const idx=v.e.role==='building'?model.buildings.findIndex(p=>p===v):targets.get(v.id);
      openView('b/'+idx,false);
      if(mobile.matches){menu(true);resize()}
    }
  });
  canvas.addEventListener('pointercancel',e=>{first=null;drag.delete(e.pointerId)});
  canvas.addEventListener('wheel',e=>{
    if(!eyeMode)return;
    e.preventDefault();zoom(Math.exp(T.MathUtils.clamp(-e.deltaY*.001,-.45,.45)));
  },{passive:false});
  addEventListener('keydown',e=>{
    if(walker.active)return;
    if(e.target.matches('input,select,textarea')||e.ctrlKey||e.altKey||e.metaKey)return;
    if(e.key==='Escape'){menu($('panel').hidden);resize();return}
    if(!eyeMode)return;
    const keys={w:[0,1],a:[-1,0],s:[0,-1],d:[1,0],arrowup:[0,1],arrowleft:[-1,0],arrowdown:[0,-1],arrowright:[1,0]};
    const d=keys[e.key.toLowerCase()];
    if(!d)return;
    e.preventDefault();
    const length=e.shiftKey?1.13:.281;
    move(d[0]*length,d[1]*length);
  });
}
function wire(){
  prepareTour();
  for(const [id,name] of Object.entries(starts))$('spawn').add(new Option(name,id));
  $('spawn').onchange=()=>{const id=$('spawn').value;$('spawn').blur();openView('p/'+id)};
  $('play').onclick=()=>{
    const id=state.current.split('/')[1];
    const center=eyeMode?camera.position:controls.target;
    const best=Object.keys(starts).sort((a,b)=>vec(cfg.street[a][1]).distanceTo(center)-vec(cfg.street[b][1]).distanceTo(center))[0];
    openView('p/'+(Object.hasOwn(starts,id)?id:id==='Trio'?'PortalD':best));
  };
  populate();
  $('search').oninput=search;
  $('search').onkeydown=e=>{
    if(e.key==='Enter')$('hits').querySelector('button')?.click();
    if(e.key==='Escape'){$('search').value='';search();$('search').blur()}
  };
  $('menu').onclick=()=>{menu($('panel').hidden);resize()};
  $('reset').onclick=()=>openView(state.current,false);
  $('share').onclick=async()=>{
    try{
      await navigator.clipboard.writeText(location.href);
      $('share').textContent='已复制预设链接';
      setTimeout(()=>$('share').textContent='复制视角链接',1500);
    }catch{prompt('复制预设视角链接',location.href)}
  };
  for(const b of $('modes').children){
    b.onclick=()=>{
      const mode=b.dataset.mode;
      if(mode===state.mode)return;
      if(mode==='room')openView(floorKey(lastRoom),false);
      else if(mode==='route')openView(sectionKey(lastRoute),false);
      else if(state.indoor)openView('b/'+targets.get(state.indoor.parent),false);
      else openView('a/Trio',false);
    };
  }
  $('host').onchange=()=>{
    const rooms=hosts.get($('host').value);
    openView(floorKey(rooms.find(v=>v.storey===1)||rooms[0]),false);
  };
  $('inside').onchange=()=>openView($('inside').value);
  $('line').onchange=()=>openView(sectionKey($('line').value),false);
  $('chain').oninput=()=>atDistance(Number($('chain').value));
  function scrub(e){
    const box=$('profile').getBoundingClientRect();
    atDistance(((e.clientX-box.left)*310/box.width-12)/286*(route.points.length-1));
  }
  $('profile').onpointerdown=e=>{$('profile').setPointerCapture(e.pointerId);scrub(e)};
  $('profile').onpointermove=e=>{if($('profile').hasPointerCapture(e.pointerId))scrub(e)};
  $('options').onchange=()=>{renderer.shadowMap.needsUpdate=true;draw()};
  $('north').onclick=snapNorth;
  $('plus').onclick=()=>zoom(1.34);$('minus').onclick=()=>zoom(1/1.34);
  addEventListener('resize',resize);
  addEventListener('hashchange',()=>openView(location.hash.slice(1)));
  if(mobile.matches)menu(false);
  interact();
  openView(location.hash.slice(1)||'a/Trio');
}
function fail(error){
  console.error(error);
  $('splash').hidden=false;
  $('state').textContent='未能加载模型。'+error.message;
  $('load').hidden=true;
  $('retry').hidden=false;
  $('retry').onclick=()=>location.reload();
}
async function start(){
  if(location.protocol==='file:'&&!$('localConfig'))throw Error('请打开打包的 CSU.html，或使用网页服务。');
  renderer=new T.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'});
  renderer.setPixelRatio(Math.min(1.5,devicePixelRatio));
  $('stage').append(renderer.domElement);
  renderer.domElement.addEventListener('webglcontextlost',()=>fail(Error('浏览器图形上下文已丢失。')));
  scene.add(ambient=new T.HemisphereLight(0xfffaff,0xece7dd,1.82));
  sun=new T.DirectionalLight(0xfff5e6,2.02);
  renderer.shadowMap.autoUpdate=false;
  renderer.shadowMap.type=T.PCFShadowMap;
  sun.castShadow=true;
  sun.shadow.mapSize.set(2048,2048);
  sun.shadow.bias=-.000019;
  scene.add(sun.target,sun,river);
  model=await loadScene(scene,()=>{renderer.shadowMap.needsUpdate=true;sampled=0;walker?.refresh();draw()});
  walker=walking(scene,model,draw,()=>openView(previous));
  cfg=model.config;
  classes=guide(cfg,openView);
  starts=Object.fromEntries(Object.entries(allStarts).filter(([id])=>cfg.street[id]));
  for(const id of lessonKeys)if(cfg.street[id])starts[id]=cfg.street[id][0];
  $('ver').title='模型版本 '+cfg.version;
  const studies=cfg.levels.filter(u=>typeof u.storey==='string').length;
  $('ver').textContent=cfg.buildings+' 个分件 · '+(cfg.levels.length-studies)+' 个楼层'+
    (studies?' · '+studies+' 处独立室内':'');
  wire();
}
start().catch(fail);
