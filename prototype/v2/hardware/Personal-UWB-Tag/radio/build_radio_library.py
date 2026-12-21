"""Generate factual DWM3001C land geometry; compare to Qorvo's Altium library.
Run with KiCad's bundled Python. Writes only alongside this script.
"""
from pathlib import Path
import csv, json
import pcbnew

BASE = Path(__file__).resolve().parent
OUT = BASE / 'PersonalRadio.pretty'
OUT.mkdir(exist_ok=True)
names = ['GND','SWD_CLK','SWD_DIO','P0.10_NFC2','P0.09_NFC1','P0.17','P0.14','P0.22','P0.05','P0.04','GND','VDD','P0.12','I2C0_SDA','I2C0_SCL','P0.21','P0.20','VUSB','USB_N','USB_P','GND','P0.11','P1.08','P0.06','P1.01','P0.13','P1.09','P1.00','P1.05','DW_GP5','DW_GP6','P0.15','P0.28','P0.19','DW_GP1','DW_GP0','P0.26','GND','P0.23','P0.07','P0.27','P0.31','P0.30','DW_GP3','DW_GP2','P0.02','RESET_P0.18','GND']
analog = {46:'AIN0',10:'AIN2',9:'AIN3',33:'AIN4',43:'AIN6',42:'AIN7'}
notes = {10:'CDK green D9: active-low LED, reference resistor 1.8k',12:'2.5-3.6V; reference bypass 10uF plus 100nF',14:'P0.24; shared internal accelerometer I2C SDA',15:'P1.04; shared internal accelerometer I2C SCL',18:'USB VBUS input; omitted in Table 2, verified Figure 1 and CDK schematic',37:'P0.26; CDK external host I2C SDA alternative',39:'P0.23; CDK external host I2C SCL alternative',47:'Active-low nRESET; MCU P0.18'}
rows=[]
for n,name in enumerate(names,1):
    if n<=17: x,y,angle=.16,-17.15+n-1,0
    elif n<=31: x,y,angle=3+n-18,-.16,90
    else: x,y,angle=18.97,-1.15-(n-32),0
    rows.append(dict(pad=n,name=name,x_mm=round(x-9.565,6),y_mm=round(y+13.55,6),size_x_mm=2.54,size_y_mm=.75,rotation_deg=angle,adc=analog.get(n,''),note=notes.get(n,'')))
with (BASE/'DWM3001C_pin_map.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def line(x1,y1,x2,y2,layer,width=.12):
    return f'(fp_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width {width}) (type solid)) (layer "{layer}"))'
def rect(x1,y1,x2,y2,layer,width=.12):
    return f'(fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width {width}) (type solid)) (fill none) (layer "{layer}"))'
lines=['(footprint "DWM3001C_Verified" (version 20240108) (generator "personal_radio_generator") (layer "F.Cu")',
 '(descr "DWM3001C 48-pad module; geometry checked to official Qorvo Altium library; antenna -Y; body center origin")',
 '(tags "DWM3001C Qorvo UWB BLE nRF52833")',
 '(attr smd)',
 '(property "Reference" "REF**" (at 0 3) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))',
 '(property "Value" "DWM3001C" (at 0 5) (layer "F.Fab") (effects (font (size 1 1) (thickness .15))))',
 '(property "Datasheet" "https://www.qorvo.com/products/p/DWM3001C" (at 0 0) (layer "F.Fab") hide (effects (font (size 1 1) (thickness .15))))',
 rect(-9.565,-13.55,9.565,13.55,'F.Fab',.1),
 # Ground boundary = body-bottom minus 17.77 mm, from Qorvo datasheet Fig 5.
 line(-19.565,-4.22,19.565,-4.22,'Dwgs.User',.15),
 rect(-19.565,-23.55,19.565,-4.22,'Dwgs.User',.15),
 '(fp_text user "ANTENNA: NO METAL ABOVE / BELOW" (at 0 -9) (layer "Dwgs.User") (effects (font (size .75 .75) (thickness .12))))',
 '(fp_text user "10 mm side clearance; top extension conservative" (at 0 -18) (layer "Dwgs.User") (effects (font (size .7 .7) (thickness .12))))',
 # Physical component courtyard. Antenna keepout is a separate rule area.
 rect(-11.18,-14.05,11.18,15.16,'F.CrtYd',.05),
 # Silk avoids both pads and antenna region, pin-1 marker lies inside body.
 rect(-7.7,-3.2,7.7,11.65,'F.SilkS'),
 '(fp_circle (center -8 -3.6) (end -7.75 -3.6) (stroke (width .12) (type solid)) (fill solid) (layer "F.SilkS"))']
for r in rows:
    lines.append(f'(pad "{r["pad"]}" smd rect (at {r["x_mm"]} {r["y_mm"]} {r["rotation_deg"]}) (size 2.54 .75) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .05) (solder_paste_margin 0))')
layers=' '.join(f'"{n}"' for n in ['F.Cu','B.Cu']+[f'In{i}.Cu' for i in range(1,31)])
lines.append(f'''(zone (net 0) (net_name "") (layers {layers}) (hatch edge .5)
 (connect_pads (clearance 0)) (min_thickness .25)
 (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))
 (fill (thermal_gap .5) (thermal_bridge_width .5))
 (polygon (pts (xy -19.565 -23.55) (xy 19.565 -23.55) (xy 19.565 -4.22) (xy -19.565 -4.22))))''')
lines.append(')')
(OUT/'DWM3001C_Verified.kicad_mod').write_text('\n'.join(lines)+'\n',encoding='utf-8')

# KiCad loads both generated file and manufacturer source, then verifies every pad.
k=pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
generated=k.FootprintLoad(str(OUT),'DWM3001C_Verified')
altium=pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.ALTIUM_DESIGNER)
original=altium.FootprintLoad(str(BASE/'qorvo-library/DWM3001C_library/Altium/DWM3001C.IntLib'),'DWM3001C')
official={int(p.GetNumber()):p for p in original.Pads()}
assert len(list(generated.Pads()))==48
for pad in generated.Pads():
    n=int(pad.GetNumber()); ref=official[n]
    x,y=pcbnew.ToMM(pad.GetPosition());ox,oy=pcbnew.ToMM(ref.GetPosition())
    assert abs(x-(ox-9.565))<1e-6 and abs(y-(oy+13.55))<1e-6,(n,'position')
    assert pad.GetSize()==ref.GetSize(),(n,'size')
    assert pad.GetOrientationDegrees()==ref.GetOrientationDegrees(),(n,'orientation')
assert len(list(generated.Zones()))==1
result={'pads_verified':48,'reference':'Qorvo DWM3001C.IntLib posted 2023-03-09','coordinate_transform_mm':[-9.565,13.55],'position_tolerance_mm':1e-6,'pad_size_rotation':'exact','rule_areas':1,'kicad_version':pcbnew.GetBuildVersion(),'fabrication_status':'feasibility; solder stencil and antenna integration require review'}
(BASE/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
