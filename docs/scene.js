// Only the flat GLB layout validated in campus/preview.py is accepted.
// Coordinates in project files are east, north, height. Three.js is Y-up.
import * as T from './assets/three.js';
import {roomVisibility} from './visibility.js';
const skinFamily=name=>['academicwindow','outdoorunit','mineframe','dormbay'].includes(name);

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

// Geometry pages and maps are content checked before attaching to the scene.
async function packet(name,[length,sha],progress){
  const r=await get('lod/'+name+'.bin?v='+sha.slice(0,16));
  let total=0;
  const stream=r.body.pipeThrough(new TransformStream({transform(bytes,c){
    total+=bytes.length;
    if(progress){
      progress.value=total;
      $('state').textContent='加载校园总览　'+(total/1e6).toFixed(1)+' / '+(length/1e6).toFixed(1)+' MB';
    }
    c.enqueue(bytes);
  }})).pipeThrough(new DecompressionStream('gzip'));
  const buf=await new Response(stream).arrayBuffer();
  if(total!==length)throw Error('分片长度异常');
  if(crypto.subtle){
    const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',buf));
    if(Array.from(digest,x=>x.toString(16).padStart(2,'0')).join('')!==sha)throw Error('数据版本不符');
  }
  const n=new DataView(buf).getUint32(0,true);
  return {...JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,n))),buf,start:n+4};
}

