"""Independent audit of saved R6 CAD and scoped differences from R5. Use KiCad Python."""
import sys,math,hashlib,xml.etree.ElementTree as ET,pathlib,json,csv,collections
import pcbnew as p
t=pathlib.Path(__file__).resolve().parents[1]
root=t.parent
a=t/'checks'
pr=t/'KiCad'
b=p.LoadBoard(str(pr/'Tag.kicad_pcb'))
m=json.loads((a/'PE-R6/manifest.json').read_text())
assert all(hashlib.sha256((pr/f).read_bytes()).hexdigest()==d for f,d in m['source_sha256'].items())
assert m['status']=='pass' and all(v==0 for k in m['checks'].values() for v in k.values())
for name in ['erc','drc']:
    assert json.loads((a/'PE-R6'/(name+'.json')).read_text())['ignored_checks']==[]
def netlist(path):
    return {nd.get('ref')+'.'+nd.get('pin'):e.get('name').lstrip('/') for e in ET.parse(path).findall('nets/net') for nd in e.findall('node')}
xml=netlist(a/'tag.xml')
for ref,s in {'U2':'QI5 ISET TS GND STAT_N PG_N VSET VBAT GND','U3':'VBAT GND VBAT GND V3','U4':'V3 BAR_SCL GND BAR_SDA GND V3 - GND GND V3','U5':'- AC0 AC1 GND NFC_SDA NFC_SCL - VNFC','U6':'V3 GND NFC_ON - VNFC VNFC','J1':'QI5 GND','J2':'VBAT GND','J3':'TS GND','J4':'AC0 AC1','J5':'V3 SWCLK SWDIO RESET_N GND','R1':'ISET GND','R2':'VSET GND','R3':'PG_N V3','R4':'VB_SNS MON_HI','U7':'VBAT GND MON_EN - MON_HI MON_HI','R15':'MON_EN GND','R5':'VB_SNS GND','R10':'NFC_ON GND','C11':'VB_SNS GND','C13':'AC0 AC1','SW1':'KEY_N GND'}.items():
    for pin,net in enumerate(s.split(),1):
        got=xml[ref+'.'+str(pin)]
        assert got==net if net!='-' else got.startswith('unconnected'),(ref,pin,got,net)
for no,name in {1:'GND',2:'SWCLK',3:'SWDIO',7:'STAT_N',9:'TS_SNS',10:'CHG_G_N',13:'CHG_R_N',22:'RGB_R_N',23:'RGB_G_N',26:'RGB_B_N',11:'GND',12:'V3',16:'BAR_SDA',17:'BAR_SCL',21:'GND',24:'PG_N',33:'VB_SNS',37:'NFC_SDA',38:'GND',39:'MON_EN',41:'NFC_SCL',40:'NFC_ON',43:'KEY_N',47:'RESET_N',48:'GND'}.items():assert xml['U1.'+str(no)]==name
prior=json.loads((t/'design/R5-pins.json').read_text())
assert prior==netlist(root/'UWB-Tag-R5/checks/tag.xml')
expected=dict(prior)
for no,name in {7:'STAT_N',9:'TS_SNS',10:'CHG_G_N',13:'CHG_R_N',22:'RGB_R_N',23:'RGB_G_N',26:'RGB_B_N'}.items():
    expected[f'U1.{no}']=name
for num in ('1','2'):del expected['D3.'+num]
for ref,pinlist in {'D1':'V3 CHG_R_K CHG_G_K unconnected-(D1-KB-Pad4)','D2':'V3 RGB_R_K RGB_G_K RGB_B_K','R12':'CHG_G_N CHG_G_K','R13':'CHG_R_N CHG_R_K','R14':'STAT_N V3','R16':'RGB_R_N RGB_R_K','R17':'RGB_G_N RGB_G_K','R18':'RGB_B_N RGB_B_K','R19':'TS TS_SNS','R20':'TS_SNS GND','C14':'TS_SNS GND'}.items():
    for i,net in enumerate(pinlist.split(),1):expected[f'{ref}.{i}']=net
