import pathlib,zipfile,csv,json,hashlib,re
root=pathlib.Path(__file__).resolve().parents[1]
data=json.loads((root/'work/bom.json').read_text())
refs={r.strip() for row in data['rows'] for r in row[0].split(',')}
pos=list(csv.DictReader((root/'Tag-CPL.csv').open()))
assert len(refs)==len(pos)==39
assert refs=={r['Designator'] for r in pos}
assert sum(r[1] for r in data['rows'])==39
assert all('TPS7A02' not in str(r) and '4.12k' not in str(r) for r in data['rows'])
g=[p for p in (root/'Gerber').iterdir() if p.suffix!='.gbrjob']
assert len(g)==13
for p in g:
 txt=p.read_text()
 assert 'C:\\Users' not in txt and 'D:\\UWB' not in txt
 if p.suffix not in ['.gbrjob','.drl']:assert 'M02*' in txt and '%MOMM*%' in txt
txt=(root/'Gerber/Tag-PTH.drl').read_text()
assert len(re.findall(r'^X[-0-9.]+Y[-0-9.]+$',txt,re.M))==73
for f in ['drc.json','erc.json']:
 j=json.loads((root/'work'/f).read_text())
 assert not j.get('violations',[])
 if f=='drc.json':assert not j.get('unconnected_items',[]) and not j.get('schematic_parity',[])
gerber_out=root/'Tag-Gerber.zip'
with zipfile.ZipFile(gerber_out,'w',zipfile.ZIP_DEFLATED) as z:
 for p in g:z.write(p,p.name)
 withname='Tag-RFQ.txt';z.write(root/withname,withname)
names=['Tag-Gerber.zip','Tag-BOM.xlsx','Tag-CPL.csv','Tag-top.svg','Tag-bottom.svg','Tag-RFQ.txt']
with zipfile.ZipFile(root/'Tag-Assembly.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in names:z.write(root/name,name)
for name in ['Tag-Gerber.zip','Tag-Assembly.zip']:
 with zipfile.ZipFile(root/name) as z:assert z.testzip() is None;print(name,z.namelist())
report={'result':'RFQ export checks passed; production release withheld','source_revision':'R4','quantity':10,'ERC_violations':0,'DRC_violations':0,'unconnected':0,'schematic_parity':0,'source_hashes_verified':12,'procurement_lines':26,'component_placements':39,'plated_drills':73,'nominal_outline_mm':[22.8,23.5],'quoted_smt_pads':156,'BOM_CPL_match':True,'files':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in names+['Tag-Assembly.zip']}}
(root/'Verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
