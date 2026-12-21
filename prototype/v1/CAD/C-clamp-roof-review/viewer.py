"""Build a standalone, offline Three.js roof-clamp concept review.

Run with Python 3.11: python viewer.py
Requires work/R06.stl, A.stl, B.stl, red.stl and black.stl.
"""

from __future__ import annotations

import base64
import json
import re
import struct
from pathlib import Path


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "enclosures-M3-R06" / "source"
PARTS = ("R06", "A", "B", "red", "black")


def vertices(path: Path) -> bytes:
    data = path.read_bytes()
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if count and 84 + count * 50 == len(data):
            return b"".join(data[84 + i * 50 + 12:84 + i * 50 + 48] for i in range(count))
    rows = re.findall(rb"\bvertex\s+([-+\deE.]+)\s+([-+\deE.]+)\s+([-+\deE.]+)", data, re.I)
    if not rows or len(rows) % 3:
        raise ValueError(f"Invalid STL: {path}")
    return b"".join(struct.pack("<fff", *(float(v) for v in row)) for row in rows)


def build() -> Path:
    three = (SOURCE / "viewer-three.min.js").read_text(encoding="utf-8")
    license_text = (SOURCE / "viewer-three.LICENSE.txt").read_text(encoding="utf-8")
    models = {}
    for name in PARTS:
        raw = vertices(HERE / "work" / f"{name}.stl")
        models[name] = base64.b64encode(raw).decode("ascii")
        print(f"{name}: {len(raw) // 36:,} triangles")
    page = PAGE.replace("/*__THREE__*/", three).replace("/*__MODELS__*/", json.dumps(models, separators=(",", ":")))
    page = page.replace("<!--__LICENSE__-->", "<!--\n" + license_text + "\n-->")
    output = HERE / "Review.html"
    output.write_text(page, encoding="utf-8")
    print(f"Built {output} ({output.stat().st_size / 1048576:.2f} MiB)")
    return output


