"""Build a fully offline review page for the three enclosure variants.

Run: python source/viewer.py
Optional: python source/viewer.py --scene source/viewer-test/scene --output Preview.html
The generated HTML embeds Three.js and every available STL; it needs no server.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import struct
from pathlib import Path


HERE = Path(__file__).resolve().parent
VARIANTS = ["Tag-300", "Anchor-800", "Anchor-2200"]
PARTS = ["Base", "Deck", "Lid", "Battery", "Switch", "Charger", "UWB", "Antenna", "Metal", "Details", "Ports", "Stem", "Bolts", "Nuts"]
PRINTED = {"Base", "Deck", "Lid"}
LABELS = {
    "Tag-300": ("Tag · 300 mAh", "Micro-Lipo #4410"),
    "Anchor-800": ("Anchor · 800 mAh", "bq25185 #6091"),
    "Anchor-2200": ("Anchor · 2200 mAh", "V1008"),
}


def stl_vertices(path: Path) -> bytes:
    data = path.read_bytes()
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if count and 84 + count * 50 <= len(data):
            out = bytearray(count * 36)
            for i in range(count):
                out[i * 36:(i + 1) * 36] = data[84 + i * 50 + 12:84 + i * 50 + 48]
            return bytes(out)
    # ASCII STL fallback. Each facet contains exactly three vertex records.
    matches = re.findall(rb"\bvertex\s+([-+\deE.]+)\s+([-+\deE.]+)\s+([-+\deE.]+)", data, re.I)
    if not matches or len(matches) % 3:
        raise ValueError(f"Invalid or empty STL: {path}")
    return b"".join(struct.pack("<fff", *(float(v) for v in row)) for row in matches)


def bounds(vertices: bytes) -> list[float]:
    vals = struct.iter_unpack("<fff", vertices)
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    for row in vals:
        for i, value in enumerate(row):
            lo[i] = min(lo[i], value)
            hi[i] = max(hi[i], value)
    return [*lo, *hi]


def build(scene: Path, output: Path) -> None:
    three_path = HERE / "viewer-three.min.js"
    if not three_path.is_file():
        raise FileNotFoundError(f"Missing vendored Three.js: {three_path}")
    models = {}
    for variant in VARIANTS:
        meshes = []
        for part in PARTS:
            path = scene / variant / f"{part}.stl"
            if not path.is_file():
                continue
            raw = stl_vertices(path)
            meshes.append({"name": part, "data": base64.b64encode(raw).decode("ascii"), "bounds": bounds(raw), "triangles": len(raw) // 36})
        if not meshes:
            raise FileNotFoundError(f"No STL files found for {variant} in {scene / variant}")
        by_name = {mesh["name"]: mesh for mesh in meshes}
        base = by_name.get("Base")
        lid = by_name.get("Lid")
        if not base or not lid or not by_name.get("Bolts") or not by_name.get("Nuts"):
            raise FileNotFoundError(f"{variant} requires Base.stl, Lid.stl, Bolts.stl and Nuts.stl")
        bb = base["bounds"]
        lb = lid["bounds"]
        size = [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(lb[5] - bb[2], 1)]
        models[variant] = {"meshes": meshes, "size": size, "baseBounds": bb, "lidBounds": lb, "boltBounds": by_name["Bolts"]["bounds"], "nutBounds": by_name["Nuts"]["bounds"], "label": LABELS[variant][0], "charger": LABELS[variant][1]}
    three_js = three_path.read_text(encoding="utf-8")
    page = PAGE.replace("/*__THREE__*/", three_js).replace("/*__MODELS__*/", json.dumps(models, separators=(",", ":")))
    license_info = (HERE / "viewer-three.LICENSE.txt").read_text(encoding="utf-8")
    page = page.replace("<head>", "<head>\n<!-- " + license_info + " -->")
    docs = {v: HERE.parent/"Print"/v/(v+".3mf") for v in VARIANTS}
    docs["sheet"] = HERE.parent/"Assembly.pdf"
    docs["coupon"] = HERE.parent/"Print"/"Optional-fit-sample.stl"
    bundle = {k: [path.name,base64.b64encode(path.read_bytes()).decode("ascii")] for k,path in docs.items() if path.exists()}
    page = page.replace("/*__FILES__*/",json.dumps(bundle, separators=(",",":")))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    print(f"Built {output} ({output.stat().st_size / 1024 / 1024:.1f} MiB)")
    for variant, model in models.items():
        print(f"  {variant}: {len(model['meshes'])} meshes, {model['size'][0]} × {model['size'][1]} × {model['size'][2]} mm, 2 copies")


PAGE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>UWB Enclosure Review · M3 R02</title>
<style>
  :root { color-scheme: light; --ink:#17242b; --muted:#6e7a7f; --line:#dce4e4; --paper:#f6f8f7; --teal:#087c79; --teal-soft:#e4f3f0; }
  *{box-sizing:border-box} html,body{height:100%;margin:0} body{font:14px/1.45 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--paper)}
  button{font:inherit;cursor:pointer} button:focus-visible{outline:3px solid #51b8b2;outline-offset:2px}
  .app{display:grid;grid-template-columns:290px minmax(0,1fr);height:100%;min-height:620px}
  aside{background:#fff;border-right:1px solid var(--line);display:flex;flex-direction:column;min-height:0;z-index:2}
  .brand{padding:29px 25px 25px;border-bottom:1px solid var(--line)} .eyebrow{font-size:11px;letter-spacing:.19em;text-transform:uppercase;font-weight:750;color:var(--teal)}
  h1{font-size:25px;letter-spacing:-.055em;line-height:1.12;margin:10px 0 8px;font-weight:690} .sub{color:var(--muted);font-size:12px;margin:0}
  .side-body{padding:25px;overflow:auto;flex:1} .section{margin-bottom:28px}.section-title{font-size:11px;letter-spacing:.13em;text-transform:uppercase;color:#76868a;font-weight:740;margin:0 0 11px}
  .stack{display:grid;gap:7px}.choice{width:100%;text-align:left;background:#fff;color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:11px 12px;display:flex;align-items:center;justify-content:space-between;transition:.18s}
  .choice:hover,.mode:hover{border-color:#87bcb7;background:#f9fdfc}.choice.active,.mode.active{border-color:var(--teal);background:var(--teal-soft);color:#075f5b}.choice .name{font-weight:650}.choice .kind{font-size:11px;color:#70848a}
  .mode-grid{display:grid;grid-template-columns:1fr 1fr;gap:7px}.mode{border:1px solid var(--line);border-radius:9px;background:#fff;color:var(--ink);padding:10px 7px;font-size:12px;font-weight:610}
  .spec{border-top:1px solid var(--line);padding-top:18px}.spec-row{display:flex;justify-content:space-between;gap:10px;padding:6px 0;font-size:12px}.spec-row span:first-child{color:var(--muted)}.spec-row strong{font-weight:660;text-align:right}
  .note{font-size:11px;color:#7a8789;line-height:1.5;margin:14px 0 0}.aside-foot{border-top:1px solid var(--line);padding:14px 25px;color:#879395;font-size:10px;letter-spacing:.02em}
  main{min-width:0;display:flex;flex-direction:column;padding:24px 28px 22px;gap:16px;min-height:0}
  .top{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}.top h2{font-size:20px;letter-spacing:-.035em;margin:0 0 3px;font-weight:670}.top p{font-size:12px;color:var(--muted);margin:0}.top-right{display:flex;gap:7px;flex-wrap:wrap;justify-content:flex-end}
  .pill{border:1px solid var(--line);background:#fff;border-radius:100px;padding:7px 11px;font-size:11px;color:#506267;white-space:nowrap}.pill b{color:var(--teal)}
  .viewport{position:relative;flex:1;min-height:360px;background:radial-gradient(ellipse at 48% 38%,#fff 0%,#f5f8f7 56%,#edf3f2 100%);border:1px solid #d9e3e2;border-radius:17px;overflow:hidden;box-shadow:0 10px 28px rgba(26,59,63,.045)}
  canvas{display:block;width:100%;height:100%;touch-action:none}.viewport:after{content:"";pointer-events:none;position:absolute;inset:0;border:1px solid rgba(255,255,255,.8);border-radius:17px}
  .view-badge{position:absolute;top:18px;left:19px;display:flex;align-items:center;gap:8px;background:rgba(255,255,255,.85);border:1px solid #e5ecea;border-radius:8px;padding:7px 9px;color:#536d70;font-size:11px;font-weight:650;backdrop-filter:blur(5px)}.dot{width:7px;height:7px;background:#1aa59e;border-radius:50%}
  .tools{position:absolute;right:17px;top:17px;display:flex;gap:6px}.tool{border:1px solid #d5e1df;background:rgba(255,255,255,.88);border-radius:8px;height:34px;min-width:34px;padding:0 9px;font-size:17px;color:#365257}.tool:hover{background:#fff;border-color:#74b1aa}.tool.reset{font-size:11px;font-weight:680;padding:0 12px}
  .axis-label{position:absolute;bottom:19px;left:21px;font-size:10px;color:#829295;letter-spacing:.11em;text-transform:uppercase}.hint{position:absolute;bottom:18px;right:19px;background:rgba(255,255,255,.78);padding:7px 10px;border-radius:7px;color:#688083;font-size:11px}
  .bottom{display:flex;justify-content:space-between;gap:15px;align-items:start}.legend{display:flex;gap:13px;flex-wrap:wrap}.legend-item{font-size:11px;color:#617477;display:flex;align-items:center;gap:6px}.swatch{width:9px;height:9px;border-radius:2px}.caption{font-size:11px;color:#879395;text-align:right;max-width:300px}
  @media(max-width:800px){.app{display:flex;flex-direction:column;height:auto;min-height:100vh}aside{display:block;border-right:0;border-bottom:1px solid var(--line)}.brand{padding:16px 18px 12px}.brand h1{font-size:20px;margin:4px 0}.side-body{padding:13px 18px;display:grid;grid-template-columns:1fr 1fr;gap:14px}.section{margin:0}.spec,.aside-foot{display:none}.stack{gap:5px}.choice{padding:8px}.mode{padding:7px 5px}main{padding:16px 18px;flex:1}.viewport{flex:none;height:55vh;min-height:400px}.bottom{flex-direction:column}.caption{text-align:left}.top-right{display:flex}}
  @media(max-width:530px){.side-body{display:block}.section{margin-bottom:12px}.stack{grid-template-columns:repeat(3,1fr)}.choice{min-height:47px;font-size:11px;line-height:1.15}.choice .kind{display:none}.mode-grid{grid-template-columns:repeat(3,1fr)}.viewport{height:52vh;min-height:340px}.view-badge{top:12px;left:12px}.tools{top:12px;right:12px}.axis-label{display:none}.hint{font-size:10px}.top h2{font-size:18px}}
.top-right a{display:inline-block;cursor:pointer;text-decoration:none;border-radius:8px;background:white;color:#29434a;border:1px solid #d4e1df;padding:10px 13px;font-size:12px;font-weight:630}
.top-right a[hidden]{display:none}.top-right a:hover{border-color:var(--teal);color:var(--teal)}#plate{background:#006e69;color:white;border-color:#006e69}#plate:hover{background:#00534f}
.note,.caption,.aside-foot,.choice .kind,.sub,.section-title,.spec-row span:first-child,.top p{color:#53676a}
@media(max-width:1000px){.top-right a{font-size:11px;padding:9px 8px}}
@media(max-width:800px){.top{display:block}.top-right{display:flex;justify-content:flex-start;margin-top:8px}.top-right a{padding:8px 7px;font-size:11px}.top p{font-size:11px}.sub{font-size:11px}.brand h1 br{display:none}.brand h1{font-size:18px}.app{min-width:0}.section-title{font-size:10px}.axis-label{display:none}}
@media(min-width:801px) {
 .brand{padding:18px 23px}.side-body{padding:18px 23px}.section{margin-bottom:17px}
 .section-title{margin-bottom:8px}.mode:last-child{grid-column:1/-1}
 .spec{padding-top:13px}.spec-row{padding:4px 0}.choice,.mode{padding:8px 10px}
 .note{margin-top:9px}.aside-foot{padding:10px 23px}
}
</style>
</head>
<body><div class="app">
  <aside><div class="brand"><div class="eyebrow">M3 edition / Revision R02</div><h1>UWB enclosure <br>review</h1><p class="sub">Qorvo DWM3001CDK C2 · 4 M3 × 20 bolts + 4 M3 nuts per device · no washers · wiring omitted</p></div>
<div class="side-body"><section class="section"><h3 class="section-title">01 / Variant</h3><div class="stack" id="variants"></div></section>
<section class="section"><h3 class="section-title">02 / View</h3><div class="mode-grid" id="modes"></div></section>
<section class="spec"><h3 class="section-title">Design notes · M3 R02</h3><div class="spec-row"><span>Envelope</span><strong id="size">—</strong></div><div class="spec-row"><span>Quantity</span><strong>2 copies</strong></div><div class="spec-row"><span>Charger</span><strong id="charger">—</strong></div><div class="spec-row"><span>Parts</span><strong>Base · Deck · Lid</strong></div><div class="spec-row"><span>Hardware / device</span><strong>4 × M3 × 20 bolts<br>4 × regular M3 nuts</strong></div><p class="note">Bolts enter through the lid into nuts on the base underside. No washers. Physical fit is untested. Electronics are simplified. Wiring is omitted.</p></section></div>
<div class="aside-foot">OFFLINE 3D REVIEW · DRAG TO ORBIT</div></aside>
<main><div class="top"><div><h2 id="title">—</h2><p id="subtitle">Assembled view</p></div><div class="top-right"><a id="sheet">Assembly PDF</a><a id="coupon">Fit sample STL</a><a id="plate">Download 3MF</a></div></div>
<div class="viewport" id="viewport"><div class="view-badge"><i class="dot"></i><span id="badge">ASSEMBLED</span></div><div class="tools"><button class="tool" id="zoomIn" aria-label="Zoom in" title="Zoom in">+</button><button class="tool" id="zoomOut" aria-label="Zoom out" title="Zoom out">−</button><button class="tool reset" id="reset">Reset view</button></div><div class="axis-label">X → right &nbsp; · &nbsp; +Y → antenna &nbsp; · &nbsp; Z ↑</div><div class="hint">Drag to orbit · Scroll to zoom</div></div>
<div class="bottom"><div class="legend"><div class="legend-item"><i class="swatch" style="background:#243443"></i>Base</div><div class="legend-item"><i class="swatch" style="background:#f2913e"></i>Deck</div><div class="legend-item"><i class="swatch" style="background:#d7e0df"></i>Lid</div><div class="legend-item"><i class="swatch" style="background:#3a444b"></i>M3 bolts</div><div class="legend-item"><i class="swatch" style="background:#a8b7bf"></i>M3 nuts</div></div><div class="caption">Right drag to pan</div></div></main></div>
<script>/*__THREE__*/</script>
<script>
const MODELS=/*__MODELS__*/;
const FILES=/*__FILES__*/;
function setFile(id,key) {
  const el=document.getElementById(id), f=FILES[key];
  el.hidden=!f;
  if(!f) return;
  el.download=f[0];el.title=f[0];el.href='data:application/octet-stream;base64,'+f[1];
}
setFile('sheet','sheet');setFile('coupon','coupon');
const COLORS={Base:0x243443,Deck:0xf2913e,Lid:0xd7e0df,Battery:0xf1d984,Switch:0x28353c,Charger:0x2775af,UWB:0xf6f7f3,Antenna:0xd5a33e,Metal:0xaebbc0,Details:0x39454c,Ports:0x68767c,Stem:0x303940,Bolts:0x3a444b,Nuts:0xa8b7bf};
const MODES={assembled:'Assembled',underside:'Underside',lid:'Lid off',internals:'Base internals',exploded:'Exploded'};
const variantOrder=['Tag-300','Anchor-800','Anchor-2200'];let variant=variantOrder[0],mode='assembled',root=new THREE.Group(),baseRadius=100,fitRadius=100,radius=100,az=-Math.PI/4,el=.58,target=new THREE.Vector3(),pan=new THREE.Vector3();
const viewport=document.getElementById('viewport');const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.25;viewport.prepend(renderer.domElement);
const scene=new THREE.Scene();scene.add(root);scene.add(new THREE.HemisphereLight(0xffffff,0xc5d4d5,2.1));const key=new THREE.DirectionalLight(0xffffff,2.6);key.position.set(100,-120,180);scene.add(key);const fill=new THREE.DirectionalLight(0xc4e4e9,1.3);fill.position.set(-110,100,100);scene.add(fill);
const camera=new THREE.PerspectiveCamera(35,1,.1,10000);camera.up.set(0,0,1);
function decodeMesh(item){const binary=atob(item.data),bytes=new Uint8Array(binary.length);for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);const count=bytes.length/4;const view=new DataView(bytes.buffer);const vertices=new Float32Array(count);for(let i=0;i<count;i++)vertices[i]=view.getFloat32(i*4,true);const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(vertices,3));geo.computeVertexNormals();const color=item.name==='Charger'&&variant!=='Tag-300'?0x22292c:(COLORS[item.name]||0x718e94);const hardware=['Bolts','Nuts'].includes(item.name);const mat=new THREE.MeshStandardMaterial({color,metalness:hardware?.78:['Battery','Metal','Antenna'].includes(item.name)?.28:.04,roughness:hardware?.36:['Battery','Metal','Antenna'].includes(item.name)?.64:.84,side:THREE.DoubleSide,flatShading:true});const mesh=new THREE.Mesh(geo,mat);mesh.name=item.name;return mesh}
function updateVariant(){setFile('plate',variant);while(root.children.length){const o=root.children[0];root.remove(o);o.geometry.dispose();o.material.dispose()}const model=MODELS[variant];model.meshes.forEach(m=>root.add(decodeMesh(m)));const box=new THREE.Box3().setFromObject(root);target=box.getCenter(new THREE.Vector3());const size=box.getSize(new THREE.Vector3());baseRadius=Math.max(size.x,size.y,size.z)*2.45;fitRadius=baseRadius*Math.max(1,.9/camera.aspect);radius=fitRadius;az=-Math.PI/4;el=.58;pan.set(0,0,0);document.getElementById('title').textContent=model.label;document.getElementById('size').textContent=model.size.join(' × ')+' mm';document.getElementById('charger').textContent=model.charger;updateMode();renderButtons();render()}
function updateMode(){const model=MODELS[variant],h=model.size[2],gap=Math.max(6,h*.18),baseShift=-h*.6,lidShift=h*2.65;for(const mesh of root.children){const n=mesh.name;mesh.visible=true;mesh.position.set(0,0,0);mesh.material.opacity=1;mesh.material.transparent=false;mesh.material.depthWrite=true;if(mode==='lid'&&['Lid','Bolts'].includes(n))mesh.visible=false;if(mode==='internals'){if(['Lid','Deck','UWB','Antenna','Metal','Details','Bolts'].includes(n))mesh.visible=false;if(n==='Battery'){mesh.material.opacity=.55;mesh.material.transparent=true;mesh.material.depthWrite=false}}if(mode==='exploded'){if(n==='Base')mesh.position.z=baseShift;else if(n==='Nuts')mesh.position.z=baseShift+model.baseBounds[2]-model.nutBounds[5]-gap;else if(['Battery','Switch','Charger','Ports','Stem'].includes(n))mesh.position.z=h*.34;else if(n==='Deck')mesh.position.z=h*.95;else if(['UWB','Antenna','Metal','Details'].includes(n))mesh.position.z=h*1.60;else if(n==='Lid')mesh.position.z=lidShift;else if(n==='Bolts')mesh.position.z=lidShift+model.lidBounds[5]-model.boltBounds[2]+gap}}
const framed=new THREE.Box3();for(const mesh of root.children){if(mesh.visible)framed.expandByObject(mesh)}target=framed.getCenter(new THREE.Vector3());const extent=framed.getSize(new THREE.Vector3());baseRadius=Math.max(extent.x,extent.y,extent.z)*2.45;fitRadius=baseRadius*Math.max(1,.9/camera.aspect);radius=fitRadius;pan.set(0,0,0);if(mode==='exploded'){az=-.95;el=.27}else if(mode==='internals'){az=-.75;el=1.2}else if(mode==='underside'){az=-.9;el=-.9}else{az=-Math.PI/4;el=.58}document.getElementById('subtitle').textContent='M3 R02 · '+model.size.join(' × ')+' mm · '+model.charger+' · 2 copies';document.getElementById('badge').textContent=MODES[mode].toUpperCase();renderButtons();render()}
function renderButtons(){document.getElementById('variants').innerHTML=variantOrder.map(v=>`<button class="choice ${v===variant?'active':''}" data-variant="${v}" aria-pressed="${v===variant}"><span class="name">${MODELS[v].label}</span><span class="kind">${v.startsWith('Tag')?'TAG':'ANCHOR'}</span></button>`).join('');document.getElementById('modes').innerHTML=Object.entries(MODES).map(([k,v])=>`<button class="mode ${k===mode?'active':''}" data-mode="${k}" aria-pressed="${k===mode}">${v}</button>`).join('')}
document.getElementById('variants').addEventListener('click',e=>{const b=e.target.closest('[data-variant]');if(b){variant=b.dataset.variant;updateVariant()}});document.getElementById('modes').addEventListener('click',e=>{const b=e.target.closest('[data-mode]');if(b){mode=b.dataset.mode;updateMode()}});
function render(){const r=Math.max(5,radius);const c=Math.cos(el),s=Math.sin(el);camera.position.set(target.x+pan.x+r*c*Math.cos(az),target.y+pan.y+r*c*Math.sin(az),target.z+pan.z+r*s);camera.lookAt(target.clone().add(pan));renderer.render(scene,camera)}
function resize(){const b=viewport.getBoundingClientRect();renderer.setSize(b.width,b.height);camera.aspect=b.width/b.height;camera.updateProjectionMatrix();const nextFit=baseRadius*Math.max(1,.9/camera.aspect);radius*=nextFit/fitRadius;fitRadius=nextFit;render()}new ResizeObserver(resize).observe(viewport);
let drag=null;renderer.domElement.addEventListener('pointerdown',e=>{renderer.domElement.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,pan:e.button===2||e.shiftKey};});renderer.domElement.addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.x=e.clientX;drag.y=e.clientY;if(drag.pan){const scale=radius*.0017;pan.x-=dx*scale*Math.sin(az)+dy*scale*Math.cos(az)*Math.sin(el);pan.y+=dx*scale*Math.cos(az)-dy*scale*Math.sin(az)*Math.sin(el);pan.z+=dy*scale*Math.cos(el)}else{az-=dx*.008;el=Math.max(-1.25,Math.min(1.25,el+dy*.008))}render()});renderer.domElement.addEventListener('pointerup',()=>drag=null);renderer.domElement.addEventListener('pointercancel',()=>drag=null);renderer.domElement.addEventListener('contextmenu',e=>e.preventDefault());renderer.domElement.addEventListener('wheel',e=>{e.preventDefault();radius=Math.max(fitRadius*.25,Math.min(fitRadius*5,radius*Math.exp(e.deltaY*.001)));render()},{passive:false});
document.getElementById('zoomIn').onclick=()=>{radius=Math.max(fitRadius*.25,radius*.8);render()};document.getElementById('zoomOut').onclick=()=>{radius=Math.min(fitRadius*5,radius*1.25);render()};document.getElementById('reset').onclick=updateMode;
updateVariant();resize();
</script></body></html>'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, default=HERE / "scene")
    parser.add_argument("--output", type=Path, default=HERE.parent / "Preview.html")
    args = parser.parse_args()
    build(args.scene, args.output)
