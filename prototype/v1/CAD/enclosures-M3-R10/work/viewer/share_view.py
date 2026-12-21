from pathlib import Path
import base64, json, gzip, re, hashlib, sys, struct
from diagram import add_diagram, embed
root=Path(__file__).resolve().parents[2]
folder=root.parent/'UWB-R10-Share'
dest=folder/'UWB-Enclosures-R10.html'
if '--stage' in sys.argv:
    dest=Path(__file__).resolve().parent/'UWB-Enclosures-R10.stage.html'
if '--preview-r09' in sys.argv and '--stage' not in sys.argv:
    raise ValueError('--preview-r09 is permitted only with --stage')
source=(root.parent/'enclosures-M3-R09'/'Preview.html') if '--preview-r09' in sys.argv else root/'work'/'Model-source.html'
if not source.is_file():
    raise FileNotFoundError(f"Preview.html is required: {source}")
original=source.read_text(encoding='utf-8')
start, data=original.split('const MODELS=',1)
models, js=data.split(';\nconst FILES=',1)
js='const COLORS='+js.split('const COLORS=',1)[1]
start=re.sub(r'<div class="top-right">.*?</div>', '',start,count=1)
start=re.sub(r'<div class="caption">.*?</div>', '<div class="caption">Drag to orbit · Right drag to pan · Scroll to zoom</div>',start,count=1)
start=start.replace('<body>','''<body><div id="loading" style="position:fixed;background:#f6f8f7;inset:0;z-index:50;display:grid;place-items:center;font:600 17px Segoe UI, sans-serif;text-align:center;padding:30px;color:#164356">Opening the three enclosures…<noscript>Open this file in Chrome or Edge with JavaScript enabled.</noscript></div>''')
js=js.replace("setFile('cad',FILES[variant]?.cad);setFile('plate',FILES[variant]?.print);setFile('csv',FILES.csv);","")
assert 'setFile(' not in js and 'FILES[' not in js and 'href=' not in start
# The public viewer keeps the installed parts and the seven assembly views.
# The full engineering preview still contains the hook inspection tools.
def replace_section(text, begin, end, value=''):
    left=text.index(begin)
    right=text.index(end,left+len(begin))
    return text[:left]+value+text[right:]