function scheduler(g,meshes,materials,install,refresh){
  const pending=new Map(),active=new Set(),loaded=new Set(),failed=new Set();
  g.pages.forEach(([ids,info],i)=>{
    const page={ids,info,key:'p'+i};
    for(const id of ids)meshes[id].page=page;
  });
  const maps=g.images.map(([mean,info],i)=>({info,key:'im'+i,uses:[]}));
  g.materials.forEach((spec,i)=>{
    const p=spec.pbrMetallicRoughness||{};
    const mat=materials[i];
    mat.userData.maps=[];
    for(const [key,tex] of [['map',p.baseColorTexture],['normalMap',spec.normalTexture]]){
      if(!tex)continue;
      const page=maps[g.textures[tex.index].source];
      page.uses.push([mat,key]);
      mat.userData.maps.push(page);
    }
  });
  const badge=document.createElement('button');
  badge.style.cssText='position:fixed;bottom:50px;right:12px;z-index:2;padding:6px 11px;border-radius:12px;background:#fffef6;color:#20554d;font-size:12px';
  badge.hidden=true;
  badge.id='detailStatus';
  document.body.append(badge);
  badge.onclick=()=>{failed.clear();refresh()};
  let timer, redraw;
  function status(){
    const count=pending.size+active.size;
    document.body.dataset.detailLoading=String(count);
    badge.hidden=!count&&!failed.size;
    badge.textContent=count?'补充近景 · 剩余 '+count+' 包':failed.size?'部分细节未加载，点此重试':'';
  }
  function pump(){
    while(active.size<3&&pending.size){
      const [page]=Array.from(pending).sort((a,b)=>a[1]-b[1])[0];
      pending.delete(page);
      active.add(page);
      packet(page.key,page.info).then(async data=>{
        const {buf,start,entries}=data;
        if(!page.ids){
          const image=await createImageBitmap(new Blob([new Uint8Array(buf,start)],{type:data.mime}),{colorSpaceConversion:'none'});
          const tex=new T.Texture(image);
          tex.wrapS=tex.wrapT=T.RepeatWrapping;
          tex.flipY=false;
          if(page.uses.some(([,key])=>key==='map'))tex.colorSpace=T.SRGBColorSpace;
          tex.needsUpdate=true;
          for(const [m,key] of page.uses){
            m[key]=tex;
            if(key==='map')m.color.copy(m.userData.original);
            m.needsUpdate=true;
          }
        }else{
          function attr([pos,len,kind],dim){
            const C={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[kind];
            return new T.BufferAttribute(new C(buf,start+pos,len/C.BYTES_PER_ELEMENT),dim);
          }
          for(const [id,parts] of entries){
            const pieces=parts.map(([material,idx,pos,normal,uv])=>{
              const q=new T.BufferGeometry();
              q.setIndex(attr(idx,1));
              q.setAttribute('position',attr(pos,3));
              if(normal)q.setAttribute('normal',attr(normal,3));
              if(uv)q.setAttribute('uv',attr(uv,2));
              q.computeBoundingSphere();
              return [q,materials[material]];
            });
            install(meshes[id],pieces);
          }
        }
        loaded.add(page);
      }).catch(e=>{console.warn(page.key,e);failed.add(page)}).finally(()=>{
        active.delete(page);
        pump();
        if(!redraw)redraw=setTimeout(()=>{redraw=null;refresh()},100);
      });
    }
    status();
  }
  function want(page,score){
    if(!page||active.has(page)||loaded.has(page)||failed.has(page))return;
    pending.set(page,Math.min(score,pending.get(page)??Infinity));
    status();
  }
  return (camera,o,frustum)=>{
    const guided=o.current?.startsWith('g/');
    const roaming=guided||o.current?.startsWith('p/');
    if(!roaming){clearTimeout(timer);timer=null}
    pending.clear();
    const {span,eye,cut,indoor,selected,white}=o;
    if(span<650||cut||indoor||selected){
      for(const m of meshes){
        let nearest=Infinity;
        for(const r of m.instances){
          if(!r.visible&&!r.near)continue;
          const self=selected&&r.id===selected.id;
          const room=indoor&&r.id===indoor.parent&&r.e.storey===indoor.storey;
          // A hall may put its roof, upper glazing and stands on a
          // different storey. Request the visible structure of this host.
          const structure=indoor&&r.id===indoor.parent&&!r.e.study&&
            (!r.e.family||skinFamily(r.e.family)||['tier','shotclock','game_net','shuttle'].includes(r.e.family));
          // The next landing and rooms entered on foot may be on another
          // storey or across a bridge. Stream these by distance to the walker.
          const walk=roaming&&!r.e.study&&(r.e.role==='inside'||guided&&r.e.role!=='trees')
            &&r.box.distanceToPoint(eye)<24;
          if(!walk&&!room&&!self&&!frustum.intersectsBox(r.box))continue;
          const shell=!indoor&&(r.e.outer_shell||/外墙|山墙|石材围护|楼板、框架/.test(r.e.part||''));
          if(r.e.role==='inside'&&!walk&&!room&&!structure&&!shell&&!skinFamily(r.e.family)&&
              (r.e.family||indoor||r.e.storey!=null))continue;
          if(cut&&!room)continue;
          if(indoor&&!room&&!structure&&r.e.role!=='building'&&r.e.role!=='fitting')continue;
          const d=r.box.distanceToPoint(eye);
          if(!room&&!self&&!structure&&d>(indoor?12:camera.isPerspectiveCamera?85:Math.min(200,span*.58)))continue;
          const base=['ground','land','ridge'].includes(r.e.role);
          if(base&&span>240)continue;
          nearest=Math.min(nearest,room?-100:walk?d-85:structure?-60:self?-40:base?120:d);
        }
        if(nearest===Infinity)continue;
        want(m.page,nearest);
        if(!white&&m.detailed)for(const [,mat] of m.pieces)
          for(const page of mat.userData.maps)want(page,nearest+(mat.alphaTest?0:170));
      }
    }
    if(!timer)timer=setTimeout(()=>{timer=null;pump()},220);
  };
}

async function readModel(){
  const local=$('localConfig');
  const cfg=local?JSON.parse(local.textContent):await (await get('views.json')).json();
  const {size,sha256,rawBytes}=cfg;
  const progress=$('load');
  if(!local&&!new URLSearchParams(location.search).has('full')){
    const info=await (await get('lod/index.json')).json();
    if(info.sha256!==sha256)throw Error('预览正在切换版本，稍后请刷新或使用 ?full=1 打开完整模型。');
    progress.max=info.overview[0];
    progress.value=0;
    const quick=await packet('overview',info.overview,progress);
    return [cfg,null,quick];
  }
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

async function parse(data,quick){
  let g=quick,bitmap=[];
  if(!quick){
  const sizeJSON=new DataView(data).getUint32(12,true);
  g=JSON.parse(new TextDecoder().decode(new Uint8Array(data,20,sizeJSON)));
  const offset=i=>28+sizeJSON+(g.bufferViews[i].byteOffset||0);
  bitmap=await Promise.all(g.images.map(async im=>{
    const bytes=new Uint8Array(data,offset(im.bufferView),g.bufferViews[im.bufferView].byteLength);
    const image=await createImageBitmap(new Blob([bytes],{type:im.mimeType}),{colorSpaceConversion:'none'});
    const tex=new T.Texture(image);
    tex.wrapS=tex.wrapT=T.RepeatWrapping;
    tex.flipY=false;
    tex.needsUpdate=true;
    return tex;
  }));
  }
  const texture=info=>info&&!quick?bitmap[g.textures[info.index].source]:null;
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
    result.userData.original=result.color.clone();
    if(quick&&p.baseColorTexture){
      const [mean]=g.images[g.textures[p.baseColorTexture.index].source];
      result.color.multiply(new T.Color(...mean));
    }
    return result;
  });
  return geometry(data,g,materials,quick);
}

