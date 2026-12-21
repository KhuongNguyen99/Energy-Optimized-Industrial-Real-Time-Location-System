"""Deterministic R2 point routing in mm, against actual footprint origins.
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
    # Direct PTH connections to the +3.3 V and ground planes. Avoid vias in SMT pads.
    for net,ref,x,y in [
        ('GND','R5.2',14.4,58.9),('GND','R7.2',38.4,53.92),
        ('+3V3','R4.1',17.0875,57.4),('+3V3','R6.1',70.6,86),
        ('GND','D1.1',78.0625,84.4),
        ('+3V3','C1.1',101.5,20.4),('GND','C1.2',106.3,20.4),
        ('+3V3','C2.1',101.5,16.1),('GND','C2.2',106.3,16.1),
        ('GND','C3.2',103.4,7.4)]:
        path(net,'F',ref,via(net,x,y),w=.45)
    path('+3V3','F','M2.4',(103.38,13.8),(102.95,14.23),'C2.1','C1.1',w=.6)
    path('+5V','F','M1.1',(9,41.22),(25.22,25),'TP3.1',(89,25),(100.84,13.16),'M2.5',(100.84,9),(100.05,8.21),'C3.1',w=.65)
    # Short B.Cu clock crossover at the source. All three long SPI data/clock runs on F.Cu.
    h=via('SCK_HOST',34.4,68.2)
    path('SCK_HOST','B','M1.19',(31.3,61.54),(34.4,64.64),h)
    path('SCK_HOST','F',h,'R1.1')
    path('SCK','F','R1.2',(42,68.2),(44.2,66),(107.3,66),(109.984,63.316),'M2.28')
    path('MOSI_HOST','F','M1.20','R2.1')
    path('MOSI','F','R2.2',(41,64.08),(42.08,63),(103,63),(104.904,61.096),'M2.26')
    path('MISO','F','M1.18',(40,59),(43,56),'TP5.1',(104.7,56),(107.444,58.744),'M2.27')
    path('CS_HOST','F','M1.10','R3.1')
    c=via('CS',18.9125,64.08)
    path('CS','F','R3.2',c,'R4.2')
    path('CS','B',c,(21.5,64.08),(25.92,68.5),(32.8,68.5),(37.3,73),(98,73),(102.364,68.636),'M2.25')
    path('IRQ','F','M1.16','R7.1',(35.0875,52.4),(36.4875,51),'TP4.1',via('IRQ',94,51))
    path('IRQ','B',(94,51),(97.284,54.284),'M2.23')
    path('RST_OD','B','M1.15',(34.07,48),(86,48),(93.22,55.22),'M2.22')
    path('RST_OD','B','M2.22',(93.22,64),via('RST_OD',88.92,68.3))
    path('RST_OD','F',(88.92,68.3),(85,72.22),'TP6.1','SW2.1.0','SW2.1.1')
    path('WAKE','F','M1.9',(8.4475,61.54),'R5.1')
    path('WAKE','B','M1.9',(23,61.54),(27.56,66.1),(31.35,66.1),(35.45,70.2),'TP7.1',(97,70.2),(99.824,67.376),'M2.24')

    path('MCU_EN','F','M1.4',(2.8,51.33),(2.8,64.5),(5.8,67.5),(32.25,67.5),(40.75,76),(49,76),'SW1.1.0','SW1.1.1')
    path('LED_A','F','R6.2',(75.3,86),(77,87.7),(79.14,87.7),(79.9375,86.9025),'D1.2')
    return dict(tracks=tracks,vias=vias,failed=[])

