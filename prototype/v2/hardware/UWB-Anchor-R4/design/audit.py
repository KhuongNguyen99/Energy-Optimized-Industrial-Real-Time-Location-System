"""Independent R4 contract. Run without -O using KiCad 10's Python, after exports."""
from pathlib import Path
import hashlib,os,json,re,csv,math
from xml.etree import ElementTree as ET
import pcbnew as k
assert __debug__
root=Path(__file__).resolve().parents[1]
rep=root/'reports'
P=root/'KiCad'
name='PoE-AoA-Anchor-R4'
B=k.LoadBoard(str(P/(name+'.kicad_pcb')))
def xy(p):
    v=p.GetPosition()
    return (round(k.ToMM(v.x),5),round(k.ToMM(v.y),5))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def read(p):return {f.GetReference():f for f in p.GetFootprints()}
foot=read(B)
def pkey(f,p):return f.GetReference()+'.'+p.GetNumber()
pad={pkey(f,p):p for f in foot.values() for p in f.Pads() if p.GetNumber()}
def norm(n):return n.lstrip('/') if not n.startswith('unconnected-') else ''
# Full specification written separately from the generator.
contract={
    '+5V':'M1.1 M2.5 TP3.1 C3.1 C5.1',
    '+3V3':'M1.2 M2.4 TP2.1 C1.1 C2.1 C4.1 R4.1 R6.1',
    'GND':'M1.3 M2.6 M2.7 M2.29 C1.2 C2.2 C3.2 C4.2 C5.2 TP1.1 D1.1 R5.2 R7.2 SW1.2 SW2.2',
    'SCK_HOST':'M1.19 R1.1','SCK':'R1.2 M2.28',
    'MOSI_HOST':'M1.20 R2.1','MOSI':'R2.2 M2.26',
    'MISO':'M2.27 M1.18 TP5.1','CS_HOST':'M1.10 R3.1','CS':'R3.2 R4.2 M2.25',
    'IRQ':'M2.23 M1.16 TP4.1 R7.1','WAKE':'M1.9 M2.24 TP7.1 R5.1',
    'RST_OD':'M1.15 M2.22 SW2.1 TP6.1','MCU_EN':'M1.4 SW1.1','LED_A':'R6.2 D1.2'}
expected={key:net for net,row in contract.items() for key in row.split()}
netlist=ET.parse(rep/'netlist.xml')
xml={p.get('ref')+'.'+p.get('pin'):norm(n.get('name')) for n in netlist.findall('nets/net') for p in n.findall('node')}
def check_nets(actual):
    assert {key:n for key,n in actual.items() if n}==expected,actual
check_nets(xml)
check_nets({key:norm(p.GetNetname()) for key,p in pad.items()})
for f in foot.values():
    for p in f.Pads():
        if p.GetNumber():assert norm(p.GetNetname())==expected.get(pkey(f,p),'')
# Inject R1 regression and a miswire. Both must be rejected even if ERC is clean.
for fault in [{'M2.26':'MISO','M2.27':'MOSI'},{'M1.16':'WAKE','M1.17':'IRQ','M1.9':''}]:
    try:check_nets(dict(xml,**fault))
    except AssertionError:pass
    else:raise AssertionError('Mismatch went undetected')
for key,ty in [('M2.26','input'),('M2.27','output'),('M1.15','open_collector'),('M1.16','input'),('M1.9','output')]:
    assert pad[key].GetPinType()==ty,(key,pad[key].GetPinType())
vendor=read(k.LoadBoard(str(root/'inputs/ESP32-PoE-ISO_Rev_N.kicad_pcb')))
hostnames=['+5V','+3.3V','GND','ESP_EN','GPIO0','GPIO1','GPIO2','GPIO3','GPIO4','GPIO5','GPI39','GPI36','GPI35','GPI34','GPIO33','GPIO32','GPIO16','GPIO15','GPIO14','GPIO13']
for ref,off in [('EXT1',0),('EXT2',10)]:
    for v in vendor[ref].Pads():
        i=int(v.GetNumber())+off
        assert norm(v.GetNetname()).split('{')[0]==hostnames[i-1]
        x,y=xy(v)
        assert math.dist(xy(pad['M1.'+str(i)]),(y-67,196.15-x))<.00001
