// Offline notes, only made durable by the explicit annotate command.
const drafts=new Map(), photosById=new Map(data.photos.map(p=>[p.id,p]))
const areas={building:["exterior","interior"],road:["road"],route:["road"],terrain:["terrain"]}
const editor=$("annotator")
let working=null, lastDraft=null, edited=null, spot=null, factor=1, pendingExport=false
let pointDirty=false, formDirty=false, photoOffset=0, stateFilter="", ownerFilter=""
const perPage=24, coords=["eastM","northM","heightM"]
function setError(message){$("editError").textContent=message}
function updateOwner(area){
 const kind=byId.get($("targetPick").value)?.kind
 $("areaPick").innerHTML=(areas[kind]||[]).map(k=>'<option value="'+k+'">'+label(k)+'</option>').join("")
 if((areas[kind]||[]).includes(area))$("areaPick").value=area
 const land=["terrain","road","route"].includes(kind)
 $("pointType").options[1].disabled=!land
 $("pointType").value=land?"survey":"anchors"
 updateSection()
}
function updateSection(){
 const indoor=$("areaPick").value==="interior"
 $("sectionLabel").querySelector("span").textContent=indoor?"实际层号":"立面或局部"
 $("sectionText").placeholder=indoor?"例如 2，未知留空":"例如 南立面"
}
function filterTargets(wanted,area){
 const q=$("targetQuery").value.trim().toLowerCase()
 const choices=objects.filter(o=>[o.id,o.name,data.campuses[o.campus]].join(" ").toLowerCase().includes(q))
 $("targetPick").innerHTML='<option value="">请选择具体对象</option>'+choices.map(o=>'<option value="'+esc(o.id)+'">'+esc(o.name)+'　'+esc(o.id)+'</option>').join("")
 if(wanted&&choices.some(o=>o.id===wanted))$("targetPick").value=wanted
 else if(choices.length===1)$("targetPick").value=choices[0].id
 updateOwner(area)
}
$("targetQuery").oninput=()=>filterTargets(null,$("areaPick").value)
$("targetPick").onchange=()=>updateOwner($("areaPick").value)
$("areaPick").onchange=updateSection
function setGroup(note){
 $("targetQuery").value=""
 filterTargets(note.target,note.area)
 $("sectionText").value=note.section||""
 $("seriesText").value=note.series||""
}
function zoomPhoto(n){
 factor=Math.max(1,Math.min(5,n))
 $("photoSurface").style.width=(factor*100)+"%"
}
$("zoomFit").onclick=()=>zoomPhoto(1)
$("zoomIn").onclick=()=>zoomPhoto(factor+.5)
$("zoomOut").onclick=()=>zoomPhoto(factor-.5)
function showPoints(){
 const list=[],pins=[]
 function pin(p,active){
  if(!p.uv)return
  pins.push('<button title="'+esc(p.id)+'" class="pin '+(p.check?"check ":"")+(active?"active":"")+'" style="left:'+(100*p.uv[0])+'%;top:'+(100*p.uv[1])+'%" '+(active?'disabled':'data-pin="'+esc(p.id)+'"')+'><em>'+esc(p.id)+'</em></button>')
 }
 working.anchors.forEach(p=>{if(edited?.point!==p)pin(p,false)})
 if(spot)pin({id:$("pointName").value||"●",uv:spot,check:$("testPoint").checked},true)
 $("markers").innerHTML=pins.join("")
 for(const type of ["anchors","survey"])working[type].forEach((p,n)=>{
   list.push('<button class="action" data-type="'+type+'" data-index="'+n+'">'+esc(p.id)+(p.check?' · 检查':type==="survey"?' · 坡路':' · 图上')+'</button>')
 })
 $("pointList").innerHTML=list.join("")
 $("picked").textContent=spot?"u "+spot[0].toFixed(5)+"　v "+spot[1].toFixed(5):"尚未点选"
 $("dropPoint").hidden=!edited
 $("putPoint").textContent=edited?"更新这个点":"记下这个点"
}
function loadPoint(point,type,copy=false){
 edited=point&&!copy?{point,type}:null
 spot=copy?null:point?.uv||null
 $("pointName").value=point?.id||""
 $("testPoint").checked=!!point?.check
 $("pointType").value=type||(["terrain","road"].includes($("areaPick").value)?"survey":"anchors")
 coords.forEach((k,i)=>$(k).value=point?point.xyz[i]:"")
 $("reusePoint").value=""
 setError("");showPoints();pointDirty=copy
}
function savePoint(){
 const id=$("pointName").value.trim(), type=$("pointType").value
 if(!/^[\p{L}\p{N}_.-]{1,48}$/u.test(id))return setError("请填 1 到 48 位字母、数字、汉字或 ._- 组成的编号")
 if(working[type].some(p=>p.id===id&&p!==edited?.point))return setError("此编号已用，点选已有编号即可修改")
 const xyz=coords.map(k=>$(k).value.trim()===""?NaN:Number($(k).value))
 if(xyz.some(x=>!Number.isFinite(x)||Math.abs(x)>=10000))return setError("请填入三项有效的米制坐标")
 if(type==="anchors"&&!spot)return setError("请先点击照片，指定这个点所在的像素位置")
 const value={id,xyz,check:$("testPoint").checked}
 if(type==="anchors")value.uv=spot.slice()
 if(edited&&edited.type===type)working[type][working[type].indexOf(edited.point)]=value
 else{
  if(edited)working[edited.type]=working[edited.type].filter(p=>p!==edited.point)
  working[type].push(value)
 }
 formDirty=true
 loadPoint()
}
$("pointList").onclick=e=>{
 const b=e.target.closest("[data-type]")
 if(b)loadPoint(working[b.dataset.type][Number(b.dataset.index)],b.dataset.type)
}
$("markers").onclick=e=>{
 const b=e.target.closest("[data-pin]")
 if(b)loadPoint(working.anchors.find(p=>p.id===b.dataset.pin),"anchors")
}
$("sourceView").onclick=e=>{
 const box=e.target.getBoundingClientRect()
 if(!box.width||!box.height)return
 spot=[(e.clientX-box.left)/box.width,(e.clientY-box.top)/box.height].map(n=>Math.round(Math.min(1,Math.max(0,n))*1e6)/1e6)
 $("pointType").value="anchors"
 pointDirty=true;showPoints()
}
$("putPoint").onclick=savePoint
$("clearPoint").onclick=()=>loadPoint()
$("dropPoint").onclick=()=>{
 if(edited)working[edited.type]=working[edited.type].filter(p=>p!==edited.point)
 formDirty=true;loadPoint()
}
$("copyLast").onclick=()=>{if(lastDraft){setGroup(lastDraft);formDirty=true}}
$("reusePoint").onchange=()=>{
 const n=$("reusePoint").value
 if(n!=="")loadPoint(lastDraft.anchors[Number(n)],"anchors",true)
}
editor.oninput=e=>{
 if(["pointName","testPoint","pointType",...coords].includes(e.target.id)){
  pointDirty=true;showPoints()
 }else if(e.target.id!=="reusePoint")formDirty=true
}
function editPhoto(id){
 const p=photosById.get(id)
 if(!p||!p.expected||p.state==="withheld")return
 working=structuredClone(drafts.get(id)||{id,expected:p.expected,target:p.target,area:p.area,section:p.section,
  series:p.series,note:p.note,survey:p.survey,anchors:p.anchors})
 $("whichPhoto").textContent=p.id.slice(0,16)
 $("datum").textContent=data.base.datum
 $("sourceView").src=photoURL(p)
 $("copyLast").disabled=!lastDraft
 $("reuseBox").hidden=!lastDraft?.anchors.length
 $("reusePoint").innerHTML='<option value="">使用同一坐标，重新点选像素</option>'+(lastDraft?.anchors||[]).map((p,i)=>'<option value="'+i+'">'+esc(p.id)+'</option>').join("")
 $("cancelDraft").disabled=!drafts.has(id)
 setGroup(working)
 $("observation").value=working.note
 zoomPhoto(1);loadPoint();formDirty=false
 editor.showModal()
 $("viewbox").scrollTo(0,0)
 editor.querySelector(".form").scrollTop=0
 editor.scrollTop=0
}
function closeEditor(){
 if((formDirty||pointDirty)&&!confirm("放弃本张尚未保存的输入吗？"))return
 editor.close()
}
$("closeNotes").onclick=closeEditor
editor.oncancel=e=>{e.preventDefault();closeEditor()}
function updateQueue(){
 if($("exportNotes")){
  $("exportNotes").textContent="导出本批标注　"+drafts.size
  $("exportNotes").disabled=!drafts.size
  for(const el of document.querySelectorAll("#photos [data-edit]")){
   const marked=drafts.has(el.dataset.edit)
   el.textContent=marked?"已选 · 修改标注":"标注与归属"
   el.closest(".card").classList.toggle("flagged",marked)
  }
 }
}
$("saveDraft").onclick=()=>{
 if(pointDirty)return setError("当前点尚未记下，请保存这个点或用“新建点”清空输入")
 const target=$("targetPick").value, area=$("areaPick").value
 if(!target||!area)return setError("请选定对象和照片类别")
 if(working.survey.length&&!["road","terrain"].includes(area))return setError("请把坡路实测点归入相应地形或道路")
 if(drafts.size>=2000&&!drafts.has(working.id))return setError("本批已达 2000 条，请先导出")
 Object.assign(working,{target,area,section:$("sectionText").value.trim(),series:$("seriesText").value.trim(),note:$("observation").value})
 lastDraft=working
 drafts.set(working.id,working);pendingExport=true
 updateQueue();editor.close()
}
$("cancelDraft").onclick=()=>{
 drafts.delete(working.id)
 if(lastDraft?.id===working.id)lastDraft=null
 pendingExport=drafts.size>0;updateQueue();editor.close()
}
window.addEventListener("beforeunload",e=>{
 if(pendingExport||(editor.open&&(formDirty||pointDirty))){e.preventDefault();e.returnValue=true}
})
function downloadNotes(){
 if(!drafts.size)return
 const text=JSON.stringify({format:"csu-photo-notes-1",base:data.base.sha256,photos:[...drafts.values()]},null,2)
 const a=document.createElement("a")
 a.href=URL.createObjectURL(new Blob([text],{type:"application/json"}))
 a.download="csu-photo-notes-"+Date.now()+".json"
 document.body.append(a);a.click();a.remove()
 pendingExport=false
 setTimeout(()=>URL.revokeObjectURL(a.href),30000)
 $("importGuide").hidden=false
}
function projectionViews(c){
 if(!c.projection?.views)return ""
 const poly=(points,color,width,pattern="none")=>{
  const coords=points.map(([x,y])=>(1000*Number(x))+","+(1000*Number(y))).join(" ")
  return '<polygon fill="none" points="'+coords+'" stroke="'+color+'" stroke-width="'+width+'" stroke-dasharray="'+pattern+'" vector-effect="non-scaling-stroke"/>'
 }
 const plots=c.projection.views.map(v=>{
  const p=photosById.get(c.ids[v.index])
  if(!p||p.state==="withheld")return ""
  const outline=poly(v.uv,"#19363a",4)+poly(v.uv,"#3cf9cf",2)+(v.observed?poly(v.observed,"#ffb653",2,"5 7"):"")
  return '<figure><div style="position:relative;line-height:0"><img loading="lazy" alt="图 '+v.index+'" src="'+photoURL(p)+'"><svg style="position:absolute;inset:0;width:100%;height:100%" viewBox="0 0 1000 1000" preserveAspectRatio="none">'+outline+'</svg></div>'+
   '<figcaption>图 '+v.index+(v.holdout?' · 留出':' · 最大误差 '+esc(v.max_px)+' px')+'<br>四边支持 '+v.sides.map(x=>Math.round(x*100)+"%").join(" · ")+'</figcaption></figure>'
 })
 return '<details><summary>在照片上复核几何投影</summary><p class="muted">青线为模型边界，橙色虚线为提案量测的四角。支持比例按上、右、下、左排列，误差使用检查分辨率。</p><div class="visuals">'+plots.join("")+'</div><p>'+esc(c.projection.note)+'</p></details>'
}
function evidenceGrid(c){
 const items=c.ids.map((k,i)=>{
  const p=photosById.get(k)
  return p&&p.state!=="withheld"?'<div>'+photoLink(p)+tag("图 "+i+(c.holdout&&i===c.ids.length-1?" · 留出":"")+(c.cited.includes(i)?" · 引用":""),c.cited.includes(i)?"":"dim")+'</div>':""
 })
 return projectionViews(c)+'<details><summary>查看照片证据</summary><div class="proof">'+items.join("")+'</div></details>'
}
function previews(prefix){
 return '<div class="visuals">'+[["before","改动前"],["after","试建结果"],["delta","变化区域"]].map(([k,l])=>{
  const path=prefix+k+".png"
  return '<figure><a href="'+esc(path)+'" target="_blank" rel="noopener"><img loading="lazy" alt="'+l+'" src="'+esc(path)+'"></a><figcaption>'+l+'</figcaption></figure>'
 }).join("")+'</div>'
}
function surveyTable(entry){
 if(!entry.samples?.length)return ""
 const cm=x=>x==null?"—":(100*Number(x)).toFixed(2)
 const m=x=>Number(x).toFixed(4)
 const rows=entry.samples, checks=rows.filter(x=>x.check)
 const after=Math.max(...checks.map(x=>x.error_m))
 const before=checks.every(x=>x.old_error_m!=null)?Math.max(...checks.map(x=>x.old_error_m)):null
 const summary=(before===null?"":cm(before)+" → ")+cm(after)+" 厘米"
 const url=esc((entry.status?"runs/":"")+entry.preview+"survey.png")
 const chart=entry.survey_view?'<a href="'+url+'" target="_blank" rel="noopener"><img loading="lazy" alt="拟合点与独立检查点的网格高程偏差，单位厘米" src="'+url+'"></a>':""
 const names=["测点高程","原高程","试建高程","原偏差","试建偏差"]
 const labels=names.map(n=>'<th scope="col">'+n+'</th>').join("")
 const cells=rows.map(x=>'<tr'+(x.check?' class="reserved"':'')+'><th scope="row">'+esc(x.id)+'<br><small>'+(x.check?'独立检查':'拟合')+'</small></th>'+
  [m(x.measured_z_m),m(x.old_z_m),m(x.new_z_m),cm(x.old_error_m),cm(x.error_m)].map((v,k)=>'<td data-label="'+names[k]+(k<3?' (m)':' (cm)')+'">'+v+'</td>').join("")+'</tr>').join("")
 return '<details class="survey"><summary>测点复核 · 独立点最大偏差 '+summary+'</summary>'+chart+
 '<div class="survey-scroll" role="region" aria-label="逐点高程和偏差" tabindex="0"><table><thead><tr><th>点号</th>'+labels+'</tr></thead><tbody>'+cells+'</tbody></table></div>'+
 '<p class="muted">高程为项目相对高度，单位米。偏差合计平面和高程误差，单位厘米。独立检查点没有参与拟合。新步道原高程取自地表，原偏差留空。</p></details>'
}
function openingSheets(prefix,entry){
 if(!entry.openings?.length)return ""
 const measurements=entry.openings.filter(o=>Number.isInteger(o.index)&&o.index>=0&&o.index<4)
 const metres=pair=>pair.map(n=>Number(n).toFixed(3)).join(" × ")+" 米"
 return '<details class="opening"><summary>对照原窗与校正后的照片</summary><p class="muted">左上是原模型，照片按同一比例校正。青色角标指示量测位置。核对玻璃净开口与墙体洞口时，请分别使用对应的原模型尺寸。</p>'+
 measurements.map(o=>{
  const path=esc(prefix+"opening-"+o.index+".png")
  return '<figure><a href="'+path+'" target="_blank" rel="noopener"><img loading="lazy" alt="窗洞与实拍对照" src="'+path+'"></a><figcaption>节点 '+esc(o.node)+' · 窗台高 '+esc(o.up)+' 米<br>原洞口 '+metres(o.original_m)+'<br>原玻璃净开口 '+metres(o.glass_m)+'<br>照片边缘 '+metres(o.observed_m)+'</figcaption></figure>'
 }).join("")+(entry.basis?'<p>'+esc(entry.basis)+'</p>':"")+'</details>'
}
function heldReviews(){
 if(!data.reviews.length)return ""
 return '<h3>未入版的试建</h3><p class="muted">以下项目仍需补拍或复核。图片展示隔离试建，没有改变当前版本。</p>'+data.reviews.map(r=>'<article class="frame rev"><div class="row">'+pill(r.status)+navigate(r.target)+esc(r.section)+'<small>'+esc(r.date)+'</small></div><p>'+esc(r.reason)+'</p>'+(r.rendered===false?"":previews("runs/"+r.preview))+openingSheets("runs/"+r.preview,r)+surveyTable(r)+evidenceGrid(r)+'</article>').join("")
}
