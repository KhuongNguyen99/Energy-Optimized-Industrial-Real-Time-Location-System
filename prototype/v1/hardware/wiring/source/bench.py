"""US Letter bench guide. Embed the supplied photos as placed picture windows in the PDF."""
from pathlib import Path
import json,sys
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfWriter,PdfReader
from variants import variants
from subprocess import run
from tempfile import TemporaryDirectory
base=Path(__file__).resolve().parent.parent
photos=base.parents[1]/'CAD/component-review/inputs/photos'
paths={entry['photo']:photos/entry['file'] for entry in json.loads((photos/'manifest.json').read_text('utf-8-sig'))}
ink='#162F46'
teal='#006767'
sub='#344D64'
rule='#92ACB6'
red='#B12F27'
black='#172433'
amber='#94400B'
for alias,name in [('Reg','segoeui'),('Med','seguisb'),('Bold','segoeuib')]:
    pdfmetrics.registerFont(TTFont(alias,'C:/Windows/Fonts/'+name+'.ttf'))
def txt(x,y,s,size=10,col=ink,font='Reg',align='L',w=None):
    width=pdfmetrics.stringWidth(s,font,size)
    if w is not None: assert width<=w,(s,width,w)
    c.setFont(font,size);c.setFillColor(colors.HexColor(col))
    {'L':c.drawString,'R':c.drawRightString,'C':c.drawCentredString}[align](x,612-y,s)
def ln(x,y,xx,yy,d=.6,col=rule):
    c.setStrokeColor(colors.HexColor(col));c.setLineWidth(d);c.line(x,612-y,xx,612-yy)
windows={}
rendered=False
def photo(x,y,w,h,num,cx,cy,wide):
    key=str(x)+'-'+str(y)
    if rendered:
        c.drawImage(str(folder/(key+'.png')),x,612-y-h,w,h)
        return
    windows[key]=(x,y,w,h)
    # JPEGs have EXIF 6 (clockwise). PDF uses a lower-left origin, guides a top-left origin.
    scale=w/wide
    c.saveState()
    clip=c.beginPath()
    clip.rect(x,612-y-h,w,h);c.clipPath(clip,stroke=0)
    c.translate(x-cx*scale,612-y+cy*scale)
    c.rotate(-90)
    c.drawImage(str(paths[num]),0,0,4000*scale,2252*scale)
    c.restoreState()
