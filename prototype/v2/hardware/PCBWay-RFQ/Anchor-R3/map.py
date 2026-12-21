import json
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.pagesizes import A4,landscape
from reportlab.platypus import Table,TableStyle,Paragraph
from reportlab.lib.styles import getSampleStyleSheet
root=Path(__file__).parent
d=json.loads((root/'checks/audit.json').read_text())
out=root/'assembly/anchor_map.pdf'
c=canvas.Canvas(str(out),pagesize=landscape(A4))
c.setTitle('Anchor R3 socket and assembly map - RFQ only')
W,H=landscape(A4)
def text(x,y,t,size=9,color=black):
    c.setFillColor(color);c.setFont('Helvetica',size);c.drawString(x,y,t)
def heading(title,page):
    text(32,H-32,title,17,HexColor('#18334B'))
    text(32,H-51,'5 PCBs  |  RFQ ONLY - physical fit approval required before fabrication',10,HexColor('#A33A20'))
    text(W-85,20,f'{page} / 3',8)
heading('Anchor R3 - top-side assembly map',1)
s=3.55;ox=48;oy=H-88
def xy(x,y):return ox+x*s,oy-y*s
c.setStrokeColor(HexColor('#334155'));c.setLineWidth(1)
c.rect(ox,oy-112*s,126*s,112*s,stroke=1,fill=0)
text(ox,oy+12,'(0,0) at upper-left board corner. Diagram top view. Not a fit template.',9)
for ref,r in d['records'].items():
    if ref in ['M1','M2']:continue
    for p in r['pads']:
        x,y=xy(p['x'],p['y']);c.setStrokeColor(HexColor('#516477'));c.setFillColor(white)
        if p['drill']:c.circle(x,y,max(1.1,p['drill']*s/2),stroke=1,fill=1)
        else:c.rect(x-1.4,y-1.8,2.8,3.6,stroke=1,fill=0)
    x,y=xy(r['x'],r['y'])
    if ref not in ['R3','R5','TP7','C4','R4','C3']:text(x+5,y+5,ref,7)
for ref,dx,dy in [('R3',8,-10),('R5',-15,12),('TP7',25,0),('C4',-20,8),('R4',25,15),('C3',12,18)]:
    r=d['records'][ref];x,y=xy(r['x'],r['y']);text(x+dx,y+dy,ref,7)
colors=['#006B68','#006B68','#255AA8','#8B4F9C','#A15A22','#AB3452']
for g,color in zip(d['sockets'],colors):
    c.setStrokeColor(HexColor(color));c.setLineWidth(1.3)
    p0=g['pads'][0];p1=g['pads'][-1];a,b=xy(min(p0['x'],p1['x'])-1.27,g['y']+1.27)
    c.rect(a,b,(abs(p1['x']-p0['x'])+2.54)*s,2.54*s,stroke=1,fill=0)
    for p in g['pads']:
        x,y=xy(p['x'],p['y']);c.circle(x,y,1.8,stroke=1,fill=0)
    x,y=xy(g['x'],g['y'])
    if g['cad_ref']=='M1':text(ox+35*s,y+2,g['ref'],8,HexColor(color))
    else:text(x-35,y+14,g['ref'],8,HexColor(color))
    for p in [p0,p1]:
        x,y=xy(p['x'],p['y']);text(x-4,y-13,p['pad'],7,HexColor(color))
text(530,H-98,'Fit 21 parts per board',13,HexColor('#18334B'))
notes=['13 SMT: C1-C5, R1-R7, D1.','8 THT: SW1, SW2 and six female sockets.','All fitted components are on the top.','','D1 cathode = CAD pad 1 = GND.','Cathode pad is the LEFT pad in this view.','','TP1-TP7: empty plated test holes.','H1-H4: mounting holes, no hardware.','','M1 and M2 CAD outlines represent modules.','Do not purchase or fit either plug-in module.','Only the six socket strips are included.','','Socket labels are assembly aliases.','They are not extra CAD components.','','Dimensions: 126 x 112 mm.','M1 row spacing: 25.4 mm.','M2 row spacing: 48.26 mm.','M2 pad 22 to pad 23: 4.064 mm.']
for i,line in enumerate(notes):text(530,H-122-i*15,line,9)
c.showPage();heading('Socket placement - exact native pad mapping',2)
styles=getSampleStyleSheet();style=styles['BodyText'];style.fontSize=8;style.leading=10
header=['Assembly alias','MPN','CAD pad range','Centroid X, Y (mm)','First CAD pad X, Y','Last CAD pad X, Y']
rows=[header]
for g in d['sockets']:
    p,q=g['pads'][0],g['pads'][-1]
    rows.append([g['ref'],g['mpn'],f"{g['cad_ref']} {g['start']}-{g['end']}",f"{g['x']:.3f}, {-g['y']:.3f}",f"{p['pad']}: {p['x']:.3f}, {-p['y']:.3f}",f"{q['pad']}: {q['x']:.3f}, {-q['y']:.3f}"])
