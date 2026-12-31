import * as T from './assets/three.js';

// All vertices are in the source model. The next horizontal target sets
// heading, while floor height comes from the same ray tests as WASD.
const point=([x,n,z])=>new T.Vector3(x,z,-n);
const distance=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
export const heading=(a,b)=>Math.atan2(b.x-a.x,a.z-b.z);

export function trip(config,id){
  const {legs,targets}=config.journeys;
  const route=targets[id].map(i=>{
    const [label,coords]=legs[i];
    return {label,points:coords.map(point)};
  });
  const room=config.teaching[id];
  const finish=room?point(room.aim):null;
  const title=room?room.wing+' 座 '+room.level+' 层 · 开间 '+String(room.bay).padStart(2,'0'):'D 座南厅 · 致知桥';
  const result={route,finish,title};
  let total=0;
  for(const section of route){
    section.start=total;
    const pts=section.points;
    for(let i=1;i<pts.length;i++)total+=distance(pts[i-1],pts[i]);
  }
  return {...result,total};
}

export function navigatorFor(plan,pos,step){
  const {route,total}=plan;
  let leg,cursor,covered;
  function seek(i){
    leg=i;cursor=1;covered=route[i].start;
    pos.copy(route[leg].points[0]);
  }
  function target(){
    return route[leg].points[cursor];
  }
  function advance(metres){
    while(metres>1e-7&&target()){
      const pt=target(),d=distance(pt,pos),ds=Math.min(.105,metres,d);
      if(d>1e-6){
        if(!step((pt.x-pos.x)*ds/d,(pt.z-pos.z)*ds/d))return false;
        covered+=ds;
        metres-=ds;
      }
      if(d<=ds+1e-6){
        cursor++;
        if(!target()&&leg+1<route.length){leg++;cursor=1}
      }
    }
    return true;
  }
  // Look into turns instead of abruptly rotating at each right angle.
  const aim=new T.Vector3(),from=new T.Vector3();
  function look(){
    if(!target())return plan.finish;
    let remaining=1.26;
    from.copy(pos);
    for(let i=leg;i<route.length;i++){
      const pts=route[i].points;
      for(let j=i===leg?cursor:1;j<pts.length;j++){
        const d=distance(from,pts[j]);
        if(d>=remaining)return aim.copy(from).lerp(pts[j],remaining/d);
        remaining-=d;
        from.copy(pts[j]);
      }
    }
    return from;
  }
  seek(0);
  return {seek,advance,look,get leg(){return leg},get left(){return target()?Math.max(0,total-covered):0},
          get done(){return !target()}};
}
