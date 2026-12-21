from pathlib import Path
import hashlib
import json
from pypdf import PdfReader

root = Path(__file__).resolve().parents[1]
pdf = PdfReader(root / "Wire-guide.pdf")
names = ("Tag-300", "Anchor-800", "Anchor-2200")
digest = hashlib.sha256()
for name in names:
    digest.update((root / 'source' / 'scene' / name / 'layout.json').read_bytes())
digest.update((root / 'Wire-lengths.csv').read_bytes())
assert pdf.metadata.get('/Keywords') == 'R09-M3 source-sha256=' + digest.hexdigest(), 'PDF is stale; rerun source/guide.py'
assert len(pdf.pages) == len(names)+1
for page, name in zip(pdf.pages, names):
    data = json.loads((root / "source" / "scene" / name / "layout.json").read_text())
    text = page.extract_text()
    assert data['revision'] == 'R09-M3' and 'R09-M3' in text
    for label in ('White lid','Red deck' if name=='Tag-300' else 'Blue deck','Black base'):
        assert label in text
    hooks = data['retainers']
    assert 'CLAMP PAIR LENGTH ALONG WIRE' in text
    for wire in ('W1/W2','W3','W4','W5'):
        group=[h for h in hooks if h['wire']==wire]
        for a,b in zip(group[::2],group[1::2]):
            total=abs(a['station']-b['station'])+(a['length']+b['length'])*.5
            assert abs(total-(10.5 if wire=='W1/W2' else 6.1 if a['compact'] else 8.5))<.00001
            assert f"{wire}\n{total:.1f}" in text
    assert all(r['kind'] in ('base', 'deck') and r['root'] in (-1, 1)
               and r['height_mm'] > 0 for r in hooks)
    for kind, wire, count in (('base', 'W1/W2', 2), ('base', 'W3', 2),
                              ('deck', 'W4', 4), ('deck', 'W5', 2)):
        group = [r for r in hooks if r['kind'] == kind and r['wire'] == wire]
        roots = [r['root'] for r in group]
        assert len(group) >= count and set(roots) == {-1, 1}, (name, kind, wire, roots)
        assert all(a != b for a, b in zip(roots, roots[1:])), (name, kind, wire, roots)
        if wire == 'W1/W2':
            assert all(r['pair'] in (2.0, 2.54) for r in group)
        else:
            assert all(not r.get('pair') for r in group)
    assert 'C = side-entry hook' in text and 'Wide C holds W1/W2 pair' in text
    assert 'widened base C hooks' in text and 'Never force the jacket' in text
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
assert 'R09-M3' in page.extract_text()
lines=[]
for operands,op in ContentStream(page.get_contents(),pdf).operations:
    if op==b'm': x,y = map(float,operands)
    if op==b'l':
        xx,yy=map(float,operands)
        if x==245 and xx>x and yy==y:lines.append((xx-x)*25.4/72)
expected=[float(r['Nominal blank mm']) for r in rows if r['Nominal blank mm']]
R04_BASELINE_MM = (47.9, 76.0, 27.8, 69.5, 76.0, 24.9,
                   16.7, 17.2, 41.1, 76.0, 56.8)
assert tuple(expected) == R04_BASELINE_MM, ('R04 cut template changed', expected)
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
print("Checked three R09-M3 layout pages, base/deck C hooks, 17 schedule rows and 11 R04 full-scale PDF blank dimensions.")

