"""Create a US Letter sheet with three scale plans driven by the actual assembly coordinates."""
from pathlib import Path
import json
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader
root=Path(__file__).resolve().parents[1]
P=root/'Assembly.pdf'
for key,filename in (('Reg','segoeui'),('Bold','segoeuib')):
    file=Path('C:/Windows/Fonts')/(filename+'.ttf')
    if file.exists():fm.registerFont(TTFont(key,str(file)))
    else:fm.registerFont(fm.getFont('Helvetica'))
R,B=('Reg','Bold') if 'Reg' in fm.getRegisteredFontNames() else ('Helvetica','Helvetica-Bold')
c=Canvas(str(P),pagesize=(612,792))
c.setTitle('DWM3001CDK C2 | R02 M3 case assembly and fit check')
c.setAuthor('UWB development project')
ink='#172E42';grey='#435C6C';teal='#006C6A';line='#D1DDDE';white='#FFFFFF';gold='#F8D977';amber='#AC6225'
def text(x,t,s,pt=10,b=False,col=ink,align='left',limit=0):
    font=B if b else R
    wd=fm.stringWidth(s,font,pt)
    if limit:assert wd<=limit,(s,wd,limit)
    c.setFillColor(HexColor(col));c.setFont(font,pt)
    {'left':c.drawString,'mid':c.drawCentredString,'end':c.drawRightString}[align](x,792-t,s)
def block(x,t,w,h,col,r=0):
    c.setFillColor(HexColor(col));c.roundRect(x,792-t-h,w,h,r,stroke=0,fill=1)
def rule(x,t,X,T,col=line,lw=.6):
    c.setLineWidth(lw);c.setStrokeColor(HexColor(col));c.line(x,792-t,X,792-T)
def dot(x,t,r,col):
    c.setFillColor(HexColor(col));c.circle(x,792-t,r,stroke=0,fill=1)
def wrap(x,t,w,words,size=10,lead=13):
    ln=''
    for word in words.split():
        s=(ln+' '+word).strip()
        if fm.stringWidth(s,R,size)>w:
            text(x,t,ln,size,False,grey)
            t+=lead;ln=word
        else:ln=s
    if ln:text(x,t,ln,size,False,grey)
    return t
def plan(key,middle):
    mm=72/25.4
    k=json.loads((root/'source'/'scene'/key/'layout.json').read_text())
    w,l,h=k['size_mm']; e=k['end'];right=k['right'];cap=key.split('-')[-1]
    left=k.get('left',-9.7);top=k.get('top',-12.)
    assert abs(w-(right-left))<.11, (key,w,left,right)
    assert abs(l-(e-top))<.11, (key,l,top,e)
    tx=lambda x:middle+(x-(left+right)/2)*mm
    ty=lambda y:271.5+(y-(top+e)/2)*mm
    def rect(x,y,w,l,color,r=0):block(tx(x),ty(y),w*mm,l*mm,color,r*mm)
    def disk(x,y,d,color):dot(tx(x),ty(y),d/2*mm,color)
    def label(x,y,s,pt=8.4,col=ink):text(tx(x),ty(y)+pt*.36,s,pt,True,col,'mid')
    rect(left,top,w,l,ink,4.6);rect(left+1.8,top+1.8,w-3.6,l-3.6,'#EEF3F4',2.8)
    rect(4,-8.91,19.15,8.91,'#CCE7E1',1.)
    label(13.575,-4.25,'RF',8.5,teal)
    for x,y in k['screws']:
        disk(x,y,8.7,ink);disk(x,y,3.5,white)
    x,y,W,H,T=k['cell']
    rect(x,y,W,H,gold,1.25)
    label(x+W/2,y+H/2-1.6,cap,10.5)
    label(x+W/2,y+H/2+2.1,'mAh',7.5)
    rect(right-5.55,15.1,3.5,8.8,'#586977',.28)
    for j in (17.,19.5,22.):rect(right-8.55,j-.25,3,.5,grey)
    rect(right-2.05,17.75,4.,1.55,teal)
    x,y,W,H=k['charger']; ismid=cap=='800'
    locators=k.get('charger_locators',[])
    rect(x,y,W,H,'#206895' if cap=='300' else '#293F53',2.54 if locators else .2)
    for xp,yp in locators:
        disk(xp,yp,2.5,'#D8B369');disk(xp,yp,2.0,white)
    a,b=k['usb_c']
    if ismid:
        for i in (11.43,20.32):rect(x+.48,y+i-3.95,7.6,7.9,white,.45)
        rect(a-6.92,b-4.47,7.91,8.94,'#AABFCA',.4)
        rect(right-1.8,b-6.5,1.8,13,teal)
        label(x+12.95,y+16,'6091',8.1,white)
    else:
        if cap=='300':rect(a-3.95,y+.35,7.9,7.6,white,.45)
        rect(a-4.47,b-6.78,8.94,7.95 if cap=='300' else 8.38,'#AABFCA',.4)
        rect(a-6.5,e-1.8,13,1.8,teal)
        label(a,y+(11.6 if cap=='300' else 5.1),'4410' if cap=='300' else 'V1008',8.25,white)
    c.saveState();c.setDash(3,2);c.setLineWidth(1.1);c.setStrokeColor(HexColor('#D27019'))
    c.roundRect(tx(7),792-ty(60.3),18*mm,8.3*mm,1.6*mm,stroke=1,fill=0);c.restoreState()
    text(middle,406,f'{w:g} × {l:g} × {h:.1f} mm',10.8,True,ink,'mid')
    text(middle,421,'USB-C on the right' if ismid else 'USB-C at the bottom',9.7,False,grey,'mid')
