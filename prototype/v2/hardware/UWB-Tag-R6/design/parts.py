from pathlib import Path
import os,uuid,csv
S=Path(__file__).resolve().parent
T=S.parent
P=T/'KiCad'
K=T/'checks'
L=P/'Wearable.pretty'
def uid(a):return str(uuid.uuid5(uuid.NAMESPACE_URL,'urn:uwb:tag:r4:'+a))
rows={}
def part(r,v,fp,x,y,a,nets,names='',m='',kind=''):
    nets=nets.split()
    if not names:names=' '.join(str(i+1) for i in range(len(nets)))
    assert len(nets)==len(names.split()),r
    rows[r]=dict(ref=r,val=v,fp=fp,x=x,y=y,a=a,pins={str(i+1):(k,n) for i,(k,n) in enumerate(zip(names.split(),nets))},mpn=m or v,kind=kind or r.rstrip('0123456789'))
def R(n,value,x,y,a,u,v):
    part('R'+str(n),value,'Resistor_SMD:R_0402_1005Metric',x,y,a,u+' '+v,m=value+' 1% 0402')
def C(n,value,x,y,a,u,v='GND'):
    size='0805_2012Metric' if value=='10u' else ('0603_1608Metric' if value in ['4.7u','1u'] else '0402_1005Metric')
    part('C'+str(n),value,'Capacitor_SMD:C_'+size,x,y,a,u+' '+v,m=value+'F 10V X7R '+size[:4])
def wire(n,v,x,y,a,u,b='GND'):
    part('J'+str(n),v,'Wearable:WirePair',x,y,a,u+' '+b, '1 2',m='Wire termination on PCB')
with (S/'DWM3001C_pin_map.csv').open(encoding='utf-8-sig') as f: data=list(csv.DictReader(f))
pins={1:'GND',2:'SWCLK',3:'SWDIO',7:'STAT_N',9:'TS_SNS',10:'CHG_G_N',13:'CHG_R_N',22:'RGB_R_N',23:'RGB_G_N',26:'RGB_B_N',11:'GND',12:'V3',16:'BAR_SDA',17:'BAR_SCL',21:'GND',24:'PG_N',33:'VB_SNS',37:'NFC_SDA',38:'GND',39:'MON_EN',40:'NFC_ON',41:'NFC_SCL',43:'KEY_N',47:'RESET_N',48:'GND'}
part('U1','DWM3001C','Wearable:DWM3001C_Verified',21,13.84,0,' '.join(pins.get(i,'-') for i in range(1,49)),' '.join(x['name'] for x in data))
part('U2','BQ25170DSGR','Wearable:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm_SolidPad',11.6,39.6,0,'QI5 ISET TS GND STAT_N PG_N VSET VBAT GND','IN ISET TS GND STAT_N PG_N VSET OUT EP')
part('U3','TPS78330DDCR','Wearable:TI_DDC0005A_TSOT-23-5',16.3,32.65,180,'VBAT GND VBAT GND V3','IN GND EN GND OUT')
part('U4','LPS22DFTR','Package_LGA:ST_HLGA-10_2x2mm_P0.5mm_LayoutBorder3x2y',6.4,29.2,180,'V3 BAR_SCL GND BAR_SDA GND V3 - GND GND V3','VDDIO SCL RES SDA SA0 CS INT GNDIO GND VDD')
part('U5','ST25DV04KC','Package_SO:TSSOP-8_4.4x3mm_P0.65mm',34.3,34.7,180,'- AC0 AC1 GND NFC_SDA NFC_SCL - VNFC','V_EH AC0 AC1 VSS SDA SCL GPO VCC',m='ST25DV04KC-IE6T3')
part('U6','TPS22919DCKR','Package_TO_SOT_SMD:SOT-363_SC-70-6',35.4,24.55,0,'V3 GND NFC_ON - VNFC VNFC','IN GND ON NC QOD OUT')
part('SW1','B3U-1000P','Button_Switch_SMD:SW_SPST_B3U-1000P',37.15,13.2,0,'KEY_N GND','1 2')
part('J5','SWD POGO','Wearable:Pogo5',2.1,15.65,0,'V3 SWCLK SWDIO RESET_N GND','VREF CLK DIO RST GND',m='5 pogo targets on PCB')
wire(1,'QI 5V',2.5,39.6,0,'QI5')
wire(2,'CELL 1S',20,46.8,90,'VBAT')
wire(3,'PACK NTC',7.2,46.8,90,'TS')
wire(4,'NFC LOOP',40.1,34.7,180,'AC0','AC1')
C(1,'100n',8.05,21.1,180,'V3')
C(2,'10u',7.85,23.1,180,'V3')
C(3,'4.7u',8.25,37.55,180,'QI5')
C(4,'4.7u',14.85,37.7,0,'VBAT')
C(5,'1u',20.45,33.4,0,'VBAT')
C(6,'10u',11.88,33.5,180,'V3')
C(7,'100n',6.4,31.8,0,'V3')
C(8,'100n',29,36.35,180,'VNFC')
C(9,'1u',34.3,21.7,180,'V3')
C(10,'100n',38.9,24.3,90,'VNFC')
C(11,'100p',26.15,34.9,90,'VB_SNS')
C(12,'100n',3.45,29.2,90,'V3')
R(1,'5.00k',8.35,39.8,180,'ISET','GND')
R(2,'27k',15.1,39.9,0,'VSET','GND')
R(3,'10k',20.8,30.45,180,'PG_N','V3')
R(4,'68k',24.6,34.9,90,'VB_SNS','MON_HI')
R(5,'33k',24.45,31.25,0,'VB_SNS','GND')
R(6,'10k',7.9,25.55,180,'BAR_SDA','V3')
R(7,'10k',4.4,25.55,180,'BAR_SCL','V3')
R(8,'10k',28.5,29.95,0,'NFC_SDA','VNFC')
R(9,'10k',28.5,31.82,0,'NFC_SCL','VNFC')
R(10,'100k',35.25,27.35,0,'NFC_ON','GND')
R(11,'100k',35.7,16.2,0,'KEY_N','V3')
# Vishay drawing 80510 p.5: common anode 1, red 2, green 3, blue 4.
# D1.4 has no connection. The status light cannot emit blue.
for ref,lines in [('D1','V3 CHG_R_K CHG_G_K -'),('D2','V3 RGB_R_K RGB_G_K RGB_B_K')]:
    part(ref,'VLMRGB1500','Wearable:Vishay_VLMRGB1500_0404',0,0,0,lines,'A KR KG KB',m='VLMRGB1500-GS08',kind='RGB')