assert xml==expected, {k:(xml.get(k),expected.get(k)) for k in set(xml)|set(expected) if xml.get(k)!=expected.get(k)}
delta={k:[prior.get(k),xml.get(k)] for k in sorted(set(prior)|set(xml)) if prior.get(k)!=xml.get(k)}
assert len(prior)==169 and len(xml)==183
refs={f.GetReference():f for f in b.GetFootprints()}
pads={ref+'.'+pad.GetNumber():pad for ref,f in refs.items() for pad in f.Pads() if pad.GetNumber()}
assert {key:pad.GetNetname().lstrip('/') for key,pad in pads.items()}==xml
bom={r['Ref']:r for r in csv.DictReader((t/'review/PCB-parts.csv').open(encoding='utf-8-sig'))}
assert bom.keys()==refs.keys()
def pos(it):
    q=it.GetPosition()
    return (round(q.x/1e6-100,6),round(q.y/1e6-70,6))
for ref,f in refs.items():
    r=bom[ref]
    assert (f.GetValue(),pos(f),f.IsFlipped())==(r['Value'],(float(r['X mm']),float(r['Y mm'])),r['Side']=='B'), (ref,f.GetValue(),pos(f),f.IsFlipped(),r)
    assert f.GetFPIDAsString()==r['Footprint'] and abs((f.GetOrientationDegrees()-float(r['KiCad angle deg'])+180)%360-180)<.001

def geo(pads):
    first=next(d for d in pads if d.GetNumber()=='1')
    def dims(v):
        return (v.x,v.y)
    return {d.GetNumber():(dims(d.GetPosition()-first.GetPosition()),dims(d.GetSize()),d.GetOrientationDegrees()%180) for d in pads if d.GetNumber()}
def edges(board):
    vals=[]
    for it in board.GetDrawings():
        if it.GetLayer()==p.Edge_Cuts:
            a=it.GetStart();b=it.GetEnd()
            mid=it.GetArcMid() if it.GetShape()==p.SHAPE_T_ARC else a
            vals.append([a.x,a.y,mid.x,mid.y,b.x,b.y])
    return sorted(vals)
spec=t/'design/reference.json'
data=json.loads(spec.read_text())
assert data['official']==json.loads(json.dumps(geo(list(refs['U1'].Pads())))) and len(data['official'])==48
assert edges(b)==data['r3_outline'] and len(edges(b))==8
assert b.GetDesignSettings().GetBoardThickness()==data['r3_thickness']==1000000
baseline=p.LoadBoard(str(root/'UWB-Tag-R5/KiCad/Tag.kicad_pcb'))
assert edges(b)==edges(baseline)
assert baseline.GetDesignSettings().GetBoardThickness()==1000000
oldrefs={f.GetReference():f for f in baseline.GetFootprints()}
kept=set(oldrefs)-{'D1','D2','D3','R12','R13','R14'}
def identity(f):
    return f.GetValue(),pos(f),f.IsFlipped(),f.GetOrientationDegrees(),f.GetFPIDAsString(),f.GetFieldText('Part'),geo(list(f.Pads()))
for ref in kept:assert identity(refs[ref])==identity(oldrefs[ref]),ref
assert len(kept)==38 and len(bom)==49 and set(refs)-kept=={'D1','D2','R12','R13','R14','R16','R17','R18','R19','R20','C14'}
for ref,xx in [('D1',2.4),('D2',6.25)]:
    f=refs[ref]
    assert not f.IsFlipped() and pos(f)==(xx,22.) and f.GetOrientationDegrees()==0
    assert f.GetFieldText('Part')=='VLMRGB1500-GS08'
    for i,(dx,dy) in enumerate([(.425,-.425),(.425,.425),(-.425,.425),(-.425,-.425)],1):
        pad=pads[ref+'.'+str(i)]
        assert pos(pad)==(round(xx+dx,4),22+dy)
        assert pad.GetSize().x==pad.GetSize().y==450000 and all(pad.IsOnLayer(l) for l in (p.F_Cu,p.F_Mask,p.F_Paste))
