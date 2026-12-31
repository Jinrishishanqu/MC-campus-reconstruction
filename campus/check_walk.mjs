// The test uses the same mesh buffers, instance transforms and ray casts
// as the browser. Only textures, WebGL drawing and keyboard events are absent.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {geometry,vec} from '../docs/scene.js';
import {locomotion} from '../docs/walking.js';
import {trip,navigatorFor} from '../docs/journey.js';

const config=JSON.parse(fs.readFileSync(0,'utf8'));
const file=fs.readFileSync(process.argv[2]),n=file.readUInt32LE(12);
const g=JSON.parse(file.toString('utf8',20,20+n));
const data=file.byteOffset?file.buffer.slice(file.byteOffset,file.byteOffset+file.length):file.buffer;
const model={...geometry(data,g),revision:0};
const {pos,ground,step}=locomotion(model);
let probes=0,denied=0,high=0,count=0;
const errors=[];
function at(p){
  return [p.x,-p.z,p.y].map(v=>Number(v.toFixed(3))).join(' ');
}
function run(label,pts,blocked){
  pos.copy(pts[0]);ground.scan(pos);
  const h=ground.floor(pos,.29);
  if(Math.abs(h-pos.y)>.087)return errors.push([label,'start',at(pos),h]);
  pos.y=h;
  for(const end of pts.slice(1)){
    const d=Math.hypot(end.x-pos.x,end.z-pos.z),m=Math.ceil(d/.105);
    const dx=(end.x-pos.x)/m,dz=(end.z-pos.z)/m;
    for(let j=0;j<m;j++){
      ground.scan(pos);probes++;
      if(!step(dx,dz)){
        if(blocked){denied++;return}
        return errors.push([label,'obstruction',at(pos),'to',at(end)]);
      }
    }
    if(!blocked&&Math.abs(pos.y-end.y)>.087)return errors.push([label,'level',at(pos),at(end)]);
  }
  if(blocked)errors.push([label,'pass through',at(pos)]);
}
const start=performance.now();
for(const test of config.probes)run(test.label,test.points.map(vec),test.blocked);
const {legs,targets}=config.journeys;
for(const [i,[label,points]] of legs.entries())run(i+' '+label,points.map(vec),false);
for(const id of Object.keys(targets)){
  const plan=trip(config,id);
  let prior;
  for(const leg of plan.route){
    if(prior)assert.ok(prior.distanceTo(leg.points[0])<.0001,id);
    prior=leg.points.at(-1);
  }
  if(id!=='Zhizhi')assert.ok(prior.distanceTo(vec(config.teaching[id].eye).setY(prior.y))<.0001,id);
  if(!config.full&&id!=='Zhizhi'&&id!=='TeachD1-10')continue;
  const nav=navigatorFor(plan,pos,step);
  ground.scan(pos);
  let stepNo=0;
  while(!nav.done&&stepNo<100000){
    ground.scan(pos);
    const before=pos.y;
    if(!nav.advance([.114,.082,.177,.061,.31][stepNo++%5])){
      errors.push([id,nav.leg,'blocked',at(pos)]);
      break;
    }
    high=Math.max(high,Math.abs(pos.y-before));
  }
  if(!nav.done){
    if(stepNo>=100000)errors.push([id,nav.leg,'unfinished',at(pos)]);
    continue;
  }
  assert.ok(nav.left<.001&&pos.distanceTo(prior)<.087,id);
  count++;
}
console.log(JSON.stringify({routes:Object.keys(targets).length,replays:count,legs:legs.length,
  probes,denied,maxRise:high,seconds:(performance.now()-start)/1000,errors:errors.length}));
if(errors.length||count!==(config.full?Object.keys(targets).length:2)){
  console.error(JSON.stringify(errors.slice(0,25)));
  process.exitCode=1;
}
