import pcbnew, csv, json, hashlib, math
from pathlib import Path
from collections import Counter,OrderedDict
root=Path(__file__).parent
src=Path(__file__).resolve().parents[2]/'UWB-Anchor-R3'
board=pcbnew.LoadBoard(str(root/'source/KiCad/PoE-AoA-Anchor-R3.kicad_pcb'))
mm=pcbnew.ToMM
fps={f.GetReference():f for f in board.GetFootprints()}
records={}
for ref,f in fps.items():
    records[ref]={'ref':ref,'value':f.GetValue(),'x':mm(f.GetPosition().x),'y':mm(f.GetPosition().y),'angle':f.GetOrientationDegrees(),'side':board.GetLayerName(f.GetLayer()),'pads':[{'pad':p.GetNumber(),'x':mm(p.GetPosition().x),'y':mm(p.GetPosition().y),'drill':mm(p.GetDrillSize().x),'type':p.GetAttribute(),'net':p.GetNetname()} for p in f.Pads()]}
groups=[('M1_EXT1','M1',1,10,'SSQ-110-01-G-S'),('M1_EXT2','M1',11,20,'SSQ-110-01-G-S'),('M2_POWER','M2',1,8,'SSQ-108-01-G-S'),('M2_ANALOG','M2',9,14,'SSQ-106-01-G-S'),('M2_DIGLO','M2',15,22,'SSQ-108-01-G-S'),('M2_DIGH','M2',23,32,'SSQ-110-01-G-S')]
socket=[]
pin_rows=[]
for alias,ref,start,end,mpn in groups:
    pads=sorted([p for p in records[ref]['pads'] if start<=int(p['pad'])<=end],key=lambda p:int(p['pad']))
    assert len(pads)==end-start+1
    for a,b in zip(pads,pads[1:]): assert abs(math.hypot(a['x']-b['x'],a['y']-b['y'])-2.54)<0.00001
    item={'ref':alias,'cad_ref':ref,'start':start,'end':end,'mpn':mpn,'x':sum(p['x'] for p in pads)/len(pads),'y':sum(p['y'] for p in pads)/len(pads),'angle':0 if pads[-1]['x']>pads[0]['x'] else 180,'pads':pads}
    socket.append(item)
    for i,p in enumerate(pads,1): pin_rows.append([alias,i,ref,p['pad'],round(p['x'],6),round(-p['y'],6),p['net']])
assert sum(len(s['pads']) for s in socket)==52
def writecsv(path,header,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
writecsv(root/'assembly/anchor_pins.csv',['Socket alias','Socket contact sequence','CAD reference','CAD pad','X mm','Y mm','Net'],pin_rows)
tht=[]
for s in socket: tht.append([s['ref'],s['mpn'],round(s['x'],6),round(-s['y'],6),s['angle'],'top',f"{s['cad_ref']} pads {s['start']}-{s['end']}"])
for ref in ['SW1','SW2']:
    p=records[ref]['pads'];tht.append([ref,'B3F-1000',sum(x['x'] for x in p)/4,-sum(x['y'] for x in p)/4,records[ref]['angle'],'top','CAD footprint origin is pad 1; this file uses body/pad centroid'])
writecsv(root/'assembly/anchor_tht.csv',['Ref','MPN','PosX mm','PosY mm','Rotation deg','Side','CAD mapping'],tht)
bom=list(csv.DictReader((src/'BOM.csv').open(encoding='utf-8-sig')))
combined=OrderedDict()
for r in bom:
    if r['Reference'][0] not in 'RCD' and not r['Reference'].startswith('SW'): continue
    key=r['MPN'];v=combined.setdefault(key,{'manufacturer':r['Manufacturer'],'mpn':key,'description':r['Value'],'package':'THT 6x6 mm tactile switch' if r['Reference'].startswith('SW') else '0805 (2012 metric)','type':'Through hole' if r['Reference'].startswith('SW') else 'Surface mount','refs':[],'notes':'D1 cathode = pad 1 = GND' if r['Reference']=='D1' else ''});v['refs'].append(r['Reference'])
for s in socket:
    v=combined.setdefault(s['mpn'],{'manufacturer':'Samtec','mpn':s['mpn'],'description':f"1x{len(s['pads'])} female socket, 2.54 mm pitch, 2.64 mm short solder tail",'package':f"1x{len(s['pads'])}, straight THT",'type':'Through hole','refs':[],'notes':'Aliases identify subsets of M1/M2 CAD pads; see anchor_map.pdf and anchor_pins.csv. Fit female sockets only.'});v['refs'].append(s['ref'])
header=['Line','Quantity per PCB','Reference designators','Manufacturer','Manufacturer part number','Description','Package','Type','Side','Assembly note']
combined['B3F-1000']['description']='Tactile switch, MCU and radio reset'
rows=[[i,len(v['refs']),', '.join(v['refs']),v['manufacturer'],v['mpn'],v['description'],v['package'],v['type'],'Top',v['notes']] for i,v in enumerate(combined.values(),1)]
writecsv(root/'assembly/anchor_bom.csv',header,rows)
(root/'checks/bom.json').write_text(json.dumps({'header':header,'rows':rows},indent=2))
manifest=json.loads((src/'reports/PE/manifest.json').read_text())
sourcechecks={name:hashlib.sha256((src/'KiCad'/name).read_bytes()).hexdigest()==h for name,h in manifest['source_sha256'].items()}
assert all(sourcechecks.values()),sourcechecks
tracks=list(board.GetTracks());vias=[t for t in tracks if isinstance(t,pcbnew.PCB_VIA)];traces=[t for t in tracks if not isinstance(t,pcbnew.PCB_VIA)]
report={'source_manifest_matches':sourcechecks,'source_board_sha256':hashlib.sha256((src/'KiCad/PoE-AoA-Anchor-R3.kicad_pcb').read_bytes()).hexdigest(),'export_board_sha256':hashlib.sha256((root/'source/KiCad/PoE-AoA-Anchor-R3.kicad_pcb').read_bytes()).hexdigest(),'dimensions_mm':[126,112],'copper_layers':board.GetCopperLayerCount(),'thickness_mm':mm(board.GetDesignSettings().GetBoardThickness()),'min_actual_track_mm':min(mm(t.GetWidth()) for t in traces),'via_drills_mm':dict(Counter(str(mm(v.GetDrillValue())) for v in vias)),'footprint_pad_drills_mm':dict(Counter(str(p['drill']) for r in records.values() for p in r['pads'] if p['drill'])),'cad_refs':len(records),'SMT_parts':13,'SMT_pads':26,'THT_fitted_parts':8,'THT_fitted_solder_joints':60,'test_plated_holes_unfitted':7,'NPTH_mounting_holes':4,'vias':len(vias),'traces':len(traces),'populated_parts_per_pcb':sum(len(v['refs']) for v in combined.values()),'unique_MPNs':len(combined),'quote_quantity_pcbs':5,'assembly_side':'Top only','records':records,'sockets':socket}
assert report['populated_parts_per_pcb']==21 and report['unique_MPNs']==11
(root/'checks/audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k not in ['records','sockets','source_manifest_matches']},indent=2))
