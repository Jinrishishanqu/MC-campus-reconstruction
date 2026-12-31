// A screen-space occlusion mask for views at walking height. Only detailed
// opaque surfaces may cover the background. This never changes the picking
// or walking meshes, or the geometry available when the floor is cut open.
import * as T from './assets/three.js';

const W=160,H=96,P=W+1;
const NEAR=1.7,ROOM=42,COURT=154;
const localFaces=new WeakMap(),distantFaces=new WeakMap();
function largeFaces(q,far){
  const panels=far?distantFaces:localFaces;
  let faces=panels.get(q);
  if(faces)return faces;
  const pos=q.attributes.position,idx=q.index.array,out=[];
  const a=new T.Vector3(),b=a.clone(),c=a.clone();
  for(let i=0;i<idx.length;i+=3){
    a.fromBufferAttribute(pos,idx[i]);
    b.fromBufferAttribute(pos,idx[i+1]).sub(a);
    c.fromBufferAttribute(pos,idx[i+2]).sub(a);
    if(b.cross(c).lengthSq()>(far?12:.64))out.push(idx[i]*3,idx[i+1]*3,idx[i+2]*3);
  }
  faces=Uint32Array.from(out);
  panels.set(q,faces);
  return faces;
}

// Clip a convex polygon in homogeneous coordinates before perspective divide.
function clip(input,n,out,plane,sign){
  let j=0,u=input[n-3],v=input[n-2],w=input[n-1];
  for(let i=0;i<n;i+=3){
    const x=input[i],y=input[i+1],z=input[i+2];
    if((z<plane)!==(w<plane)){
      const t=(plane-w)/(z-w);
      out[j++]=u+t*(x-u);out[j++]=v+t*(y-v);out[j++]=plane;
    }
    if((z-plane)*sign>=0){
      out[j++]=x;out[j++]=y;out[j++]=z;
    }
    u=x;v=y;w=z;
  }
  return j;
}

