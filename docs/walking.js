import * as T from './assets/three.js';
import {heading,navigatorFor,trip} from './journey.js';

const $=id=>document.getElementById(id);
const V=T.Vector3, clamp=T.MathUtils.clamp;
export const starts={PortalD:'潇湘 · D 座草坡',Teaching:'潇湘 · 教学楼前',Third:'麓南 · 三教前坪',Hall:'麓南 · 礼堂',Gate:'岳麓山 · 牌楼',Entrance:'岳麓山 · 民主楼',MineFront:'岳麓山 · 采矿楼前坪'};

function student(){
  const root=new T.Group(),body=new T.Group(),limbs=[];
  root.add(body);
  function part(parent,geo,color,x,y,z){
    const obj=new T.Mesh(geo,new T.MeshStandardMaterial({color,roughness:.76}));
    obj.position.set(x,y,z);
    obj.castShadow=true;
    parent.add(obj);
    return obj;
  }
  function oval(parent,c,x,y,z,w,h,d){
    const m=part(parent,new T.SphereGeometry(1,16,12),c,x,y,z);
    m.scale.set(w,h,d);
    return m;
  }
  const coat=0xd85e31,denim=0x263b53,skin=0xeab993,hair=0x302622;
  part(body,new T.CylinderGeometry(.198,.174,.53,14),coat,0,1.146,0).scale.z=.78;
  oval(body,coat,0,1.34,.04,.225,.112,.187);
  oval(body,skin,0,1.552,0,.143,.176,.143);
  oval(body,hair,0,1.627,.028,.158,.138,.161);
  oval(body,hair,0,1.55,.092,.142,.136,.086);
  oval(body,0x127069,0,1.713,.01,.166,.087,.17);
  oval(body,0x126059,0,1.675,-.132,.154,.017,.116);
  oval(body,0x174740,0,1.148,.18,.174,.24,.108);
  oval(body,0x2b766e,0,1.056,.25,.146,.102,.072);
  part(body,new T.BoxGeometry(.071,.043,.014),0xffcf72,0,1.228,.284);
  for(const s of [-1,1]){
    oval(body,hair,s*.055,1.557,-.133,.012,.016,.01);
    oval(body,0x1b4f4b,s*.133,1.261,-.086,.032,.165,.055);
    const leg=new T.Group(),knee=new T.Group(),arm=new T.Group(),elbow=new T.Group();
    body.add(leg,arm);leg.add(knee);arm.add(elbow);
    leg.position.set(.095*s,.926,0);knee.position.y=-.422;
    arm.position.set(.224*s,1.334,0);elbow.position.y=-.293;
    part(leg,new T.CapsuleGeometry(.091,.31,4,10),denim,0,-.202,0);
    part(knee,new T.CapsuleGeometry(.076,.313,4,10),denim,0,-.189,0);
    oval(knee,0xf7ecd9,0,-.424,-.048,.09,.075,.154);
    part(arm,new T.CapsuleGeometry(.079,.192,4,10),coat,0,-.115,0);
    part(elbow,new T.CapsuleGeometry(.065,.159,4,10),coat,0,-.096,0);
    oval(elbow,skin,0,-.251,0,.056,.077,.056);
    limbs.push({s,leg,knee,arm,elbow});
  }
  const shade=part(root,new T.CircleGeometry(.32,24),0x1a2623,0,.035,0);
  shade.rotation.x=-Math.PI/2;
  shade.material=new T.MeshBasicMaterial({color:0x1b2728,transparent:true,opacity:.22,depthWrite:false});
  shade.castShadow=false;
  return {root,pose(phase,stride){
    body.position.y=stride*(.028*Math.abs(Math.sin(phase))-.018);
    for(const {s,leg,knee,arm,elbow} of limbs){
      const swing=s*Math.sin(phase)*stride;
      leg.rotation.x=.49*swing;
      knee.rotation.x=-.67*Math.max(0,s*Math.cos(phase))*stride;
      arm.rotation.x=-.42*swing;
      elbow.rotation.x=.15+.38*stride;
    }
  }};
}

