"""Straight blank dimensions for the printed bench template. Source = CSV. Millimeters at actual size."""
from pathlib import Path
import csv
from reportlab.lib.colors import HexColor
def gauges(c,root):
    from guide import box,line,write,para,INK,MUTED,EDGE,TEAL,PAPER,MM
    with (root/'Wire-lengths.csv').open(encoding='utf-8-sig') as f:
        records=[r for r in csv.DictReader(f) if r['Nominal blank mm']]
    assert len(records)==11
    write(c,30,34,'UWB  /  DWM3001CDK C2',9.4,True,TEAL)
    write(c,582,34,'R09-M3  /  26 AWG',9.1,True,MUTED,'right')
    write(c,30,66,'Wire cut template',23,True)
    write(c,30,86,'US Letter at 100%   /   All dimensions in millimeters   /   Start with unpowered loose wire',10,color=MUTED)
    line(c,30,100,582,100,INK,1)
    box(c,30,112,552,51,'#EAF3F2',5)
    write(c,42,130,'1   Check the 50 mm line with a ruler.',9.1,True,TEAL)
    write(c,42,146,'2   Align the wire end at zero. The solid bar ends at the nominal cut.',8.55,color=INK)
    x=422
    line(c,x,136,x+50*MM,136,INK,1.15)
    for j in range(11):
        a=x+j*5*MM
        h=6 if j in (0,10) else 3
        line(c,a,136-h,a,136+h,INK,1)
    write(c,x+25*MM,155,'50 mm',7.7,True,INK,'center')
    write(c,30,182,'Leave an extra 5 mm at first. Trim after routing. Never use these marks to cut an attached battery lead.',9,True)
    box(c,30,194,552,22,INK,3)
    for u,label in [(39,'ID'),(77,'CONNECTION'),(243,'0'),(277,'BLANK AT ACTUAL SIZE'),(491,'CUT'),(550,'QTY')]:
        write(c,u,209,label,8.2,True,'#FFFFFF')
    current=None
    y=216
    counts={'Tag-300':0,'Anchor-800':0,'Anchor-2200':0}
    for i,r in enumerate(records):
        name=r['Enclosure']
        if name!=current:
            current=name
            box(c,30,y,552,22,'#E6F1F1')
            write(c,39,y+15,name.replace('-','  /  ')+' mAh',9.35,True,TEAL)
            write(c,571,y+15,{'Tag-300':'4410','Anchor-800':'6091','Anchor-2200':'V1008'}[name],8.6,True,TEAL,'right')
            y+=22
        counts[name]+=1
        colour='#bb3732' if r['Color']=='red' else '#202631'
        length=float(r['Nominal blank mm'])
        if counts[name]%2==0:box(c,30,y,552,26,PAPER)
        box(c,38,y+6,29,14,colour,3)
        write(c,52.5,y+16.2,r['Wire'],8.4,True,'#FFFFFF','center')
        title=r['From'].replace('Inline socket rear','Socket')+'  >  '+r['To']
        write(c,77,y+16,title,8.7,False,INK)
        x=245
        h=y+13
        end=x+length*MM
        line(c,x,h,end,h,colour,2.6)
        for xx in [x,end]:line(c,xx,h-6,xx,h+6,INK,1)
        c.saveState();c.setDash(2,2);line(c,end+1,h,end+5*MM,h,MUTED,.9);c.restoreState()
        line(c,end+5*MM,h-3,end+5*MM,h+3,MUTED,.85)
        write(c,491,y+16,f'{length:.1f}',9,True)
        write(c,558,y+16,'2',9,True)
        y+=26
    assert counts=={'Tag-300':3,'Anchor-800':3,'Anchor-2200':5} and y==568
    line(c,30,y,582,y)
    write(c,30,594,'USING A PREWIRED PLUG',10.6,True,TEAL)
    para(c,30,610,552,'For an existing pigtail, measure from the rear face of its housing to the cut tip. The housing already contains the crimp. Use the shorter dimensions below in place of the corresponding full blanks above.',9,11.2)
    tails=[r for r in records if r['From back of existing plug to cut tip mm']]
    assert len(tails)==4
    for i,r in enumerate(tails):
        x=30+i*139
        box(c,x,637,134,46,PAPER,4,EDGE)
        write(c,x+10,653,r['Enclosure']+'  /  '+r['Wire'],8.45,True,MUTED)
        write(c,x+10,674,r['From back of existing plug to cut tip mm']+' mm',13,True,INK)
    para(c,30,703,552,'Keep pack leads intact. W1 and W2 blanks on this page apply only to the charger side of the 2200 mAh adapter. The dashed 5 mm is a temporary trimming margin. It is excluded from the listed lengths.',8.9,11)
    line(c,30,738,582,738)
    write(c,30,755,'PRINT 100%  /  US LETTER  /  VERIFY BEFORE CUTTING',8.2,True,MUTED)
    write(c,582,766,'04 / 04',7.7,True,MUTED,'right')
    c.showPage()