export function roomVisibility(records,meshes){
  const structures=records.filter(({e})=>!e.study&&!e.family&&!e.folds&&!e.deploy&&
    (e.role==='building'||e.role==='inside'||e.role==='fitting'));
  const a=new Float64Array(18),b=a.slice(),matrix=new T.Matrix4();
  const grid=new Uint8Array(W*H),open=new Uint16Array(P*(H+1));
  const left=new Int32Array(H),right=left.slice();
  const lastView=new T.Matrix4(),matrixWorld=lastView.elements;
  let revision=-1,enabled=false,depth;
  function fill(n){
    let lo=H,hi=0;
    for(let j=0;j<n;j+=3){
      a[j]=W/2*(a[j]/a[j+2]+1);
      a[j+1]=H/2*(a[j+1]/a[j+2]+1);
      const y=Math.ceil(a[j+1]-.5);
      if(y<lo)lo=y;
      if(y>hi)hi=y;
    }
    if(hi<=lo||lo>=H||hi<=0)return;
    lo=Math.max(lo,0);hi=Math.min(hi,H);
    left.fill(W,lo,hi);right.fill(0,lo,hi);
    for(let i=0,j=n-3;i<n;j=i,i+=3){
      const x=a[j],y=a[j+1],v=a[i+1];
      const first=Math.max(lo,Math.ceil(Math.min(y,v)-.5));
      const last=Math.min(hi,Math.ceil(Math.max(y,v)-.5));
      if(first>=last)continue;
      const slope=(a[i]-x)/(v-y);
      for(let k=first;k<last;k++){
        const u=Math.ceil(x+(k+.5-y)*slope-.5);
        if(u<left[k])left[k]=u;
        if(u>right[k])right[k]=u;
      }
    }
    for(let y=lo;y<hi;y++){
      const s=Math.max(0,left[y]),t=Math.min(W,right[y]);
      if(s<t)grid.fill(1,y*W+s,y*W+t);
    }
  }
  function raster(q,m){
    const faces=largeFaces(q,depth===COURT),p=q.attributes.position.array;
    for(let i=0;i<faces.length;i+=3){
      for(let j=0;j<3;j++){
        const k=faces[i+j],x=p[k],y=p[k+1],z=p[k+2];
        a[3*j]=m[0]*x+m[4]*y+m[8]*z+m[12];
        a[3*j+1]=m[1]*x+m[5]*y+m[9]*z+m[13];
        a[3*j+2]=m[3]*x+m[7]*y+m[11]*z+m[15];
      }
      const min=Math.min(a[2],a[5],a[8]),max=Math.max(a[2],a[5],a[8]);
      if(max<NEAR||min>depth||
         a[0]<-a[2]&&a[3]<-a[5]&&a[6]<-a[8]||a[0]>a[2]&&a[3]>a[5]&&a[6]>a[8]||
         a[1]<-a[2]&&a[4]<-a[5]&&a[7]<-a[8]||a[1]>a[2]&&a[4]>a[5]&&a[7]>a[8])continue;
      if(min>=NEAR&&max<=depth){fill(9);continue}
      const n=clip(a,9,b,NEAR,1);
      if(n)fill(clip(b,n,a,depth,-1));
    }
  }
  function cover(vp,eye,range){
    depth=range;
    for(const r of structures){
      const distance=r.box.distanceToPoint(eye);
      if(range===ROOM?distance>31:distance>COURT)continue;
      const mesh=meshes[r.mesh];
      if(mesh.page&&!mesh.detailed)continue;
      const m=matrix.multiplyMatrices(vp,r.matrix).elements;
      for(const [q,mat] of mesh.pieces){
        if(!q.index||mat.transparent||mat.alphaTest)continue;
        raster(q,m);
      }
    }
  }
  function update(vp,eye,active,id){
    if(!active){enabled=false;return}
    if(enabled&&revision===id&&lastView.equals(vp))return;
    lastView.copy(vp);revision=id;
    grid.fill(0);
    cover(vp,eye,ROOM);
    // In a courtyard, nearby walls may cover little of the horizon.
    // Extend the depth range, but only cull beyond the new far plane.
    let covered=0;
    for(let i=0;i<grid.length;i++)covered+=grid[i];
    if(covered<grid.length*.65)cover(vp,eye,COURT);
    // One summed-area table answers whether any part of a projected
    // bounding rectangle could see through a gap in the foreground.
    for(let y=0;y<H;y++){
      let line=0;
      for(let x=0;x<W;x++){
        line+=1-grid[y*W+x];
        open[(y+1)*P+x+1]=line+open[y*P+x+1];
      }
    }
    enabled=open[P*H+W]<W*H;
  }
  function hidden({min:l,max:h}){
    if(!enabled)return false;
    const m=matrixWorld;
    const x=(l.x+h.x)*.5,y=(l.y+h.y)*.5,z=(l.z+h.z)*.5;
    const i=h.x-x,j=h.y-y,k=h.z-z;
    const w=m[3]*x+m[7]*y+m[11]*z+m[15];
    const r=Math.abs(m[3])*i+Math.abs(m[7])*j+Math.abs(m[11])*k;
    const n=w-r,f=w+r;
    if(n<=depth+4)return false;
    const u=m[0]*x+m[4]*y+m[8]*z+m[12],v=m[1]*x+m[5]*y+m[9]*z+m[13];
    const s=Math.abs(m[0])*i+Math.abs(m[4])*j+Math.abs(m[8])*k;
    const t=Math.abs(m[1])*i+Math.abs(m[5])*j+Math.abs(m[9])*k;
    // Include a border around the entire candidate, even when smaller
    // than one sample. The view frustum also includes extra turn margin.
    const x0=Math.max(0,Math.floor(W/2*(1+(u-s)/(u<s?n:f)))-1);
    const x1=Math.min(W,Math.ceil(W/2*(1+(u+s)/(u>-s?n:f)))+1);
    const y0=Math.max(0,Math.floor(H/2*(1+(v-t)/(v<t?n:f)))-1);
    const y1=Math.min(H,Math.ceil(H/2*(1+(v+t)/(v>-t?n:f)))+1);
    return x1>x0&&y1>y0&&open[y1*P+x1]-open[y1*P+x0]===open[y0*P+x1]-open[y0*P+x0];
  }
  return {update,hidden};
}