// Instance transforms change as the user moves between scenes. Index each
// shared geometry in its own coordinates, so rows of the same desk, window
// or seat share one spatial index. A streamed replacement gets its own key.
const indices=new WeakMap();
function faceIndex(q){
  let entry=indices.get(q);
  if(entry)return entry;
  if(!q.boundingBox)q.computeBoundingBox();
  const {min,max}=q.boundingBox,xyz=q.attributes.position.array,ix=q.index?.array;
  const count=(ix?ix.length:q.attributes.position.count)/3;
  const bounds=new Float32Array(count*6);
  const n=Math.min(96,Math.max(1,Math.floor(Math.sqrt(count/10))));
  const scale=n/Math.max(max.x-min.x,max.z-min.z,.001);
  const col=x=>clamp(Math.floor((x-min.x)*scale),0,n-1);
  const row=z=>clamp(Math.floor((z-min.z)*scale),0,n-1);
  const cells=new Array(n*n),wide=[];
  for(let face=0;face<count;face++){
    const i=face*3,u=ix?ix[i]*3:i*3,v=ix?ix[i+1]*3:u+3,w=ix?ix[i+2]*3:u+6;
    const j=face*6;
    for(let k=0;k<3;k++){
      const a=xyz[u+k],b=xyz[v+k],c=xyz[w+k];
      bounds[j+k]=Math.min(a,b,c);
      bounds[j+k+3]=Math.max(a,b,c);
    }
    const left=col(bounds[j]),right=col(bounds[j+3]),top=row(bounds[j+2]),bottom=row(bounds[j+5]);
    // A large paving or terrain triangle can span hundreds of cells.
    if((right-left+1)*(bottom-top+1)>36){wide.push(face);continue}
    for(let z=top;z<=bottom;z++)for(let x=left;x<=right;x++)
      (cells[z*n+x]??=[]).push(face);
  }
  entry={col,row,n,cells,wide,bounds,ix,xyz};
  indices.set(q,entry);
  return entry;
}

function terrain(model,showTrees){
  const center=new V(Infinity,0,0),near=[],trunks=[];
  const ray=new T.Ray(),hit=new V(),end=new V(),start=new V();
  const a=new V(),b=new V(),c=new V(),normal=new V(),target=new V();
  const segment=new T.Box3(),local=new T.Box3();
  const roles=new Set(['ground','land','pitch','underpass','detail','building','works','attachment','fitting','inside','fenestration']);
  let revision=-1;
  function scan(pos){
    if(center.distanceToSquared(pos)<25&&revision===model.revision)return;
    revision=model.revision;center.copy(pos);near.length=0;trunks.length=0;
    const trees=showTrees();
    // 5 m of walking before the next scan, 9 m maximum following camera.
    for(const r of model.records){
      if(r.e.study||r.box.distanceToPoint(pos)>16)continue;
      if(r.e.role==='trees'&&trees){
        trunks.push(new V().setFromMatrixPosition(r.matrix));
      }else if(roles.has(r.e.role)&&!r.e.ceiling){
        near.push({r,inverse:r.matrix.clone().invert(),norm:new T.Matrix3().getNormalMatrix(r.matrix)});
      }
    }
  }
  let best,wet;
  function test(list,data,object,down,water,p){
    const {bounds,ix,xyz}=data;
    const lo=local.min,hi=local.max;
    for(const face of list){
      const j=face*6;
      if(bounds[j]>hi.x||bounds[j+3]<lo.x||bounds[j+1]>hi.y||bounds[j+4]<lo.y||
         bounds[j+2]>hi.z||bounds[j+5]<lo.z)continue;
      const i=face*3;
      a.fromArray(xyz,ix?ix[i]*3:i*3);
      b.fromArray(xyz,ix?ix[i+1]*3:i*3+3);
      c.fromArray(xyz,ix?ix[i+2]*3:i*3+6);
      if(!ray.intersectTriangle(a,b,c,false,hit))continue;
      hit.applyMatrix4(object.r.matrix);
      if(down){
        if(hit.y<=best||hit.y<target.y)continue;
        T.Triangle.getNormal(a,b,c,normal).applyNormalMatrix(object.norm);
        if(Math.abs(normal.y)>.69){best=hit.y;wet=water}
      }else best=Math.min(best,hit.distanceTo(p));
    }
  }
  function query(p,down){
    segment.makeEmpty().expandByPoint(p).expandByPoint(target);
    for(const object of near){
      const {r,inverse}=object;
      if(!segment.intersectsBox(r.box))continue;
      start.copy(p).applyMatrix4(inverse);
      end.copy(target).applyMatrix4(inverse);
      local.makeEmpty().expandByPoint(start).expandByPoint(end).expandByScalar(1e-7);
      ray.origin.copy(start);
      ray.direction.subVectors(end,start).normalize();
      for(const [q,m] of model.meshes[r.mesh].pieces){
        const water=m.name==='water';
        if(!down&&water)continue;
        if(!q.boundingBox)q.computeBoundingBox();
        if(!local.intersectsBox(q.boundingBox))continue;
        const data=faceIndex(q);
        const {col,row,n,cells,wide}=data;
        const x0=col(local.min.x),x1=col(local.max.x),z0=row(local.min.z),z1=row(local.max.z);
        for(let z=z0;z<=z1;z++)for(let x=x0;x<=x1;x++){
          const list=cells[z*n+x];
          if(list)test(list,data,object,down,water,p);
        }
        if(wide.length)test(wide,data,object,down,water,p);
      }
    }
  }
  const high=new V();
  function floor(p,limit=.39){
    best=-Infinity;wet=false;
    high.copy(p);high.y+=limit;
    target.copy(p);target.y-=6;
    query(high,true);
    return wet?-Infinity:best;
  }
  function range(p,dir,len){
    target.copy(p).addScaledVector(dir,len);
    best=len;query(p,false);return best;
  }
  function blocked(p,to){
    for(const trunk of trunks){
      if(Math.abs(p.y-trunk.y)>2)continue;
      const d=(to.x-trunk.x)**2+(to.z-trunk.z)**2;
      if(d<.16&&d<(p.x-trunk.x)**2+(p.z-trunk.z)**2)return true;
    }
    return false;
  }
  function ready(pos){
    for(const {r} of near){
      const m=model.meshes[r.mesh];
      if(m.page&&!m.detailed&&r.box.distanceToPoint(pos)<5)return false;
    }
    return true;
  }
  return {floor,range,scan,blocked,ready};
}

