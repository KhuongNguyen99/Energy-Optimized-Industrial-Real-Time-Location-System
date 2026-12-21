from pathlib import Path
import json
from pypdf import PdfReader

root = Path(__file__).resolve().parents[1]
pdf = PdfReader(root / "Wire-guide.pdf")
names = ("Tag-300", "Anchor-800", "Anchor-2200")
assert len(pdf.pages) == len(names)+1
for page, name in zip(pdf.pages, names):
    data = json.loads((root / "source" / "scene" / name / "layout.json").read_text())
    text = page.extract_text()
    assert data['revision'] == 'R04-M3' and 'R04-M3' in text
    hooks = [r for r in data['retainers'] if r['kind'] == 'deck']
    assert sum(r['wire'] == 'W4' for r in hooks) >= 4
    assert sum(r['wire'] == 'W5' for r in hooks) >= 2
    for wire in ('W4', 'W5'):
        roots = [r['root'] for r in hooks if r['wire'] == wire]
        assert set(roots) == {-1, 1}, (name, wire, roots)
        assert all(a != b for a, b in zip(roots, roots[1:])), (name, wire, roots)
    assert all(r['root'] in (-1, 1) for r in hooks)
    assert 'C = deck hook (gap = entry)' in text
    assert 'alternating C hook' in text and 'Never force the jacket' in text
    assert 'Print/26AWG-fit.stl' in text
    assert '1.40 mm jacket OD' in text
    assert name.split("-")[-1] in text
    for wire in data["wires"]:
        spans = wire["spans"]
        route = (f'{spans[0]["length_mm"]:.3f}+{spans[1]["length_mm"]:.3f}'
                 if len(spans) == 2 else f'{wire["length_mm"]:.3f}')
        cut = (f'{spans[1]["cut_mm"]:.1f}*' if len(spans) == 2 else
               "FACTORY" if wire["cut_mm"] is None else f'{wire["cut_mm"]:.1f}')
        assert route in text, (name,wire["id"],route)
        assert cut in text, (name,wire["id"],cut)
    assert "25 mm" in text and "26 AWG" in text and "J1 + / J1 -" in text

import csv
from pypdf.generic import ContentStream
with (root/'Wire-lengths.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
assert len(rows)==17
page = pdf.pages[3]
assert 'R04-M3' in page.extract_text()
lines=[]
for operands,op in ContentStream(page.get_contents(),pdf).operations:
    if op==b'm': x,y = map(float,operands)
    if op==b'l':
        xx,yy=map(float,operands)
        if x==245 and xx>x and yy==y:lines.append((xx-x)*25.4/72)
expected=[float(r['Nominal blank mm']) for r in rows if r['Nominal blank mm']]
assert len(lines)==len(expected)==11 and max(abs(a-b) for a,b in zip(lines,expected))<.0001,(lines,expected)
for name in names:
    data=json.loads((root/'source'/'scene'/name/'layout.json').read_text())
    for w in data['wires']:
        rr=[r for r in rows if r['Wire']==w['id'] and r['Enclosure']==name]
        assert len(rr)==len(w['spans'])
        for r,s in zip(rr,w['spans']):
            assert float(r['Routed mm'])==s['length_mm']
            assert (float(r['Nominal blank mm']) if r['Nominal blank mm'] else None)==s['cut_mm']
            assert r['AWG']=='26' and r['Color']==w['color']
            if r['From back of existing plug to cut tip mm']:
                assert r['From back of existing plug to cut tip mm']+' mm' in page.extract_text()
print("Checked three R04-M3 layout pages, alternating C hooks, 17 schedule rows and 11 full-scale PDF blank dimensions.")
