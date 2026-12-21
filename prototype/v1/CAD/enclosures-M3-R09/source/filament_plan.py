"""Create the print key from the same three CAD meshes and finishes as Preview.html."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
plates=json.loads((root/'source/plate-check.json').read_bytes())['by_color']
assert [p['print_count']*len(p['parts']) for p in plates.values()]==[6,6,4,2]
layout=r"""plates=>{
const board=document.createElement('main')
board.id='sheet'
document.body.appendChild(board)
const css=document.createElement('style')
css.textContent = '#sheet{position:fixed;left:0;top:0;width:1290px;height:836px;z-index:30;background:#edf1f3;color:#152635;display:block;padding:0;font:16px Segoe UI,Arial,sans-serif} #sheet h2{margin:0;font-size:32px;line-height:39px;font-weight:650;letter-spacing:-1.1px} #sheet header{display:flex;justify-content:space-between;align-items:center;padding:25px 42px 20px;border-bottom:1px solid #cad3da;background:#fbfcfd} #sheet small{font-size:12px;color:#456070;font-weight:600;letter-spacing:1.7px} #sheet section{display:flex;text-align:center} #sheet article{width:430px} #sheet h3{font-size:23px;letter-spacing:-.65px;margin:21px 0 1px} #sheet article span{font-size:15px;color:#455b69} #sheet canvas{display:block;margin:0 auto} #sheet footer{position:absolute;bottom:0;background:#fbfcfd;border-top:1px solid #cad3da;left:0;right:0;padding:20px 42px 24px;display:grid;grid-template-columns:repeat(4,1fr);gap:18px} #sheet footer div{display:grid;grid-template-columns:32px 1fr;align-items:center;gap:0 14px} #sheet i{width:32px;height:32px;border-radius:100%;display:block;grid-row:1/3;box-shadow:inset 0 0 0 1px #182c4336} #sheet b{font-size:18px;font-weight:650} #sheet footer span{font-size:15px;color:#40596b;margin-top:3px}'
document.head.appendChild(css)
board.innerHTML='<header><h2>Enclosure filament plan</h2><small>UWB &nbsp; / &nbsp; R09 &nbsp; &nbsp; · &nbsp; &nbsp; TWO OF EACH MODEL</small></header><section></section><footer></footer>'
const wrap = board.querySelector('section')
const spool = board.querySelector('footer')
for (const v of variantOrder) {
    variant=v
    const data=MODELS[v]
    const item=document.createElement('article')
    item.innerHTML='<h3>'+data.label+'</h3><span>White lid &nbsp; / &nbsp; <strong style="color:'+data.filaments.Deck.hex+'">'+data.filaments.Deck.name+' deck</strong> &nbsp; / &nbsp; Black base</span>'
    wrap.appendChild(item)
    const paint=new THREE.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true})
    paint.setPixelRatio(2)
    paint.setSize(430,572)
    paint.outputColorSpace=THREE.SRGBColorSpace
    paint.shadowMap.enabled=true
    paint.shadowMap.type=THREE.PCFSoftShadowMap
    item.appendChild(paint.domElement)
    const assembly=new THREE.Scene()
    const group=new THREE.Group()
    assembly.add(group)
    for (const key of ['Lid','Deck','Base']) {
        const mesh=decodeMesh(data.meshes.find(i=>i.name===key))
        mesh.position.z={Base:0,Deck:54,Lid:108}[key]
        mesh.receiveShadow=mesh.castShadow=true
        mesh.material.side=THREE.FrontSide
        mesh.material.shadowSide=THREE.BackSide
        mesh.material.roughness=.70
        group.add(mesh)
    }
    const center=new THREE.Box3().setFromObject(group).getCenter(new THREE.Vector3())
    group.position.copy(center).multiplyScalar(-1)
    const width=135,height=width*572/430
    const cam=new THREE.OrthographicCamera(-width/2,width/2,height/2,-height/2,1,1000)
    cam.up.set(0,0,1)
    cam.position.set(160,-285,160)
    cam.lookAt(0,0,0)
    assembly.add(new THREE.HemisphereLight(0xffffff,0xc5ccd2,1.44))
    function light(x,y,z,intensity,color,cast){
        const l=new THREE.DirectionalLight(color,intensity)
        l.position.set(x,y,z)
        if(cast){
            l.castShadow=true
            Object.assign(l.shadow.camera,{left:-115,right:115,top:115,bottom:-115,near:1,far:550})
            l.shadow.mapSize.set(2048,2048)
            l.shadow.bias=-.0003
            l.shadow.normalBias=.04
        }
        assembly.add(l)
    }
    light(-190,-187,166,2.55,0xfffcf7,true)
    light(120,105,75,1.18,0xe5f1ff,false)
    light(80,-60,5,.26,0xffffff,false)
    paint.render(assembly,cam)
}
for (const p of Object.values(plates)) {
    const c=p.color
    const quantity=Object.keys(p.parts).length
    const part={Black:'bases',White:'lids',Blue:'anchor decks',Red:'tag decks'}[c.name]
    spool.insertAdjacentHTML('beforeend','<div><i style="background:'+c.hex+'"></i><b>'+c.name+' · '+quantity*p.print_count+' '+part+'</b><span>'+quantity+' per plate &nbsp; / &nbsp; Print '+(p.print_count===1?'once':'twice')+'</span></div>')
}
}"""
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,channel="chrome")
    page=browser.new_page(viewport={'width':1290,'height':836},device_scale_factor=1.25)
    page.goto((root/'Preview.html').as_uri())
    page.evaluate(layout,plates)
    assert page.locator('#sheet canvas').count()==3
    page.locator('#sheet').screenshot(path=str(root/'Filament-plan.png'))
    browser.close()
print("Rendered three exploded print sets from the assembled meshes.")

