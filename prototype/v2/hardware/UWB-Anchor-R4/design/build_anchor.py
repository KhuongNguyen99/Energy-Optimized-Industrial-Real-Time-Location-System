"""Editable anchor carrier generator. Run with KiCad 10 bundled python."""
from pathlib import Path
import os,sys,json,uuid,subprocess,csv,re,math,shutil
import pcbnew as p
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]; DESIGN=ROOT/'design'; PROJECT=ROOT/'KiCad'
PROJECT.mkdir(exist_ok=True); PRETTY=PROJECT/'Anchor.pretty'; PRETTY.mkdir(exist_ok=True)
K=Path(os.environ['LOCALAPPDATA'])/'Programs/KiCad/10.0'; CLI=K/'bin/kicad-cli.exe'; LIB=K/'share/kicad'
NAME='PoE-AoA-Anchor-R4'; uid=lambda x:str(uuid.uuid5(uuid.NAMESPACE_URL,'uwb-anchor-r4/'+x))
q=json.dumps
def xy(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
parts=[]
def add(ref,value,pins,fp,pos,sheet,mpn,manufacturer='',datasheet=''):
    parts.append(dict(ref=ref,value=value,pins=pins,fp=fp,pos=pos,sheet=sheet,mpn=mpn,manufacturer=manufacturer,datasheet=datasheet))
# pin tuple = number, label, net, electrical type
ol_names=['5V','3V3','GND','EN','GPIO0','UART_TX','GPIO2','UART_RX','GPIO4','GPIO5','GPI39','GPI36','GPI35','GPI34','GPIO33','GPIO32','GPIO16','GPIO15','GPIO14','GPIO13']
ol_nets=['+5V','+3V3','GND','MCU_EN',None,None,None,None,'WAKE','CS_HOST',None,None,None,None,'RST_OD','IRQ',None,'MISO','SCK_HOST','MOSI_HOST']
ol_types=['power_out','power_out','power_out','input','bidirectional','output','bidirectional','input','output','output','input','input','input','input','open_collector','input','bidirectional','input','output','output']
add('M1','ESP32-POE-ISO Rev N (WROOM)',[(str(i+1),ol_names[i],ol_nets[i],ol_types[i]) for i in range(20)],'Anchor:Olimex_ESP32_POE_ISO_RevN',(23,106),(70,60),'ESP32-POE-ISO','Olimex','https://github.com/OLIMEX/ESP32-POE-ISO')
# Verified shield mapping is supplied separately in shield.json before generation.
shield=json.loads((DESIGN/'shield.json').read_text())
add('M2','QM33120WEVB + JL359 dual antenna',shield,'Anchor:QM33120WEVB_Arduino',(91,11.74),(215,65),'QM33120WDK1','Qorvo','https://www.qorvo.com/products/ek/QM33120WDK1')
def two(ref,value,n1,n2,fp,pos,sheet,mpn,labels=('1','2')):
    add(ref,value,[('1',labels[0],n1,'passive'),('2',labels[1],n2,'passive')],fp,pos,sheet,mpn)
R='Resistor_SMD:R_0805_2012Metric'; C='Capacitor_SMD:C_0805_2012Metric'
for i,host,dest,pos,sch in [(1,'SCK_HOST','SCK',(76.54,74.45),(62,130)),(2,'MOSI_HOST','MOSI',(81.8,75.35),(105,130)),(3,'CS_HOST','CS',(79.08,100.4),(148,130))]:
    two('R'+str(i),'33R',host,dest,R,pos,sch,'RC0805FR-0733RL')
two('R4','10k','+3V3','CS',R,(73,96.8),(191,130),'RC0805FR-0710KL')
two('R5','100k','WAKE','GND',R,(72,101),(234,130),'RC0805FR-07100KL')
two('R7','100k','IRQ','GND',R,(67,74.1),(255,130),'RC0805FR-07100KL')
two('C1','10uF 10V X7R','+3V3','GND',C,(83.9,20.4),(62,155),'C2012X7R1A106K125AC')
two('C2','100nF 50V X7R','+3V3','GND',C,(83.9,16.1),(105,155),'CC0805KRX7R9BB104')
two('C3','10uF 10V X7R','+5V','GND',C,(81,7.4),(148,155),'C2012X7R1A106K125AC')
two('C4','100nF 50V X7R','+3V3','GND',C,(59.71,100.6),(175,155),'CC0805KRX7R9BB104')
two('C5','100nF 50V X7R','+5V','GND',C,(78.65,16.1),(190,155),'CC0805KRX7R9BB104')
two('R6','1k','+3V3','LED_A',R,(6.5,57),(191,155),'RC0805FR-071KL')
two('D1','GREEN POWER','GND','LED_A','LED_SMD:LED_0805_2012Metric',(12.5,57),(234,155),'LTST-C170KGKT',('K','A'))
two('SW1','MCU RESET','MCU_EN','GND','Button_Switch_THT:SW_PUSH_6mm',(6,18),(62,180),'B3F-1000')
two('SW2','RADIO RESET','RST_OD','GND','Button_Switch_THT:SW_PUSH_6mm',(6,37),(105,180),'B3F-1000')
for i,net in enumerate(['GND','+3V3','+5V','IRQ','MISO','RST_OD','WAKE']):
    add('TP'+str(i+1),net,[('1',net,net,'passive')],'TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm',[(88,72),(42,41),(48,45),(70,70),(74,67),(63,65),(76.54,99.1)][i],(160+i*25,185),'Test pad')
for i,pos in enumerate([(4,4),(122,4),(4,108),(122,108)]):
    add('H'+str(i+1),'M3 NPTH',[],'MountingHole:MountingHole_3.2mm_M3',pos,(45+i*35,210),'M3 nylon standoff 12mm')

for a in parts:
    if not a["manufacturer"]:
        a["manufacturer"]={"R":"Yageo","C":"Yageo" if a["ref"] in ('C2','C4','C5') else "TDK","D":"Lite-On","S":"Omron","H":"Generic"}.get(a["ref"][0],"")
def line_shape(f,a,b,layer=p.F_Fab,width=.15):
    s=p.PCB_SHAPE(f);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(xy(*a));s.SetEnd(xy(*b));s.SetWidth(p.FromMM(width));s.SetLayer(layer);f.Add(s)
def rect(f,x0,y0,x1,y1,layer=p.F_Fab):
    for a,b in [((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]:line_shape(f,a,b,layer)
def pad(f,num,x,y):
    t=p.PAD(f);t.SetNumber(str(num));t.SetShape(p.PAD_SHAPE_RECT if str(num)=='1' else p.PAD_SHAPE_CIRCLE);t.SetAttribute(p.PAD_ATTRIB_PTH);t.SetSize(xy(1.8,1.8));t.SetDrillSize(xy(1,1));t.SetPosition(xy(x,y));ls=p.LSET.AllCuMask();ls.AddLayer(p.F_Mask);ls.AddLayer(p.B_Mask);t.SetLayerSet(ls);f.Add(t)
def footprints():
    f=p.FOOTPRINT(None); f.SetAttributes(p.FP_THROUGH_HOLE);f.SetValue('ESP32-POE-ISO Rev N');f.SetReference('M1')
    # Exact coordinates from manufacturer Rev N PCB; offset from nominal board xmin=90.15,ymin=90.
    src=p.LoadBoard(str(ROOT/'inputs/ESP32-PoE-ISO_Rev_N.kicad_pcb'))
    for c in src.GetFootprints():
        if c.GetReference() in ['EXT1','EXT2']:
            for t in c.Pads():
                n=int(t.GetNumber())+(10 if c.GetReference()=='EXT2' else 0)
                pad(f,n,p.ToMM(t.GetPosition().x)-90.15,p.ToMM(t.GetPosition().y)-90)
    rect(f,0,0,28,98);rect(f,9,86,27,101);rect(f,-1,59,8,68)
    # Carrier sockets only courtyard, module envelope shown on fab layer.
    for x in [1.29,26.69]:rect(f,x-1.5,31.8,x+1.5,57.6,p.F_CrtYd)
    f.SetFPIDAsString('Anchor:Olimex_ESP32_POE_ISO_RevN');p.PCB_IO_MGR.FindPlugin(p.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(PRETTY),f)
    # Face-up shield geometry per KiCad Arduino_Uno shield project, NOT the face-down module.
    f=p.FOOTPRINT(None); f.SetAttributes(p.FP_THROUGH_HOLE)
    for first,count,x0,y,dx in [(1,8,0,0,2.54),(9,6,22.86,0,2.54),
                                 (15,8,35.56,-48.26,-2.54),(23,10,13.716,-48.26,-2.54)]:
        for k in range(count):pad(f,first+k,round(x0+k*dx,3),y)
    for y,a,b in [(0,-1.5,19.28),(0,21.36,37.06),(-48.26,-10.65,15.22),(-48.26,16.28,37.06)]:rect(f,a,y-1.5,b,y+1.5,p.F_CrtYd)
    rect(f,-27,-51,73,3);rect(f,-72,-39,-42,-9)
    f.SetValue('QM33120WEVB + JL359'); f.SetReference('M2');f.SetFPIDAsString('Anchor:QM33120WEVB_Arduino');p.PCB_IO_MGR.FindPlugin(p.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(PRETTY),f)
    (PROJECT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Anchor")(type "KiCad")(uri "${KIPRJMOD}/Anchor.pretty")(options "")(descr "R4 top-side carrier sockets")))')
    for a in parts:
        if not a['fp'].startswith('Anchor:'):
            lib,name=a['fp'].split(':');f=p.FootprintLoad(str(LIB/'footprints'/(lib+'.pretty')),name)
            a['fp']='Anchor:'+a['ref']+'_'+name;f.SetFPIDAsString(a['fp'])
            p.PCB_IO_MGR.FindPlugin(p.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(PRETTY),f)

def schematic():
    from draw_anchor import render
    render(parts,uid,NAME,PROJECT)
    (PROJECT/'sym-lib-table').write_text('(sym_lib_table\n (version 7)\n (lib (name "Anchor") (type "KiCad") (uri "${KIPRJMOD}/Anchor.kicad_sym") (options "") (descr "Anchor module pin map"))\n)\n')
    (PROJECT/(NAME+'.kicad_pro')).write_text(json.dumps({'board':{'design_settings':{'rules':{'min_clearance':.2,'min_track_width':.2,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_hole_clearance':.25,'min_copper_edge_clearance':.4}}}},indent=2))
    pro=PROJECT/(NAME+'.kicad_pro')
    settings=json.loads(pro.read_text())
    settings['erc']={'rule_severities':{k:'warning' for k in ('single_global_label','four_way_junction','simulation_model_issue','footprint_filter')}}
    settings['board']['design_settings']['rule_severities']={k:'warning' for k in ('missing_courtyard','track_not_centered_on_via','tuning_profile_track_geometries','footprint_filters_mismatch','footprint_type_mismatch')}
    pro.write_text(json.dumps(settings,indent=2))
    subprocess.run([str(CLI),'sch','export','netlist','--format','kicadxml','-o',str(ROOT/'reports/netlist.xml'),str(PROJECT/(NAME+'.kicad_sch'))],check=True)

def board():
    b=p.BOARD();b.SetCopperLayerCount(2)
    netmap={};nodes={}
    for n in ET.parse(ROOT/'reports/netlist.xml').findall('nets/net'):
        ni=p.NETINFO_ITEM(b,n.attrib['name']);b.Add(ni);netmap[n.attrib['name']]=ni
        for c in n.findall('node'):nodes[(c.attrib['ref'],c.attrib['pin'])]=(ni,c)
    fparts={};pads=[]
    for a in parts:
        lib,name=a['fp'].split(':');f=p.FootprintLoad(str(PRETTY if lib=='Anchor' else LIB/'footprints'/(lib+'.pretty')),name)
        if not f:raise Exception(a['fp'])
        f.SetReference(a['ref']);f.SetValue(a['value']);f.SetFPIDAsString(a['fp']);f.SetPath(p.KIID_PATH('/'+uid('root')+'/'+uid(a['ref'])));f.SetPosition(xy(*a['pos']))
        f.SetAttributes(f.GetAttributes() & ~p.FP_EXCLUDE_FROM_BOM)
        if a['ref'] in ['M1','M2']:
            model_file=a['ref']+'-concept.step'
            shutil.copyfile(ROOT/'Assembly'/model_file,PROJECT/model_file)
            model=p.FP_3DMODEL();model.m_Filename='${KIPRJMOD}/'+model_file;f.Add3DModel(model)
        if a['ref'] in ('M2','R5'):f.SetOrientationDegrees(180)
        if a['ref'] in ('M1','R1','R3'):f.SetOrientationDegrees(90)
        f.Reference().SetVisible(False);f.Value().SetVisible(False)
        for field,value in [('Manufacturer',a['manufacturer']),('MPN',a['mpn']),('Datasheet',a['datasheet'])]:
            f.SetField(field,value);f.GetField(field).SetVisible(False)
        for t in f.Pads():
            if (a['ref'],t.GetNumber()) in nodes:
                ni,c=nodes[(a['ref'],t.GetNumber())];t.SetNet(ni);t.SetPinType(c.attrib['pintype']);t.SetPinFunction(c.get('pinfunction',''))
            pos=t.GetPosition();size=t.GetSize();net=t.GetNetname()
            if a["ref"] in ("R1","R3"):size=p.VECTOR2I(size.y,size.x)
            pads.append(dict(ref=a['ref'],pin=t.GetNumber(),x=p.ToMM(pos.x),y=p.ToMM(pos.y),w=p.ToMM(size.x),h=p.ToMM(size.y),net=net if net and not net.startswith('unconnected-') else None,th=t.GetAttribute()!=p.PAD_ATTRIB_SMD))
        b.Add(f);fparts[a['ref']]=f
        # Freeze the actual installed footprint in a project-local library.
        savedpos=f.GetPosition();angle=f.GetOrientationDegrees();f.SetPosition(xy(0,0));f.SetOrientationDegrees(0)
        p.PCB_IO_MGR.FindPlugin(p.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(PRETTY),f)
        f.SetOrientationDegrees(angle);f.SetPosition(savedpos)
    for a,c in [((0,0),(126,0)),((126,0),(126,112)),((126,112),(0,112)),((0,112),(0,0))]:
        s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(xy(*a));s.SetEnd(xy(*c));s.SetLayer(p.Edge_Cuts);s.SetWidth(p.FromMM(.05));b.Add(s)
    def text(t,x,y,size=1,layer=p.F_SilkS):
        a=p.PCB_TEXT(b);a.SetText(t);a.SetPosition(xy(x,y));a.SetTextSize(xy(size,size));a.SetTextThickness(p.FromMM(.15));a.SetLayer(layer);a.SetMirrored(layer==p.B_SilkS);b.Add(a)
    for t,x,y in [('R4   /   UWB   +   PoE',32,5),('M2   /   POWER',66,5),('JL359  ->',111,66),
                   ('DIGITAL     D0  to  SCL',51,56),('1',94,11.74),('D8',77,56),
                   ('M1    /    EXT2',57,75),('EXT1',48,105),('RJ45  ->',113,94),('USB',91,109),
                   ('MCU',9,26),('UWB',9,45),('3V3',9,61),('ESP32-POE-ISO',57,109),
                   ('SCK',77.5,71.3),('MOSI',82,71.3),('GND',91.9,72),('IRQ',66,70),
                   ('MISO',78,67),('RESET',58,65)]:text(t,x,y)
    for a in parts:
        if a['ref'].startswith(('R','C','D','TP')):
            x,y=a['pos']
            if a['ref']=='R1':x-=2.1
            if a['ref']=='R3':x+=2.3
            text(a['ref'],x,y-2)
    for i,lbl in enumerate(['GND','3V3','5V','IRQ','MISO','RST','WAKE']):
        x,y=next(u['pos'] for u in parts if u['ref']=='TP'+str(i+1))
        text(lbl,x,y+2.7,1,p.B_SilkS)
    text('R4   /   SIGNAL TEST ONLY',61,47,1.1,p.B_SilkS)
    (DESIGN/'pads.json').write_text(json.dumps(pads,indent=2))
    import router
    cache=DESIGN/'routes.json'
    result=router.route(pads,DESIGN)
    cache.write_text(json.dumps(result,indent=2))
    for n,l,w,x1,y1,x2,y2 in result['tracks']:
        t=p.PCB_TRACK(b);t.SetStart(xy(x1,y1));t.SetEnd(xy(x2,y2));t.SetWidth(p.FromMM(w));t.SetLayer(p.F_Cu if l=='F' else p.B_Cu);t.SetNet(netmap[n]);b.Add(t)
    for n,x,y in result['vias']:
        v=p.PCB_VIA(b);v.SetPosition(xy(x,y));v.SetWidth(p.FromMM(.6));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(netmap[n]);b.Add(v)
    for net,layer in [('/GND',p.F_Cu),('/GND',p.B_Cu)]:
        if net not in netmap:continue
        z=p.ZONE(b);z.SetLayer(layer);z.SetNet(netmap[net]);z.SetLocalClearance(p.FromMM(.21 if layer==p.B_Cu else .25));z.SetPadConnection(p.ZONE_CONNECTION_THERMAL);z.SetThermalReliefGap(p.FromMM(.21 if layer==p.B_Cu else .25));z.SetThermalReliefSpokeWidth(p.FromMM(.35));z.SetMinThickness(p.FromMM(.2));poly=z.Outline();poly.NewOutline()
        for x,y in [(1,1),(102,1),(102,73),(85,73),(85,111),(39,111),(39,73),(1,73)]:poly.Append(int(p.FromMM(x)),int(p.FromMM(y)))
        b.Add(z)
    # Clearance reservations on both carrier copper layers within the outline.
    for name,x0,x1,y0,y1 in [('ESP antenna',8,38.9,73.1,112),('PoE underside',85.1,126,73.1,112),('UWB clearance',102.1,126,8,73.1)]:
        z=p.ZONE(b);z.SetIsRuleArea(True);z.SetZoneName(name)
        layers=p.LSET()
        for layer in [p.F_Cu,p.B_Cu]:layers.AddLayer(layer)
        z.SetLayerSet(layers);z.SetDoNotAllowVias(True);z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowPads(True);z.SetDoNotAllowZoneFills(True);z.SetDoNotAllowFootprints(False)
        poly=z.Outline();poly.NewOutline()
        outline=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)] if name!='PoE underside' else [(x0,y0),(126,y0),(126,106),(120,106),(120,112),(x0,112)]
        for x,y in outline:poly.Append(int(p.FromMM(x)),int(p.FromMM(y)))
        b.Add(z)
    # Normalize through-hole mask openings in both storage forms before filling.
    target=PROJECT/(NAME+'.kicad_pcb')
    p.SaveBoard(str(target),b)
    pat=re.compile(r'(\(pad\s+"[^"]*"\s+thru_hole\b[\s\S]*?\(layers )"\*\.Cu"(\))')
    for file in [target,*PRETTY.glob('*.kicad_mod')]:
        body=file.read_text(encoding='utf-8')
        body=pat.sub(r'\1"*.Cu" "*.Mask"\2',body)
        assert body.count(' thru_hole ')==body.count('(layers "*.Cu" "*.Mask")'),file
        file.write_text(body,encoding='utf-8')
    # The CLI preserves mask layers on serialization. Never round-trip the corrected board through SWIG SaveBoard.
    subprocess.run([str(CLI),'pcb','drc','--refill-zones','--save-board','--all-track-errors','--schematic-parity','--exit-code-violations','-o',str(ROOT/'reports/build-drc.txt'),str(target)],check=True)
    with (ROOT/'BOM.csv').open('w',newline='') as out:
        wr=csv.writer(out);wr.writerow(['Reference','Value','Manufacturer','MPN','Footprint','Assembly note'])
        for a in parts:wr.writerow([a['ref'],a['value'],a['manufacturer'],a['mpn'],a['fp'],'Purchased complete module on sockets' if a['ref'].startswith('M') else ''])
    print('Board saved',len(result['tracks']),'tracks',len(result['vias']),'vias')

if __name__=='__main__':
    footprints();schematic();board()