def render(path):
    global c
    c=canvas.Canvas(str(path),pagesize=(792,612),pageCompression=1)
    c.setTitle('Wiring reference   /   DWM3001CDK C2')
    txt(37,43,'UWB    /    DWM3001CDK C2      +      M3 ENCLOSURES',8.6,teal,'Bold')
    txt(755,43,'POWER HARNESS     /     REV A      /      04 OF 04',8.6,sub,'Bold','R')
    ln(37,54,755,54,1.25,ink)
    txt(37,81,'Find the terminals',19,ink,'Bold')
    txt(755,80,'COMPONENT SIDE UP     /     DISCONNECT ALL POWER FIRST',9,teal,'Bold','R')
    txt(37,100,'Use continuity mode only on unpowered hardware. Check a loose pack separately in DC volts with insulated probes.',10,sub)
    ln(37,112,755,112)
    txt(37,133,'A2    Radio board',12,ink,'Bold')
    txt(407,133,'SW1    External slide switch',12,ink,'Bold')
    photo(37,144,135,103,8,1620,2450,650)
    photo(407,144,135,103,8,511,1503,592)
    bx=185
    txt(bx,154,'Antenna up, USB ports on the left.',10,ink,'Med')
    txt(bx,169,'J1 sits beside the white J12 socket.',9.8,sub)
    txt(bx,191,'W5    Upper round hole   /   −',10,black,'Bold')
    txt(bx,207,'W4    Lower square pad   /   +',10,red,'Bold')
    txt(bx,228,'Verify the upper pad goes to ground.',9.6,sub)
    txt(bx,242,'Keep J2 fitted and J12 empty.',9.6,sub)
    bx=554
    txt(bx,154,'Identify the common lug by meter.',10,ink,'Med')
    txt(bx,169,'It alternates between the two ends.',9.6,sub)
    txt(bx,191,'W3    End lug closed in ON',9.9,red,'Bold')
    txt(bx,207,'W4    Common   /   usually center',9.9,red,'Bold')
    txt(bx,228,'Leave the other end unwired. Insulate it.',9.6,sub)
    txt(bx,242,'The switch does not isolate USB power.',9.6,sub)
    ln(37,261,755,261,1.1,ink)
    for x,num,title in [(37,1,'Micro-Lipo 4410'),(282,2,'bq25185 / 6091'),(527,3,'V1008')]:
        txt(x,282,'0'+str(num)+'    '+title,12,ink,'Bold')
    photo(37,293,112,119,8,558,1980,831)
    photo(282,293,112,119,7,368,1980,1010)
    photo(527,293,112,119,4,840,1665,822)
    def side(x,first,second):
        for i,(hdr,lines) in enumerate((first,second)):
            h=305+57*i
            txt(x,h,hdr,9.3,teal,'Bold',w=106)
            for k,row in enumerate(lines): txt(x,h+14+k*12,row,9.2,ink,w=106)
    side(159,('W1 / W2',['Bottom JST socket','Check + and −']),('W3 / W5',['BAT and GND','Right edge, lowest','two holes']))
    side(404,('W1 / W2',['BATT socket','Left, + then −']),('W3 / W5',['LOAD socket','Right, + then −']))
    side(649,('W5 / W2',['OUT− then B−','Bottom left pair']),('W1 / W3',['Two right pads','Confirm B+ and','OUT+ first.']))
    for x,lines in [(37,['Keep the 500 mA bridge open.','Use a polarity-checked adapter if needed.','Never feed USB 5 V into J1.']),
                    (282,['The guide gives a 500 mA default.','Verify the current despite the 1 A print.','Check the 250 mA setting for this build.']),
                    (527,['Check B+ to OUT+ continuity unpowered','and verify the pinout. Never connect','B− to OUT− or bypass the protection.'])]:
        for k,s in enumerate(lines):txt(x,431+k*14,s,9.5,sub,w=229)
    ln(37,474,755,474,1.15,ink)
    txt(37,495,'Before the first charge',12,amber,'Bold')
    txt(37,514,'Use a protected 1S pack with documented 4.2 V charging and an allowed current at least as high as the verified charger setting.',9.9,ink,w=718)
    txt(37,530,'If a rating, connector polarity or pad is uncertain, leave the pack unplugged. Keep leads clear of the pouch, antenna and M3 posts.',9.9,ink,w=718)
    txt(37,546,'Check that W3 to W4 is open in OFF and closed in ON before assembly. Use charger USB-C only with the radio switched off.',9.9,ink,w=718)
    ln(37,558,755,558,.6,rule)
    txt(37,577,'Charge under supervision on a nonflammable surface. Stop if the pack swells, heats abnormally or shows damage.',10,teal,'Bold',w=718)
    c.showPage();c.save()
if __name__=='__main__':
    root=Path(sys.argv[1])
    p=root/'checks'/'bench.pdf'
    # Export the five printed picture windows through Poppler so no hidden portions
    # of the original photographs or EXIF records travel with the portable document.
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        stage=folder/'placement.pdf'
        render(stage)
        for key,(x,y,w,h) in windows.items():
            run(['pdftoppm','-png','-singlefile','-r','288','-x',str(4*x),'-y',str(4*y),
                 '-W',str(4*w),'-H',str(4*h),str(stage),str(folder/key)],check=True)
        rendered=True
        render(p)
    out=PdfWriter()
    for v in variants:
        out.append(str(root/'checks'/v['code']/'plot.pdf'),outline_item=v['code']+'   /   '+v['board'],import_outline=False)
    out.append(str(p),outline_item='Terminal photographs and checks')
    out.add_metadata({'/Title':'DWM3001CDK C2  |  Tag and anchor wiring','/Author':'UWB development  /  Rev A','/Subject':'External LiPo power harnesses for the three M3 cases'})
    for page in out.pages:
        assert tuple(page.mediabox)[2:]==(792,612),tuple(page.mediabox)
    out.write(str(root/'UWB-Wiring.pdf'))

