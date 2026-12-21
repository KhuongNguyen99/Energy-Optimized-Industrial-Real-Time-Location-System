"""Deterministic R4 point routing in mm, against actual footprint origins.
Every component pin is picked from the placed board. Route on the named layer.
Use KiCad DRC + schematic parity after any edit.
"""
import json,math
def route(pads,base):
    tracks=[];vias=[]
    def path(net,layer,*points,w=.25):
        prev=None
        for v in points:
            if isinstance(v,str):
                ref,pin,*idx=v.split('.')
                p=[a for a in pads if a['ref']==ref and a['pin']==pin][int(idx[0]) if idx else 0]
                assert p['net']=='/'+net,(v,p,net)
                pt=p['x'],p['y']
            else:pt=v
            if prev:
                dx,dy=[abs(round(x-y,5)) for x,y in zip(pt,prev)]
                if max(dx,dy)<.0001:continue
                assert not min(dx,dy) or abs(dx-dy)<.0001,(net,prev,pt,dx,dy)
                tracks.append(['/'+net,layer,w,*prev,*pt])
            prev=pt
    def via(net,x,y):
        vias.append(['/'+net,x,y])
        return (x,y)
    # Top and bottom GND pours. Dedicated returns next to bypass caps and pulls.
    for ref,x,y in [('R5.2',69.6,101),('R7.2',69.4,74.1),('D1.1',11.5625,55.3),
                    ('C1.2',86.3,20.4),('C2.2',86.3,16.1),('C3.2',83.4,7.4),
                    ('C4.2',62.2,100.6),('C5.2',79.6,17.7)]:
        path('GND','F',ref,via('GND',x,y),w=.45)
    for pt in [(80.0,69.5),(81,97.5),(78.65,63),(72,81.6),(66.3,76.6),
               (71,55),(90,54),(90.8,72),(49.5,66.5),(46.5,62.5),(43.5,53),(40.5,53),
               (40,39),(47.5,43),(53,18),(70,15),(63,90),(55,96),(53,107),(82,103),
               (83.1,81),(83.1,88),(83.1,95)]:
        via('GND',*pt)
    # Short local supply taps and low resistance 0.75 mm rail trunks.
    path('+3V3','F','M2.4',(83.38,13.8),(82.95,14.23),'C2.1','C1.1',w=.60)
    path('+5V','F','M2.5',(80.84,9),(80.05,8.21),'C3.1',w=.65)
    path('+5V','F','M2.5',(77.7,14.88),'C5.1',w=.6)
    path('+5V','F','M1.1',(56.22,93),(48,84.78),via('+5V',48,67),w=.75)
    path('+5V','B',(48,67),via('+5V',48,62.5),w=.75)
    path('+5V','F',(48,62.5),'TP3.1',(68,25),(73,25),(77.7,20.3),'C5.1',w=.75)
    path('+3V3','B','M1.2',(58.76,94),(42,77.24),'TP2.1',(60,23),(76,23),(83.38,15.62),'M2.4',w=.75)
    path('+3V3','F','M1.2','C4.1',w=.5)
    path('+3V3','F','TP2.1',(20,41),(5.5875,55.4125),'R6.1',w=.35)
    path('+3V3','F','C4.1',(58.76,98),(62.76,94),(69.2875,94),'R4.1',w=.4)
    path('LED_A','F','R6.2',(8.5,57),(10.2,58.7),(12.7,58.7),(13.4375,57.9625),'D1.2')
    # Use R1/R2/R3 as in-line scope access. No extra clock stubs.
    path('SCK_HOST','F','M1.19','R1.1')
    path('SCK','F','R1.2',(78.0775,72),(80.5,72),(89.984,62.516),'M2.28')
    path('MOSI_HOST','F','M1.20',(79.08,76.65),(80.38,75.35),'R2.1')
    # Fan three nets around the clock. Cross the header in 0.74 mm pad gaps.
    path('MOSI','F','R2.2',(82.7125,72.7375),(91.254,64.196),(91.254,59.1),
         (90.554,58.4),(86.504,58.4),'M2.26')
    path('MISO','F','M1.18','TP5.1',(76,65),(85,65),(87.444,62.556),'M2.27')
    path('CS_HOST','F','M1.10','R3.1')
    path('CS','F','R3.2',(79.08,98.2),(80.48,96.8),(81.65,95.63),
         (81.65,79.1),(83.9,76.85),(83.9,73.05),(93.794,63.156),(93.794,58.8),(92.494,57.5),(84.864,57.5),'M2.25')
    path('CS','F','R4.2',(80.48,96.8))
    # Use the insulated 0.80 mm channel between the two R3 pads for WAKE.
    path('WAKE','F','M1.9',(76.54,101),'TP7.1')
    path('WAKE','F','TP7.1',(77.84,100.4),(82.2,100.4),(84.6,98),
         (84.6,73.05),(96.334,61.316),(96.334,58.5),
         (94.434,56.6),(83.224,56.6),'M2.24')
    path('WAKE','F',(76.54,101),'R5.1')
    path('IRQ','F','M1.16',(68.92,76.9325),'R7.1',(70,70.1875),'TP4.1',(70,68),(75.5,62.5),(76.3,62.5),(77.284,61.516),'M2.23')
    path('RST_OD','F','M1.15',(63,75.93),'TP6.1',(68.22,65),'M2.22')
    path('RST_OD','F','TP6.1',(40.5,65),via('RST_OD',24.5,49))
    path('RST_OD','B',(24.5,49),'SW2.1.1','SW2.1.0')
    path('MCU_EN','B','M1.4',(63.84,96.84),(51.25,84.25),(51.25,56),via('MCU_EN',45,49.75))
    path('MCU_EN','F',(45,49.75),via('MCU_EN',39,43.75))
    path('MCU_EN','B',(39,43.75),(13.25,18),'SW1.1.1','SW1.1.0')
    return dict(tracks=tracks,vias=vias,failed=[])

