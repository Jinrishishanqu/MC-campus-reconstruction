import * as T from './assets/three.js';
import {OrbitControls} from './assets/orbit.js';
const $ = id => document.getElementById(id);
const scene = new T.Scene(), targets = [], batches = [], forests = [];
const school = {XX:'潇湘',LN:'麓南',YL:'岳麓山',LINK:'校际'};
const labels = {Plan:'潇湘平面',Smart:'智能信息大楼',West:'西南片区',Humanities:'文科楼',Public:'公共教学楼',CrossDiscipline:'交叉学科楼',Medical:'医学生命科学楼',Physics:'物理楼',Arts:'建筑与艺术楼',Chemistry:'化学楼',Faculties:'东南院系楼群',Science:'岳麓山西片区',Shenghua:'升华雕塑',OldLibrary:'老图书馆片区'};
const vec = ([x,y,z]) => new T.Vector3(x,z,-y);
const rad = T.MathUtils.degToRad;
const small = matchMedia('(max-width:660px)');
let renderer, camera, controls, config, current, resizeCamera, scheduled=false;
let clay, selected, focusBox, sun;
const displayName=(e,name)=>name.startsWith(school[e.campus])?name:school[e.campus]+' · '+name;
const fail = err => {
  console.error(err);
  $('splash').hidden=false;
  $('state').textContent='加载失败，请检查网络和浏览器 WebGL 2 支持。'+err.message;
  $('load').hidden=true;
  $('retry').hidden=false;
  $('retry').onclick=()=>location.reload();
};
async function get(path) {
  const r=await fetch('./assets/'+path);
  if (!r.ok) throw Error(path+' '+r.status);
  return r;
}
async function loadScene() {
  config=await (await get('views.json')).json();
  const {size,sha256}=config;
  $('ver').textContent=config.version;
  $('load').max=size;
  $('load').value=0;
  let count=0;
  const stream=(await get('campus.bin?v='+sha256.slice(0,12))).body
    .pipeThrough(new TransformStream({transform(chunk,c){
      count+=chunk.length;
      $('load').value=count;
      $('state').textContent='下载三维模型　'+(count/1e6).toFixed(1)+' / '+(size/1e6).toFixed(1)+' MB';
      c.enqueue(chunk);
    }})).pipeThrough(new DecompressionStream('gzip'));
  const data=await new Response(stream).arrayBuffer();
  $('state').textContent='正在组装 '+config.buildings+' 个建筑分件和地形…';
  if(crypto.subtle) {
    const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',data));
    if(Array.from(digest,n=>n.toString(16).padStart(2,'0')).join('')!==sha256)
      throw Error('快照校验失败，请刷新页面');
  }
  const sizeJSON=new DataView(data).getUint32(12,true);
  const g=JSON.parse(new TextDecoder().decode(new Uint8Array(data,20,sizeJSON)));
  const offset=i=>28+sizeJSON+(g.bufferViews[i].byteOffset||0);
  const bitmap=await Promise.all(g.images.map(async im=>{
    const bytes=new Uint8Array(data,offset(im.bufferView),g.bufferViews[im.bufferView].byteLength);
    const pic=await createImageBitmap(new Blob([bytes],{type:im.mimeType}),{colorSpaceConversion:'none'});
    const tex=new T.Texture(pic);
    tex.wrapS=tex.wrapT=T.RepeatWrapping;
    tex.flipY=false;
    tex.needsUpdate=true;
    return tex;
  }));
  const texture=info=>info?bitmap[g.textures[info.index].source]:null;
  const materials=g.materials.map(m=>{
    const p=m.pbrMetallicRoughness||{}, [r,b,c,a]=p.baseColorFactor||[1,1,1,1];
    const map=texture(p.baseColorTexture);
    if(map)map.colorSpace=T.SRGBColorSpace;
    const n=m.normalTexture?.scale??1;
    return new T.MeshStandardMaterial({
      color:new T.Color(r,b,c),map,roughness:p.roughnessFactor??1,
      metalness:p.metallicFactor??1,side:T.DoubleSide,
      normalMap:texture(m.normalTexture),normalScale:new T.Vector2(n,n),
      opacity:a,transparent:m.alphaMode==='BLEND',depthWrite:m.alphaMode!=='BLEND',
      alphaTest:m.alphaMode==='MASK'?(m.alphaCutoff??.5):0
    });
  });
  const attr=i=>{
    const a=g.accessors[i],n={SCALAR:1,VEC2:2,VEC3:3}[a.type];
    const C={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType];
    return new T.BufferAttribute(new C(data,offset(a.bufferView)+(a.byteOffset||0),a.count*n),n);
  };
  const geo=g.meshes.map(m=>m.primitives.map(p=>{
    const q=new T.BufferGeometry();
    for(const [src,dst] of [['POSITION','position'],['NORMAL','normal'],['TEXCOORD_0','uv']])
      if(p.attributes[src]!=null)q.setAttribute(dst,attr(p.attributes[src]));
    q.setIndex(attr(p.indices));
    q.computeBoundingBox();
    return [q,materials[p.material]];
  }));
  const trees=new Map();
  for(const node of g.nodes){
    const {mesh,extras:e,name}=node;
    const root=new T.Group();
    if(node.translation)root.position.fromArray(node.translation);
    if(node.rotation)root.quaternion.fromArray(node.rotation);
    if(node.scale)root.scale.fromArray(node.scale);
    root.updateMatrix();
    if(e.role==='trees'){
      const key=[mesh,Math.floor(root.position.x/110),Math.floor(root.position.z/110)].join('/');
      if(!trees.has(key))trees.set(key,{mesh,list:[]});
      trees.get(key).list.push(root.matrix);
      continue;
    }
    for(const [q,mat] of geo[mesh]){
      const obj=new T.Mesh(q,mat);
      obj.castShadow=!mat.transparent;
      obj.receiveShadow=true;
      obj.userData.base=mat;
      root.add(obj);
    }
    scene.add(root);
    batches.push({root,e,name});
    if(e.role==='building')targets.push({root,e,name});
  }
  // A single instanced proxy per distant tree keeps the overview usable.
  const proxy=new T.IcosahedronGeometry(1,0);
  const far=new T.InstancedMesh(proxy,new T.MeshLambertMaterial(),g.nodes.length);
  const temp=new T.Matrix4(),shape=new T.Matrix4().makeScale(3.64,3.23,3.64).setPosition(0,6.1,0);
  const palette=['#4d713d','#628343','#718847','#506e49'].map(c=>new T.Color(c));
  const groups=new Map();
  for(const {mesh,list} of trees.values()){
    if(!groups.has(mesh))groups.set(mesh,[]);
    groups.get(mesh).push(...list);
  }
  for(const [mesh,list] of groups){
    const parts=geo[mesh].map(([q,m])=>{
      const obj=new T.InstancedMesh(q,m,list.length);
      obj.frustumCulled=false;
      scene.add(obj);
      return obj;
    });
    forests.push({list,parts,mesh});
  }
  far.frustumCulled=false;
  scene.add(far);
  return ()=>{
    let index=0;
    const active=$('tree').checked&&!$('clay').checked;
    const eye=camera.isPerspectiveCamera?camera.position:controls.target;
    const radius=camera.isPerspectiveCamera?150:camera.right/camera.zoom<205?178:0;
    for(const {list,parts,mesh} of forests){
      let close=0;
      if(active)for(const matrix of list){
        const a=matrix.elements;
        if((eye.x-a[12])**2+(eye.z-a[14])**2<radius*radius){
          for(const part of parts)part.setMatrixAt(close,matrix);
          close++;
        }else{
          far.setMatrixAt(index,temp.multiplyMatrices(matrix,shape));
          far.setColorAt(index++,palette[mesh%4]);
        }
      }
      for(const part of parts){
        part.count=close;
        part.visible=close>0;
        part.instanceMatrix.needsUpdate=true;
      }
    }
    far.count=index;
    far.visible=index>0;
    far.instanceMatrix.needsUpdate=true;
    if(far.instanceColor)far.instanceColor.needsUpdate=true;
  };
}