PAGE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Battery clamp roof | UWB wire retention concept review</title>
<!--__LICENSE__-->
<style>
:root{color-scheme:light;--ink:#16283a;--muted:#627386;--line:#d9e3e8;--paper:#f3f6f7;--teal:#167d83;--teal-dark:#0b5b65;--teal-soft:#e1f2f0}
*{box-sizing:border-box}html,body{min-height:100%;margin:0}body{font:14px/1.45 Inter,"Segoe UI",Arial,sans-serif;color:var(--ink);background:var(--paper)}button{font:inherit;cursor:pointer}button:focus-visible{outline:3px solid #39abb0;outline-offset:2px}
.shell{max-width:1650px;margin:auto;padding:24px clamp(16px,3vw,42px) 30px}.top{display:flex;align-items:start;justify-content:space-between;gap:22px;border-bottom:1px solid var(--line);padding-bottom:20px}.eyebrow{display:flex;align-items:center;gap:9px;text-transform:uppercase;letter-spacing:.18em;font-weight:800;font-size:11px;color:var(--teal)}.eyebrow i{display:inline-block;width:7px;height:7px;border-radius:50%;background:#37b5aa;box-shadow:0 0 0 4px #d8f0ec}.top h1{font-size:clamp(27px,3vw,41px);letter-spacing:-.055em;line-height:1.07;margin:10px 0 7px;font-weight:750}.subtitle{margin:0;color:var(--muted);max-width:700px}.concept{border:1px solid #b6d9d5;background:#e5f4f0;border-radius:999px;color:#126b68;padding:7px 12px;font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.1em;white-space:nowrap;margin-top:7px}
.toolbar{display:flex;flex-wrap:wrap;align-items:end;gap:14px;margin:20px 0 16px}.control{display:flex;flex-direction:column;gap:7px}.control label,.detail-label{font-size:10px;text-transform:uppercase;letter-spacing:.16em;color:#738394;font-weight:800}.segments{display:flex;align-items:center;padding:4px;background:#e7edef;border:1px solid #d9e2e7;border-radius:11px;gap:3px}.segments button{border:0;background:transparent;padding:8px 13px;border-radius:7px;color:#516475;white-space:nowrap;font-size:12px;font-weight:700;min-height:34px}.segments button.active{background:#fff;color:#102b3d;box-shadow:0 1px 5px #132a3b1a}.segments button[data-choice="A"].active,.segments button[data-mode="compare"].active{color:var(--teal-dark)}.toolbar-spacer{flex:1}.switch{display:flex;align-items:center;gap:8px;min-height:42px;padding:0 12px;border:1px solid var(--line);border-radius:10px;background:#fff;color:#31495b;font-size:12px;font-weight:700}.switch input{accent-color:var(--teal);width:16px;height:16px;margin:0}.view-buttons{display:flex;align-items:center;gap:4px}.view-buttons button{min-height:42px;padding:0 12px;background:#fff;border:1px solid var(--line);border-radius:9px;color:#385266;font-weight:700;font-size:12px}.view-buttons button:hover,.switch:hover{border-color:#89c5c3}
.viewer-grid{display:grid;grid-template-columns:minmax(0,1fr);gap:14px}.viewer-grid.compare{grid-template-columns:repeat(2,minmax(0,1fr))}.panel{min-width:0;background:#fff;border:1px solid var(--line);border-radius:17px;overflow:hidden;box-shadow:0 9px 30px #263d5010}.panel-head{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:16px 19px 12px}.panel-title{display:flex;align-items:center;gap:11px}.step{width:31px;height:31px;border-radius:9px;display:grid;place-items:center;background:#edf3f5;color:#326e73;font-size:11px;font-weight:800;letter-spacing:.07em}.panel h2{font-size:16px;line-height:1.15;margin:0;letter-spacing:-.025em}.panel .small{font-size:11px;color:#788896;margin-top:3px}.badge{font-size:10px;letter-spacing:.12em;text-transform:uppercase;font-weight:800;padding:6px 8px;border-radius:6px;background:#eff5f5;color:#447e80;white-space:nowrap}.badge.reference{background:#f2f4f6;color:#768491}.viewport{height:min(59vh,610px);min-height:390px;position:relative;background:radial-gradient(circle at 48% 42%,#ffffff 0%,#f3f7f8 70%,#e9f0f2 100%);touch-action:none;overflow:hidden}.viewport canvas{display:block;width:100%;height:100%}.viewport .corner{position:absolute;left:17px;bottom:15px;pointer-events:none;display:flex;gap:12px;align-items:center;color:#718390;font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.1em}.corner span{display:flex;align-items:center;gap:5px}.dot{width:7px;height:7px;border-radius:50%;display:inline-block}.dot.red{background:#ca5347}.dot.black{background:#333d4e}.corner em{font-style:normal;border-left:1px solid #cbd8df;padding-left:11px}.panel-foot{padding:12px 19px 15px;display:flex;justify-content:space-between;gap:12px;color:#687987;font-size:11px}.panel-foot strong{color:#183c4c;font-weight:700}.compare .viewport{height:min(56vh,560px)}
.bottom{display:grid;grid-template-columns:1.15fr .85fr;gap:14px;margin-top:14px}.note{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px 20px}.note h3{margin:0 0 8px;font-size:12px;text-transform:uppercase;letter-spacing:.12em;color:#466575}.note p{margin:0;color:#566b7a;font-size:12px;line-height:1.6}.specs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:11px}.spec{border-right:1px solid var(--line)}.spec:last-child{border:0}.spec b{display:block;font-size:18px;letter-spacing:-.04em;line-height:1.1;margin-top:5px}.spec span{font-size:10px;color:#748493}.footer{margin-top:15px;color:#8b99a4;font-size:11px;display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}.hidden{display:none!important}
@media(max-width:950px){.toolbar-spacer{display:none}.toolbar{gap:10px}.viewer-grid.compare{grid-template-columns:1fr 1fr}.compare .viewport{height:440px;min-height:350px}.bottom{grid-template-columns:1fr}}
@media(max-width:680px){.shell{padding:16px 12px 22px}.top{padding:2px 4px 16px}.top h1{font-size:29px}.concept{font-size:9px;padding:6px 8px}.toolbar{margin:15px 0}.control{width:100%}.segments button{flex:1;padding:8px 5px;font-size:11px}.viewer-grid.compare{grid-template-columns:1fr}.viewport,.compare .viewport{height:390px;min-height:330px}.panel-head{padding:13px 15px 10px}.panel-foot{padding:10px 15px 13px}.bottom{gap:10px}.specs{gap:7px}.spec b{font-size:15px}.note{padding:15px}.switch,.view-buttons button{min-height:39px}}
</style>
</head>
<body>
<div class="shell">
 <header class="top"><div><div class="eyebrow"><i></i> UWB · Mechanical study / R06</div><h1>Battery clamp roof</h1><p class="subtitle">Compare the original hook with two softened shoulder concepts. Rotate and zoom to inspect the same wire path in each design.</p></div><div class="concept">Concept review</div></header>
 <div class="toolbar">
  <div class="control"><label>Design</label><div class="segments" id="design"><button data-choice="R06">Original</button><button data-choice="A">Round shoulder</button><button data-choice="B" class="active">Soft bevel</button></div></div>
  <div class="control"><label>Layout</label><div class="segments" id="layout"><button data-mode="single" class="active">Single</button><button data-mode="compare">Side by side</button></div></div>
  <div class="toolbar-spacer"></div><label class="switch"><input id="wires" type="checkbox" checked> Show wires</label><div class="view-buttons"><button id="iso" title="Reset three-quarter view">3D view</button><button id="end" title="Look along the wire axis">End-on</button></div>
 </div>
 <main class="viewer-grid" id="grid">
  <section class="panel hidden" id="reference"><div class="panel-head"><div class="panel-title"><div class="step">00</div><div><h2>Original</h2><div class="small">R06 reference geometry</div></div></div><span class="badge reference">Reference</span></div><div class="viewport" id="view-reference"><div class="corner"><span><i class="dot red"></i> W1</span><span><i class="dot black"></i> W2</span><em>drag to orbit · scroll to zoom</em></div></div><div class="panel-foot"><span>Existing roof clamp profile</span><strong>R06</strong></div></section>
  <section class="panel" id="selected"><div class="panel-head"><div class="panel-title"><div class="step" id="step">02</div><div><h2 id="selected-title">Soft bevel</h2><div class="small" id="selected-caption">Faceted transition at the hook root</div></div></div><span class="badge" id="selected-badge">Concept B</span></div><div class="viewport" id="view-selected"><div class="corner"><span><i class="dot red"></i> W1</span><span><i class="dot black"></i> W2</span><em>drag to orbit · scroll to zoom</em></div></div><div class="panel-foot"><span id="selected-foot">Soft bevel at the hook root</span><strong id="selected-code">B</strong></div></section>
 </main>
 <section class="bottom"><div class="note"><h3>Shared geometry</h3><div class="specs"><div class="spec"><span>Hook root</span><b>3.00 mm</b></div><div class="spec"><span>Wire outer diameter</span><b>1.40 mm</b></div><div class="spec"><span>Wire route</span><b>W1 / W2</b></div></div></div><div class="note"><h3>Reading the study</h3><p>Both wires run along X. The first hook starts on the negative Y side and opens toward positive Y. Designs share alignment and wire geometry. Rotate either model in comparison mode to move both views together.</p></div></section>
 <div class="footer"><span>CAD concept geometry · dimensions in millimetres · not a production release</span><span>Offline interactive review</span></div>
</div>
<script>/*__THREE__*/</script>
<script>
const DATA=/*__MODELS__*/;
const NAMES={R06:{title:'Original',caption:'R06 reference geometry',foot:'Existing roof clamp profile',badge:'Reference',step:'00'},A:{title:'Round shoulder',caption:'Smooth transition from root to hook',foot:'Rounded shoulder at the hook root',badge:'Concept A',step:'01'},B:{title:'Soft bevel',caption:'Faceted transition at the hook root',foot:'Soft bevel at the hook root',badge:'Concept B',step:'02'}};
let choice='B',mode='single',showWires=true,az=-0.93,el=0.53,zoom=29;
const views=[];
function geometry(encoded){const bytes=atob(encoded),buffer=new ArrayBuffer(bytes.length),v=new Uint8Array(buffer);for(let i=0;i<bytes.length;i++)v[i]=bytes.charCodeAt(i);const positions=new Float32Array(buffer),geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(positions,3));geo.computeVertexNormals();return geo}
const geos={};for(const [key,value] of Object.entries(DATA))geos[key]=geometry(value);
function makeView(id){const host=document.getElementById(id),scene=new THREE.Scene();scene.background=new THREE.Color(0xf4f8f9);const camera=new THREE.PerspectiveCamera(32,1,.05,200);camera.up.set(0,0,1);const renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.25;host.prepend(renderer.domElement);
scene.add(new THREE.AmbientLight(0xffffff,.8));const lights=[[0xffffff,1.7,[5,-7,12]],[0xd5edee,.85,[-8,4,7]],[0xffffff,.55,[2,7,-4]]];for(const [color,power,pos] of lights){const light=new THREE.DirectionalLight(color,power);light.position.set(...pos);scene.add(light)}
const baseMat=new THREE.MeshStandardMaterial({color:0x527d89,metalness:.08,roughness:.72,side:THREE.DoubleSide});const wireMats={red:new THREE.MeshStandardMaterial({color:0xd84235,metalness:.13,roughness:.38,side:THREE.DoubleSide}),black:new THREE.MeshStandardMaterial({color:0x273140,metalness:.13,roughness:.42,side:THREE.DoubleSide})};const parts={};for(const key of ['R06','A','B','red','black']){const mesh=new THREE.Mesh(geos[key],key==='red'?wireMats.red:key==='black'?wireMats.black:baseMat);scene.add(mesh);parts[key]=mesh}
const grid=new THREE.GridHelper(19,19,0xc6d5dc,0xdce5e9);grid.rotation.x=Math.PI/2;grid.position.z=-4.18;grid.material.transparent=true;grid.material.opacity=.42;scene.add(grid);
const obj={host,scene,camera,renderer,parts};views.push(obj);let dragging=false,lastX=0,lastY=0,pinch=null;host.addEventListener('pointerdown',e=>{host.setPointerCapture(e.pointerId);dragging=true;lastX=e.clientX;lastY=e.clientY});host.addEventListener('pointermove',e=>{if(!dragging||pinch)return;const dx=e.clientX-lastX,dy=e.clientY-lastY;lastX=e.clientX;lastY=e.clientY;az-=dx*.007;el=Math.max(-1.35,Math.min(1.35,el+dy*.007));draw()});host.addEventListener('pointerup',()=>dragging=false);host.addEventListener('pointercancel',()=>dragging=false);host.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(8,Math.min(40,zoom*Math.exp(e.deltaY*.001)));draw()},{passive:false});let touches={};host.addEventListener('touchstart',e=>{for(const t of e.changedTouches)touches[t.identifier]=[t.clientX,t.clientY];if(e.touches.length===2)pinch=Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY)},{passive:true});host.addEventListener('touchmove',e=>{if(e.touches.length===2){const dist=Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY);if(pinch)zoom=Math.max(8,Math.min(40,zoom*pinch/dist));pinch=dist;draw()}},{passive:true});host.addEventListener('touchend',e=>{if(e.touches.length<2)pinch=null},{passive:true});return obj}
makeView('view-reference');makeView('view-selected');
function draw(){for(const v of views){const rect=v.host.getBoundingClientRect();if(rect.width<1||rect.height<1)continue;const w=Math.round(rect.width),h=Math.round(rect.height);if(v.renderer.domElement.width!==Math.round(w*v.renderer.getPixelRatio())||v.renderer.domElement.height!==Math.round(h*v.renderer.getPixelRatio()))v.renderer.setSize(w,h,false);v.camera.aspect=w/h;const distance=zoom*Math.max(1,1.35/v.camera.aspect);v.camera.position.set(distance*Math.cos(el)*Math.cos(az),distance*Math.cos(el)*Math.sin(az),distance*Math.sin(el)-.3);v.camera.lookAt(0,0,-.3);v.camera.updateProjectionMatrix();v.renderer.render(v.scene,v.camera)}}
function refresh(){const label=NAMES[choice],compare=mode==='compare';document.getElementById('grid').classList.toggle('compare',compare);document.getElementById('reference').classList.toggle('hidden',!compare);for(const v of views){const selected=v.host.id==='view-reference'?'R06':choice;for(const [key,mesh] of Object.entries(v.parts))mesh.visible=(key===selected||((key==='red'||key==='black')&&showWires))}for(const [id,val] of [['step',label.step],['selected-title',label.title],['selected-caption',label.caption],['selected-badge',label.badge],['selected-foot',label.foot],['selected-code',choice]])document.getElementById(id).textContent=val;document.getElementById('selected-badge').classList.toggle('reference',choice==='R06');for(const btn of document.querySelectorAll('[data-choice]'))btn.classList.toggle('active',btn.dataset.choice===choice);for(const btn of document.querySelectorAll('[data-mode]'))btn.classList.toggle('active',btn.dataset.mode===mode);requestAnimationFrame(draw)}
document.getElementById('design').addEventListener('click',e=>{const b=e.target.closest('[data-choice]');if(b){choice=b.dataset.choice;refresh()}});document.getElementById('layout').addEventListener('click',e=>{const b=e.target.closest('[data-mode]');if(b){mode=b.dataset.mode;if(mode==='compare'&&choice==='R06')choice='B';refresh()}});document.getElementById('wires').addEventListener('change',e=>{showWires=e.target.checked;refresh()});document.getElementById('iso').addEventListener('click',()=>{az=-.93;el=.53;zoom=29;draw()});document.getElementById('end').addEventListener('click',()=>{az=0;el=0;zoom=29;draw()});new ResizeObserver(()=>requestAnimationFrame(draw)).observe(document.getElementById('grid'));refresh();
</script>
</body>
</html>'''


if __name__ == "__main__":
    build()