// Used by keyboard, joystick, the guided walk and the GLB route check.
export function locomotion(model,pos=new V(),showTrees=()=>true){
  const ground=terrain(model,showTrees);
  const next=new V(),dir=new V(),head=new V();
  function step(dx,dz){
    const len=Math.hypot(dx,dz);
    if(len<1e-6)return false;
    dir.set(dx/len,0,dz/len);
    for(const height of [.46,1.42]){
      head.copy(pos);head.y+=height;
      if(ground.range(head,dir,len+.22)<len+.218)return false;
    }
    next.copy(pos);next.x+=dx;next.z+=dz;
    if(ground.blocked(pos,next))return false;
    const h=ground.floor(next);
    if(h<pos.y-.55)return false;
    next.y=h;pos.copy(next);return true;
  }
  return {ground,pos,step};
}

export function walking(scene,model,draw,leave){
  const {root,pose}=student(),keys=new Set();
  const {pos,ground,step}=locomotion(model,root.position,()=>$('tree').checked&&!$('clay').checked);
  const head=new V(),view=new V(),up=new V(0,1,0);
  const hud=$('roam'),pad=$('stick'),knob=pad.firstElementChild;
  let active=false,cam,yaw,pitch,distance,phase,stride,frame,last,first=false;
  let sx=0,sy=0,pointer=null;
  root.visible=false;scene.add(root);
  let nav=null,plan,paused=false,fast=false,finished=false,eyeY;
  const box=$('routeGuide'),selectLeg=$('walkLeg'),pause=$('pauseTrip');
  function updateTrip(){
    selectLeg.selectedIndex=nav.leg;
    $('nextLeg').disabled=nav.leg===plan.route.length-1;
    $('walkDistance').textContent='余 '+Math.ceil(nav.left)+' 米';
    $('walkProgress').value=1-nav.left/plan.total;
    pause.textContent=finished?'重走':paused?'继续':'暂停';
    $('walkingStatus').textContent=finished?'已到达':paused?'已暂停':ground.ready(pos)?'行进中':'加载楼层';
  }
  function seek(i){
    nav.seek(i);
    finished=false;
    ground.scan(pos);
    eyeY=pos.y;
    yaw=heading(pos,nav.look());
    pitch=-.085;
    root.rotation.y=-yaw;
    updateTrip();place();wake();
  }
  function guideTo(id){
    plan=trip(model.config,id);
    nav=navigatorFor(plan,pos,step);
    box.hidden=false;
    paused=fast=false;
    $('tempo').textContent='1×';
    $('walkGoal').textContent=plan.title;
    selectLeg.replaceChildren(...plan.route.map((s,i)=>new Option((i+1)+' · '+s.label,i)));
    seek(0);
  }
  function free(){
    nav=null;box.hidden=true;
    $('pov').textContent=first?'第三人称':'第一人称';
    $('walkingStatus').textContent='';
  }
  function follow(dt){
    ground.scan(pos);
    if(!ground.ready(pos)||paused){updateTrip();return}
    if(!nav.done&&!nav.advance(dt*(fast?3.9:1.95))){
      paused=true;updateTrip();$('walkingStatus').textContent='前方受阻';place();return;
    }
    const aim=nav.look();
    let angle=0;
    if(aim){
      const diff=heading(pos,aim)-yaw;
      angle=Math.atan2(Math.sin(diff),Math.cos(diff));
      const easing=1-Math.exp(-dt*(nav.done?5:9));
      yaw+=clamp(angle*easing,-dt*3.9,dt*3.9);
      const slope=nav.done?Math.atan2(aim.y-pos.y-1.62,Math.hypot(aim.x-pos.x,aim.z-pos.z)):
        clamp((aim.y-pos.y)*.42-.08,-.32,.17);
      pitch+=(slope-pitch)*easing;
    }
    // The feet stand directly on the meshed steps. Ease the eye up or
    // down each riser, without projecting the route through the slab.
    eyeY+=(pos.y-eyeY)*(1-Math.exp(-dt*14));
    root.rotation.y=-yaw;
    phase+=dt*(fast?12:8);
    stride=clamp(stride+(nav.done?-1:1)*dt*9,0,1);
    pose(phase,stride);
    if(nav.done&&Math.abs(angle)<.003&&stride===0){
      eyeY=pos.y;paused=finished=true;
    }
    updateTrip();place();
    if(!paused)frame=requestAnimationFrame(tick);
  }
  $('endTrip').onclick=leave;
  $('resumeFree').onclick=()=>{free();place()};
  $('tempo').onclick=()=>{fast=!fast;$('tempo').textContent=fast?'2×':'1×'};
  pause.onclick=()=>{
    if(finished){paused=false;seek(0);return}
    paused=!paused;updateTrip();wake();
  };
  selectLeg.onchange=()=>{selectLeg.blur();seek(selectLeg.selectedIndex)};
  $('nextLeg').onclick=()=>seek(nav.leg+1);
  function place(){
    head.copy(pos);head.y=(nav?eyeY:pos.y)+(first?1.62:1.28);
    view.set(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),-Math.cos(yaw)*Math.cos(pitch));
    const back=first?0:Math.max(0,ground.range(head,view.clone().negate(),distance)-.12);
    root.visible=back>.65;
    cam.position.copy(head).addScaledVector(view,-back);
    cam.lookAt(view.add(head));
    hud.dataset.position=pos.toArray().map(v=>v.toFixed(2)).join(',');
    draw();
  }
  function tick(now){
    if(!active)return;
    frame=0;
    const dt=Math.min(.085,(now-last)/1000);last=now;
    if(nav)return follow(dt);
    const key=(a,b)=>Number(keys.has(a)||keys.has(b));
    const x=sx+key('d','arrowright')-key('a','arrowleft');
    const z=sy+key('w','arrowup')-key('s','arrowdown');
    const speed=keys.has('shift')||Math.hypot(sx,sy)>.86?4.5:1.95;
    const d=dt*speed/Math.max(1,Math.hypot(x,z));
    const dx=(x*Math.cos(yaw)+z*Math.sin(yaw))*d,dz=(x*Math.sin(yaw)-z*Math.cos(yaw))*d;
    ground.scan(pos);
    let moved=false;
    const n=Math.max(1,Math.ceil(Math.hypot(dx,dz)/.14));
    for(let i=0;i<n;i++)moved=step(dx/n,dz/n)||step(dx/n,0)||step(0,dz/n)||moved;
    if(moved){
      root.rotation.y=Math.atan2(-dx,-dz);
      phase+=dt*(speed>3?12:8);
    }
    stride=clamp(stride+(moved?1:-1)*dt*9,0,1);
    pose(phase,stride);place();
    if(x||z||stride)frame=requestAnimationFrame(tick);
  }
  function wake(){
    if(active&&!frame){last=performance.now();frame=requestAnimationFrame(tick)}
  }
  function release(){
    pointer=null;sx=sy=0;knob.style.transform='';keys.clear();
  }
  function toggle(){
    first=!first;
    $('pov').textContent=first?'第三人称':'第一人称';
    pitch=first?-.04:-.21;
    place();
  }
  $('pov').onclick=toggle;
  $('quit').onclick=leave;
  addEventListener('keydown',e=>{
    if(!active||e.ctrlKey||e.metaKey||e.altKey||e.target.matches('input,textarea,select'))return;
    const k=e.key.toLowerCase();
    if(k==='escape'){e.stopImmediatePropagation();return leave()}
    if(nav&&k===' '&&!e.repeat&&e.target.tagName!=='BUTTON'){e.preventDefault();pause.click();return}
    if(k==='v'&&!e.repeat)return toggle();
    if(!['w','s','a','d','arrowup','arrowdown','arrowleft','arrowright','shift'].includes(k))return;
    if(nav)free();
    e.preventDefault();keys.add(k);wake();
  });
  addEventListener('keyup',e=>keys.delete(e.key.toLowerCase()));
  addEventListener('blur',release);
  function stick(e){
    if(pointer!==e.pointerId)return;
    const b=pad.getBoundingClientRect(),x=e.clientX-b.left-b.width/2,y=e.clientY-b.top-b.height/2;
    const scale=Math.max(36,Math.hypot(x,y));
    sx=x/scale;sy=-y/scale;
    knob.style.transform='translate('+sx*36+'px,'+(-sy*36)+'px)';
    wake();
  }
  pad.onpointerdown=e=>{pointer=e.pointerId;pad.setPointerCapture(pointer);stick(e)};
  pad.onpointermove=stick;
  pad.onlostpointercapture=pad.onpointercancel=pad.onpointerup=e=>{if(pointer===e.pointerId)release()};
  return {
    get active(){return active},
    // Floor slabs and roofs above the walker determine the lighting.
    // Use the body, even when the following camera crosses a doorway.
    covered(){return ground.range(head,up,12)<12},
    start(camera,id,goal){
      cam=camera;active=true;hud.hidden=false;
      first=!!goal||id.startsWith('Teach')&&id!=='Teaching';
      distance=4.7;pitch=first?-.04:-.21;phase=stride=0;
      $('pov').textContent=first?'第三人称':'第一人称';$('spawn').value=id;
      cam.fov=60;cam.updateProjectionMatrix();
      if(goal)return guideTo(goal);
      yaw=-cam.rotation.y;
      pos.copy(cam.position);
      // Start on the approach to the entrance rather than across the road.
      if(id==='Teaching')pos.z=371;
      ground.scan(pos);
      // An interior eye point already knows the floor, even when the web
      // client has not received its mesh yet. Avoid spawning one level down.
      if(first)pos.y-=1.62;
      const h=ground.floor(pos,first? .29:0);
      if(first){if(Math.abs(h-pos.y)<.38)pos.y=h}
      else pos.y=Number.isFinite(h)&&h>pos.y-5?h:pos.y-1.65;
      root.rotation.y=-yaw;pose(0,0);place();
    },
    stop(){
      free();release();cancelAnimationFrame(frame);frame=0;active=false;root.visible=false;hud.hidden=true;
    },
    aim(dx,dy){
      if(nav&&!paused){paused=true;updateTrip()}
      yaw+=dx*.004;pitch=clamp(pitch-dy*.004,-1.08,.62);place()},
    north(){if(nav){paused=true;updateTrip()}yaw=0;place()},
    zoom(f){distance=clamp(distance/f,1.8,9);place()},
    refresh(){
      if(!active)return;
      ground.scan(pos);
      const h=ground.floor(pos);
      if((!nav||ground.ready(pos))&&h>pos.y-.55)pos.y=h;
      if(nav&&!paused)wake();
      place();
    }
  };
}
