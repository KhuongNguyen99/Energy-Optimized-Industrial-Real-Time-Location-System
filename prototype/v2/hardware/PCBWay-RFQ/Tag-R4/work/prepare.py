import pcbnew, csv, json, hashlib, pathlib, collections, re
root=pathlib.Path(__file__).resolve().parents[1]
src=root.parents[1]/'UWB-Tag-R4'
b=pcbnew.LoadBoard(str(root/'work/KiCad/Tag.kicad_pcb'))
manifest=json.loads((src/'checks/PE-final/manifest.json').read_text())
for f,h in manifest['source_sha256'].items():
 assert hashlib.sha256((src/'KiCad'/f).read_bytes()).hexdigest()==h, f
rows=list(csv.DictReader((src/'review/PCB-parts.csv').open(encoding='utf-8-sig')))
fps={f.GetReference():f for f in b.GetFootprints()}
assert len(rows)==len(fps)==44
groups={}; assembled=[]; excluded=[]; smd=collections.Counter(); holes=[]
for row in rows:
 ref=row['Ref']; f=fps[ref]
 assert f.GetValue()==row['Value'],ref
 assert abs(pcbnew.ToMM(f.GetPosition().x)-100-float(row['X mm']))<1e-5,ref
 assert abs(pcbnew.ToMM(f.GetPosition().y)-70-float(row['Y mm']))<1e-5,ref
 assert ('B' if f.IsFlipped() else 'F')==row['Side'],ref
 for p in f.Pads():
  if p.GetDrillSize().x: holes.append([ref,p.GetNumber(),pcbnew.ToMM(p.GetDrillSize().x)])
 if ref.startswith('J'):
  excluded.append([ref,0,row['Value'],row['Footprint'],'N/A','N/A','YES - no fitted part','Bare PCB lands / pogo targets only. No connector or external wiring included.'])
  continue
 assembled.append(ref)
 for p in f.Pads():
  if p.GetAttribute()==pcbnew.PAD_ATTRIB_SMD: smd[ref]+=1
 spec=row['Part or specification']; mpn='TBD - supplier proposal'; mfr='TBD'; note=spec
 if ref[0]=='U':
  mpn=spec;mfr='Qorvo' if ref=='U1' else ('STMicroelectronics' if ref in ['U4','U5'] else 'Texas Instruments')
 elif ref.startswith('D'): mpn=spec;mfr='Lite-On'
 elif ref=='SW1': mpn=spec;mfr='Omron'
 elif ref in ['C2','C5','C6']: mpn=spec.split()[0];mfr='TDK'
 elif ref=='R1': mpn=spec.split()[0];mfr='Vishay'
 else: note+='; manufacturer and exact MPN require customer approval before purchase/build.'
 if ref=='C13': note+='; fit 33 pF for quotation, final tuning value not released.'
 if ref=='U2': note+='; exposed pad plus 2 thermal holes; filled, capped, flat via-in-pad required.'
 if ref=='U1': note+='; module overhang requires dielectric support and panel/reflow review.'
 key=(row['Value'],row['Footprint'],mfr,mpn,note)
 groups.setdefault(key,[]).append(ref)
bom=[]
for (val,fp,mfr,mpn,note),refs in groups.items():bom.append([', '.join(refs),len(refs),val,fp,mfr,mpn,'NO',note])
headers=['Designators','Quantity per PCB','Value','Package / footprint','Manufacturer','Manufacturer part number','DNP','Notes']
(root/'work/bom.json').write_text(json.dumps({'headers':headers,'rows':bom,'excluded':excluded},indent=2))
with (root/'Tag-BOM.csv').open('w',newline='',encoding='utf-8') as ff:
 w=csv.writer(ff);w.writerow(headers);w.writerows(bom)
pos=list(csv.DictReader((root/'work/Tag-raw-pos.csv').open()))
assert set(assembled)<=set(x['Ref'] for x in pos)
with (root/'Tag-CPL.csv').open('w',newline='') as ff:
 w=csv.writer(ff);w.writerow(['Designator','Mid X (mm)','Mid Y (mm)','Rotation (deg)','Layer','Value','Package'])
 for p in pos:
  if p['Ref'] in assembled:w.writerow([p['Ref'],p['PosX'],p['PosY'],p['Rot'],'Bottom' if p['Side']=='bottom' else 'Top',p['Val'],p['Package']])
tracks=list(b.GetTracks()); vias=[t for t in tracks if isinstance(t,pcbnew.PCB_VIA)]
bb=b.GetBoardEdgesBoundingBox()
stats={'revision':'R4','quantity':10,'layers':b.GetCopperLayerCount(),'size_mm':[round(pcbnew.ToMM(bb.GetWidth()),3),round(pcbnew.ToMM(bb.GetHeight()),3)],'thickness_mm':pcbnew.ToMM(b.GetDesignSettings().GetBoardThickness()),'components':len(assembled),'unique_bom_lines':len(bom),'top_components':sum(not fps[r].IsFlipped() for r in assembled),'bottom_components':sum(fps[r].IsFlipped() for r in assembled),'smt_pad_objects':sum(smd.values()),'smt_pads_per_part':dict(smd),'through_hole_component_placements':0,'bga':0,'qfn_wson':1,'lga':1,'route_vias':len(vias),'pad_drills':holes,'min_track_mm':min(pcbnew.ToMM(t.GetWidth()) for t in tracks if not isinstance(t,pcbnew.PCB_VIA)),'min_drill_mm':min(pcbnew.ToMM(t.GetDrillValue()) for t in vias),'source_hashes_verified':len(manifest['source_sha256']),'unresolved_mpn_lines':sum(x[5].startswith('TBD') for x in bom)}
(root/'work/stats.json').write_text(json.dumps(stats,indent=2));print(json.dumps(stats,indent=2))
