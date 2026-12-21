let current='uwb',mode='drawing',photoIndex=0,dispose=null;
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const binary=b=>Uint8Array.from(atob(b),c=>c.charCodeAt(0));
const stepURLs=Object.fromEntries(Object.entries(FILES).map(([k,b])=>[k,URL.createObjectURL(new Blob([binary(b)],{type:'application/step'}))]));
const images=PHOTOS.map((b,i)=>i?URL.createObjectURL(new Blob([Uint8Array.from(atob(b),c=>c.charCodeAt(0))],{type:'image/jpeg'})):null);
function picture(box,spec,trim=false){
 const [n,x,y,w,h,label]=spec;
 let img=document.createElement('img');img.alt=label||'A set of components in the supplied overview';img.src=images[n];box.append(img);
 const position=()=>{let W=box.clientWidth,H=box.clientHeight;if(!W||!H)return;
 let a=Math[trim?'max':'min'](W/w,H/h);
 let left=Math.min(0,Math.max(W-2252*a,(W-w*a)/2-x*a)),top=Math.min(0,Math.max(H-4000*a,(H-h*a)/2-y*a));
 if(2252*a<W)left=(W-2252*a)/2;if(4000*a<H)top=(H-4000*a)/2;Object.assign(img.style,{width:2252*a+'px',top:top+'px',left:left+'px'})};
 position();let ro=new ResizeObserver(position);ro.observe(box);return ()=>ro.disconnect()
}
function fullPhoto(n){$('modalTitle').textContent='Photo '+n+' of 9'+(n===9?' · All six sets':'');$('full').src=images[n];$('full').alt='Original source photo '+n;$('modal').showModal()}
$('overview').onclick=()=>fullPhoto(9);$('close').onclick=()=>$('modal').close();$('modal').onclick=e=>{if(e.target===$('modal'))$('modal').close()};
function choose(k,m='drawing'){
 current=k;mode=m;photoIndex=0;render()
}
function render(){
 if(dispose)dispose();dispose=null;
 let k=current,p=info[k], model=!!MESH[k];
 document.querySelectorAll('[data-part]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.part===k))
 $('views').innerHTML=[['drawing','Dimensions'],...(model?[['step','3D model']]:[]),['photos','Photos']].map(([id,t])=>`<button data-mode="${id}" aria-pressed="${id===mode}">${t}</button>`).join('');
 $('views').querySelectorAll('button').forEach(btn=>btn.onclick=()=>{mode=btn.dataset.mode;photoIndex=0;render();$('views').querySelector('[aria-pressed=true]').focus({preventScroll:true})});
 $('counter').textContent=String(keys.indexOf(k)+1).padStart(2,'0')+' / 08';
 let s=$('stage');
 if(mode==='drawing'){s.innerHTML=draw(k);$('caption').textContent=p.cap}
 if(mode==='photos'){
 const f=p.photos[photoIndex];
 s.innerHTML='<div id="imageBox" class="photo"></div><div class="controls"><button id="fullButton">Full photo ↗</button><button id="prev" aria-label="Previous photo">←</button><button id="next" aria-label="Next photo">→</button></div>';
 dispose=picture($('imageBox'),f);$('caption').textContent='Photo '+f[0]+' · '+f[5];
 $('counter').textContent=(photoIndex+1)+' / '+p.photos.length;
 $('fullButton').onclick=()=>fullPhoto(f[0]);
 for(let [id,delta] of [['prev',-1],['next',1]])$(id).onclick=()=>{photoIndex=(photoIndex+delta+p.photos.length)%p.photos.length;render();$(id).focus({preventScroll:true})}
 }
 if(mode==='step'){
 s.innerHTML='<canvas id="model" tabindex="0" aria-label="Rotate this model by dragging or pressing arrow keys"></canvas><div class="controls"><button id="minus" aria-label="Zoom out">−</button><button id="plus" aria-label="Zoom in">+</button><button id="flat">Top</button><button id="resetView">Reset</button></div>';
 $('caption').textContent=p.step+' Drag to rotate.';dispose=viewer(k,$('model'))
 }
 $('facts').innerHTML=`<span class="evidence ${p.cls||''}">${p.kind}</span><h2>${p.title}</h2><p class="sub">${p.sub}</p><div class="readout"><div class="value">${p.v}</div><small>${p.what}</small></div>`+p.rows.map(([l,v])=>`<div class="row"><span>${l}</span><strong>${v}</strong></div>`).join('')+`<div class="notice">${p.alert}</div><div class="sources">${p.sources.map(([name,url])=>'<a href="'+url+'" target="_blank" rel="noopener">'+name+'</a>').join('')}${model?'<a href="'+stepURLs[k]+'" download="'+({uwb:"DWM3001CDK-C2-community",blue:"Adafruit-4410",black:"Adafruit-6091"}[k])+'.step">Download STEP</a>':''}</div><details><summary>Details and limits</summary><p>${p.more}</p></details>`
}
$('nav').innerHTML=keys.map((k,i)=>{let p=info[k];return ({0:'<div class="navhead">Shared parts</div>',2:'<div class="navhead">Chargers</div>',5:'<div class="navhead">Batteries</div>'}[i]||'')+`<button class="part" data-part="${k}">${thumbnail(k)}<span class="id">${p.nav}<small>${p.part}</small></span><span class="qty">×${p.qty}</span></button>`}).join('');
$('nav').querySelectorAll('button').forEach(el=>el.onclick=()=>{choose(el.dataset.part);if(innerWidth<741)document.querySelector('.middle').scrollIntoView({block:'nearest'})})
$('groups').innerHTML=bundles.map(([name,batt,crop,spec,mah,charger],i)=>`<article class="panel group"><div class="photo" id="group${i}"></div><div class="grouptext"><div class="between"><h3>${name} · ${mah}</h3><b>× 2</b></div><p>${info[batt].part} + ${charger}</p><button data-jump="${batt}">Battery drawing</button> &nbsp; <button data-jump="${crop}">Charger drawing</button></div></article>`).join('');
bundles.forEach((b,i)=>picture($('group'+i),b[3],true));
document.querySelectorAll('[data-jump]').forEach(el=>el.onclick=()=>{choose(el.dataset.jump);$(innerWidth<741?'stage':'inspector').scrollIntoView({block:'start'})})
$('paper').innerHTML=sheet();
$('print').onclick=()=>window.print();
render();
const allFields={};
function fields(group,labels){
 return '<div class="fields">'+labels.map(([label,ref],i)=>{let id='d'+Object.keys(allFields).length;allFields[id]=[group,label];return `<label>${label}<input type="number" name="${id}" inputmode="decimal" min="0" max="999" step="any" aria-label="${group} · ${label}, millimeters" placeholder="${ref}"></label>`}).join('')+'</div>'
}
function fieldset(group,labels){return '<div class="fgroup"><b>'+group+'</b>'+fields(group,labels)+'</div>'}
$('boardInputs').innerHTML=fieldset('DWM3001CDK',[['Width','43'],['PCB length','54'],['Length incl. antenna','≈62–63'],['PCB thickness','≈1.68'],['Above PCB','jumper on'],['Below PCB','pin tails']])+fieldset('Charger assemblies',[['Micro-Lipo height','6.37 or 7.2'],['bq25185 height','6.37 or 7.2'],['V1008 width','≈13.5'],['V1008 PCB length','≈17.5'],['V1008 incl. USB','≈19'],['V1008 height','incl. USB']]);
$('packInputs').innerHTML=bundles.map(b=>{let p=info[b[1]];return fieldset(p.nav+' · '+p.part,[['Width',p.w],['Length',p.l],['Thickness',p.t]])}).join('');
$('switchInputs').innerHTML=fields('Slide switch',[['Body length','8.8 ?'],['Body depth','3.9 ?'],['Body height','3.5 ?'],['Stem projection','4 ?'],['Stem width','1.5 ?'],['Travel','2 ?']]);
const choices={sets:['Battery and charger pairings','Please confirm','All three pairings as pictured','See changes in my notes'],stem:['Meaning of 4 mm','Unconfirmed','Stem projection','Body dimension','Other, see notes'],access:['External access','Please confirm','USB-C, switch, both micro-USBs, buttons and LEDs','USB-C and switch only','Custom, see notes']};
$('options').innerHTML=Object.entries(choices).map(([key,[label,...ops]])=>'<label>'+label+'<select name="'+key+'">'+ops.map(x=>'<option>'+x+'</option>').join('')+'</select></label>').join('');
const f=$('form'),storage='uwb-component-review-01';
function generate(){
 let data=Object.fromEntries(new FormData(f)),lines=['UWB component review 01 · mm',data.decision,'Pairings — '+data.sets,'4 mm switch — '+data.stem,'Access — '+data.access],groups={};
 for(let [id,[group,label]] of Object.entries(allFields))if(data[id]){(groups[group]??=[]).push(label+' '+data[id])}
 for(let [group,v] of Object.entries(groups))lines.push(group+' — '+v.join(', '));
 if(!Object.keys(groups).length)lines.push('No physical measurements entered.');
 else lines.push('Blank fields remain unmeasured.');
 if(data.notes.trim())lines.push('Notes — '+data.notes.trim());
 $('reply').textContent=lines.join('\n');return data
}
function update(){
 let obj=generate();$('feedback').textContent='';
 try{localStorage.setItem(storage,JSON.stringify(obj));$('saveStatus').textContent='Saved in this browser. Copy or save your reply and send it in chat.'}
 catch{$('saveStatus').textContent='Local saving is unavailable. Copy or save your reply before closing.'}
}
try{let old=JSON.parse(localStorage.getItem(storage));if(old){for(let [id,v] of Object.entries(old)){let input=f.elements.namedItem(id);if(input)input.value=v}$('saveStatus').textContent='Restored your local draft. Nothing has been sent.'}}catch{}
f.oninput=update;f.onchange=update;f.onsubmit=e=>e.preventDefault();generate();
$('copy').onclick=async()=>{
 if(!f.reportValidity())return;generate();
 try{await navigator.clipboard.writeText($('reply').textContent);$('feedback').textContent='Copied. Paste your reply into the chat to send it.'}
 catch{$('preview').open=true;const r=document.createRange();r.selectNodeContents($('reply'));getSelection().removeAllRanges();getSelection().addRange(r);$('feedback').textContent='Reply selected. Press Ctrl+C or use Save reply as .txt.'}
};
$('download').onclick=()=>{if(!f.reportValidity())return;generate();let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([$('reply').textContent],{type:'text/plain;charset=utf-8'}));a.download='UWB-dimension-reply.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);$('feedback').textContent='Attach the saved text file in chat to share your reply.'}
$('reset').onclick=()=>{if(confirm('Clear this local draft and all entered dimensions?')){HTMLFormElement.prototype.reset.call(f);try{localStorage.removeItem(storage)}catch{}generate();$('saveStatus').textContent='Draft cleared. No answers sent.';$('feedback').textContent=''}};

