"use strict";
window.UWB_REMOTE = true;

// This viewer has no access to the BLE and geometry control endpoints.
window.addEventListener("DOMContentLoaded", async () => {
  const local = location.origin === "http://127.0.0.1:8767";
  const access = $("access"), field = $("pair"), wire = $("wire");
  const controls = $("signin").querySelector("button");
  let project, auth, socket, sample, code, offset=0, renewAt=0;
  let last=0, lastGet=0, retry=0, tick=0, joined=false, connecting=false, fetching=false;
  let generation=0, healthCheck=0, message="";
  function status(txt,bad=false) {
    wire.textContent=txt;
    wire.classList.toggle("late",bad);
  }
  async function gatewayCode() {
    const r=await fetch("./api/viewer",{method:"POST",headers:{"X-UWB-Local":"1"}});
    if(!r.ok)throw Error("Local pairing failed.");
    return (await r.json()).code;
  }
  function disconnect() {
    const old=socket;socket=null;joined=false;
    if(old)old.close();
  }
  function signOut(reason="") {
    generation++;disconnect();
    auth=sample=state=code=null;last=0;follow=null;frameKey=null;status("Signed out");
    devices=[];ready=false;$("tip").hidden=$("empty").hidden=true;
    $("tags").replaceChildren();$("devices").replaceChildren();
    $("fields").replaceChildren();$("bias").replaceChildren();
    makeRows();updateConnection(false);
    $("logout").hidden=true;$("authError").textContent=reason;
    field.value="";draw();
    if(!access.open)access.showModal();
  }
  async function cloud(path,body) {
    const headers={apikey:project.key};
    if(body)headers["Content-Type"]="application/json";
    else headers.Authorization="Bearer "+auth.access_token;
    const result=await fetch(project.url+path,{headers,method:body?"POST":"GET",
      body:body?JSON.stringify(body):undefined,cache:"no-store",signal:AbortSignal.timeout(9000)});
    if(!result.ok) throw Error(String(result.status));
    const server=Date.parse(result.headers.get("Date"));
    if(Number.isFinite(server)) offset=server-Date.now();
    return result.json();
  }
  function receive(row) {
    const stamp=Date.parse(row?.updated_at);
    if(!Number.isFinite(stamp)||stamp<=last)return;
    last=stamp;sample=row.snapshot;
    display();
  }
  function display() {
    if(!auth)return;
    const seconds=Math.max(0,(Date.now()+offset-last)/1000);
    const active=sample?.mode==="live" && seconds<25;
    if(!active) {
      if(ready || $("health").lastElementChild.textContent!=="No live data") {
        state=null;follow=null;frameKey=null;$("tip").hidden=$("empty").hidden=true;
        updateConnection(false);
        for(const field of $("tags").querySelectorAll("strong"))field.textContent="-";
        for(const row of [...$("tags").children,...$("devices").children])row.title="";
      }
      $("scanNote").textContent="Keep UWB Cloud.cmd running on the gateway PC.";
      $("health").lastElementChild.textContent="No live data";
      status(!sample?"Awaiting gateway":sample.mode==="stop"?"Gateway paused":"Gateway offline",true);
      if(local && message) $("scanNote").textContent=message;
      return;
    }
    const data=structuredClone(sample);
    // A snapshot is a point in time. Do not advance a tag across a radio gap.
    for(const a of data.anchors) if(a.age!=null)a.age+=seconds;
    for(const t of data.tags){
      if(t.age!=null)t.age+=seconds;
      if(t.heard!=null)t.heard+=seconds;
      if(t.fix && t.age>(t.fix.mode==="stationary" && t.motion!=="moving" ? 75:4))t.stale=true;
    }
    render(data);
    status((joined?"Realtime":"Refreshing")+" · "+elapsed(seconds),seconds>15);
  }
  async function refresh() {
    if(fetching || !auth)return;
    const run=generation;
    fetching=true;lastGet=Date.now();
    try{
      const rows=await cloud("/rest/v1/uwb_live?id=eq.1&select=updated_at,snapshot");
      if(run===generation)receive(rows[0]);
    }catch(e){
      if(e.message==="401" && run===generation)renewAt=0;
    }finally {fetching=false;}
  }
  function openSocket() {
    disconnect();
    retry=Date.now()+8000;
    const ws=socket=new WebSocket(project.url.replace("https:","wss:")+
      "/realtime/v1/websocket?vsn=1.0.0&apikey="+encodeURIComponent(project.key));
    const topic="realtime:uwb-monitor";
    const send=(name,event,payload)=>ws.send(JSON.stringify({topic:name,event,payload,ref:String(++tick)}));
    const pulse=setInterval(()=>{
      if(ws.readyState===WebSocket.OPEN) send("phoenix","heartbeat",{});
    },22000);
    ws.onopen=()=>{
      if(ws!==socket)return;
      send(topic,"phx_join",{access_token:auth.access_token,config:{
        broadcast:{self:false,ack:false},presence:{enabled:false,key:""},
        postgres_changes:[{event:"*",schema:"public",table:"uwb_live"}]}});
    };
    ws.onmessage=({data})=>{
      if(ws!==socket || typeof data!=="string")return;
      const msg=JSON.parse(data);
      if(msg.topic!==topic)return;
      if(msg.event==="postgres_changes") {
        joined=true;
        receive(msg.payload.data?.record);
      } else if(msg.event==="phx_reply" && msg.payload.status==="ok") {
        refresh();
      } else if(msg.event==="phx_error" || msg.event==="phx_close" || msg.payload?.status==="error") {
        ws.close();
      }
    };
    ws.onclose=()=>{clearInterval(pulse);if(ws===socket){socket=null;joined=false;}};
  }
  async function signIn(value, renewal=false) {
    if(connecting)return;
    connecting=true;controls.disabled=true;
    const run=++generation;
    try{
      if(!/^[a-f0-9]{24}\.[a-zA-Z0-9_-]{43}$/.test(value))throw Error("400");
      const [id,password]=value.split(".");
      const login=await cloud("/auth/v1/token?grant_type=password",
        {email:"uwb-"+id+"@example.com",password});
      if(run!==generation)return;
      if(login.user?.app_metadata?.uwb_role!=="viewer")throw Error("403");
      code=value;auth=login;renewAt=Date.now()+1000*(login.expires_in-120);
      field.value="";access.close();$("logout").hidden=false;
      openSocket();await refresh();display();
    }catch(err){
      if(run!==generation)return;
      if(["400","401","403"].includes(err.message))signOut("Check your viewer code and try again.");
      else if(renewal)renewAt=Date.now()+30000;
      else signOut("Unable to sign in. Check the gateway and internet connection.");
    }finally{connecting=false;controls.disabled=false;}
  }
  async function syncLocal(){
    try {message=(await (await fetch("./api/status")).json()).message;}catch{message="Gateway offline";}
    if(!auth && !connecting && !access.open &&
        (message.startsWith("Publishing") || message==="Local receiver paused"))
      await signIn(await gatewayCode());
    if(!auth && !access.open)status(message);
  }
  $("signin").onsubmit=e=>{e.preventDefault();signIn(field.value.trim());};
  access.oncancel=e=>e.preventDefault();
  $("logout").onclick=()=>{
    if(auth) fetch(project.url+"/auth/v1/logout?scope=local",{method:"POST",
      headers:{apikey:project.key,Authorization:"Bearer "+auth.access_token}}).catch(()=>{});
    signOut();
  };
  $("copyCode").onclick=async()=>{
    try{
      await navigator.clipboard.writeText(await gatewayCode());
      $("copyCode").textContent="Copied";
    }catch{showError("Clipboard unavailable. Check browser permissions.");}
    setTimeout(()=>{$("copyCode").textContent="Copy viewer code";},2000);
  };
  try{project=await (await fetch("./project.json",{cache:"no-store"})).json();}
  catch{status("Configuration unavailable",true);return;}
  if(local){
    $("webMap").href=project.page;
    $("webMap").hidden=$("localMap").hidden=$("copyCode").hidden=false;
    await syncLocal();
  }else access.showModal();
  setInterval(()=>{
    const now=Date.now();
    if(local && now-healthCheck>3000){healthCheck=now;syncLocal();}
    if(!auth)return;
    if(now>renewAt)signIn(code,true);
    if(!socket && now>retry && !connecting)openSocket();
    if(now-lastGet>(joined?15000:2200))refresh();
    if(joined && now+offset-last>20000)disconnect();
    display();
  },1000);
});
