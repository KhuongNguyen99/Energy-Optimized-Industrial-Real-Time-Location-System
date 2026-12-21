from pathlib import Path
import pcbnew,csv,json,hashlib,zipfile,re
root=Path(__file__).parent
source_text=(Path(__file__).resolve().parents[2]/'UWB-Anchor-R3/KiCad/PoE-AoA-Anchor-R3.kicad_pcb').read_text()
rfq_text=(root/'source/KiCad/PoE-AoA-Anchor-R3.kicad_pcb').read_text()
expected_text,change_count=re.subn(r'(\(pad\s+"[^"]*"\s+thru_hole\b[\s\S]*?\(layers )"\*\.Cu"(\))',r'\1"*.Cu" "*.Mask"\2',source_text)
assert change_count==67 and expected_text==rfq_text,'Native board changed beyond the 67 mask-layer additions'
b=pcbnew.LoadBoard(str(root/'source/KiCad/PoE-AoA-Anchor-R3.kicad_pcb'))
mask_count=0
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH:
            assert p.IsOnLayer(pcbnew.F_Mask) and p.IsOnLayer(pcbnew.B_Mask)
            mask_count+=1
assert mask_count==67
old=json.loads((root/'checks/original_audit.json').read_text())
new=json.loads((root/'checks/audit.json').read_text())
assert old['records']==new['records'],'Pad geometry, nets or placements changed'
assert old['sockets']==new['sockets']
assert new['quote_quantity_pcbs']==5
for name in ['drc','erc']:
    r=json.loads((root/f'checks/{name}.json').read_text())
    assert not r.get('violations') and not r.get('unconnected_items') and not r.get('schematic_parity')
def readcsv(file):
    return list(csv.DictReader((root/'assembly'/file).open(encoding='utf-8-sig')))
smt=readcsv('anchor_smt.csv');tht=readcsv('anchor_tht.csv');pins=readcsv('anchor_pins.csv');bom=readcsv('anchor_bom.csv')
assert len(smt)==13 and len(tht)==8 and len(pins)==52 and len(bom)==11
assert sum(int(r['Quantity per PCB']) for r in bom)==21
allrefs={ref.strip() for r in bom for ref in r['Reference designators'].split(',')}
assert allrefs=={r['Ref'] for r in smt+tht}
for r in smt:
    record=new['records'][r['Ref']]
    assert abs(float(r['PosX'])-record['x'])<1e-6 and abs(float(r['PosY'])+record['y'])<1e-6
    assert float(r['Rot'])==record['angle'] and r['Side']=='top'
assert len({(r['CAD reference'],r['CAD pad']) for r in pins})==52
gfiles=sorted(p for p in (root/'fab').iterdir() if p.suffix!='.gbrjob')
assert len(gfiles)==12
for p in gfiles:
    t=p.read_text()
    assert t.strip().endswith('M30') if p.suffix=='.drl' else t.strip().endswith('M02*')
fm=(root/'fab/PoE-AoA-Anchor-R3-F_Mask.gts').read_text()
bm=(root/'fab/PoE-AoA-Anchor-R3-B_Mask.gbs').read_text()
assert len(re.findall(r'D03\*',fm))==93
assert len(re.findall(r'D03\*',bm))==67
paste=(root/'fab/PoE-AoA-Anchor-R3-F_Paste.gtp').read_text()
assert len(re.findall(r'D03\*',paste))==26
report={'status':'PASS','quote_boards':5,'assembly_boards':5,'fitted_parts_per_board':21,'unique_MPNs':11,'SMT_centroids':13,'THT_centroids':8,'socket_pad_mappings':52,'mask_PTH_openings_added_each_side':67,'mask_front_flashes':93,'mask_back_flashes':67,'paste_flashes':26,'native_DRC_ERC_clean':True,'original_source_hashes_still_match':all(new['source_manifest_matches'].values()),'unchanged_pad_geometry_nets_and_placements':True,'source_sha256':new['source_board_sha256'],'RFQ_copy_sha256':new['export_board_sha256'],'gerber_job_omitted':'Automatic job reports stroke-inclusive dimensions and unspecified Finish=None; RFQ notes govern quote assumptions.'}
(root/'checks/package_check.json').write_text(json.dumps(report,indent=2))
fab_note='RFQ ONLY - 5 PCBs. No fabrication release.\n126 x 112 mm board outline centreline, 4 layers, nominal 1.6 mm.\nQuote assumptions: FR-4 TG150, 1 oz outer and inner copper, lead-free HASL, green mask, white silk.\nLayers: F.Cu / In1.Cu / In2.Cu / B.Cu. Both inner planes GND.\nMin track 0.25 mm, design clearance 0.20 mm, min drill 0.30 mm.\nPTH drills: 20 x 0.30 mm; 59 x 1.00 mm; 8 x 1.10 mm. NPTH: 4 x 3.20 mm.\nRFQ copy corrects missing top/bottom mask openings on 67 THT pads. Copper and drills unchanged.\nPhysical module/socket fit check remains required before fabrication release.\n'
(root/'fab_rfq.txt').write_text(fab_note)
assemblyfiles=['anchor_bom.xlsx','anchor_bom.csv','anchor_smt.csv','anchor_tht.csv','anchor_pins.csv','anchor_map.pdf','anchor_rfq.txt']
for file in assemblyfiles:assert (root/'assembly'/file).is_file()
with zipfile.ZipFile(root/'anchor_fab.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in gfiles:z.write(p,p.name)
    z.write(root/'fab_rfq.txt','RFQ_ONLY.txt')
with zipfile.ZipFile(root/'anchor_asm.zip','w',zipfile.ZIP_DEFLATED) as z:
    for file in assemblyfiles:z.write(root/'assembly'/file,file)
    for p in gfiles:z.write(p,'gerbers/'+p.name)
    z.write(root/'fab_rfq.txt','gerbers/RFQ_ONLY.txt')
for filename in ['anchor_fab.zip','anchor_asm.zip']:
    with zipfile.ZipFile(root/filename) as z:
        assert z.testzip() is None
        assert not any('inspect' in n or '.bak' in n or 'node_modules' in n for n in z.namelist())
        report[filename]={'bytes':(root/filename).stat().st_size,'sha256':hashlib.sha256((root/filename).read_bytes()).hexdigest(),'files':z.namelist()}
(root/'checks/package_check.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