assert len([ref for ref in bom if ref.startswith('D')])==2
for ref,value in {'R12':'2.2k','R13':'3.3k','R14':'10k','R16':'3.3k','R17':'2.2k','R18':'2.2k','R19':'4.7M','R20':'910k','C14':'4.7n'}.items():
    assert refs[ref].GetValue()==value
assert len([r for r in refs if not r.startswith('J')])==44
assert bom['R1']['Part or specification'].startswith('PNM0402E5001BST1 ')
assert bom['U3']['Part or specification']=='TPS78330DDCR'
for ref,f in refs.items():
    assert f.GetFieldText('Part')==bom[ref]['Part or specification'],ref
    assert f.GetFieldText('Part')==next(e for e in ET.parse(a/'tag.xml').findall('components/comp') if e.get('ref')==ref).find("fields/field[@name='Part']").text
# TI TPS783 DDC0005A top view mirrored onto back with U3 at (6.70,6.85).
ground_via_mm={2:(9.05,6.85),4:(5.35,8.55)}
for n,(x,y,func) in enumerate([(8.05,5.90,'IN'),(8.05,6.85,'GND'),(8.05,7.8,'EN'),(5.35,7.8,'GND'),(5.35,5.9,'OUT')],1):
    pp=pads[f'U3.{n}']
    assert pos(pp)==(x,y) and pp.GetPinFunction()==f"{func}_{n}"
    assert (pp.GetSize().x,pp.GetSize().y)==(1100000,600000) and pp.IsOnLayer(p.B_Paste) and pp.IsOnLayer(p.B_Cu)
for n,destination in ground_via_mm.items():
    assert any(isinstance(o,p.PCB_VIA) and pos(o)==destination and o.GetNetname().strip('/')=='GND' for o in b.GetTracks())
def ends(item):
    return {tuple(round(c/1e6-o,6) for c,o in zip((point.x,point.y),(100,70))) for point in [item.GetStart(),item.GetEnd()]}
def path(net,coords):
    for x,y in zip(coords,coords[1:]):
        assert any(not isinstance(o,p.PCB_VIA) and o.GetLayer()==p.B_Cu and ends(o)=={x,y} and o.GetWidth()>=300000 and o.GetNetname().strip('/')==net for o in b.GetTracks()),(net,x,y)
for n,destination in ground_via_mm.items():path('GND',[pos(pads['U3.'+str(n)]),destination])
path('V3',[(4.95,5.90),(4.95,6.6),(4.95,6.86),(4.01,7.8),(3.18,7.8)])
path('VBAT',[(9.94,7.8),(8.45,7.8),(7.45,7.8),(7.08,7.43),(7.08,6.27),(7.45,5.9),(8.05,5.9)])
assert refs['U7'].GetValue()=='TPS22917DBVR'
assert refs['R15'].GetValue()=='100k'
assert b.GetCopperLayerCount()==4
assert 'B57371V2103H060' in bom['J3']['Part or specification']
row=[]
for n in range(1,6):
    pad=pads['J5.'+str(n)]
    assert pad.IsOnLayer(p.B_Cu) and not pad.IsOnLayer(p.B_Paste) and pad.IsOnLayer(p.B_Mask)
    x,y=pos(pad)
    row.append((n,pad.GetNetname(),round(22.8-x,3),y))
