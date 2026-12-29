"""Rebuild the V2 field sheet. Logical endpoints, not a connector footprint."""
import csv
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
root=Path(__file__).resolve().parents[1]
wires=list(csv.DictReader((root/'Harness.csv').open()))
c=Canvas(str(root/'Anchor-V2.pdf'),pagesize=(842,595),invariant=1)
c.setTitle('Anchor V2  |  Interconnect and commissioning')
N='#132D42'; B='#195374'; T='#007870'; G='#476379'; L='#EAF1F4'; W='#FFFFFF'
def text(x,y,s,size=10,ink=N,bold=False):
    font='Helvetica-Bold' if bold else 'Helvetica'
    c.setFont(font,size)
    c.setFillColor(HexColor(ink))
    assert x+c.stringWidth(s,font,size)<825,(s,size)
    c.drawString(x,y,s)
def rect(x,y,w,h,fill):
    c.setFillColor(HexColor(fill)); c.rect(x,y,w,h,fill=1,stroke=0)
def line(x,y,X,Y,col,width=1):
    c.setLineWidth(width); c.setStrokeColor(HexColor(col));c.line(x,y,X,Y)
def page(title,sub,no):
    rect(0,512,842,83,N);rect(0,512,8,83,'#16B8AA')
    text(35,566,'FACILITY LOCATION    /    ENGINEERING PROTOTYPE                                     ANCHOR V2',10,'#8AE4D4',True)
    text(34,528,title,24,W,True)
    text(35,488,sub,11,G)
    line(35,37,807,37,'#B8CFD6')
    text(35,19,'UWB    /    ANCHOR V2      +      DESIGN REVIEW     /     HOLD FOR BENCH QUALIFICATION',9,G,True)
    text(748,19,'0%d    /    02'%no,9,B,True)

page('Three-wire interconnect','Logical schematic. Locate pin 1 on each board before counting. Port rows below do not indicate physical position.',1)
for x,label,name,detail in [(35,'A1   /   RADIO','DWM3001CDK','J10   /   Raspberry Pi interface'),(568,'A2   /   ETHERNET','RP2350-POE-ETH-Kit','Side pads   /   SKU 35199')]:
    rect(x,228,239,235,L);rect(x,393,239,70,B)
    text(x+15,443,label,10,'#BCF6EC',True)
    text(x+15,422,name,16,W,True);text(x+15,403,detail,10,W)
for i,(left,right,caption,clr,rev) in enumerate([
 ('VRPI  /  supply in','VSYS  /  after D2','RED     /     SUPPLY','#BC3E40',True),
 ('GND  /  return','GND  /  return','BLACK     /     RETURN',N,False),
 ('P0.27  /  UART TX','GP1  /  UART0 RX','YELLOW     /     1 MBAUD','#A86400',False)]):
    row=wires[i];y=363-53*i
    a,b=sorted([row['From'],row['To']])
    text(49,y-4,left,11,N,True);text(198,y-4,a.replace('CDK.',''),11,B,True)
    text(582,y-4,'PIN '+b.split('.')[1],11,B,True);text(643,y-4,right,11,N,True)
    line(274,y,568,y,clr,2)
    for x in [274,568]:
        c.setFillColor(HexColor(clr));c.circle(x,y,3.3,fill=1,stroke=0)
    text(366,y+9,caption,9,clr,True)

    if i!=1:
        x=295 if rev else 546
        for dy in (6,-6):line(x,y,x+(10 if rev else -10),y+dy,clr,2)
    if i==2:
        rect(300,y-7,50,14,clr);text(303,y-3,'R1   '+row['Series_ohm']+' R',9,W,True)
        text(359,y-16,'3.3 V logic    /    8N1    /    one way',9,G)
rect(35,155,772,54,'#FFF2DA')
text(48,188,'POWER HOLD    /    Qualify the PoE module and both boards separately before connecting W1, W2 and W3.',11,'#7A4100',True)
text(48,168,'Remove all harness connections before USB service. No battery. Leave VBUS pin 32, 3V3 and the PoE header H2 untouched.',10,N)
text(35,128,'Assembly',13,T,True)
text(35,109,'Use three 26 AWG leads up to 100 mm. Insulate R1 near J10.19 and secure the wires away from the antenna.',10)
text(35,92,'Align the top PCB edges with the CDK antenna up and the RJ45 facing down. Put the kit 56 mm to the right, left edge to left edge.',10)
text(35,63,'Drawing basis    /    Qorvo QSG Rev B pp. 3-5 and 7     +     Waveshare RP2350-POE-ETH logic schematic, Pin Out and PoE Power',9,G)
c.showPage()

page('First cell   /   commissioning checks','Bench plan with one reference and three listeners. Keep the existing tags and the R4 directional equipment separate.',2)
for i,(title,one,two) in enumerate([
 ('Check the kit before power','Use only the matching PoE module. Confirm voltage, rated current, isolation, PSE compatibility and header orientation.',
  'Require a verified module rating of at least 1.25 times the measured combined peak demand. Stop if unknown.'),
 ('Measure each board separately','Under network traffic, apply a 150 mA dummy load at VSYS. Require 4.35 to 5.25 V. Measure CDK startup and receive peaks.',
  'Qualify VRPI separately. Require peak current at most 150 mA, buck input at least 3.70 V and logic rails at 3.15 to 3.45 V.'),
 ('Program and identify each pair','Remove PoE and disconnect the harness. Save the CDK flash before writing a standalone image. Check the serial number.',
  'Use the table below. Power off before assembly. Check continuity and repeat the loaded rail checks on the wired pair.'),
 ('Verify radio timing','Inspect GP1, 1 Mbaud 8N1, and UDP port 47002. Confirm clock marks at 10 Hz and no unreported loss. Test a reference outage.',
  'Survey antenna centers and calibrate delays. Hold the longer clock window until position error is measured on site.')]):
    y=448-71*i
    rect(35,y-1,31,22,T)
    text(43,y+5,'0'+str(i+1),11,W,True);text(78,y+3,title,13,N,True)
    text(78,y-15,one,10,G);text(78,y-30,two,10,G)
for i in range(5):
    y=178-i*22
    rect(35,y-6,772,22,N if not i else (L if i%2 else '#F6F9FA'))
    values=['ID','CDK image','RP2350 image','Bridge IPv4','Domain'] if not i else [
        str(i),'reference.hex' if i==1 else 'listener.hex','anchor-%d.uf2'%i,'192.168.42.%d'%(10+i),'0xB7']
    for x,v in zip((50,119,305,489,690),values):text(x,y,v,10,N if i else W,not i)
text(35,59,'Collector  192.168.42.2    /    Subnet  255.255.255.0    /    No gateway    /    Isolated test network    /    No authenticated traffic',10,G)
c.showPage()
c.save()
