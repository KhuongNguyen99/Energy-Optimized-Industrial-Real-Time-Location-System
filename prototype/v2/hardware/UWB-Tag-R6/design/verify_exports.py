"""Verify the PE export, compare fitted parts, and check plotted copper, paste and mask."""
from pathlib import Path
import csv, json, hashlib, zipfile, tempfile, sys
t=Path(__file__).resolve().parents[1]
cam=t/'checks/CAM'
sys.path.insert(0,str(cam))
import check_via_in_pad as check
pe=t/'checks/PE-R6'
digest=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
m=json.loads((pe/'manifest.json').read_text())
assert m['status']=='pass'
assert all(digest(pe/k)==v for k,v in m['sha256'].items())
assert all(digest(t/'KiCad'/k)==v for k,v in m['source_sha256'].items())
def read(f,key):
    with f.open(encoding='utf-8-sig',newline='') as stream: values=list(csv.DictReader(stream))
    assert len(values)==len(set(r[key] for r in values))
    return {r[key]:r for r in values}
def write(f,rows):
    with f.open('w',newline='',encoding='utf-8-sig') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
parts=read(t/'review/PCB-parts.csv','Ref')
bom=read(pe/'bom.csv','Reference')
pos=read(pe/'placements.csv','Ref')
assert parts.keys()==pos.keys()==bom.keys() and len(parts)==49
for ref,r in parts.items():
    p=pos[ref]
    assert r['Value']==bom[ref]['Value']==p['Val'] and bom[ref]['Part']==r['Part or specification']
    assert p['Package']==r['Footprint'].split(':')[1] and r['Footprint']==bom[ref]['Footprint']
    assert float(p['PosX'])==float(r['X mm']) and abs(float(p['PosY'])+float(r['Y mm'])-23.5)<1e-7
    assert p['Side']=={'F':'top','B':'bottom'}[r['Side']] and (float(p['Rot'])-float(r['KiCad angle deg']))%360==0
fit=[k for k in pos if k not in {'J1','J2','J3','J4','J5'}]
assert len(fit)==44 and set(k for k in fit if k.startswith('D'))=={'D1','D2'}
write(t/'review/Fitted-BOM.csv',[bom[k] for k in fit])
write(t/'review/Fitted-placements.csv',[pos[k] for k in fit])
check.self_test()
# Copy exact archive bytes under Protel extensions for the original R5 geometric checker.
mapping={'Tag-PTH.drl':'Tag-PTH.drl'}
for side,exts in [('F',('gtl','gts','gtp')),('B',('gbl','gbs','gbp'))]:
    for layer,ext in zip(('Cu','Mask','Paste'),exts):
        mapping[f'Tag-{side}_{layer}.gbr']=f'Tag-{side}_{layer}.{ext}'
with zipfile.ZipFile(pe/'fabrication.zip') as z, tempfile.TemporaryDirectory() as w:
    assert len(z.namelist())==13 and len(set(z.namelist()))==13
    for name in z.namelist():
        source=pe/('drill' if name.endswith('.drl') else 'gerbers')/name
        assert z.read(name)==source.read_bytes()
        if name in mapping: (Path(w)/mapping[name]).write_bytes(z.read(name))
    assert check.run(Path(w),'Tag',cam/'R6-final.json')==0
report=json.loads((cam/'R6-final.json').read_text())
assert report['pass'] and report['plated_holes_checked']==report['via_drills']==75
mins={side:{layer:min(o['clearance_mm'] for o in report['nearest_per_via_and_layer'] if o['side']==side and o['layer']==layer)
    for layer in ('via_land_to_copper_pad','copper_pad','mask','paste')} for side in 'FB'}
for layer in ('Cu','Mask','Paste'):
    items=check.gerber(pe/'gerbers'/f'Tag-F_{layer}.gbr',layer=='Cu')
    for x0 in (2.40,6.25):
        for dx in (-.425,.425):
            for dy in (-.425,.425):
                pads=[q for q in items if abs(q['x']-x0-dx)<1e-6 and abs(q['y']-1.5-dy)<1e-6]
                assert len(pads)==1 and abs(pads[0]['shape'].area-.45**2)<1e-7
(t/'checks/export-review.json').write_text(json.dumps(dict(fabrication_sha256=digest(pe/'fabrication.zip'),PE_hash_match=True,
    full_references=len(parts),fitted=len(fit),top=sum(pos[k]['Side']=='top' for k in fit),LED_lands_copper_mask_paste_checked=8,
    via_count=75,clearances_mm=mins,CAM_aliases=mapping),indent=2))
print('Assembly records and 8 plotted LED pads agree with the saved board.')

