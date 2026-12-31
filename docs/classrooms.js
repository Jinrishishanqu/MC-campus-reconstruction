import * as T from './assets/three.js';
import {vec,unitKey} from './scene.js';

const $=id=>document.getElementById(id);
const two=n=>String(n).padStart(2,'0');
const fullTitle=b=>b.wing+' 座 '+b.level+' 层 · 开间 '+two(b.bay);
const capacity=b=>b.rows+' 排 · '+b.seats+' 席';
const EPS=.0001;

// Slice on the four original partition lines. Move the two near edges
// just inside the wall so that a viewer can see every row from the rear.
function section(b){
  const v=b.corners.map(([x,y])=>new T.Vector3(x,0,-y));
  const center=v.reduce((c,p)=>c.add(p),new T.Vector3()).multiplyScalar(.25);
  const front=v[0].clone().lerp(v[1],.5);
  const axis=center.clone().sub(front).normalize();
  const az=Math.atan2(axis.x,axis.z)+.52;
  const toward=new T.Vector3(Math.sin(az),0,Math.cos(az));
  const planes=v.map((p,i)=>{
    const d=v[(i+1)%4].clone().sub(p);
    const normal=new T.Vector3(-d.z,0,d.x).normalize();
    const plane=new T.Plane().setFromNormalAndCoplanarPoint(normal,p);
    if(plane.distanceToPoint(center)<0)plane.negate();
    plane.constant+=plane.normal.dot(toward)<-EPS?-.24:.115;
    return plane;
  });
  const length=center.distanceTo(front)*2;
  const width=Math.max(v[0].distanceTo(v[1]),v[2].distanceTo(v[3]));
  center.y=b.aim[2]-.55+(b.hall?.length?1:0);
  return {center,planes,az:T.MathUtils.radToDeg(az),span:Math.hypot(length,width)*1.19,
    tilt:b.hall?46:42,ratio:.88};
}

export function guide(cfg,openView){
  const byLevel=new Map(),rooms=cfg.teaching||{},pins=$('bayPins');
  const list=$('classPicker'),bar=$('classBar');
  const entries=Object.entries(rooms);
  let timer;
  for(const [id,b] of entries){
    b.id=id;
    const key=unitKey('way/'+b.owner,b.level);
    if(!byLevel.has(key))byLevel.set(key,[]);
    byLevel.get(key).push(b);
    b.title=fullTitle(b)+(b.hall?' · '+b.hall:'');
    cfg.street[id]=[b.title,b.eye,b.aim,b.hall?22:20];
    cfg.rooms['Walk'+id]=[b.owner,b.level,b.title];
  }
  if(entries.length){
    const jump=$('classrooms');
    jump.hidden=false;
    jump.textContent='选择教室　·　'+entries.length+' 个模型开间';
    $('longWalk').hidden=!cfg.journeys;
    $('longWalk').onclick=()=>openView('g/Zhizhi');
    jump.onclick=()=>openView('f/'+rooms['TeachD1-01'].owner+'/1');
  }
  function present(unit,key){
    const items=unit?byLevel.get(unitKey(unit.parent,unit.storey)):null;
    const id=key.slice(2),current=rooms[id];
    const all=key.startsWith('f/');
    bar.hidden=!items||(!all&&!current);
    pins.hidden=bar.hidden||!all;
    pins.replaceChildren();
    if(bar.hidden)return;
    const floor='f/'+items[0].owner+'/'+unit.storey;
    $('classFloor').disabled=all;
    $('classFloor').onclick=()=>openView(floor);
    list.replaceChildren(new Option(items[0].wing+' 座 '+unit.storey+' 层 · 选择开间',''));
    for(const b of items){
      list.add(new Option(fullTitle(b),b.id));
      if(all){
        const tag=document.createElement('button');
        tag.textContent=two(b.bay);tag.title=b.title+' · '+capacity(b);
        tag.dataset.room=b.id;
        tag.setAttribute('aria-label',tag.title);
        const [x,y,z]=b.eye,[a,d]=b.aim;
        tag.world=vec([(x+a)/2,(y+d)/2,z-.51]);
        tag.onclick=()=>openView('c/'+b.id);
        pins.append(tag);
      }
    }
    list.value=current?.id||'';
    list.onchange=()=>openView(list.value?(key.startsWith('s/')?'s/':'c/')+list.value:floor);
    $('classViews').hidden=all;
    $('classSize').textContent=all?items.length+' 间 · 位置推定':'模型 '+capacity(current);
    if(!current)return;
    $('classCut').disabled=key.startsWith('c/');
    $('classEye').disabled=key.startsWith('s/');
    $('classCut').onclick=()=>openView('c/'+id);
    $('classEye').onclick=()=>openView('s/'+id);
    $('classWalk').onclick=()=>openView('p/'+id);
    $('fromGate').hidden=!cfg.journeys;
    $('fromGate').onclick=()=>openView('g/'+id);
    const cmd=cfg.game?.commands[id],button=$('classGame');
    button.hidden=!cmd;
    button.textContent='MC 命令';
    button.title=cmd?cfg.game.world+'　'+cmd:'';
    button.onclick=async()=>{
      try{
        await navigator.clipboard.writeText(cmd);
        button.textContent='命令已复制';
        clearTimeout(timer);
        timer=setTimeout(()=>button.textContent='MC 命令',1600);
      }catch{prompt(cfg.game.world+' · 后排落点',cmd)}
    };
  }
  function project(camera){
    if(pins.hidden)return;
    const placed=[],pt=new T.Vector3();
    for(const tag of pins.children){
      pt.copy(tag.world).project(camera);
      const x=(1+pt.x)*innerWidth/2,y=(1-pt.y)*innerHeight/2;
      const w=innerWidth<=540?19:28;
      tag.hidden=Math.abs(pt.x)>1||Math.abs(pt.y)>1||placed.some(([i,j])=>Math.abs(i-x)<w&&Math.abs(j-y)<w*.91);
      if(tag.hidden)continue;
      placed.push([x,y]);
      tag.style.left=x+'px';tag.style.top=y+'px';
    }
  }
  function find(q,add){
    const match=q.match(/^(?:潇湘)?(?:综合教学楼|教学楼)?([abcd])座?(\d)(?:层|楼|f)?(?:开间|教室)?(\d{1,2})$/);
    if(!match)return;
    const id='Teach'+match[1].toUpperCase()+match[2]+'-'+two(match[3]);
    if(rooms[id])add('c/'+id,rooms[id].title+' · 单间剖面',q,-15);
  }
  return {present,project,find,at:id=>rooms[id],section:id=>section(rooms[id])};
}
