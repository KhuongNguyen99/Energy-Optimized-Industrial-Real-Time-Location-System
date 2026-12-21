"""Check the four RFQ attachments against native reports and pad data. Stdlib only."""
from pathlib import Path
import csv, hashlib, io, json, math, re, zipfile
from xml.etree import ElementTree as ET
assert __debug__
root=Path(__file__).resolve().parents[1]
rfq=root/'RFQ'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
pads=json.loads((root/'design/pads.json').read_text())
routes=json.loads((root/'design/routes.json').read_text())
src=next((root/'KiCad').glob('*.kicad_pcb'))
fab=json.loads((root/'reports/fab.json').read_text())
assert sha(src)==fab['source_sha256'][src.name]==json.loads((root/'reports/contract.json').read_text())['board_sha256']
assert all(sha(root/'KiCad'/n)==h for n,h in fab['source_sha256'].items())
assert set(fab['uploads'])=={f.name for f in rfq.iterdir()}
assert all(sha(rfq/n)==v['sha256'] for n,v in fab['uploads'].items())
pth=[(a['x'],a['y']) for a in pads if a['th'] and a['pin']]
smd=[(a['x'],a['y']) for a in pads if not a['th']]
holes=[(a['x'],a['y']) for a in pads if a['th'] and not a['pin']]
vias=[(x,y) for net,x,y in routes['vias']]
def match(expected,actual,tol=.00001):
    assert len(expected)==len(actual),(len(expected),len(actual))
    rem=actual.copy()
    for xy in expected:
        near=min(rem,key=lambda u:math.dist(u,xy))
        assert math.dist(xy,near)<tol,(xy,near)
        rem.remove(near)
    assert not rem
with zipfile.ZipFile(rfq/'R4-Gerbers.zip') as z:
    assert not z.testzip()
    def get(end):
        (name,)=[n for n in z.namelist() if n.endswith(end)]
        return z.read(name).decode()
    assert sum('%TF.FileFunction,Copper,' in z.read(n).decode() for n in z.namelist())==2
    for ext,expected in [('.gts',pth+smd),('.gbs',pth),('.gtp',smd)]:
        data=get(ext)
        assert '%FSLAX46Y46*%' in data and '%MOMM*%' in data
        flashes=[(int(x)*1e-6,-int(y)*1e-6) for x,y in re.findall(r'X(-?\d+)Y(-?\d+)D03\*',data)]
        match(expected,flashes)
    for ext,expected in [('-PTH.drl',pth+vias),('-NPTH.drl',holes)]:
        data=get(ext)
        assert 'METRIC' in data
        coords=[(float(x),-float(y)) for x,y in re.findall(r'X([.\d-]+)Y([.\d-]+)',data)]
        match(expected,coords,.0008)
with zipfile.ZipFile(rfq/'R4-BOM.xlsx') as z:
    assert not z.testzip()
    sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    rows=[[''.join(c.itertext()) for c in row] for row in sheet.findall('.//{*}row')][1:]
    assert len(rows)==11 and sum(int(x[1]) for x in rows)==21
    bom={}
    for row in rows:
        refs=[ref.strip() for ref in row[2].split(',')]
        assert len(refs)==int(row[1])
        for ref in refs:
            assert ref not in bom
            bom[ref]=row[4]
with zipfile.ZipFile(rfq/'R4-Centroids.zip') as z:
    assert not z.testzip()
    assigned=set()
    for n,count in [('R4-SMT.csv',13),('R4-THT.csv',8)]:
        parts=list(csv.reader(io.StringIO(z.read(n).decode('utf-8-sig'))))
        assert len(parts)==count+1
        for row in parts[1:]:
            assert row[0] not in assigned
            assigned.add(row[0])
    assert assigned==set(bom)
with zipfile.ZipFile(rfq/'R4-Notes.zip') as z:
    assert not z.testzip()
    assert 'QUOTE 5' in z.read('R4-RFQ.txt').decode()
    sockets=[row for row in rows if row[3]=='Samtec']
    assert len(sockets)==3
    for row in sockets:
        assert 'R4-Notes.zip' in row[9] and 'anchor_' not in row[9]
        assert all(name in row[9] and name in z.namelist() for name in ['R4-SocketMap.svg','R4-PinMap.csv'])
    assert 'R4-SocketMap.svg' in z.namelist() and 'R4-AssemblyMap.svg' in z.namelist()
try:match(pth,pth[1:]+[(0,0)])
except AssertionError:pass
else:raise AssertionError('Failed to reject wrong mask position')
out=dict(status='pass',board_sha256=sha(src),mask_F=len(pth+smd),mask_B=len(pth),paste_F=len(smd),PTH_drills=len(pth+vias),NPTH_drills=len(holes),bom_lines=len(rows),matched_designators=len(assigned),wrong_position_rejected=True,attachments=fab['uploads'])
(root/'reports/CAM.json').write_text(json.dumps(out,indent=2))
print('RFQ matches source, masks, drills, placement IDs and expected files')