def split_deck(items):
    for variant, case in items.items():
        for part in ('Upper', 'Keeper'):
            path = root/'source'/'scene'/variant/f'{part}.stl'
            data = path.read_bytes()
            if len(data) >= 84 and (count := struct.unpack_from('<I', data, 80)[0]) and len(data) >= 84 + count*50:
                vertices = b''.join(data[84+i*50+12:84+i*50+48] for i in range(count))
            else:
                rows = re.findall(rb'\bvertex\s+([-+\deE.]+)\s+([-+\deE.]+)\s+([-+\deE.]+)', data, re.I)
                if not rows or len(rows)%3:
                    raise ValueError(f'Invalid STL: {path}')
                vertices = b''.join(struct.pack('<fff', *(float(x) for x in row)) for row in rows)
            lo=[float('inf')]*3
            hi=[float('-inf')]*3
            for point in struct.iter_unpack('<fff', vertices):
                for axis, value in enumerate(point):
                    lo[axis]=min(lo[axis],value)
                    hi[axis]=max(hi[axis],value)
            case['meshes'].append(dict(name=part, data=base64.b64encode(vertices).decode('ascii'),
                                       bounds=lo+hi,
                                       triangles=len(vertices)//36))

start=start.replace('32 alternating C-hooks with soft bevels','exploded assemblies')
start=start.replace('R09','R10')
start=replace_section(start,'.hook-controls{','</style>',
    '@media(max-width:800px){.mode:last-child{grid-column:1/-1}}\n')
start=replace_section(start,'<div id="hookControls"','<div class="wire-list"','</div>')
js, removed=re.subn(r"hooksW\d+:'[^']+',",'',js)
assert removed==4
js=replace_section(js,'const HOOK_VIEWS=','const variantOrder=')
js=js.replace('hookPreviousWires=true,hookPair=0,','').replace('renderer.localClippingEnabled=true;','')
js=replace_section(js,'function hookView()', 'function updateVariant()')
js=js.replace('selected=null;hookPair=0;', 'selected=null;')
js=replace_section(js,',view=hookView()', 'for(const mesh of root.children)', ';')
js=js.replace('mesh.material.clippingPlanes=hook?hook.planes:null;','')
js=replace_section(js,'if(hook){mesh.visible=',"if(mode==='lid'")
js=js.replace('&&!hook)',')').replace('target=hook?hook.center:', 'target=').replace('extent=hook?hook.size:', 'extent=')
js=replace_section(js,'*(hook&&variant===',';fitRadius=', '*2.45')
js=replace_section(js,'if(hook){az=',"if(mode==='exploded')")
js=replace_section(js,"document.getElementById('badge').textContent=", 'renderButtons();renderWires();render()',
    "document.getElementById('badge').textContent=MODES[mode].toUpperCase();")
js=replace_section(js,'.filter(([k])=>!HOOK_VIEWS', '.map(([k,v])=>')
js=js.replace('hookView()&&selected&&!hookView().wires.includes(selected)||','')
js=replace_section(js,"document.getElementById('hookPrev')","document.getElementById('variants').addEventListener")
js=replace_section(js,'const wasHook=', 'updateMode()}});','mode=b.dataset.mode;')
assert 'hook' not in js.lower() and 'hook' not in start.split('<script>')[0].lower()
assert "const MODES={wiring:'All wiring',base:'Base · W1–3',deck:'Deck · W4–5',assembled:'Full model',underside:'Underside',lid:'Lid off',exploded:'Exploded'}" in js
js=js.replace("deck:'Deck · W4–5',assembled:", "deck:'Deck · W4–5',deckUnderside:'Deck underside',assembled:")
# The installed Deck mesh can be inspected from an oblique angle below;
# the existing wire-path view and assembled underside remain independent.
js=js.replace("if(mode==='deck'){mesh.visible=['Deck','W4','W5'].includes(n);}",
              "if(mode==='deck'){mesh.visible=['Deck','W4','W5'].includes(n);}if(mode==='deckUnderside')mesh.visible=n==='Deck';")
js=js.replace("else if(mode==='underside'){az=-.9;el=-.9}",
              "else if(mode==='underside'){az=-.9;el=-.9}else if(mode==='deckUnderside'){az=-.96;el=-.82}")
js=js.replace("mode==='deck'&&['W1','W2','W3'].includes(selected)",
              "mode==='deck'&&['W1','W2','W3'].includes(selected)||mode==='deckUnderside'&&selected")
js=js.replace("'M3 R09 · '", "'M3 R10 · '")
if '--preview-r09' not in sys.argv:
    assert "function partColor(name){return MODELS[variant].filaments[name]?.hex||COLORS[name]||0x718e94}" in js
    js=js.replace("MODELS[variant].filaments[name]?.hex", "MODELS[variant].filaments[['Upper','Keeper'].includes(name)?'Deck':name]?.hex")
    assert "if(n==='Deck')mesh.position.z=h*.95;" in js
    js=js.replace("if(n==='Deck')mesh.position.z=h*.95;", "if(n==='Deck')mesh.visible=false;else if(n==='Keeper'){mesh.visible=true;mesh.position.z=h*.75}else if(n==='Upper'){mesh.visible=true;mesh.position.z=h*1.17}")
    js=js.replace("mesh.visible=true;mesh.position.set(0,0,0);", "mesh.visible=!['Upper','Keeper'].includes(n);mesh.position.set(0,0,0);")
items=json.loads(models)
if '--preview-r09' not in sys.argv:
    split_deck(items)
add_diagram(items)
start, js=embed(start,js)
raw=bytearray()
offsets={}
for variant,case in items.items():
    case.pop('retainers',None)
    for m in case['meshes']:
        b=base64.b64decode(m.pop('data'))
        assert len(b)==m['triangles']*36
        d=hashlib.sha256(b).hexdigest()
        if d not in offsets:
            offsets[d]=len(raw)
            raw.extend(b)
        m['offset']=offsets[d]
packed=gzip.compress(raw,compresslevel=6,mtime=0)
assert gzip.decompress(packed)==raw
for v,case in json.loads(models).items():
    for m,old in zip(items[v]['meshes'][:len(case['meshes'])],case['meshes'],strict=True):
        pos=m['offset']
        assert raw[pos:pos+m['triangles']*36]==base64.b64decode(old['data'])
pattern='function decodeMesh(item){'
js=js.split(pattern,1)[0]+pattern+"const vertices=new Float32Array(vertexBuffer,item.offset,item.triangles*9);const geo="+js.split(pattern,1)[1].split('const geo=',1)[1]
init="""
const loading=document.getElementById('loading');
async function openViewer(){
if(!window.DecompressionStream)throw new Error('Open this file in a recent version of Chrome or Edge.');
const raw=atob('"""+base64.b64encode(packed).decode('ascii')+"""');
const compressed=new Uint8Array(raw.length);
for(let i=0;i<raw.length;i++)compressed[i]=raw.charCodeAt(i);
const stream=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
const vertexBuffer=await new Response(stream).arrayBuffer();
if(vertexBuffer.byteLength!=="""+str(len(raw))+""")throw new Error('Incomplete model data.');
"""
tail="""
loading.remove();
}
openViewer().catch(e=>{loading.textContent='Could not open the 3D viewer. Save the file and open it in a recent version of Chrome or Edge with WebGL enabled. '+e.message;console.error(e)});
</script></body></html>"""
out=start+'const MODELS='+json.dumps(items,separators=(',',':'))+';\n'+init+js.split('</script></body></html>')[0]+tail
assert all(x not in out for x in ['Wire-guide.pdf','Wire-lengths.csv','.3mf','-Wired.step','Print/By-color/','Filament-plan.png','phape','D:/UWB','C:\\Users'])
assert 'M3 R09' not in out and 'REVISION R09' not in out
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text(out,encoding='utf-8')
if '--stage' not in sys.argv:(root/'Preview.html').write_bytes(dest.read_bytes())
print(dest,dest.stat().st_size,'bytes;',len(offsets),'unique mesh buffers')

