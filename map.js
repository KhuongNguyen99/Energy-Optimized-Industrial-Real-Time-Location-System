"use strict";
const $ = id => document.getElementById(id);
const canvas = $("grid"), view = {w:0, h:0, x:0, y:0, z:1};
const colors = ["#ffad56", "#b49aff"];
const fmt = n => Number.isFinite(n) ? n.toFixed(1) : "—";
const elapsed = s => s == null ? "" : s < 1 ? "now" : s < 90 ? Math.floor(s)+"s ago" : Math.floor(s/60)+"m ago";
let state, ready=false, busy=false, polling=false, revision, frameKey, follow=null;
let devices=[], drag=null, lastOK=0, alertTimer;
const pressed = id => $(id).getAttribute("aria-pressed")==="true";
const setPress = (id, yes) => $(id).setAttribute("aria-pressed",String(yes));
function showError(message) {
  clearTimeout(alertTimer);
  $("alert").textContent=message;
  $("alert").hidden=false;
  alertTimer=setTimeout(()=>{$("alert").hidden=true;},7000);
}
async function request(path, data) {
  const res=await fetch("/api/"+path, data ? {method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(data),signal:AbortSignal.timeout(36000)} : {signal:AbortSignal.timeout(4000)});
  const reply=await res.json();
  if(!res.ok) throw Error(reply.error || "Request failed");
  return reply;
}
function updateConnection(online) {
  ready=online;
  if(!ready) {
    $("health").dataset.tone="warn";
    $("health").lastElementChild.textContent="Receiver offline";
    $("scanNote").textContent="No connection to the local receiver. Reopen UWB Map.cmd.";
    $("scanNote").className="sub error";
    $("count").textContent="— / 4";
    $("sync").textContent="Offline";
    $("connect").textContent="Offline";
    for(const el of $("devices").children) {
      el.dataset.tone="";
      el.querySelector(".status span").textContent="Offline";
    }
    for(const el of $("tags").children) {
      el.classList.add("old");
      el.querySelector(".taghead span").textContent="Offline";
      el.querySelector(".tagfoot").textContent="No current estimate";
      el.disabled=true;
    }
    draw();
  }
  for(const id of ["live","demo","setup","connect","preview","measure","export"]) $(id).disabled=!online || busy;
  if(online) $("setup").disabled=busy || state.mode==="demo";
}
async function poll() {
  if(polling || busy) return;
  polling=true;
  const key=serial;
  try {
    const data=await request("state");
    if(!busy && key===serial) render(data);
  } catch(err) {
    if(performance.now()-lastOK>2500 || !lastOK) updateConnection(false);
    console.warn(err.message);
  } finally { polling=false; }
}
let serial=0;
async function change(mode) {
  if(busy) return;
  busy=true; serial++;
  updateConnection(ready);
  $("connect").textContent="Switching…";
  try { render(await request("mode",{mode})); }
  catch(err){ showError(err.message); }
  finally {busy=false; updateConnection(ready); poll();}
}
function makeRows() {
  for(let i=1;i<=4;i++) {
    const row=document.createElement("div");
    row.className="device";
    row.innerHTML='<span class="mast"><svg><use href="#i-radio"/></svg></span><div class="devname">A'+i+
      (i===1?'<small>Reference</small>':'')+'</div><div class="status"><i></i><span>Waiting</span></div>';
    $("devices").append(row);
    const label=document.createElement("b"); label.textContent="A"+i; $("fields").append(label);
    for(const [j,axis] of ["X","Y","Z","Bias"].entries()) {
      const input=document.createElement("input");
      input.type="number";input.step="any";input.required=true;input.id="a"+i+"-"+j;
      input.setAttribute("aria-label","A"+i+" "+axis+" in meters");
      if(j===3) {
        const bias=document.createElement("label");bias.textContent="A"+i+" · m";bias.append(input);$("bias").append(bias);
        input.oninvalid=()=>{$("bias").parentElement.open=true;};
      } else $("fields").append(input);
    }
  }
  for(let i=1;i<=2;i++) {
    const tag=document.createElement("button");
    tag.className="tag";
    tag.style.setProperty("--tag",colors[i-1]);
    tag.innerHTML='<div class="taghead"><b><i></i>T'+i+'</b><span>Waiting</span></div>'+
      '<div class="metrics"><span><small>X</small><strong>—</strong></span><span><small>Y</small><strong>—</strong></span></div>'+
      '<div class="tagfoot">No position yet</div>';
    tag.disabled=true;
    tag.onclick=()=>{
      follow=follow===i ? null : i;
      if(!follow) fit(); else draw();
      showRows();
    };
    $("tags").append(tag);
  }
}
function anchorStatus(a) {
  if(a.phase==="connected") {
    if(a.sync) return ["Synced","ok"];
    if(a.age!==null && a.age>=4) return ["No reports","warn"];
    if(a.radio===false) return ["Radio error","warn"];
    return [a.age===null ? "Connected" : "No sync","warn"];
  }
  if(a.phase==="retrying") return ["Retrying","warn"];
  if(a.phase==="connecting") return ["Connecting",""];
  if(a.phase==="off") return ["Offline",""];
  return [state.error?"Unavailable":"Searching",""];
}
function showRows() {
  const sim=state.mode==="demo", stopped=state.mode==="stop";
  const linked=state.anchors.filter(a=>a.phase==="connected").length;
  const synced=state.anchors.filter(a=>a.sync).length;
  const health=sim?"Simulated data":state.error?"Receiver issue":stopped?"Disconnected":
    linked===4?"4 anchors connected":linked?"Connecting · "+linked+" of 4":"Scanning for anchors";
  $("health").lastElementChild.textContent=health;
  $("health").dataset.tone=sim||state.error?"warn":linked?"ok":"";
  $("count").textContent=linked+" / 4";
  $("sync").textContent=synced+" synchronized";
  $("connect").textContent=sim?"Return to live":stopped||state.failed?"Scan & connect":"Disconnect";
  $("connect").classList.toggle("primary",stopped||sim||state.failed);
  const error=state.anchors.find(a=>a.error||a.warning);
  let note;
  if(sim) note="Simulated anchors and tags. Bluetooth is disconnected.";
  else if(stopped) note="Start a scan to connect A1 through A4.";
  else if(state.error) note=state.error+(state.failed?"":" Retrying automatically.");
  else if(error) note="A"+error.id+" · "+(error.error||error.warning);
  else if(!linked && state.scans) note="Looking for UWB-A1 through UWB-A4. Check power and close other receivers.";
  else if(!linked) note="Finding nearby anchors over Bluetooth LE…";
  else if(synced<3) note="Keep A1 powered. A fix needs three synchronized anchors to hear the same tag.";
  else if(!state.layout) note="Enter the antenna positions to enable XY tracking.";
  else note="Move a tag to wake it. Resting tags report about once a minute.";
  $("scanNote").textContent=window.UWB_REMOTE ?
    (synced<3 ? "Three synchronized anchors must hear the same tag." :
      state.layout ? "Showing updates from the PC gateway." : "Waiting for measurements on the gateway PC.") : note;
  $("scanNote").className=state.error||error?"sub error":"sub";
  for(const a of state.anchors) {
    const row=$("devices").children[a.id-1], [status,tone]=anchorStatus(a);
    row.dataset.tone=tone;
    row.querySelector(".status span").textContent=status;
    const loc=state.layout?.sites[a.id-1];
    row.title=[sim?"Simulated A"+a.id:"UWB-A"+a.id,a.address,
      a.rssi!=null?"Discovery "+a.rssi+" dBm":null,loc?"XYZ "+loc.join(", ")+" m":null,
      a.age!=null?"Last report "+elapsed(a.age):null,a.error||a.warning].filter(Boolean).join("\n");
  }
  for(const t of state.tags) {
    const row=$("tags").children[t.id-1], f=t.fix;
    row.classList.toggle("old",t.stale);
    row.disabled=!f;
    row.setAttribute("aria-pressed",String(follow===t.id));
    const coords=row.querySelectorAll("strong");
    coords[0].textContent=fmt(f?.x_m);coords[1].textContent=fmt(f?.y_m);
    const motion= t.heard!==null && t.heard<75 ? t.motion : null;
    const label=t.stale?"Last known":motion==="moving"?"Moving":motion==="stationary"?"Stationary":
      f?"Tracked":t.heard===null?"Waiting":t.heard<75?"Detected":"Last heard";
    row.querySelector(".taghead span").textContent=follow===t.id&&!t.stale?"Following":label;
    const metric=f && pressed("sigma") ? "σ "+f.sigma_xy_m.toFixed(2)+" m" :
      f?.initialized?"Acquiring":fmt(f?.speed_m_s)+" m/s";
    const note=f? f.anchors_used+" anchors  ·  "+metric+"  ·  "+elapsed(t.age):
      t.heard===null?"No packets received":!state.layout?"Heard "+elapsed(t.heard)+" · Setup needed":
      "Heard "+elapsed(t.heard)+" · Awaiting fix";
    row.querySelector(".tagfoot").textContent=t.reason ? (f?"Fix "+elapsed(t.age)+" · ":"")+t.reason : note;
    row.title=f? (follow===t.id?"Click to stop following":"Click to follow T"+t.id)+"\nXY sigma "+f.sigma_xy_m.toFixed(2)+
      " m · Fit RMS "+f.rms_m.toFixed(2)+" m\n"+label+" · "+note : note;
  }
}
function render(data) {
  state=data;lastOK=performance.now();
  const sim=state.mode==="demo";
  setPress("live",!sim);setPress("demo",sim);
  $("demoFlag").hidden=!sim;
  $("empty").hidden=!!state.layout || sim;
  const key=JSON.stringify([sim,state.layout]);
  if(frameKey!==key) {
    frameKey=key;
    follow=null; $("tip").hidden=true;
    fit(!sim);
  }
  if(follow && !state.tags[follow-1].fix) follow=null;
  updateConnection(true);
  showRows();draw();
}
async function setup() {
  try {
    const form=await request("config");
    revision=form.revision;
    form.rows.forEach((r,i)=>r.forEach((v,j)=>{$("a"+(i+1)+"-"+j).value=v??"";}));
    $("height").value=form.height??"";
    $("validation").textContent="";
    $("dialog").showModal();$("a1-0").focus();
  } catch(err){showError(err.message);}
}
$("layout").onsubmit=async e=>{
  e.preventDefault();
  if(busy) return;
  const rows=[1,2,3,4].map(i=>[0,1,2,3].map(j=>$("a"+i+"-"+j).valueAsNumber));
  busy=true; serial++; e.submitter.disabled=true;
  try {
    await request("setup",{rows,height:$("height").valueAsNumber,revision});
    $("dialog").close();frameKey=null;
  } catch(err){$("validation").textContent=err.message;}
  finally {busy=false; e.submitter.disabled=false; poll();}
};
$("close").onclick=$("cancel").onclick=()=>$("dialog").close();
$("setup").onclick=$("measure").onclick=setup;
$("demo").onclick=$("preview").onclick=()=>change("demo");
$("live").onclick=()=>change("live");
$("connect").onclick=()=>change(state.mode==="live"&&!state.failed?"stop":"live");
function fit(native=false) {
  follow=null;
  const points=state?.layout ? [...state.layout.sites] : [];
  for(const t of state?.tags||[]) if(t.fix) points.push([t.fix.x_m,t.fix.y_m]);
  Grid.fit(view,points,native);
  draw();
}
function gridlines(ctx,v,mini) {
  const {w,h,z}=v;
  const [x0,y0]=Grid.locate(0,h,v),[x1,y1]=Grid.locate(w,0,v);
  const unit=z*Grid.ppm;
  const big=[.5,1,2,5,10,20,50,100,200,500,1000].find(n=>n*unit>=68)||1000;
  const small=unit>=65 ? .1 : unit>=9 ? 1 : big/5;
  ctx.fillStyle="#0b131e";ctx.fillRect(0,0,w,h);
  function lines(step,tone) {
    ctx.beginPath();ctx.strokeStyle=tone;ctx.lineWidth=1;
    for(let i=Math.ceil(x0/step);i<=Math.floor(x1/step);i++){
      const x=Math.floor((step*i-x0)*unit)+.5;
      ctx.moveTo(x,0);ctx.lineTo(x,h);
    }
    for(let i=Math.ceil(y0/step);i<=Math.floor(y1/step);i++){
      const y=Math.floor((y1-i*step)*unit)+.5;
      ctx.moveTo(0,y);ctx.lineTo(w,y);
    }
    ctx.stroke();
  }
  lines(small,"#14212e");
  if(unit>=65 && big>1) lines(1,"#1c2e3c");
  lines(big,"#203445");
  const [ox,oy]=Grid.project(0,0,v);
  ctx.beginPath();ctx.strokeStyle="#334e60";
  ctx.moveTo(Math.floor(ox)+.5,0);ctx.lineTo(Math.floor(ox)+.5,h);
  ctx.moveTo(0,Math.floor(oy)+.5);ctx.lineTo(w,Math.floor(oy)+.5);ctx.stroke();
  if(mini) return;
  ctx.fillStyle="#8398ab";ctx.font="11px Consolas,monospace";ctx.textAlign="center";
  for(let i=Math.ceil(x0/big);i<=Math.floor(x1/big);i++) {
    const x=(big*i-x0)*unit;
    if(x>40 && x<w-32) ctx.fillText(Grid.pretty(big*i),x,19);
  }
  ctx.textAlign="left";
  for(let i=Math.ceil(y0/big);i<=Math.floor(y1/big);i++) {
    const y=(y1-i*big)*unit;
    if(y>38 && y<h-42) ctx.fillText(Grid.pretty(big*i),12,y+4);
  }
  ctx.fillText("X",w-22,19);ctx.fillText("Y",12,19);
  const len=big*unit;
  ctx.strokeStyle="#9fb3c4";ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(22,h-30);ctx.lineTo(22,h-24);ctx.lineTo(22+len,h-24);ctx.lineTo(22+len,h-30);ctx.stroke();
  ctx.fillStyle="#b1c4d5";ctx.fillText(big+" m",22,h-37);
}
function circle(ctx,x,y,r,fill,stroke,width=1) {
  ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);
  if(fill){ctx.fillStyle=fill;ctx.fill();}
  if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke();}
}
function paint(ctx,v,mini=false) {
  gridlines(ctx,v,mini);
  if(!state?.layout) return;
  const {w,h}=v;
  const labels=[];
  const project=(x,y)=>Grid.project(x,y,v);
  function badge(x,y,name,tone) {
    if(mini||x<0||x>w||y<0||y>h) return;
    const choices=[[0,-32],[0,32],[35,0],[-35,0],[30,-28],[-30,-28]];
    const [a,b]=choices.map(([dx,dy])=>[x+dx,y+dy]).find(([a,b])=>
      a>=18 && b>=13 && a<=w-18 && b<=h-13 && labels.every(([u,l])=>Math.abs(a-u)>36||Math.abs(b-l)>24))||[x,y-32];
    labels.push([a,b]);ctx.fillStyle="#0d1925";ctx.strokeStyle=tone+"75";ctx.lineWidth=1;
    ctx.beginPath();ctx.roundRect(a-16,b-11,32,22,6);ctx.fill();ctx.stroke();
    ctx.fillStyle=tone;ctx.font="bold 12px Consolas,monospace";ctx.textAlign="center";ctx.fillText(name,a,b+4);
  }
  for(const t of state.tags) {
    if(!t.fix) continue;
    const tone=colors[t.id-1], [x,y]=project(t.fix.x_m,t.fix.y_m);
    if(pressed("trails")) {
      const pts=t.trail.map(p=>project(...p));
      ctx.lineCap="round";
      for(let n=1;n<pts.length;n++) {
        ctx.globalAlpha=(.06+.83*n/pts.length)*(t.stale || !ready ? .45 : 1);
        ctx.strokeStyle=tone;ctx.lineWidth=mini?1:2.5;ctx.beginPath();ctx.moveTo(...pts[n-1]);ctx.lineTo(...pts[n]);ctx.stroke();
        if(!mini && n%4===0)circle(ctx,...pts[n],2.7,tone);
      }
      ctx.globalAlpha=1;
    }
  }
  ctx.lineCap="butt";
  state.layout.sites.forEach(([ax,ay,az],i)=>{
    const a=state.anchors[i], [x,y]=project(ax,ay);
    const tone=!ready?"#8091a3":a.sync?"#49e2c1":a.phase==="connected"?"#ffe096":"#a0b2c7";
    if(mini){ctx.fillStyle=tone;ctx.fillRect(Math.floor(x)-1,Math.floor(y)-1,3,3);return;}
    ctx.beginPath();ctx.roundRect(x-11,y-11,22,22,5);ctx.fillStyle="#0c1c26";ctx.fill();
    ctx.lineWidth=1.8;ctx.strokeStyle=tone;ctx.stroke();
    ctx.fillStyle=tone;ctx.beginPath();ctx.roundRect(x-4,y-4,8,8,1.5);ctx.fill();
    badge(x,y,"A"+a.id,tone);
    devices.push({x,y,text:"A"+a.id+" · "+(ready?anchorStatus(a)[0]:"Offline")+"\n"+Grid.xy(ax,ay)+"   Z "+az+" m"});
  });
  for(const t of state.tags) {
    if(!t.fix) continue;
    const f=t.fix,[x,y]=project(f.x_m,f.y_m),tone=colors[t.id-1];
    const stale=t.stale||!ready;
    if(mini){
      circle(ctx,x,y,2,stale?"#0b131e":tone,tone); continue;
    }
    if(!stale && pressed("sigma")) {
      const r=f.sigma_xy_m*Grid.ppm*v.z;
      if(r>10) ctx.setLineDash([4,3]);
      circle(ctx,x,y,r,tone+"20",tone,1.5);ctx.setLineDash([]);
      circle(ctx,x,y,Math.min(4,Math.max(1,r/2)),tone);
    } else {
      if(!stale)circle(ctx,x,y,19,tone+"14",tone+"44");
      circle(ctx,x,y,10,"#0a121a",tone,2);
      if(!stale) circle(ctx,x,y,6,tone); else circle(ctx,x,y,4,null,tone);
    }
    badge(x,y,"T"+t.id,tone);
    devices.push({x,y,text:"T"+t.id+" · "+(stale?"Last known":f.mode)+"\n"+Grid.xy(f.x_m,f.y_m)+
      "\n"+f.anchors_used+" anchors · XY σ "+f.sigma_xy_m.toFixed(2)+" m"});
  }
}
function draw() {
  if(!view.w || !view.h)return;
  const ctx=canvas.getContext("2d");
  ctx.setTransform(canvas.width/view.w,0,0,canvas.height/view.h,0,0);
  if(follow && state?.tags[follow-1].fix) {
    const f=state.tags[follow-1].fix;view.x=Grid.pixel(f.x_m);view.y=Grid.pixel(f.y_m);
  }
  devices=[];
  paint(ctx,view);
  $("native").classList.toggle("active",view.z===1);
  $("scale").textContent=view.z===1?"10 cm/px":"10 cm cells · "+Grid.pretty(10/view.z)+" cm/px";
  $("zoomLevel").textContent=Grid.pretty(view.z)+"×";
}
new ResizeObserver(()=>{
  view.w=canvas.clientWidth;view.h=canvas.clientHeight;
  canvas.width=Math.round(view.w*devicePixelRatio);canvas.height=Math.round(view.h*devicePixelRatio);
  draw();
}).observe($("viewport"));
function magnify(factor,x,y) {Grid.zoom(view,view.z*factor,x,y);draw();}
$("plus").onclick=()=>magnify(1.5);
$("minus").onclick=()=>magnify(1/1.5);
$("fit").onclick=()=>fit();
$("native").onclick=()=>{Grid.zoom(view,1);draw();};
for(const id of ["trails","sigma"]) $(id).onclick=()=>{setPress(id,!pressed(id));if(ready)showRows();draw();};
canvas.addEventListener("wheel",e=>{
  e.preventDefault();magnify(Math.exp(-Math.sign(e.deltaY)*.18),e.offsetX,e.offsetY);
},{passive:false});
canvas.onpointerdown=e=>{
  if(e.button!==0)return;
  follow=null;
  canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,view.x,view.y];
  canvas.classList.add("grabbing");$("tip").hidden=true;
};
canvas.onlostpointercapture=()=>{drag=null;canvas.classList.remove("grabbing");};
canvas.onpointermove=e=>{
  const x=e.offsetX,y=e.offsetY;
  if(drag){
    view.x=drag[2]-(e.clientX-drag[0])/view.z;view.y=drag[3]+(e.clientY-drag[1])/view.z;
    draw();
  }
  $("cursor").textContent=Grid.xy(...Grid.locate(x,y,view));
  const d=devices.findLast(p=>Math.hypot(p.x-x,p.y-y)<17);
  $("tip").hidden=!d||!!drag;
  if(d){
    $("tip").textContent=d.text;
    $("tip").style.left=Math.max(4,Math.min(x+18,view.w-$("tip").offsetWidth-8))+"px";
    $("tip").style.top=Math.max(4,Math.min(y+18,view.h-$("tip").offsetHeight-8))+"px";
  }
};
canvas.onpointerleave=()=>{$("tip").hidden=true;$("cursor").textContent="X —   Y —";};
canvas.onkeydown=e=>{
  const move={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];
  if(move){e.preventDefault();follow=null;view.x+=move[0]*50/view.z;view.y+=move[1]*50/view.z;draw();}
  if(e.key==="+"||e.key==="=")magnify(1.5);
  if(e.key==="-")magnify(1/1.5);
  if(e.key==="1")$("native").click();
  if(e.key.toLowerCase()==="f")fit();
};
$("export").onclick=()=>{
  const v=Grid.exportView(view);
  if(v.w*v.h>16000000 || Math.max(v.w,v.h)>12000) {
    showError("Zoom in to export a smaller area at 10 cm per pixel.");return;
  }
  const buffer=document.createElement("canvas");buffer.width=v.w;buffer.height=v.h;
  paint(buffer.getContext("2d"),v,true);
  buffer.toBlob(blob=>{
    if(!blob){showError("Unable to export. Zoom in and try again.");return;}
    const link=document.createElement("a");link.href=URL.createObjectURL(blob);
    link.download="UWB-"+(state.mode==="demo"?"demo-":"")+"10cm-X"+(v.x-(v.w-1)/2)/10+
      "-Y"+(v.y-(v.h-1)/2)/10+".png";
    link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000);
  });
};
$("fields").innerHTML="<span></span><span>X · m</span><span>Y · m</span><span>Z · m</span>";
makeRows();
if (!window.UWB_REMOTE) {
  poll();
  setInterval(poll,450);
}
