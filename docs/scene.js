// Only the flat GLB layout validated in campus/preview.py is accepted.
// Coordinates in project files are east, north, height. Three.js is Y-up.
import * as T from './assets/three.js';

export const vec = ([x,y,z]) => new T.Vector3(x,z,-y);
const $ = id => document.getElementById(id);
const EMPTY=new T.Vector3(), ONE=new T.Vector3(1,1,1);
const rotation=new T.Quaternion();

async function get(path) {
  const response=await fetch('./assets/'+path,{cache:'no-cache'});
  if(!response.ok)throw Error(path+' '+response.status);
  return response;
}

function embedded(node){
  // Decode a bounded block at a time. Base64 is aligned to four characters.
  let offset=0, raw=node.textContent;
  node.remove();
  return new ReadableStream({
    pull(controller){
      if(offset>=raw.length){raw='';controller.close();return}
      const block=atob(raw.slice(offset,offset+262144));
      offset+=262144;
      const bytes=new Uint8Array(block.length);
      for(let i=0;i<block.length;++i)bytes[i]=block.charCodeAt(i);
      controller.enqueue(bytes);
    }
  });
}

async function readModel(){
  const local=$('localConfig');
  const cfg=local?JSON.parse(local.textContent):await (await get('views.json')).json();
  const {size,sha256,rawBytes}=cfg;
  const progress=$('load');
  progress.max=size;
  progress.value=0;
  const source=local?embedded($('localModel')):(await get('campus.bin?v='+sha256.slice(0,12))).body;
  let count=0;
  const reader=source.pipeThrough(new TransformStream({transform(chunk,c){
    count+=chunk.length;
    progress.value=count;
    $('state').textContent=(local?'读取模型　':'下载模型　')+(count/1e6).toFixed(1)+' / '+(size/1e6).toFixed(1)+' MB';
    c.enqueue(chunk);
  }})).pipeThrough(new DecompressionStream('gzip')).getReader();
  const bytes=new Uint8Array(rawBytes);
  let pos=0;
  for(;;){
    const {done,value}=await reader.read();
    if(done)break;
    bytes.set(value,pos);
    pos+=value.length;
  }
  if(pos!==rawBytes||count!==size)throw Error('模型包长度与视角清单不符，请刷新页面。');
  $('state').textContent='正在组装 '+cfg.buildings+' 个建筑分件与地形…';
  if(crypto.subtle){
    const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
    if(Array.from(hash,n=>n.toString(16).padStart(2,'0')).join('')!==sha256)
      throw Error('快照校验失败，请刷新页面。');
  }
  return [cfg,bytes.buffer];
}

