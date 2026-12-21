"""Scale-accurate paper fit check generated from the saved R3 pad inventory. Requires PyMuPDF."""
import fitz,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
pads=json.loads((root/'design/pads.json').read_text())
pdf=fitz.open()
mm=72/25.4
p=pdf.new_page(width=210*mm,height=297*mm)
def color(s):return tuple(int(s[i:i+2],16)/255 for i in [0,2,4])
ink=color('162F42'); teal=color('006C6B'); rust=color('AA4224');mid=color('496574');faint=color('B6C9CD');blue=color('EFF5F7');rose=color('FCF2EC')
def t(x,y,s,size=9,b=False,c=ink,align='left'):
    font='hebo' if b else 'helv'
    length=fitz.get_text_length(s,fontname=font,fontsize=size)
    p.insert_text((x*mm-length*{'left':0,'center':.5,'right':1}[align],y*mm),s,fontsize=size,fontname=font,color=c)
def rect(x,y,w,h,c=ink,fill=None,lw=.5,d=None):
    p.draw_rect(fitz.Rect(x*mm,y*mm,(x+w)*mm,(y+h)*mm),color=c,width=lw,fill=fill,dashes=d)
def line(x,y,u,v,c=mid,w=.6):
    p.draw_line((x*mm,y*mm),(u*mm,v*mm),color=c,width=w)
t(14,16,'UWB   /   DIRECTIONAL PoE ANCHOR',9,True,teal)
t(196,16,'R3    /    ASSEMBLY CHECK',9,True,teal,'right')
t(14,28,'Socket fit template',23,True)
t(14,36,'Print A4 at 100% or Actual Size. Disable Fit to page. Check both scale bars with a ruler.',10,False,mid)
t(14,47,'TOP VIEW    /    COMPONENT SIDE UP',8,True,ink)
t(196,47,'mm    /    NOMINAL SCALE  1 : 1',8,True,ink,'right')
ox=22;oy=56
def frame(x,y,w,h,c,fill):
    rect(ox+x,oy+y,w,h,c,fill,.65,'[3 2] 0')
frame(23,78,98,28,teal,blue)
frame(18,9,100,54,rust,rose)
frame(133,21,30,30,teal,blue)
for y in [27,45]:rect(ox+118,oy+y-2.7,15,5.4,rust,None,.55)
rect(ox,oy,126,112,ink,None,1)
for a in pads:
    ref=a['ref'];x=ox+a['x'];y=oy+a['y'];pin=a['pin']
    if ref in ('M1','M2') or ref.startswith('H'):
        c=ink if ref.startswith('H') else (rust if a['net'] in ('/+5V','/+3V3') else teal if a['net'] else mid)
        r=1.6 if ref.startswith('H') else .5
        p.draw_circle((x*mm,y*mm),r*mm,color=c,width=.45)
        if (ref,pin) in [('M1','1'),('M1','11'),('M2','1'),('M2','9'),('M2','15'),('M2','23')]:
            rect(x-1.04,y-1.04,2.08,2.08,c,None,.45)
    elif ref.startswith('SW'):p.draw_circle((x*mm,y*mm),.5*mm,color=mid,width=.4)
    elif ref.startswith('TP'):p.draw_circle((x*mm,y*mm),.5*mm,color=faint,width=.5)
    else:rect(x-a['w']/2,y-a['h']/2,a['w'],a['h'],faint,None,.25)
def l(x,y,s,n=7,c=mid):t(ox+x,oy+y,s,n,True,c,'center')
l(38,90,'M1   /   HOST',8,teal);l(38,95,'Rev N   WROOM',7)
l(66,101,'EXT1');l(61,83.5,'EXT2');l(85,110,'USB',7);l(108,93,'RJ45 PoE  >',8,teal)
l(69,31,'M2   /   QM33120WEVB',11,rust);l(69,37,'POWER above, DIGITAL below',8)
l(69,42,'SMA connectors face right  >',8)
l(148,34,'JL359',10,teal);l(148,40,'Estimated',7)
l(61.5,7.3,'A5         A0');l(90,7.3,'POWER');l(96,12.5,'P8')
l(64,55.8,'D0                 D7');l(89,55.8,'D8                      SCL')
l(38,60.5,'COMMS   /   leave clear',6);l(9.25,15,'SW1');l(9.25,34,'SW2')
l(28,70,'126 x 112   /   CARRIER',8,ink)
line(160,133,160,158,ink,.85)
for y in [133,158]:line(158, y,162,y,ink,.85)
t(165,146,'25 mm',9,True)
line(14,178,114,178,ink,.85)
for x in range(14,115,10):line(x,176 if x in [14,114] else 177,x,180,ink,.85)
t(119,179,'100 mm',9,True)
t(14,193,'Before ordering a prototype',14,True)
for j,(a,b) in enumerate([
    ('01    Check the 52 header centres','Confirm both 10-pin EXT rows and all four shield groups. Verify the offset between D7 and D8.'),
    ('02    Check every overhang','Use the real shield and antenna. Check COMMS pins, USB plug, RJ45 latch, screws and support.'),
    ('03    Verify polarity with the power off','Check POWER pin 5 for 3.3 V and pin 4 for 5 V. Carrier M2 numbers run in the opposite direction.')]):
    t(14,204+j*20,a,10,True,teal);t(14,210+j*20,b,9.2,False,ink)
line(14,262,196,262,faint)
t(14,270,'Dashed envelopes are estimates. Solid rings mark nominal hole centres. Squares mark group starts.',9,False,mid)
t(14,277,'This sheet cannot establish connector height, electrical continuity, antenna accuracy or isolation.',9,False,mid)
t(14,287,'ENGINEERING PROTOTYPE     /     CHECK AGAINST THE ACTUAL HARDWARE',8,True,rust)
pdf.save(root/'exports/Anchor-fit-1to1.pdf',deflate=True,garbage=3)