tab=Table([[Paragraph(str(v),style) for v in row] for row in rows],colWidths=[107,123,90,125,150,150],rowHeights=[36]+[39]*6)
tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#E7EEF4')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LINEBELOW',(0,0),(-1,0),0.5,HexColor('#697988')),('BOTTOMPADDING',(0,0),(-1,-1),8)]));tab.wrapOn(c,780,400);tab.drawOn(c,32,H-80-270)
lines=['Coordinates match Gerbers/drills and placement files: absolute origin (0,0) at the upper-left corner, X right, Y up.',
'Negative Y is expected for all board locations. Socket centroids are calculated from the actual CAD hole coordinates.',
'For sockets, rotation 0 means the first-to-last listed CAD pad direction points right; 180 means it points left.',
'All contacts at 2.54 mm pitch. Short solder tail: 2.64 mm. Female mating openings face away from the PCB.',
'M2 POWER CAD pad numbers run opposite to the Qorvo POWER header numbers. Follow CAD coordinates, not module labels.',
'Each alias maps to one physical socket strip. Together the aliases cover every M1/M2 pad exactly once (52 contacts).',
'See anchor_pins.csv for all 52 contact coordinates and nets. No continuous strip may bridge the gaps between groups.',
'The PDF is a positioning guide, not a dimensional acceptance or production-release drawing.']
for i,line in enumerate(lines):text(32,207-i*18,line,9)
c.showPage();heading('Assembly scope and placement conventions',3)
lines=['PCB quantity: 5. Quote fabrication, parts sourcing and assembly of the custom carrier only.',
'Populate C1-C5, R1-R7, D1, SW1, SW2 and the six socket strips. Total: 21 fitted parts / 11 unique MPNs.',
'Per board: 26 SMT pads and 60 THT solder joints (52 socket contacts plus 8 switch leads).',
'Bare PCB drills: 87 plated holes (20 vias + 52 socket + 8 switch + 7 test holes) and 4 unplated mounting holes.',
'Quote excludes Olimex ESP32-POE-ISO, Qorvo QM33120WDK1/QM33120WEVB/JL359 and any male module plugs.',
'Also exclude mounting standoffs, screws, antennas, cables and enclosure. Do not populate TP1-TP7 or H1-H4.',
'anchor_smt.csv: native KiCad SMT centroid export, millimetres, top side, KiCad rotation convention.',
'anchor_tht.csv: 8 top-side fitted THT placements, calculated using pad-array/body centroids.',
'SW1 centroid: X=9.250, Y=-20.250 mm. SW2 centroid: X=9.250, Y=-39.250 mm.',
'For SW1/SW2, the upper row contains the duplicated CAD pad 1 and lower row duplicated CAD pad 2.',
'Do not treat the switch CAD footprint origin (one lead) as its body centre.',
'D1: cathode at X=11.5625, Y=-57.0000 mm; anode at X=13.4375, Y=-57.0000 mm.',
'Fit passives before sockets. Preserve access to the module mating space and all test holes.',
'The source requires an actual module, header sex, tail length, socket stack and cable/antenna fit check.',
'Fabrication remains on hold pending that physical fit check and final manufacturer DFM/stack confirmation.',
'PCB: 126 x 112 mm; 4 layers; nominal 1.6 mm FR-4; F.Cu / In1.Cu / In2.Cu / B.Cu.',
'Both inner planes are GND. Minimum routed width 0.25 mm; design clearance 0.20 mm; vias 0.60 / 0.30 mm.',
'Quote assumptions: FR-4 TG150, 1 oz outer and inner copper, lead-free HASL, green mask and white silk.',
'RFQ copy adds top/bottom mask openings on all 67 THT pads. Original files unchanged. Copper and drills unchanged.',
'Fresh KiCad 10.0.9 checks: zero ERC/DRC errors, zero unconnected items and zero schematic-parity discrepancies.',
'Source: R3 BOM.csv, Assembly-BOM.csv, README.md and native KiCad board; verified 2026-12-20.',
'PCBWay file requirements: https://www.pcbway.com/assembly-file-requirements.html']
for i,line in enumerate(lines):text(32,H-90-i*20,line,9)
c.save()
print(out)
