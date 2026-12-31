import * as T from './assets/three.js';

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

// Cache only triangles near the walker. Both the overview and loaded detail
// meshes share the same world frame. Reject water, steep faces and large steps.
function terrain(model){
  const down=new V(0,-1,0),ray=new T.Ray(),hit=new V(),end=new V();
  const center=new V(Infinity,0,0),triangles=[],trunks=[];
  const a=new V(),b=new V(),c=new V(),normal=new V();
  let revision=-1;
  const roles=new Set(['ground','land','pitch','underpass','detail','building','works','attachment','fitting','inside','fenestration']);
  function scan(pos){
    if(center.distanceToSquared(pos)<144&&revision===model.revision)return;
    revision=model.revision;center.copy(pos);triangles.length=0;trunks.length=0;
    for(const r of model.records){
      if(r.e.study||r.box.distanceToPoint(pos)>28)continue;
      if(r.e.role==='trees'&&$('tree').checked&&!$('clay').checked){
        trunks.push(new V().setFromMatrixPosition(r.matrix));
        continue;
      }
      if(!roles.has(r.e.role)||r.e.ceiling)continue;
      for(const [q,m] of model.meshes[r.mesh].pieces){
        const v=q.attributes.position,ix=q.index?.array;
        const length=ix?ix.length:v.count;
        const water=m.name==='water';
        for(let i=0;i<length;i+=3){
          a.fromBufferAttribute(v,ix?ix[i]:i).applyMatrix4(r.matrix);
          b.fromBufferAttribute(v,ix?ix[i+1]:i+1).applyMatrix4(r.matrix);
          c.fromBufferAttribute(v,ix?ix[i+2]:i+2).applyMatrix4(r.matrix);
          const x0=Math.min(a.x,b.x,c.x),x1=Math.max(a.x,b.x,c.x);
          if(x0>pos.x+24||x1<pos.x-24)continue;
          const z0=Math.min(a.z,b.z,c.z),z1=Math.max(a.z,b.z,c.z);
          if(z0>pos.z+24||z1<pos.z-24)continue;
          if(Math.min(a.y,b.y,c.y)>pos.y+8||Math.max(a.y,b.y,c.y)<pos.y-6)continue;
          T.Triangle.getNormal(a,b,c,normal);
          triangles.push({x0,x1,z0,z1,a:a.clone(),b:b.clone(),c:c.clone(),walk:Math.abs(normal.y)>.69,water});
        }
      }
    }
  }
  function floor(p,limit=.39){
    let top=-Infinity,wet=false;
    ray.origin.copy(p);ray.origin.y+=limit;
    ray.direction.copy(down);
    for(const t of triangles){
      if(!t.walk||p.x<t.x0||p.x>t.x1||p.z<t.z0||p.z>t.z1)continue;
      if(ray.intersectTriangle(t.a,t.b,t.c,false,hit)&&hit.y>top){
        top=hit.y;wet=t.water;
      }
    }
    return wet?-Infinity:top;
  }
  function range(p,dir,len){
    ray.set(p,dir);end.copy(p).addScaledVector(dir,len);
    const x0=Math.min(p.x,end.x),x1=Math.max(p.x,end.x),z0=Math.min(p.z,end.z),z1=Math.max(p.z,end.z);
    for(const t of triangles){
      if(t.x0>x1||t.x1<x0||t.z0>z1||t.z1<z0||t.water)continue;
      if(ray.intersectTriangle(t.a,t.b,t.c,false,hit))len=Math.min(len,p.distanceTo(hit));
    }
    return len;
  }
  function blocked(p,to){
    for(const trunk of trunks){
      if(Math.abs(p.y-trunk.y)>2)continue;
      const d=(to.x-trunk.x)**2+(to.z-trunk.z)**2;
      if(d<.16&&d<(p.x-trunk.x)**2+(p.z-trunk.z)**2)return true;
    }
    return false;
  }
  return {floor,range,scan,blocked};
}

export function walking(scene,model,draw,leave){
  const {root,pose}=student(),ground=terrain(model),keys=new Set();
  const pos=root.position,next=new V(),dir=new V(),head=new V(),view=new V();
  const hud=$('roam'),pad=$('stick'),knob=pad.firstElementChild;
  let active=false,cam,yaw,pitch,distance,phase,stride,frame,last,first=false;
  let sx=0,sy=0,pointer=null;
  root.visible=false;scene.add(root);
  function place(){
    head.copy(pos);head.y+=first?1.62:1.28;
    view.set(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),-Math.cos(yaw)*Math.cos(pitch));
    const back=first?0:Math.max(0,ground.range(head,view.clone().negate(),distance)-.12);
    root.visible=back>.65;
    cam.position.copy(head).addScaledVector(view,-back);
    cam.lookAt(view.add(head));
    hud.dataset.position=pos.toArray().map(v=>v.toFixed(2)).join(',');
    draw();
  }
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
  function tick(now){
    if(!active)return;
    frame=0;
    const dt=Math.min(.085,(now-last)/1000);last=now;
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
    if(k==='v'&&!e.repeat)return toggle();
    if(!['w','s','a','d','arrowup','arrowdown','arrowleft','arrowright','shift'].includes(k))return;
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
    start(camera,id){
      cam=camera;active=true;hud.hidden=false;
      first=id.startsWith('Teach')&&id!=='Teaching';
      distance=4.7;pitch=first?-.04:-.21;phase=stride=0;
      $('pov').textContent=first?'第三人称':'第一人称';$('spawn').value=id;
      cam.fov=60;cam.updateProjectionMatrix();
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
      release();cancelAnimationFrame(frame);frame=0;active=false;root.visible=false;hud.hidden=true;
    },
    aim(dx,dy){yaw+=dx*.004;pitch=clamp(pitch-dy*.004,-1.08,.62);place()},
    north(){yaw=0;place()},
    zoom(f){distance=clamp(distance/f,1.8,9);place()},
    refresh(){
      if(!active)return;
      ground.scan(pos);
      const h=ground.floor(pos);
      if(h>pos.y-.55)pos.y=h;
      place();
    }
  };
}