text(30,35,'QORVO   /   DWM3001CDK C2',9.1,True,teal)
text(582,35,'R02     •     M3 MECHANICAL PROTOTYPE',8.6,True,grey,'end')
text(29,69,'UWB case assembly',26,True)
text(31,90,'Base layouts viewed from above, antenna end up. Print two of each design for six devices.',10.6,False,grey,limit=546)
rule(30,104,582,104,ink,1.1)
for x,key,title,charger in [(118,'Tag-300','Tag  /  300 mAh','Micro-Lipo 4410'),(306,'Anchor-800','Anchor  /  800 mAh','bq25185 6091'),(494,'Anchor-2200','Anchor  /  2200 mAh','V1008')]:
    text(x,126,title,12.3,True,ink,'mid')
    text(x,141,charger,10,False,teal,'mid')
    plan(key,x)
for x in (212.,400.):rule(x,116,x,426)
block(30,436,552,26,'#F0F5F6',4)
text(41,452,'RF',9.5,True,teal)
text(60,452,'Keep clear for the antenna',9.5,False,ink)
c.saveState();c.setDash(2,1.4);rule(221,449,240,449,'#D27019',1.25);c.restoreState()
text(246,452,'Wire slot in the deck',9.5,False,ink)
text(386,452,'25 mm at 100%',9.3,True,ink)
for x in (495,495+25*72/25.4):rule(x,445,x,453,ink,1)
rule(495,449,495+25*72/25.4,449,ink,1)
def step(x,t,n,title,msg,maxline=4):
    text(x,t,n,10.4,True,teal)
    text(x+21,t,title,11.5,True)
    bottom=wrap(x,t+16,263,msg,9.95,12.9)
    if bottom>t+16+(maxline-1)*12.9+.1:print('Tall',n,bottom)
step(30,486,'01','Print one set first','Open the matching 3MF at 100% in millimeters. Print the base and deck face up, lid face down. Start with a 0.4 mm nozzle, 0.2 mm layers and three walls. Inspect the USB-C bridge.')
step(320,486,'02','Fit the switch and charger','Slide the switch into the right pocket, pins inward. Apply 0.8 mm double-sided insulating tape to the charger pad. Align the Adafruit holes with the four pins. The V1008 sits between rails.')
step(30,562,'03','Set the pack in place','Dry-fit with power disconnected. Allow 0.5 mm for a removable pad. Keep wiring out of the RF zone and screw posts. Route the loose harness through the deck before placing the board. Do not drill the PCB.')
step(320,562,'04','Close with M3 hardware','Seat the board on the pins with USB ports left. Tape four M3 nuts temporarily into the back pockets. Insert four M3 × 20 mm bolts through the lid. Tighten gently with the hex key.')
rule(30,630,582,630)
text(30,649,'Before making the second set',12.5,True,ink)
end=wrap(30,666,552,'Check switch travel, plug reach and button access. The lid and deck must sit flat without pressing on the pack or trapping wires. Verify connector polarity, charging limits and wiring separately before applying power.',10.3,14)
text(30,701,'M3 fit   /   No washers or inserts   /   Ø3.5 holes   /   Ø8.7 bosses   /   Ø6.4 head bores   /   Nut pockets 5.9 across flats, 5 deep',9.2,False,grey,limit=552)
text(30,723,'Optional fit sample',10.1,True,teal)
text(127,723,'Mate both small pieces. Check one M3 bolt and nut, switch and locating pins.',9.65,False,grey,limit=455)
rule(30,738,582,738)
text(30,755,'US LETTER    /    SCALE PLANS AT 100%    /    DIMENSIONS IN MM',8.2,True,grey)
text(582,755,'01    /    01',8.5,True,grey,'end')
c.showPage();c.save()
pdf=PdfReader(P)
assert len(pdf.pages)==1 and list(pdf.pages[0].mediabox)==[0,0,612,792]
assert all(s in pdf.pages[0].extract_text() for s in ['V1008','Tag','6091','100%'])
print('Verified US Letter, 1 page')