async function parse(data){
  const sizeJSON=new DataView(data).getUint32(12,true);
  const g=JSON.parse(new TextDecoder().decode(new Uint8Array(data,20,sizeJSON)));
  const offset=i=>28+sizeJSON+(g.bufferViews[i].byteOffset||0);
  const bitmap=await Promise.all(g.images.map(async im=>{
    const bytes=new Uint8Array(data,offset(im.bufferView),g.bufferViews[im.bufferView].byteLength);
    const image=await createImageBitmap(new Blob([bytes],{type:im.mimeType}),{colorSpaceConversion:'none'});
    const tex=new T.Texture(image);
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
    const result=new T.MeshStandardMaterial({
      color:new T.Color(r,b,c),map,roughness:Math.max(.19,p.roughnessFactor??1),
      metalness:Math.min(.42,p.metallicFactor??1),side:T.DoubleSide,
      normalMap:texture(m.normalTexture),normalScale:new T.Vector2(n,n),
      opacity:a,transparent:m.alphaMode==='BLEND',depthWrite:m.alphaMode!=='BLEND',
      alphaTest:m.alphaMode==='MASK'?(m.alphaCutoff??.5):0,
      emissive:new T.Color(...(m.emissiveFactor||[0,0,0])),
      emissiveIntensity:m.extensions?.KHR_materials_emissive_strength?.emissiveStrength||1
    });
    result.name=m.name;
    return result;
  });
  const attributes=new Map();
  function attr(i){
    if(attributes.has(i))return attributes.get(i);
    const a=g.accessors[i], n={SCALAR:1,VEC2:2,VEC3:3}[a.type];
    const C={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType];
    const out=new T.BufferAttribute(new C(data,offset(a.bufferView)+(a.byteOffset||0),a.count*n),n);
    attributes.set(i,out);
    return out;
  }
  const meshes=g.meshes.map(mesh=>{
    const box=new T.Box3();
    const pieces=mesh.primitives.map(p=>{
      const geo=new T.BufferGeometry();
      for(const [src,dst] of [['POSITION','position'],['NORMAL','normal'],['TEXCOORD_0','uv']])
        if(p.attributes[src]!=null)geo.setAttribute(dst,attr(p.attributes[src]));
      geo.setIndex(attr(p.indices));
      geo.computeBoundingBox();
      geo.computeBoundingSphere();
      box.union(geo.boundingBox);
      return [geo,materials[p.material]];
    });
    return {box,pieces,instances:[],parts:[]};
  });
  const records=g.nodes.map((node,i)=>{
    const {extras:e,mesh,name}=node;
    const matrix=new T.Matrix4().compose(node.translation?new T.Vector3().fromArray(node.translation):EMPTY,
      node.rotation?new T.Quaternion().fromArray(node.rotation):rotation,
      node.scale?new T.Vector3().fromArray(node.scale):ONE);
    const b=meshes[mesh],box=b.box.clone().applyMatrix4(matrix);
    const rec={e,name,i,matrix,box,mesh,id:e.parent_osm||e.osm,visible:false};
    b.instances.push(rec);
    return rec;
  });
  return {records,meshes};
}

export async function loadScene(scene){
  const [config,data]=await readModel();
  const {records,meshes}=await parse(data);
  const clay=new T.MeshStandardMaterial({color:0xe3e0d5,roughness:1,side:T.DoubleSide});
  const buildings=records.filter(v=>v.e.role==='building');
  const floors=new Map(),places=new Map();
  let treeCount=0;
  for(const r of records){
    if(r.e.role==='trees')treeCount++;
    if(r.id){
      if(!places.has(r.id))places.set(r.id,[]);
      places.get(r.id).push(r);
    }
    if(r.e.role==='inside'&&!r.e.ceiling){
      const key=unitKey(r.id,r.e.storey);
      if(!floors.has(key))floors.set(key,new T.Box3());
      floors.get(key).union(r.box);
    }
  }
  const grouped=[],single=[];
  for(const m of meshes){
    if(!m.instances.length)continue;
    const instanced=m.instances.length>1;
    for(const [geo,material] of m.pieces){
      const obj=instanced?new T.InstancedMesh(geo,material,m.instances.length):new T.Mesh(geo,material);
      obj.matrixAutoUpdate=false;
      if(instanced){
        if(m.parts.length)obj.instanceMatrix=m.parts[0].instanceMatrix;
        obj.instanceMatrix.setUsage(T.DynamicDrawUsage);
        obj.frustumCulled=false;
      }else obj.matrix.copy(m.instances[0].matrix);
      obj.matrixWorldNeedsUpdate=true;
      obj.userData.base=material;
      obj.castShadow=!material.transparent;
      obj.receiveShadow=true;
      scene.add(obj);
      m.parts.push(obj);
    }
    (instanced?grouped:single).push(m);
  }
  const proxy=new T.InstancedMesh(new T.IcosahedronGeometry(1,0),new T.MeshLambertMaterial(),treeCount);
  const temp=new T.Matrix4(),shape=new T.Matrix4().makeScale(3.78,3.49,3.89).setPosition(0,6.01,0);
  const palette=['#4d713d','#628343','#718847','#506e49'].map(c=>new T.Color(c));
  proxy.frustumCulled=false;
  scene.add(proxy);
  const frustum=new T.Frustum(),vp=new T.Matrix4();
  let lastClay=null,lastSport=null;
  const kit=records.filter(r=>r.e.deploy).map(r=>[r,r.matrix.clone()]);
  function update(camera,options){
    const {cut,indoor,tree,ridge,works,white,eye,span}=options;
    // Move stored, shared fixtures in the same ENU frame as Blender.
    // Refresh world boxes as well so picking and frustum tests stay correct.
    if(options.sport!==lastSport){
      lastSport=options.sport;
      for(const [r,home] of kit){
        const {e,matrix}=r,b=meshes[r.mesh];
        matrix.copy(home);
        if(lastSport&&(e.deploy==='practice'||e.deploy===lastSport)){
          matrix.elements[12]+=e.practice_dx;
          matrix.elements[14]-=e.practice_dy;
        }
        r.box.copy(b.box).applyMatrix4(matrix);
        if(b.instances.length===1)for(const obj of b.parts){
          obj.matrix.copy(matrix);
          obj.matrixWorldNeedsUpdate=true;
        }
      }
    }
    const changed=lastClay!==white;
    lastClay=white;
    const at=eye||camera.position;
    const reach=camera.isPerspectiveCamera?132:span<=280?184:0;
    let far=0;
    camera.updateMatrixWorld();
    frustum.setFromProjectionMatrix(vp.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse));
    const visible=r=>{
      const {e}=r;
      if(options.sport&&e.folds)return false;
      if(cut)return e.role==='inside'&&!e.ceiling&&r.id===cut.parent&&e.storey===cut.storey;
      if(e.role==='ridge')return ridge;
      if(e.role==='works'&&!works)return false;
      const isGreen=e.role==='planting'||e.role==='trees'||e.family==='shrub';
      if(isGreen&&(white||!tree))return false;
      if(e.role==='inside'){
        // These four classes include exterior walls and glazed openings.
        if(e.family&&!['outdoorunit','academicwindow'].includes(e.family)&&
           !indoor&&span>420)return false;
        if(indoor&&e.family&&r.id===indoor.parent&&e.storey!==indoor.storey&&
           !['academicwindow','outdoorunit','tier','shotclock','game_net','shuttle'].includes(e.family))return false;
      }
      if(e.role==='trees'){
        const a=r.matrix.elements;
        if((at.x-a[12])**2+(at.z-a[14])**2>reach*reach){
          proxy.setMatrixAt(far,temp.multiplyMatrices(r.matrix,shape));
          proxy.setColorAt(far++,palette[r.mesh%4]);
          return false;
        }
      }
      return true;
    };
    function apply(batch,count){
      for(const obj of batch.parts){
        if(changed)obj.material=white?clay:obj.userData.base;
        obj.visible=count>0&&!(white&&obj.userData.base.transparent);
        if(obj.isInstancedMesh)obj.count=count;
      }
    }
    for(const m of single){
      const r=m.instances[0];
      r.visible=visible(r);
      apply(m,r.visible?1:0);
    }
    for(const m of grouped){
      let n=0;
      const main=m.parts[0];
      for(const r of m.instances){
        r.visible=visible(r);
        if(!r.visible||!frustum.intersectsBox(r.box))continue;
        main.setMatrixAt(n++,r.matrix);
      }
      if(n)main.instanceMatrix.needsUpdate=true;
      apply(m,n);
    }
    proxy.count=far;
    proxy.visible=far>0;
    if(far){
      proxy.instanceMatrix.needsUpdate=true;
      proxy.instanceColor.needsUpdate=true;
    }
  }
  // Filter candidate meshes with world bounds before testing triangles.
  const ray=new T.Raycaster(),testMesh=new T.Mesh(),point=new T.Vector3();
  function pick(cursor,camera){
    ray.setFromCamera(cursor,camera);
    let best=Infinity,hit=null;
    for(const [key,list] of places){
      for(const r of list){
        if(!r.visible||r.e.role==='trees')continue;
        if(!ray.ray.intersectBox(r.box,point))continue;
        if(!r.box.containsPoint(ray.ray.origin)&&point.distanceTo(ray.ray.origin)>best)continue;
        testMesh.matrixWorld.copy(r.matrix);
        for(const [q,mat] of meshes[r.mesh].pieces){
          testMesh.geometry=q;
          testMesh.material=mat;
          const h=ray.intersectObject(testMesh,false)[0];
          if(h&&h.distance<best){hit=r;best=h.distance}
        }
      }
    }
    return hit;
  }
  return {config,records,buildings,places,floors,update,pick};
}

export const unitKey=(id,level)=>id+'/'+level;
