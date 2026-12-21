"""Rev B service note. Photo viewports and independent vector leaders on US Letter."""
import bench as b
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import math
red='#C33416'
green='#007256'
gold='#FE642B'
mint='#20F5BB'
white='#FFFFFF'
def box(x,y,w,h,r,col):
    c.setFillColor(HexColor(col))
    c.roundRect(x,612-y-h,w,h,r,fill=1,stroke=0)
def ring(x,y,w,h,rot,col):
    c.saveState()
    c.translate(x,612-y);c.rotate(-rot)
    for stroke,size in [('#14212A',4.1),(col,2.25)]:
        c.setLineWidth(size);c.setStrokeColor(HexColor(stroke));c.roundRect(-w/2,-h/2,w,h,3,fill=0,stroke=1)
    c.restoreState()
def leader(x,y,end,s,fc,edge,width):
    yy=612-y
    for col,w,a in [('#121720',4.5,1.6),(edge,2.6,0)]:
        c.setLineWidth(w);c.setStrokeColor(HexColor(col));c.setFillColor(HexColor(col))
        c.line(x+8,yy,end+1,yy)
        p=c.beginPath();p.moveTo(x-a,yy);p.lineTo(x+9+a,yy+4.4+a);p.lineTo(x+9+a,yy-4.4-a);p.close()
        c.drawPath(p,stroke=0,fill=1)
    box(end-1,y-10,width+2,20,3,white)
    box(end,y-9,width,18,2,fc)
    b.txt(end+width/2,y+3.65,s,10.4,white,'Bold','C')
def window(x,y,width,height,num,cx,cy,view,tx,ty):
    b.photo(x,y,width,height,num,cx,cy,view)
    return x+(tx-cx)*width/view,y+(ty-cy)*width/view
def page(path):
    global c
    c=b.c=canvas.Canvas(str(path),pagesize=(792,612),pageCompression=1)
    c.setTitle('Adafruit bq25185 Rev B  |  Set charge current to 250 mA')
    c.setAuthor('UWB development  /  Anchor-800')
    t=b.txt; ln=b.ln
    t(24,27,'ANCHOR-800     /     ADAFRUIT 6091     /     bq25185  REV B',9.6,b.teal,'Bold')
    t(24,54,'Set the charge current to 250 mA',21,b.ink,'Bold')
    box(436,18,332,43,4,'#FFF1E7')
    t(450,35,'Disconnect the battery, USB-C and all other leads.',11.6,'#8C3313','Bold')
    t(450,50,'Keep the USB-C socket at the top in both views.',10,b.ink)
    ln(24,71,768,71,1.05,b.ink)
    t(24,93,'1    FRONT     /     Cut the IS link',14,red,'Bold')
    t(408,93,'2    BACK     /     Bridge the 250 mA pads',14,green,'Bold')
    x,y=window(24,104,360,242,7,316,1915,1130,660.6,2328.1)
    ring(x,y,37.6,24,12.4,gold)
    leader(x+23,y,x+72,'CUT   /   IS',red,gold,66)
    x,y=window(408,104,360,242,2,312,1328,1580,1439.5,2086)
    ring(x,y,31.6,17.7,2.4,mint)
    leader(x+19,y,702,'SOLDER',green,mint,54)
    t(24,366,'Bottom row beside IS, just below VS',11.4,b.ink,'Med')
    t(408,366,'Middle row between 1 Amp and 3.65V',11.4,b.ink,'Med')
    x,y=window(24,377,360,100,7,480,2278,360,660.7,2328.0)
    ux,uy=math.sin(math.radians(12.6)),math.cos(math.radians(12.6))
    for a1,a2 in [(-29,-5),(5,29)]:
        ln(x-ux*a1,y+uy*a1,x-ux*a2,y+uy*a2,4.6,'#181D1E')
        ln(x-ux*a1,y+uy*a1,x-ux*a2,y+uy*a2,2.45,gold)
    for i in (-1,1):
        xx=x-ux*32*i; yy=612-(y+uy*32*i)
        c.setFillColor(HexColor(gold));c.circle(xx,yy,2.1,fill=1,stroke=0)
    x,y=window(408,377,360,100,2,1030,1992,680,1429,2086)
    for co,w in [('#192D2B',4.9),(mint,2.6)]:
        c.setStrokeColor(HexColor(co));c.setLineWidth(w);c.ellipse(x-20,612-y-10,x+20,612-y+10,fill=0,stroke=1)
    t(24,497,'Cut across the thin copper neck between the two gold halves.',11,b.ink,'Med',w=359)
    t(24,514,'Follow the orange marks. Use a light, shallow cut.',10.8,b.sub)
    t(24,530,'Confirm the two halves no longer have direct continuity.',10.8,b.sub)
    t(408,497,'Join both gold halves with one small bead of solder.',11,b.ink,'Med',w=359)
    t(408,514,'Span the V-shaped gap inside the green oval.',10.8,b.sub)
    t(408,530,'Check continuity across that pair. Leave adjacent rows open.',10.8,b.sub)
    ln(24,545,768,545,1.05,b.ink)
    t(24,564,'Leave TH and VS intact. Keep the pack disconnected until its 4.2 V and 250 mA charge ratings are confirmed.',10.8,b.ink,'Bold')
    t(24,585,'Your front and back photos    /    Adafruit bq25185 pinout guide    /    Rev B design files, SJ3 and SJ5',9.2,b.sub)
    c.linkURL('https://learn.adafruit.com/adafruit-bq25185-usb-dc-solar-lithium-ion-polymer-charger/pinouts',(145,22,318,37),relative=0)
    c.linkURL('https://github.com/adafruit/Adafruit-bq25185-Charger-Breakout-PCB',(320,22,486,37),relative=0)
    c.showPage();c.save()
def main():
    b.folder=Path('source/jumper-windows')
    b.folder.mkdir(exist_ok=True)
    stage=b.folder/'views.pdf'
    if not stage.is_file(): 
        page(stage)
        for key,(x,y,w,h) in b.windows.items():
            run(['pdftoppm','-singlefile','-png','-r','288','-x',str(4*x),'-y',str(4*y),'-W',str(4*w),'-H',str(4*h),str(stage),str(b.folder/key)],check=True)
    b.rendered=True
    page(Path('bq25185-250mA.pdf'))
    run(['pdftoppm','-png','-singlefile','-r','144','bq25185-250mA.pdf','bq25185-250mA'],check=True)
if __name__=='__main__':main()
