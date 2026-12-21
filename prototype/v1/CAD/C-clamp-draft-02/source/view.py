"""Build an offline interactive STEP comparison with transverse sections cut out of the actual solids."""
from model import *
from base64 import b64encode
src=ROOT/'source'
def cross(o,y):
    s=cq.Workplane('XZ',origin=(0,y,0)).newObject([o]).section().val()
    w=max(s.Wires(),key=lambda q:q.Length())
    assert w.IsClosed()
    return [[round(p.x,4),round(p.z,4)] for p in w.positions([i/700 for i in range(700)])]
data={}
geometry={}
for k,file in [('ref',REF),('new',ROOT/'Alternating-hooks-wired.step')]:
    ww,plate=sorted(cq.importers.importStep(str(file)).solids().vals(),key=lambda s:s.Volume())
    data[k]=[cross(plate,y) for y in [3.5,9.25]]
    for ob,obj in [('s',plate),('w',ww)]:
        path=WORK/(k+ob+'.stl')
        obj.exportStl(str(path),tolerance=.012,angularTolerance=.155,relative=False,ascii=False)
        geometry[k+ob]=b64encode(path.read_bytes()).decode()
(WORK/'content.json').write_text(json.dumps(dict(geometry=geometry,cuts=data,dimensions=json.loads((CHECKS/'geometry.json').read_text())),separators=(',',':')))
if (src/'template.html').exists():
    from embed import run
    run()
