"""Render the R11 tag and anchor supports from the installed scene meshes at one scale."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, math, base64, struct
from viewer import stl_vertices

root = Path(__file__).resolve().parents[1]
src = root/'source'
out = root/'work'/'local-clamps'
out.mkdir(exist_ok=True,parents=True)
def closeup(name, number):
    scene=src/'scene'/name
    pos=[x for x in json.loads((scene/'layout.json').read_text())['retainers'] if x['wire']=='W3']
    a,b=pos[2*number:2*number+2]
    x=(a['x']+b['x'])/2
    v=(a['v']+b['v'])/2
    angle=math.radians(a['angle'])
    c,s=math.cos(angle),math.sin(angle)
    def crop(part):
        stream=bytearray()
        for row in struct.iter_unpack('<9f',stl_vertices(scene/(part+'.stl'))):
            pts=[]
            for dx,dy,dz in zip(*[row[i::3] for i in range(3)]):
                X,Y=dx-x,dy+v
                pts.append((X*c-Y*s,X*s+Y*c,dz-a['z']))
            if part=='Base':
                if all(abs(X)<a['length']+a['gap']/2+.96 and abs(Y)<a['width']/2+.002 and Z>=2.-a['z']-.002 for X,Y,Z in pts):
                    for pt in pts:stream.extend(struct.pack('<3f',*pt))
            else:
                for pt in pts:stream.extend(struct.pack('<3f',*pt))
        return base64.b64encode(stream).decode()
    return [crop('Base'), None, a['z'], a['length'],a['foot_mm']]
rows=[('Tag-300',0,'300 mAh','Tag reference'),('Anchor-800',0,'800 mAh','Across the base'),
      ('Anchor-800',1,'800 mAh','Near the switch'),('Anchor-2200',0,'2200 mAh','Beside the plug')]
panels=[]
meshes=[]
for name,num,cap,label in rows:
    data=closeup(name,num)
    meshes.append(data)
    panels.append(f'<article><header class="{"red" if name=="Tag-300" else ""}">{"TAG" if name=="Tag-300" else "ANCHOR"} &nbsp; / &nbsp; {cap}</header><h2>{label}</h2><div class="stage"></div><p>{data[3]:.2f} mm long &nbsp;·&nbsp; {data[4]:.2f} mm wall</p></article>')
page_data=r'''<!DOCTYPE html><html lang=en><meta charset=utf-8><style>
*{box-sizing:border-box}body{margin:0;background:#f4f7f9;font-family:"Segoe UI",sans-serif;color:#192f40}
main{padding:26px 30px 24px} h1{font-size:30px;letter-spacing:-.65px;font-weight:650;margin:0 0 22px}
h1 span{font-size:16px;float:right;color:#4f6776;font-weight:500;letter-spacing:0;line-height:42px}
section{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
article{background:white;border:1px solid #d5e0e5;border-radius:12px;overflow:hidden}
.stage{width:100%;height:320px}
header{color:#1267a9;font-weight:700;margin:17px 17px 3px;font-size:13px;letter-spacing:1px}
.red{color:#bd3e48}h2{font-weight:600;margin:0 17px;font-size:20px;letter-spacing:-.3px}
p{margin:0 8px 19px;font-size:15px;text-align:center;font-weight:500}
footer{margin:18px 0 0;font-size:15px;color:#486372}footer b{color:#123745}</style>
<main><h1>Base C-clamps <span>R11 &nbsp; / &nbsp; Charger to switch &nbsp; / &nbsp; 26 AWG</span></h1>
<section>CARDS</section><footer><b>All four pairs</b> &nbsp; · &nbsp; Same view and scale. Red shows a straight 1.40 mm wire gauge. Length is measured along the wire for one clamp.</footer></main>
<script>THREEJS</script><script>
const data=GEOMETRY;
for (const [i,el] of Array.from(document.querySelectorAll(".stage")).entries()){
const w=el.clientWidth,h=el.clientHeight;
const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
renderer.setPixelRatio(2);renderer.setSize(w,h);el.appendChild(renderer.domElement);
const scene=new THREE.Scene(), camera=new THREE.OrthographicCamera(-7.65,7.65,7.65*h/w,-7.65*h/w,.1,180);
camera.up.set(0,0,1);camera.position.set(-55,34,23);camera.lookAt(0,0,-3.96);
scene.add(new THREE.HemisphereLight(0xf6faff,0xd3dadf,1.52));
for(const [x,y,z,p] of [[-21,-36,58,2.55],[31,-16,17,.62],[30,45,27,1.32]]){
let l=new THREE.DirectionalLight(0xffffff,p);l.position.set(x,y,z);scene.add(l);}
for(let j=0;j<2;j++){
let g; if(j===1){g=new THREE.CylinderGeometry(.7,.7,11.15,64);g.rotateZ(Math.PI/2);}else{const buf=Uint8Array.from(atob(data[i][0]),c=>c.charCodeAt(0));
g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(buf.buffer),3));g.computeVertexNormals();}
const m=new THREE.MeshStandardMaterial({color:j?0xe54538:0x394f60,roughness:.65,side:THREE.DoubleSide});
const mesh=new THREE.Mesh(g,m);scene.add(mesh);
}
renderer.render(scene,camera);
}
</script></html>'''
page=(out/'clamps.html')
page.write_text(page_data.replace('CARDS',''.join(panels)).replace('THREEJS',(src/'viewer-three.min.js').read_text()).replace('GEOMETRY',json.dumps(meshes)),encoding='utf-8')
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    tab=browser.new_page(viewport={'width':1320,'height':520},device_scale_factor=1.25)
    errors=[]
    tab.on('pageerror',lambda e: errors.append(str(e)))
    tab.goto(page.as_uri())
    assert not errors and tab.locator('canvas').count()==4,errors
    tab.locator('main').screenshot(path=str(root/'Anchor-clamps.png'))
    browser.close()