for pin in ['GPIO4','GPIO32','GPIO33']:
    connected=sorted(ref for ref,f in vendor.items() if any(norm(p.GetNetname()).split('{')[0]==pin for p in f.Pads()))
    assert connected=={'GPIO4':['EXT1','U6','UEXT1'],'GPIO32':['EXT2','U6'],'GPIO33':['EXT2','R42','U6']}[pin],connected
# Protect resistor designators from mistaken revision renaming in the guide.
guide=(root/'README.md').read_text(encoding='utf-8')
assert "M1's own R36 and carrier R4" in guide and 'R1–R3 allow series tuning' in guide
assert vendor['R36'].GetValue().lower().startswith('10k')
assert {p.GetNetname() for p in vendor['R36'].Pads()}=={vendor['EXT1'].FindPadByNumber(n).GetNetname() for n in ['2','10']}
assert all(foot[r].GetValue()=='33R' for r in ('R1','R2','R3')) and foot['R4'].GetValue()=='10k'
assert vendor['R42'].GetValue().startswith('NA')
assert vendor['R31'].GetValue().startswith('2.2k')
# Use the Arduino SHIELD template (four independent headers) as a second coordinate source.
share=Path(os.environ.get('KICAD10_FOOTPRINT_DIR',str(Path(os.environ['LOCALAPPDATA'])/'Programs/KiCad/10.0/share/kicad/footprints'))).parent
template=next((share/'template/Arduino_Uno').glob('*.kicad_pcb'))
uno=read(k.LoadBoard(str(template)))
matched=0
for j,b0,delta in [('J1',1,1),('J3',9,1),('J4',22,-1),('J2',32,-1)]:
    for t in uno[j].Pads():
        key='M2.'+str(b0+delta*(int(t.GetNumber())-1))
        x,y=xy(t)
        assert math.dist(xy(pad[key]),(218.94-x,109.2-y))<.00001,key
        matched+=1
assert matched==32 and foot['M2'].GetLayer()==k.F_Cu
assert xy(pad['M2.4'])==(83.38,11.74) and xy(pad['M2.26'])==(84.904,60)
for ref in ['M1','M2']:
    for p in foot[ref].Pads():assert p.GetDrillSize().x==1000000
for i,pt in enumerate([(4,4),(122,4),(4,108),(122,108)],1):
    h=next(iter(foot['H'+str(i)].Pads()))
    assert h.GetAttribute()==k.PAD_ATTRIB_NPTH and h.GetDrillSize().x==3200000 and xy(h)==pt
assert B.GetCopperLayerCount()==2 and B.GetDesignSettings().GetBoardThickness()==1600000
edges=B.GetBoardEdgesBoundingBox()
assert abs(k.ToMM(edges.GetWidth())-126)<.06 and abs(k.ToMM(edges.GetHeight())-112)<.06
assert {(B.GetLayerName(z.GetLayer()),norm(z.GetNetname())) for z in B.Zones() if not z.GetIsRuleArea() and z.HasFilledPolysForLayer(z.GetLayer())}=={('F.Cu','GND'),('B.Cu','GND')}
assert {z.GetZoneName() for z in B.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks() and z.GetDoNotAllowZoneFills() and z.GetDoNotAllowVias()}=={'ESP antenna','PoE underside','UWB clearance'}
tracks=[v for v in B.GetTracks() if not isinstance(v,k.PCB_VIA)]
vias=[v for v in B.GetTracks() if isinstance(v,k.PCB_VIA)]
assert all(v.GetWidth()>=250000 for v in tracks)
assert all(v.GetWidth(k.F_Cu)==600000 and v.GetDrillValue()==300000 for v in vias)
assert all(v.GetLayer()==k.F_Cu for v in tracks if norm(v.GetNetname()) in {'SCK','SCK_HOST','MISO','MOSI','MOSI_HOST','CS','CS_HOST','WAKE','IRQ'})

# Both faces open at every soldered terminal. Keepouts apply to tracks, fills, pads and vias.
for z in B.Zones():
    if z.GetIsRuleArea():
        assert z.GetDoNotAllowPads() and all(z.GetLayerSet().Contains(face) for face in (k.F_Cu,k.B_Cu))