for n,val,channel in [(12,'2.2k','CHG_G'),(13,'3.3k','CHG_R'),(16,'3.3k','RGB_R'),(17,'2.2k','RGB_G'),(18,'2.2k','RGB_B')]:
    R(n,val,0,0,0,channel+'_N',channel+'_K')
R(14,'10k',0,0,0,'STAT_N','V3')

# Observe the charger thermistor without driving it. The hardware interlock remains on U2.3.
R(19,'4.7M',0,0,0,'TS','TS_SNS')
R(20,'910k',0,0,0,'TS_SNS','GND')
part('C14','4.7n','Capacitor_SMD:C_0402_1005Metric',0,0,0,'TS_SNS GND',m='4.7nF 16V X7R 0402 10%')
part('C13','33p tune','Capacitor_SMD:C_0402_1005Metric',38.75,38.1,0,'AC0 AC1',m='33pF C0G 50V 1% 0402 provisional, tune on assembly')

# High-side, normally-off battery probe. Pin 4 (CT) is intentionally open.
part('U7','TPS22917DBVR','Package_TO_SOT_SMD:SOT-23-6',12.85,6.63,0,'VBAT GND MON_EN - MON_HI MON_HI','VIN GND ON CT QOD VOUT')
R(15,'100k',11.8,4.1,0,'MON_EN','GND')
rows['R4']['mpn']='68k 0.1% 0402 thin film 25ppm/K or better'
rows['R5']['mpn']='33k 0.1% 0402 thin film 25ppm/K or better'
rows['C11']['mpn']='100pF C0G 25V 5% 0402'
rows['J3']['mpn']='RT1 TDK B57371V2103H060 on insulated flex, pair of wire lands'
rows['R1']['mpn']='PNM0402E5001BST1 5.00k 0.1% 0402 25ppm/K'
rows['C5']['mpn']='C1608X7R1C105K080AC 1uF 16V X7R 0603 10%'
for cap in ('C6','C2'):
    rows[cap]['mpn']='C2012X7R1A106K125AC 10uF 10V X7R 0805 10%'
from placement import loc,top
assert set(loc)==set(rows)
for r,(x,y,a) in loc.items():
    rows[r].update(x=x,y=y,a=a,side='F' if r in top else 'B')


