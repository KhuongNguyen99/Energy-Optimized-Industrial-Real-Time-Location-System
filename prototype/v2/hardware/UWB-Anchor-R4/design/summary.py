"""Generate the one-page engineering review with PyMuPDF. Rerun after tests."""
from pathlib import Path
import fitz,csv,json
root=Path(__file__).resolve().parents[1]
def records(name):
    with (root/name).open() as f:return list(csv.DictReader(f))
lengths={row['signal']:row for row in records('reports/lengths.csv')}
results={row['scenario']:row for row in records('../../firmware/UWB-Anchor-R4/analysis/capacity-results.csv')}
pr={int(row['receivers_per_channel']):float(row['eligible_pct_per_scheduled_blink']) for row in records('../../firmware/UWB-Anchor-R4/analysis/scheduled-diversity.csv') if float(row['loss_per_reception'])==.05}
assert json.loads((root/'reports/contract.json').read_text())['status']=='pass'
assert 'Passed the portable software and capacity checks' in (root/'reports/native-tests.log').read_text()
doc=fitz.open()
p=doc.new_page(width=612,height=792)
def color(s):return tuple(int(s[i:i+2],16)/255 for i in (0,2,4))
nav=color('123044');teal=color('006A68');green=color('08877C');red=color('984520');light=color('E9F1F3');gray=color('405967')
def text(x,y,s,size=10,c=nav,b=False,align=0):
    font='hebo' if b else 'helv'
    wide=fitz.get_text_length(s,fontname=font,fontsize=size)
    x-=wide*align
    assert x+wide<610,s
    p.insert_text((x,y),s,fontname=font,fontsize=size,color=c)
def box(x,y,w,h,c):p.draw_rect((x,y,x+w,y+h),fill=c,color=None)
text(35,35,'ENGINEERING REVIEW    /    R4',10,teal,True)
text(577,35,'DIRECTIONAL UWB    +    ISOLATED PoE',9,teal,True,1)
text(35,70,'R4 two-layer directional anchor',25,nav,True)
text(35,92,'Design target of 5,000 tags across the facility and up to 1,000 in one area.',12,gray)
box(35,108,542,28,light)
text(45,126,'PROTOTYPE    /    Check module fit before fabrication. Field capacity remains unverified.',10,red,True)
p.insert_image(fitz.Rect(35,154,325,332),filename=str(root/'exports/Anchor-concept.png'))
text(35,347,'Estimated module envelopes. Carrier measures 126 x 112 mm.',9,gray)
text(346,166,'R3 to R4 routed lengths',13,nav,True)
for j,label in enumerate(['SCK','MOSI','MISO']):
    row=lengths[label]
    text(346,190+j*18,label,10,teal,True)
    text(403,190+j*18,f"{float(row['R3 planar mm']):.1f} to {float(row['R4 planar mm']):.1f} mm",10)
    text(574,190+j*18,("same" if row["change percent"]=="0.0" else row["change percent"]+"%"),9,gray,False,1)
for j,s in enumerate(['Top SPI with ground below.','52 socket positions cross-checked.','No ERC, DRC or parity violations.','One radio per board, on channel 5 or 9.','R5 tag and bench firmware unchanged.']):
    text(346,256+17*j,s,10,gray)
box(35,366,542,1,light)
text(35,393,'How often could three receivers supply usable timing?',15,nav,True)
text(35,412,'1,000 moving tags at one report per 2.5 s, 10 Hz clock references and 5% independent link loss.',10,gray)
for i,(label,val,c) in enumerate([('Random   /   4 listeners',float(results['one_zone_1000']['eligible_fix_pct']),red),('Scheduled   /   4 listeners',pr[4],teal),('Scheduled   /   6 listeners',pr[6],green)]):
    y=435+i*28
    text(35,y+10,label,10,nav,True)
    box(190,y,323,12,light);box(190,y,323*val/100,12,c)
    text(577,y+10,f'{val:.2f}%',10,c,True,1)
text(35,530,'Random timing uses a simulated 32-byte STS128 packet. Scheduled values assume collision-free slots.',10,gray)
text(35,546,'These percentages count eligible reports. They exclude geometry, phase error and shared obstructions.',10,gray)
text(35,562,'Current bench packets have two tag IDs and no STS. Fleet operation requires compatible tag firmware.',10,gray)
box(35,580,542,1,light)
text(35,609,'What the tests established',15,nav,True)
for j,(a,b) in enumerate([
('Data path','5,000 synthetic identities, 20,208 records and 808 valid UDP datagrams on loopback.'),
('Firmware','ESP32 objects compiled. Final linking needs the vendor driver and session provider.'),
('Next test','Use four sites with two boards per site and a separate timing source per channel.'),
('Release gates','Verify rearm latency, PoE loading, slot timing, calibration, battery use and crowded-zone fixes.')]):
    y=635+25*j
    text(35,y,a,10,teal,True);text(117,y,b,9.8,nav)
box(35,732,542,1,light)
text(35,752,'See README.md, Verification.md and the linked capacity results for assumptions, evidence and limits.',9,gray)
doc.save(root/'exports/Anchor-R4-review.pdf',garbage=3,deflate=True)

