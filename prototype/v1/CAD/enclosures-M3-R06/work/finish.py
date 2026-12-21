from pathlib import Path
import json,hashlib,re
def save(p,s):p.write_bytes(s.encode('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=Path('../enclosures-M3-R05')
files=[Path('Wire-lengths.csv')]+sorted(Path('Print').glob('*/Deck.stl'))+sorted(Path('Print').glob('*/Lid.stl'))
assert len(files)==7 and all(sha(f)==sha(old/f) for f in files)
for p in Path('source/scene').glob('*/layout.json'):
    before=json.loads((old/p).read_bytes())
    after=json.loads(p.read_bytes())
    assert before['wires']==after['wires']
    assert [i for i in before['retainers'] if i['wire']!='W1/W2']==[i for i in after['retainers'] if i['wire']!='W1/W2']
data={p.as_posix():sha(p) for p in files}
save(Path('checks/R05-compatible.json'),json.dumps(dict(unchanged_sha256=data,compared_with=old.name,scope="Identical deck and lid STL files and wire CSV. All five wires and all W3, W4 and W5 hook definitions identical in each layout."),indent=2))
p=Path('README.md')
s=p.read_text(encoding='utf-8-sig')
s=s[:s.index('**Updating')]+'''**Updating from R05** — Reprint only the base for each case. The [comparison drawing](Root-detail.png) shows the wider joint under both W1/W2 hooks. The deck, lid, M3 × 20 hardware, wire openings and page 4 cut lengths carry over. [File comparison](checks/R05-compatible.json)

'''+s[s.index('[Interactive 3D viewer]'):]
s=s.replace('20 × 52 mm','20 × 57 mm')
s=s[:s.index('- The nominal upright')]+'''- Both hooks that retain the battery leads now meet the raised support across **3.00 mm**, up from 1.85 mm in R05. The extra 1.15 mm goes outward. Its full width continues 0.50 mm above the wire centerline, then a tapered web with rounded ends blends into the original shoulder. The hook and support print as one piece. The rear hook on the 2200 also joins the switch fence.
- The wire-facing curve, rounded tips and 5 mm gap stay in the same positions. The ramp advances 0.20 mm horizontally per 0.15 mm layer. Side entry lets the wire turn into place without prying the hooks apart.
- Single-wire hooks keep their 1.40 mm uprights. Standard W3 and deck feet measure 1.85 mm. Compact W3 feet measure 1.60 mm to preserve the 0.45 mm pack allowance on each side. The flared shelves extend to the base floor.
'''+s[s.index('- Each wide pair'):]
s=s.replace('At least three extrusion crossings through each of the four lower deck hook layers and at least two on the base','At least four extrusion paths cross the middle of each W1/W2 root in the first four layers above wire center. W3 and deck hooks have at least three')
s=s.replace('then source/sections.py.', 'then source/sections.py. The optional source/root_detail.py comparison uses the sibling enclosures-M3-R05 folder.')
save(p,s)
p=Path('checks/plugin/README.md')
s=p.read_text()
save(p,s[:s.index('Final R06 results')]+'[R06 results](verified/README.md) cover the seven released STEP files. The full report includes their hashes.\n')
p=Path('source/package.py')
s=p.read_text().replace("for item in inspected['inputs']:","""for f,checksum in read('checks/R05-compatible.json')['unchanged_sha256'].items():assert sha(f)==checksum
for item in inspected['inputs']:""")
s=s.replace("assert g['min_lower_crossings']>=2", "assert g['min_lower_crossings']>=(4 if g['wire']=='W1/W2' else 3)")
s=s.replace("    assert all(i['wall_mm']", """    battery=[i for i in base if i['wire']=='W1/W2']
    assert len(battery)==2
    assert all(abs(i['nominal_foot_mm']-3.)<1.e-6 and min(i['sizes_mm'])>=3 and i['width_at_0_25_below_mm']>=3 for i in battery)
    assert all(i['wall_mm']""")
s=s.replace("for part in ['Base','Deck']}","for part in ['Base']}").replace("R06-Bases-Decks.zip","R06-Bases.zip")
save(p,s)
p=Path('work/register.ps1')
save(p,p.read_text().replace("'Base-sections.png',","'Base-sections.png','Root-detail.png','checks/R05-compatible.json',").replace('1.40 mm clamp walls','3.00 mm W1/W2 joint'))
for p in ['README.md','checks/plugin/README.md']:
    path=Path(p)
    print('Pending links', [r for r in re.findall(r'\]\((.*?)\)',path.read_text()) if not r.startswith('https') and not (path.parent/r).exists()])

