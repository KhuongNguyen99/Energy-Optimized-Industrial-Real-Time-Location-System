// The same five wire records drive the drawing, the length list and the 3D highlights.
const elById=id=>document.getElementById(id);
const drawing=elById('circuitDrawing'), lines=elById('circuitLines');
let inCircuit=false;
const paths={
  W1:{from:'Battery +', to:'Charger +',parts:['battery','charger'],
      d:'M184 49H320',tag:[252,49],ends:[[184,49,'+'],[320,49,'+']]},
  W2:{from:'Battery −', to:'Charger −',parts:['battery','charger'],
      d:'M184 105H320',tag:[252,105],ends:[[184,105,'−'],[320,105,'−']]},
  W3:{from:'Charger +', to:'Switch end',parts:['charger','switch'],
      d:'M437 142V186Q437 204 419 204H304Q286 204 286 222V262Q286 278 302 278H320',
      tag:[365,204],ends:[[437,142,'+'],[320,278,'']]},
  W4:{from:'Switch middle', to:'UWB board +',parts:['switch','board'],
      d:'M320 312H184',tag:[252,312],ends:[[320,312,''],[184,312,'+']]},
  W5:{from:'Charger −', to:'UWB board −',parts:['charger','board'],
      d:'M365 142V156Q365 172 349 172H236Q218 172 218 190V246Q218 262 202 262H184',
      tag:[252,172],ends:[[365,142,'−'],[184,262,'−']]}
};
function port([x,y,sign]){
  const mark=sign?`<path class="polarity" d="M-4.6 0H4.6${sign==='+'?'M0-4.6V4.6':''}"/>`:'';
  return `<g transform="translate(${x} ${y})"><circle class="port" r="${sign?10.5:8.5}"/>${mark}</g>`;
}
function wireDrawing(w){
  const p=paths[w.id], [x,y]=p.tag;
  const joint=variant==='Anchor-2200'&&['W1','W2'].includes(w.id)?
    `<g transform="translate(211 ${y})"><rect x="-9" y="-7" width="18" height="14" rx="2" fill="#fff9e9" stroke="#8d846a"/><path d="M0-7V7M-5-2H5" stroke="#978c70"/></g>`:'';
  return `<g class="circuit-wire ${w.color}" role="button" tabindex="0" data-line="${w.id}"
    aria-label="${w.id}, ${w.color}, ${p.from} to ${p.to}">
    <path class="trace" d="${p.d}"/><path class="pick" d="${p.d}"/>
    ${p.ends.map(port).join('')}${joint}
    <g transform="translate(${x} ${y})"><rect class="wire-tag" x="-21" y="-13" width="42" height="26" rx="9"/>
      <text y="5">${w.id}</text></g>
    </g>`;
}
function mm(n){return Number(n).toFixed(1)+' mm'}
function cutText(w){
  if(w.segments?.length===2)return 'Cut adapter wire only · '+mm(w.segments[1].cut_mm);
  return w.cut_mm==null?'Keep the battery wire intact':'Cut length · '+mm(w.cut_mm);
}
function segmentRows(w){
  if(w.segments?.length!==2)return '';
  return `<div class="terminal"><span>Battery</span><strong>${mm(w.segments[0].length_mm)} · keep intact</strong></div>
    <div class="terminal"><span>Adapter</span><strong>${mm(w.segments[1].length_mm)} in the model</strong></div>`;
}
function wireHint(w){
  const tag=variant==='Tag-300',adapter=variant==='Anchor-2200';
  if(w.id==='W1'||w.id==='W2'){
    const mark=w.id==='W1'?'+':'−';
    return adapter?`Keep the battery wire intact. Only cut the short ${w.color} adapter wire. Match it to the battery ${mark} mark on the charger.`:
      `Keep the ${w.color} battery wire intact. Check that it lines up with ${mark} at the charger’s battery socket.`;
  }
  if(w.id==='W3')return 'Use the switch end that connects to the middle when you turn it on. Leave the other end empty and cover it.';
  if(w.id==='W4')return 'Use the middle switch contact. With the antenna up and both USB ports on the left, the UWB board’s + point is the lower square one.';
  const origin=tag?'This wire skips the switch.':
    adapter?'Use the charger’s outgoing black wire. Keep it separate from the black battery wire.':'Use the black wire from the charger’s second socket.';
  return origin+' With the antenna up and both USB ports on the left, the UWB board’s − point is the upper round one.';
}
function setCircuit(open){
  inCircuit=open;
  viewport.classList.toggle('circuit-open',open);
  elById('circuitPanel').hidden=!open;
  elById('showCircuit').setAttribute('aria-pressed',open);
  elById('showModel').setAttribute('aria-pressed',!open);
  elById('modelLegend').hidden=open;
  elById('wiresToggle').hidden=open;
}
function showDiagram(){
  setCircuit(true);
  renderButtons();
  renderWires();
}
function showModel(findWire=false){
  setCircuit(false);
  if(findWire){
    mode='wiring';
    wiresVisible=true;
    updateMode();
  }else{
    renderButtons();
    renderWires();
    render();
  }
}
function renderCircuit(model,w){
  if(drawing.dataset.case!==variant){
    drawing.dataset.case=variant;
    elById('cellSize').textContent=variant.split('-')[1]+' mAh';
    elById('circuitName').textContent={'Tag-300':'One battery socket','Anchor-800':'Two separate sockets','Anchor-2200':'Battery adapter'}[variant];
    elById('chargerNote').textContent=model.circuit.note;
    elById('chargerModel').textContent=model.charger;
    drawing.querySelectorAll('[data-part="charger"] .board-marks text').forEach((node,i)=>node.textContent=model.circuit.marks[i]);
    lines.innerHTML=model.wires.map(wireDrawing).join('');
  }
  const marked=elById('boardLabels').checked;
  drawing.classList.toggle('with-labels',marked);
  lines.classList.toggle('has-selection',!!w);
  for(const g of lines.children)g.setAttribute('aria-pressed',g.dataset.line===selected);
  for(const part of drawing.querySelectorAll('.part'))part.classList.toggle('linked',!!w&&paths[w.id].parts.includes(part.dataset.part));
  elById('findIn3D').hidden=!w;
  elById('wireTitle').textContent=w?`${w.id} · ${w.color} · ${paths[w.id].from} → ${paths[w.id].to}`:'Select a wire to follow it';
  elById('wireHelp').textContent=w?wireHint(w):
    'This diagram shows connections. Positions on the parts may differ. Check the + and − marks before connecting the battery.'+
    (variant==='Anchor-2200'?' Confirm which points are for the battery and which feed the UWB board.':'');
}
function renderWires(){
  const model=MODELS[variant], w=model.wires.find(row=>row.id===selected);
  elById('wiresToggle').setAttribute('aria-pressed',wiresVisible);
  elById('wiresToggle').textContent=wiresVisible?'Wires visible':'Wires hidden';
  document.querySelector('.wire-panel .intro').textContent='Choose a wire to see where it connects. Lengths in bold follow the 3D model.';
  const activeFocus=document.activeElement?.dataset.wire;
  elById('wires').innerHTML=model.wires.map(row=>{
    const p=paths[row.id],active=selected===row.id,color='#'+COLORS[row.id].toString(16).padStart(6,'0');
    return `<button class="wire ${active?'active':''}" data-wire="${row.id}" aria-pressed="${active}">
      <span class="wire-top"><span class="wire-id"><i class="wire-swatch" style="background:${color}"></i>${row.id}</span>
      <span class="wire-length">${mm(row.length_mm)}</span></span>
      <span class="wire-route">${p.from} → ${p.to}</span>
      <span class="wire-cut">${cutText(row)}</span></button>`;
  }).join('');
  if(activeFocus)elById('wires').querySelector('[data-wire="'+activeFocus+'"]').focus({preventScroll:true});
  const endpoints=w?paths[w.id]:null;
  elById('wireDetail').innerHTML=w?`<h3>${w.id} · ${w.color} wire</h3>
    <div class="terminal"><span>From</span><strong>${endpoints.from}</strong></div>
    <div class="terminal"><span>To</span><strong>${endpoints.to}</strong></div>
    <div class="terminal"><span>Route</span><strong>${mm(w.length_mm)} in the model</strong></div>
    ${segmentRows(w)}
    <p><b>${cutText(w)}</b></p><p>${wireHint(w)}</p>
    <details><summary>Board and switch labels</summary><p>${safe(w.from)} → ${safe(w.to)}</p></details>`:
    '<p>Cut lengths are estimates for new wire. Check the fit first. Keep the original battery wires intact.</p>';
  if(inCircuit)renderCircuit(model,w);
}
function selectWire(id){
  selected=selected===id?null:id;
  wiresVisible=true;
  if((mode==='base'&&['W4','W5'].includes(selected))||(mode==='deck'&&['W1','W2','W3'].includes(selected)))mode='wiring';
  updateMode();
}
elById('showCircuit').onclick=showDiagram;
elById('showModel').onclick=()=>showModel();
elById('findIn3D').onclick=()=>{showModel(true);elById('showModel').focus({preventScroll:true})};
elById('boardLabels').onchange=()=>drawing.classList.toggle('with-labels',elById('boardLabels').checked);
elById('wires').addEventListener('click',e=>{
  const b=e.target.closest('[data-wire]');
  if(b)selectWire(b.dataset.wire);
});
function selectLine(e){
  const g=e.target.closest('[data-line]');
  if(g)selectWire(g.dataset.line);
}
lines.addEventListener('click',selectLine);
lines.addEventListener('keydown',e=>{
  if(e.key==='Enter'||e.key===' '){e.preventDefault();selectLine(e)}
});

