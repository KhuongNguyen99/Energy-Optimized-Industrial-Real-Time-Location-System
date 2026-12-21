from pathlib import Path
p=Path('source/guide.py')
s=p.read_text(encoding='utf-8-sig')
s=s[:s.index('def demo_layout')]+s[s.index('def load_layouts'):]
s=s.replace('       python source/guide.py --demo   # visual proof only; writes work/guide/demo.pdf','').replace('import argparse','').replace('def load_layouts(demo):','def load_layouts():').replace('demo_layout(name) if demo else json.loads','json.loads').replace('def page(c,d,index,demo):','def page(c,d,index):')
s=s[:s.index('    if demo:')]+'''    c.showPage()

def main():
    from gauges import gauges
    data=load_layouts()
    dest=ROOT/"Wire-guide.pdf"
'''+s[s.index('    dest.parent.mkdir'):]
s=s.replace('page(c,d,i,args.demo)','page(c,d,i)\n    gauges(c,ROOT)').replace(' / 03"',' / 04"').replace('len(pdf.pages)==3','len(pdf.pages)==4')
s=s.replace('    for w in d["wires"]:\n        # Each span','''    order = ["W3","W1","W2","W4","W5"] if d["name"]=="Anchor-800" else list(COLORS)
    for w in sorted(d["wires"],key=lambda item: order.index(item["id"])):
        # Each span''')
s=s.replace('    # Leader end picks','''    if d["name"]=="Anchor-2200" and not upper:
        # W4 is positioned above the paired lead keeper.
        for color,thickness in (("#FFFFFF",2.15),(COLORS["W4"],1.05)):
            line(c,px(39.56),py(19.5),px(44.45),py(19.5),color,thickness*MM)
    # Leader end picks''')
s=s.replace('    for key,piece in labels:', '    for key,piece in labels:')
s=s.replace('        write(c,px(8),py(52),"J1",7,True,INK)','        write(c,px(8),py(52),"J1",7,True,INK)')
p.write_text(s,encoding='utf-8')
p=Path('source/verify_print.py')
s=Path('work/guide/check.py').read_text(encoding='utf-8-sig').replace('parents[2]','parents[1]').replace('len(pdf.pages) == len(names)','len(pdf.pages) == len(names)+1').split('print("Verified')[0]
s+='''
import csv
from pypdf.generic import ContentStream
with (root/'Wire-lengths.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
assert len(rows)==17
page = pdf.pages[3]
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
print("Checked three layout pages, 17 schedule rows and 11 full-scale PDF blank dimensions.")
'''
p.write_text(s,encoding='utf-8')