pth=[q for f in foot.values() for q in f.Pads() if q.GetAttribute()==k.PAD_ATTRIB_PTH]
assert len(pth)==67
assert all(q.GetLayerSet().Contains(face) for q in pth for face in (k.F_Mask,k.B_Mask))
assert sum(file.read_text().count('(layers "*.Cu" "*.Mask")') for file in (P/'Anchor.pretty').glob('*.kicad_mod'))==67
assert all(norm(v.GetNetname()) in {'GND','+5V','MCU_EN','RST_OD'} for v in vias)
# Conservative rectangle bound around every component pad, including test points.
for v in vias:
    x,y=xy(v)
    for f in foot.values():
        for q in f.Pads():
            bb=q.GetBoundingBox()
            dx=max(0,k.ToMM(bb.GetLeft())-x,x-k.ToMM(bb.GetRight()))
            dy=max(0,k.ToMM(bb.GetTop())-y,y-k.ToMM(bb.GetBottom()))
            assert math.hypot(dx,dy)>.30,(x,y,f.GetReference())
rows=list(csv.DictReader((root/'BOM.csv').open()))
assert len(rows)==len(foot)==len(netlist.findall('components/comp'))
for row in rows:
    c=foot[row['Reference']]
    assert c.GetValue()==row['Value'] and c.GetField('MPN').GetText()==row['MPN']
pe=load(rep/'PE/manifest.json')
assert all(digest(P/p)==h for p,h in pe['source_sha256'].items())
assert not pe['ignored_board_rules'] and not pe['ignored_schematic_rules']
for group in pe['checks'].values():assert all(value==0 for value in group.values())
st=load(rep/'STEP/inventory.json')
assert st['status']=='pass' and st['sha256']==digest(root/'exports/Anchor-concept.step')
occ=st['occurrences']
def find(substr):return [x['bounds_mm'] for x in occ if substr in x['name']]
for key,count in [('R_0805',7),('C_0805',5),('LED_0805',1),('SW_PUSH',2),('Header_pin_',52),('Header_tip_',52),('EXT_socket',2),('/Socket[',4)]:
    assert len(find(key))==count,key
for item in occ:
    m=re.search(r'/(M[12])-concept.*?/Header_pin_(\d+)\[',item['name'])
    if not m:continue
    lo,hi=item['bounds_mm']
    assert math.dist(((lo[0]+hi[0])/2,-(lo[1]+hi[1])/2),xy(pad['.'.join(m.groups())]))<.001
# Pairwise separation of module envelopes and fitted carrier components, excluding intentional joints.
def dist(a,b):return math.sqrt(sum(max(0,a[0][i]-b[1][i],b[0][i]-a[1][i])**2 for i in range(3)))
m1,m2=find('/M1-concept'),find('/M2-concept')
gap=min(dist(a,b) for a in m1 for b in m2)
passive_gap=min(dist(a,b) for a in m1+m2 for k0 in ['R_0805','C_0805','LED_0805','SW_PUSH'] for b in find(k0))
assert gap>0 and passive_gap>0
sheet=load(root/'design/shield.json')
with (root/'Radio-Pinout.csv').open('w',newline='') as fout:
    w=csv.writer(fout)
    w.writerow(['R4 M2 pad','Qorvo header','Qorvo pin','Shield signal','Carrier net','Symbol type','X mm','Y mm'])
    for s,label,net,ty in sheet:
        i=int(s)
        group,n=('POWER',9-i) if i<=8 else ('Analog',i-8) if i<=14 else ('DigLo',i-14) if i<=22 else ('DigH',i-22)
        assert (net or '')==expected.get('M2.'+s,'')
        w.writerow([i,group,n,label,net,ty,*xy(pad['M2.'+s])])
info=dict(status='pass',board_sha256=digest(P/(name+'.kicad_pcb')),reference_template_sha256=digest(template),board_size_mm=[126,112],layers=2,unmasked_pth_both_faces=len(pth),via_in_pad=0,spi_vias=0,parts=len(rows),functional_nets=len(contract),host_positions=20,shield_positions=matched,regression_faults_rejected=2,tracks=len(tracks),vias=len(vias),step_pins_aligned=52,step_solids=st['solid_count'],module_model_min_gap_mm=round(gap,3),component_to_module_model_min_gap_mm=round(passive_gap,3),scope='Distances are bounding-box separations for approximate models only. No enclosure, cables, fasteners or physical samples verified.')
(rep/'contract.json').write_text(json.dumps(info,indent=2)+'\n')
print(info)