// Also used without WebGL for walking checks against the exact exported mesh.
export function geometry(data,g,materials=g.materials,quick=false){
  const attributes=new Map();
  function attr(i){
    if(attributes.has(i))return attributes.get(i);
    const a=g.accessors[i], n={SCALAR:1,VEC2:2,VEC3:3}[a.type];
    const C={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType];
    const out=new T.BufferAttribute(new C(data,28+new DataView(data).getUint32(12,true)+(g.bufferViews[a.bufferView].byteOffset||0)+(a.byteOffset||0),a.count*n),n);
    attributes.set(i,out);
    return out;
  }
  const meshes=quick?g.entries.map((list,i)=>{
    const box=new T.Box3(...g.bounds[i].map(x=>new T.Vector3().fromArray(x)));
    const pieces=list.map(([mat,pos,len])=>{
      const xyz=new Int16Array(g.buf,g.start+pos,len/2);
      const q=new T.BufferGeometry();
      q.setAttribute('position',new T.BufferAttribute(Float32Array.from(xyz,x=>x*.1),3));
      q.computeVertexNormals();
      return [q,materials[mat]];
    });
    return {box,pieces,instances:[],parts:[]};
  }):g.meshes.map(mesh=>{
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
  return {records,meshes,materials};
}

export async function loadScene(scene,refresh){
  const [config,data,quick]=await readModel();
  const {records,meshes,materials}=await parse(data,quick);
  const clay=new T.MeshStandardMaterial({color:0xe3e0d5,roughness:1,side:T.DoubleSide});
  const buildings=records.filter(v=>v.e.role==='building');
  const floors=new Map(),places=new Map();
  let treeCount=0;
  for(const r of records){
    if(r.e.role==='trees')treeCount++;
    if(r.id&&!r.e.study){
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
  let revision=0;
  function install(m,pieces){
    if(pieces){
      revision++;
      for(const obj of m.parts){
        scene.remove(obj);
        obj.geometry.dispose();
        obj.dispose?.();
      }
      m.pieces=pieces;
      m.parts=[];
      m.detailed=true;
      lastClay=null;
    }
    if(!m.instances.length)return;
    const instanced=m.instances.length>1;
    for(const [geo,material] of m.pieces){
      const obj=instanced?new T.InstancedMesh(geo,material,m.instances.length):new T.Mesh(geo,material);
      obj.matrixAutoUpdate=false;
      if(instanced){
        if(m.parts.length)obj.instanceMatrix=m.parts[0].instanceMatrix;
        obj.instanceMatrix.setUsage(T.DynamicDrawUsage);
        obj.frustumCulled=false;
      }else{
        obj.matrix.copy(m.instances[0].matrix);
        if(!geo.boundingBox)geo.computeBoundingBox();
        obj.userData.bounds=geo.boundingBox.clone().applyMatrix4(obj.matrix);
      }
      obj.matrixWorldNeedsUpdate=true;
      obj.userData.base=material;
      obj.castShadow=!material.transparent;
      obj.receiveShadow=true;
      scene.add(obj);
      m.parts.push(obj);
    }
    if(!pieces)(instanced?grouped:single).push(m);
  }
  for(const m of meshes)install(m);
  const stream=quick?scheduler(quick,meshes,materials,install,refresh):null;
  const proxy=new T.InstancedMesh(new T.IcosahedronGeometry(1,0),new T.MeshLambertMaterial(),treeCount);
  const temp=new T.Matrix4(),shape=new T.Matrix4().makeScale(3.78,3.49,3.89).setPosition(0,6.01,0);
  // The overview crowns have their own extent. A tree mesh may be more
  // slender than its proxy, so use the actual proxy bounds in street views.
  proxy.geometry.computeBoundingBox();
  const crown=proxy.geometry.boundingBox.clone().applyMatrix4(shape);
  for(const r of records)if(r.e.role==='trees')r.crown=crown.clone().applyMatrix4(r.matrix);
  const palette=['#4d713d','#628343','#718847','#506e49'].map(c=>new T.Color(c));
  proxy.frustumCulled=false;
  scene.add(proxy);
  const frustum=new T.Frustum(),vp=new T.Matrix4();
  const background=roomVisibility(records,meshes);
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
          obj.userData.bounds.copy(obj.geometry.boundingBox).applyMatrix4(matrix);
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
    vp.copy(camera.projectionMatrix);
    // Keep the first few degrees on either side of a turn in the instance
    // buffers. A walker can turn between two expensive visibility updates.
    if(options.current?.startsWith('g/')||options.current?.startsWith('p/')){
      vp.elements[0]*=.74;vp.elements[5]*=.74;
    }
    frustum.setFromProjectionMatrix(vp.multiply(camera.matrixWorldInverse));
    const street=camera.isPerspectiveCamera&&!cut&&typeof indoor?.storey!=='string';
    background.update(vp,at,street,revision);
    const visible=r=>{
      const {e}=r;
      r.near=false;
      // A photographed room without a known position lives in its own
      // glTF scene. Its local metres must never enter campus views.
      if(e.study||typeof indoor?.storey==='string'){
        return !!e.study&&indoor?.storey===e.study&&r.id===indoor.parent&&(!cut||!e.ceiling);
      }
      if(options.sport&&e.folds)return false;
      if(cut)return e.role==='inside'&&!e.ceiling&&r.id===cut.parent&&e.storey===cut.storey;
      if(e.role==='ridge')return ridge;
      if(e.role==='works'&&!works)return false;
      const isGreen=e.role==='planting'||e.role==='trees'||e.family==='shrub';
      if(isGreen&&(white||!tree))return false;
      if(e.role==='inside'){
        // These four classes include exterior walls and glazed openings.
        if(e.family&&!skinFamily(e.family)&&
           !indoor&&span>420)return false;
        if(indoor&&e.family&&r.id===indoor.parent&&e.storey!==indoor.storey&&
           !skinFamily(e.family)&&!['tier','shotclock','game_net','shuttle'].includes(e.family))return false;
      }
      if(e.role==='trees'){
        const a=r.matrix.elements;
        if(!meshes[r.mesh].parts.length||(at.x-a[12])**2+(at.z-a[14])**2>reach*reach){
          if(!meshes[r.mesh].parts.length&&reach>0&&(at.x-a[12])**2+(at.z-a[14])**2<=reach*reach)r.near=true;
          if(street&&(!frustum.intersectsBox(r.crown)||background.hidden(r.crown)))return false;
          proxy.setMatrixAt(far,temp.multiplyMatrices(r.matrix,shape));
          proxy.setColorAt(far++,palette[r.mesh%4]);
          return false;
        }
      }
      return true;
    };
    function apply(batch,count,single=false){
      for(const obj of batch.parts){
        if(changed)obj.material=white?clay:obj.userData.base;
        obj.visible=count>0&&!(white&&obj.userData.base.transparent);
        if(street&&single&&obj.visible){
          const box=obj.userData.bounds;
          // Retain off-screen casters around the observer.
          if(box.distanceToPoint(at)>48&&(!frustum.intersectsBox(box)||background.hidden(box)))obj.visible=false;
        }
        if(obj.isInstancedMesh)obj.count=count;
      }
    }
    for(const m of single){
      const r=m.instances[0];
      r.visible=visible(r);
      apply(m,r.visible?1:0,true);
    }
    for(const m of grouped){
      let n=0;
      const main=m.parts[0];
      for(const r of m.instances){
        r.visible=visible(r);
        if(!r.visible||!frustum.intersectsBox(r.box)||background.hidden(r.box))continue;
        main?.setMatrixAt(n++,r.matrix);
      }
      if(n&&main)main.instanceMatrix.needsUpdate=true;
      apply(m,n);
    }
    stream?.(camera,options,frustum);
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
  return {config,records,buildings,places,floors,update,pick,meshes,get revision(){return revision}};
}

export const unitKey=(id,level)=>id+'/'+level;