assert all(abs(row[i][2]-row[i-1][2]-1.27)<1e-5 for i in range(1,5))
tracks=list(b.GetTracks())
zones=list(b.Zones())
metal=tracks+list(pads.values())+zones
via=[i for i in tracks if isinstance(i,p.PCB_VIA)]
min_y=round(min(it.GetBoundingBox().GetY()/1e6-70 for it in metal),6)
report=dict(revision='R6',saved_source_hash_matches=len(m['source_sha256']),KiCad=p.GetBuildVersion(),physical_engineering=m['checks'],board_pin_assignments=len(xml),pin_changes_vs_R5=delta,unchanged_R5_footprints=len(kept),R5_outline_and_thickness_match=True,LED_centres_front_mm={q:pos(refs[q]) for q in ("D1","D2")},LED_pad_geometry_verified=True,R3_board_edges_identical=True,pcb_parts_verified=len(bom),U1_pad_deltas_and_sizes_verified=len(data['official']),J5_from_rear_pin_net_x_mm_y_mm=row,thickness_mm=b.GetDesignSettings().GetBoardThickness()/1e6,zones=[(p.LayerName(z.GetLayer()),z.GetNetname(),z.IsFilled()) for z in zones],min_copper_y_mm=min_y,antenna_clearance_boundary_mm=.4,route_via_count=len(via),EP_drills=[(pos(d),d.GetDrillSize().x/1e6) for d in refs['U2'].Pads() if d.GetAttribute()==p.PAD_ATTRIB_PTH],total_outer_track_lengths_mm={n:round(sum(z.GetLength() for z in tracks if not isinstance(z,p.PCB_VIA) and z.GetNetname().strip('/')==n)/1e6,3) for n in ['MON_HI','MON_EN','AC0','AC1','NFC_SCL','NFC_SDA','VB_SNS','VBAT','VSET','ISET','TS','QI5','STAT_N','TS_SNS','CHG_R_N','CHG_G_N','RGB_R_N','RGB_G_N','RGB_B_N']})
assert min_y>=.4 and len(zones)==4 and all(z.IsFilled() for z in zones)
def gap(v,a):
    q=v.GetPosition();z=a.GetBoundingBox()
    return (math.hypot(max(0,z.GetX()-q.x,q.x-z.GetRight()),max(0,z.GetY()-q.y,q.y-z.GetBottom()))-v.GetWidth(p.F_Cu)/2)/1e6
d=min(gap(v,a) for v in via for f in refs.values() for a in f.Pads() if a.GetAttribute()==p.PAD_ATTRIB_SMD)
assert d>=.125-1e-6,d
report.update(U3_package="DDC0005A",U3_land_mm=[1.1,.6],U3_pitch_mm=.95,U3_rows_mm=2.7,U3_ground_vias_mm=ground_via_mm,local_supply_width_mm=.30,bom_part_fields_verified=len(bom))
assert len(via)==75 and not report['EP_drills']
thermal=[(8.05,12.4),(8.5,15.0)]
assert all(any(pos(v)==xy and v.GetNetname().strip('/')=='GND' and v.GetDrillValue()==200000 for v in via) for xy in thermal)
path('GND',[(8.5,13.65),(8.5,12.85),thermal[0]])
path('GND',[(8.5,13.65),thermal[1]])
land=pads['U2.9']
assert pos(land)==(8.5,13.65) and land.GetSize().x==900000 and land.GetSize().y==1600000
assert land.IsOnLayer(p.B_Cu) and land.IsOnLayer(p.B_Mask) and not land.IsOnLayer(p.F_Cu)
assert len([d for d in refs['U2'].Pads() if d.GetNumber()=='9'])==1
assert all(not d.GetDrillSize().x for f in refs.values() for d in f.Pads())
report.update(R5_GND_vias_mm=thermal, R5_thermal_land_mm=[.9,1.6],R5_unchanged_outside_indicator_scope=True)
report.update(route_via_to_SMD_minimum_mm=d,segments=len(tracks)-len(via))
assert len(m.get('ignored_board_rules',[]))==0
assert b.GetCopperLayerCount()==4
report.update(fitted_count=44, nonplaced_land_sets=5, channels=5)
(a/'review.json').write_text(json.dumps(report,indent=2))
print('Pass',len(bom),'parts',len(xml),'pin assignments, R3 outline identical. Minimum via to SMD gap',d)


