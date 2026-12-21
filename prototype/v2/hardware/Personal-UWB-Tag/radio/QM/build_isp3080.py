"""ISP3080-UX 157-pad geometry from manufacturer Altium library; KiCad Python."""
from pathlib import Path
import csv,json,pcbnew
B=Path(__file__).resolve().parent
O=B/'PersonalRadioQM.pretty';O.mkdir(exist_ok=True)
a=pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.ALTIUM_DESIGNER)
official=a.FootprintLoad(str(B/'source-library/ISP3080C.PcbLib'),'ISP3080-UX')
names={n:'GND' for n in range(1,121)}
names.update({2:'DW_GPIO0',4:'DW_GPIO1',6:'DW_GPIO5',8:'DW_GPIO3',10:'DW_GPIO2',12:'DW_GPIO4',14:'DW_GPIO7',18:'DW_RF2_NC',24:'UWB_ANT',26:'DW_RF1',30:'DW_XTI',32:'XTAL_XTI',34:'DW_XTO',36:'XTAL_XTO',44:'BLE_ANT',46:'BLE_OUT',56:'P0.09_NFC1',57:'P0.10_NFC2',60:'VDD',61:'P0.22',62:'SWDIO',64:'SWDCLK',65:'P0.17',66:'P0.18_nRESET',67:'P0.14',68:'USB_D+',69:'P0.28_AIN4',70:'USB_D-',72:'VBUS',73:'P0.21',74:'P0.06',75:'P0.25',76:'P0.05_AIN3',77:'P0.27',78:'P0.04_AIN2',79:'P0.26',80:'P0.02_AIN0',82:'P0.03_AIN1',84:'P0.11',86:'P0.07',88:'P1.09',90:'P0.08',92:'P0.12',94:'P1.00',108:'DW_GPIO6'})
names.update({n:'NC_MECHANICAL' for n in range(121,158)})
links={24:26,26:24,30:32,32:30,34:36,36:34,44:46,46:44}
rows=[]
for p in sorted(official.Pads(),key=lambda p:int(p.GetNumber())):
 n=int(p.GetNumber());x,y=pcbnew.ToMM(p.GetPosition());sx,sy=pcbnew.ToMM(p.GetSize());angle=(p.GetOrientationDegrees()+180)%360
 rows.append(dict(pad=n,name=names[n],x_mm=round(-x,6),y_mm=round(-y,6),size_x_mm=sx,size_y_mm=sy,rotation_deg=angle,required_link_to_pad=links.get(n,''),connection='isolated unconnected solder land' if n>=121 or n==18 else ('ground' if names[n]=='GND' else 'signal')))
with (B/'ISP3080_UX_pin_map.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def rect(x1,y1,x2,y2,layer,width=.1):return f'(fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width {width}) (type solid)) (fill none) (layer "{layer}"))'
L=['(footprint "ISP3080_UX_Verified" (version 20240108) (generator "personal_radio_generator") (layer "F.Cu")',
 '(descr "ISP3080-UX: QM33110 UWB + nRF52833 + LIS2DE12; exact 157-pad manufacturer CAD rotated180; antenna -Y")',
 '(tags "InsightSiP ISP3080 QM33110 UWB BLE") (attr smd)',
 '(property "Reference" "REF**" (at 0 2.7) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',
 '(property "Value" "ISP3080-UX" (at 0 4) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))',
 rect(-6,-6,6,6,'F.Fab'),rect(-6.25,-6.25,6.25,6.25,'F.CrtYd',.05),
 rect(-6.1,.65,6.1,6.1,'F.SilkS',.12),
 '(fp_circle (center 6.35 6.35) (end 6.55 6.35) (stroke (width .12) (type solid)) (fill solid) (layer "F.SilkS"))',
 rect(-11,-7,11,-1,'Dwgs.User',.15),
 '(fp_text user "ANTENNA: ONLY ISOLATED MECHANICAL LANDS" (at 0 -3) (layer "Dwgs.User") (effects (font (size .55 .55) (thickness .1))))',
 '(fp_text user "PCB EDGE: Y -6 TO -7 mm" (at 0 -7.6) (layer "Dwgs.User") (effects (font (size .6 .6) (thickness .1))))']
for r in rows:
 L.append(f'(pad "{r["pad"]}" smd rect (at {r["x_mm"]} {r["y_mm"]} {r["rotation_deg"]}) (size {r["size_x_mm"]} {r["size_y_mm"]}) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin 0) (solder_paste_margin 0))')
def zone(layers,x1,y1,x2,y2,pads='not_allowed',footprints='not_allowed'):
 return f'''(zone (net 0) (net_name "") (layers {' '.join(chr(34)+x+chr(34) for x in layers)}) (hatch edge .5)
 (connect_pads (clearance 0)) (min_thickness .25)
 (keepout (tracks not_allowed) (vias not_allowed) (pads {pads}) (copperpour not_allowed) (footprints {footprints}))
 (fill (thermal_gap .5) (thermal_bridge_width .5))
 (polygon (pts (xy {x1} {y1}) (xy {x2} {y1}) (xy {x2} {y2}) (xy {x1} {y2}))))'''
# Pads allowed because the manufacturer explicitly requires NC mechanical lands.
# All other component footprints forbidden. Review the NC lands remain isolated.
L.append(zone(['F.Cu','B.Cu']+[f'In{i}.Cu' for i in range(1,31)],-11,-7,11,-1,pads='allowed'))
# Conservative 0.25mm margin around crystal input pads30/32 and shortest bridge.
L.append(zone([f'In{i}.Cu' for i in range(1,31)],.6,-.65,1.9,.35))
L.append(')');(O/'ISP3080_UX_Verified.kicad_mod').write_text('\n'.join(L)+'\n')
k=pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
f=k.FootprintLoad(str(O),'ISP3080_UX_Verified')
orig={int(p.GetNumber()):p for p in official.Pads()}
assert len(list(f.Pads()))==157
for p in f.Pads():
 q=orig[int(p.GetNumber())];x,y=pcbnew.ToMM(p.GetPosition());qx,qy=pcbnew.ToMM(q.GetPosition())
 assert abs(x+qx)<1e-6 and abs(y+qy)<1e-6
 assert p.GetSize()==q.GetSize()
 assert abs((p.GetOrientationDegrees()-q.GetOrientationDegrees()-180)%360)<1e-6
assert len(list(f.Zones()))==2
results={'part':'ISP3080-UX','source_library':'manufacturer ISP3080C.PcbLib','datasheet':'isp_uwb_DS3080_R7 2025-07-15','pad_count':157,'verified_pad_position_size_orientation':'all157 exact to source under180degree rotation,1e-6mm tolerance','NC_mechanical_pads':'121-157 included isolated','body_mm':[12,12,1.5],'antenna':'negativeY','origin':'body center','keepout_mm':[-11,-7,11,-1],'mask':'1:1 per manufacturer datasheet','paste':'1:1 provisional assembly default; stencil process review required','crystal_keepout':'all internal copper layers, input30/32 lands+bridge bounding rectangle plus0.25mm design margin','required_carrier_links':[[24,26],[44,46],[30,32],[34,36]],'kicad_version':pcbnew.GetBuildVersion()}
(B/'ISP3080_UX_verification.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))