let updateTrees;
function draw(){
  if(scheduled)return;
  scheduled=true;
  requestAnimationFrame(()=>{
    scheduled=false;
    updateTrees();
    renderer.render(scene,camera);
    $('splash').hidden=true;
  });
}
function layers(){
  renderer.shadowMap.needsUpdate=true;
  for(const {root,e,name} of batches){
    const id=e.parent_osm||e.osm;
    root.visible=!(e.role==='ridge'&&!$('ridge').checked ||
      e.role==='works'&&!$('works').checked ||
      e.role==='planting'&&(!$('tree').checked||$('clay').checked) ||
      current==='a/Lecture'&&id==='way/272333087' ||
      ['a/Court','a/Swim'].includes(current)&&
      (['way/983556518','way/1253865410','way/1253865411'].includes(id)||name.includes('两馆广场')));
    for(const obj of root.children)obj.material=$('clay').checked?clay:obj.userData.base;
  }
  draw();
}
function menu(show){
  $('panel').hidden=!show;
  $('menu').textContent=show?'收起':'浏览';
  $('menu').setAttribute('aria-expanded',show);
}
function openView(key){
  let [mode,id]=key.split('/'), title, info, target, size, tilt, az, ratio;
  let eye,lens;
  selected=null;
  if(mode==='s'&&Object.hasOwn(config.street,id)){
    [title,eye,target,lens]=config.street[id];
  }else if(mode==='b'&&targets[Number(id)]){
    selected=targets[Number(id)];
    const box=new T.Box3().setFromObject(selected.root);
    const center=box.getCenter(new T.Vector3());
    target=[center.x,-center.z,center.y];
    size=Math.max(48,box.getSize(new T.Vector3()).length()*1.5);
    az=17;tilt=28;ratio=.72;
    title=displayName(selected.e,selected.name);
    info=[selected.e.basis,selected.e.notes].filter(Boolean).join('。');
  }else{
    if(mode!=='a'||!Object.hasOwn(config.aerial,id))return openView('a/Trio');
    [title,target,size,az,tilt,ratio]=config.aerial[id];
    title=labels[id]||title;
  }
  current=key;
  if(focusBox){scene.remove(focusBox);focusBox.dispose();focusBox=null}
  if(selected){
    focusBox=new T.BoxHelper(selected.root,0xc46526);
    scene.add(focusBox);
  }
  $('ridge').checked=mode==='s'||id==='Mountain';
  $('sky').value=mode==='a'?id:'';
  $('walk').value=mode==='s'?id:'';
  $('note').replaceChildren(document.createElement('strong'),document.createTextNode(info||'地貌按公开高程拟合，建筑细节与在建状态取自不同时间的资料。'));
  $('note').firstChild.textContent=title;
  for(const b of $('tabs').children)b.classList.toggle('active',b.dataset.id===id);
  controls?.dispose();
  const t=vec(target);
  renderer.shadowMap.enabled=Boolean(eye||size<430);
  const r=eye?90:Math.max(size*.65,55);
  sun.target.position.copy(t);
  sun.position.set(-500,850,420).add(t);
  Object.assign(sun.shadow.camera,{left:-r,right:r,top:r,bottom:-r,near:1,far:2200});
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.normalBias=r/1200;
  if(eye){
    camera=new T.PerspectiveCamera(55,1,.1,8400);
    camera.position.copy(vec(eye));
    resizeCamera=a=>{
      camera.aspect=a;
      camera.fov=T.MathUtils.radToDeg(2*Math.atan(18/lens/Math.max(a,1.22)));
    };
  }else{
    camera=new T.OrthographicCamera(-1,1,1,-1,.1,12000);
    camera.position.setFromSphericalCoords(4800,rad(90-tilt),rad(az)).add(t);
    resizeCamera=a=>{
      const side=!$('panel').hidden&&!small.matches?320:0;
      const w=size*Math.max(innerWidth/(innerWidth-side),a*ratio)*.53;
      camera.left=-w;camera.right=w;camera.top=w/a;camera.bottom=-w/a;
      if(side)camera.setViewOffset(innerWidth,innerHeight,-side/2,0,innerWidth,innerHeight);
      else camera.clearViewOffset();
    };
  }
  controls=new OrbitControls(camera,renderer.domElement);
  controls.target.copy(t);
  controls.maxPolarAngle=Math.PI*.49999;
  controls.zoomToCursor=true;
  controls.minDistance=.6;controls.maxDistance=6000;
  controls.minZoom=.1;controls.maxZoom=Math.max(12,(size||10)/4);
  controls.update();
  controls.addEventListener('change',draw);
  if(small.matches)menu(false);
  history.replaceState(null,'','#'+key);
  resize();
  layers();
}
function resize(){
  renderer.setSize(innerWidth,innerHeight);
  resizeCamera(innerWidth/innerHeight);
  camera.updateProjectionMatrix();
  draw();
}
function wire(){
  for(const [id,text] of Object.entries({Trio:'全景',Campus:'潇湘',Lunan:'麓南',Yuelu:'岳麓山'})){
    const b=document.createElement('button');
    b.textContent=text;b.dataset.id=id;b.onclick=()=>openView('a/'+id);
    $('tabs').append(b);
  }
  for(const [name,mode,data] of [['sky','a',config.aerial],['walk','s',config.street]]){
    const el=$(name);
    el.add(new Option('选择视角…',''));
    for(const [key,[caption]] of Object.entries(data))
      el.add(new Option(mode==='a'?labels[key]||caption:caption,key));
    el.onchange=()=>{if(el.value)openView(mode+'/'+el.value)};
  }
  $('search').oninput=()=>{
    const hits=$('hits');
    hits.replaceChildren();
    const norm=x=>x.toLowerCase().replace(/\s/g,'').replace('三教','第三教').replace('新校区','潇湘').replace('南校区','麓南').replace('校本部','岳麓山');
    const q=norm($('search').value);
    if(!q)return;
    targets.forEach(({name,e},index)=>{
      const text=displayName(e,name);
      if(!norm(text).includes(q))return;
      const b=document.createElement('button');b.textContent=text;
      b.onclick=()=>{hits.replaceChildren();$('search').value='';openView('b/'+index)};
      hits.append(b);
    });
    if(!hits.childElementCount)hits.textContent='没有匹配的建筑，试试更短的名称。';
  };
  $('menu').onclick=()=>{menu($('panel').hidden);resize()};
  $('reset').onclick=()=>openView(current);
  $('share').onclick=async()=>{
    try{
      await navigator.clipboard.writeText(location.href);
      $('share').textContent='已复制预设链接';
      setTimeout(()=>$('share').textContent='复制视角链接',1700);
    }catch{prompt('复制预设视角链接',location.href)}
  };
  $('options').onchange=layers;
  addEventListener('resize',resize);
  addEventListener('hashchange',()=>openView(location.hash.slice(1)));
  openView(location.hash.slice(1)||'a/Trio');
}
async function start(){
  renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'});
  renderer.setPixelRatio(Math.min(1.5,devicePixelRatio));
  $('stage').append(renderer.domElement);
  scene.background=new T.Color(0xdbe9ef);
  scene.add(new T.HemisphereLight(0xfffaff,0xded7c8,1.92));
  sun=new T.DirectionalLight(0xfff5df,2.13);
  renderer.shadowMap.autoUpdate=false;
  renderer.shadowMap.type=T.PCFShadowMap;
  sun.castShadow=true;
  sun.shadow.mapSize.set(2048,2048);
  sun.shadow.bias=-.000018;
  scene.add(sun.target);
  sun.position.set(-5,8,4);
  scene.add(sun);
  clay=new T.MeshStandardMaterial({color:0xe1dbce,roughness:1,side:T.DoubleSide});
  updateTrees=await loadScene();
  wire();
}
if(location.protocol!=='file:')start().catch(fail);
