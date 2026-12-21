"""Check the two saved KiCad projects together with the KiCad 10 Python interpreter."""
from pathlib import Path
import hashlib, json, csv
import pcbnew as pcb

root=Path(__file__).resolve().parents[1]
out=root/'checks'
def check(project, name, results):
    project=root/project
    reports=out/results
    m=json.loads((reports/'manifest.json').read_text())
    assert m['status']=='pass' and not m['ignored_board_rules'] and not m['ignored_schematic_rules']
    for home,files in ((project,m['source_sha256']),(reports,m['sha256'])):
        for rel,expected in files.items():
            assert hashlib.sha256((home/rel).read_bytes()).hexdigest()==expected,rel
    for report in ('erc','drc'):
        r=json.loads((reports/(report+'.json')).read_text())
        assert r['ignored_checks']==[]
        assert all(v==0 for v in m['checks'][report].values())
    b=pcb.LoadBoard(str(project/(name+'.kicad_pcb')))
    return b,{f.GetReference():f for f in b.GetFootprints()}

main,parts=check('KiCad','Tag','PE-final')
flex,sense=check('RT1-flex','RT1-flex','PE-flex')
assert set(sense)=={'RT1','J1'}
expected={'1':'TS','2':'GND'}
for f in (parts['J3'],sense['J1'],sense['RT1']):
    assert {p.GetNumber():p.GetNetname().lstrip('/') for p in f.Pads()}==expected
assert sense['RT1'].GetFieldText('MPN')=='B57371V2103H060'
assert all(p.IsOnLayer(pcb.F_Paste)==(f.GetReference()=='RT1') and p.IsOnLayer(pcb.F_Cu) and not p.IsOnLayer(pcb.B_Cu) for f in sense.values() for p in f.Pads())
assert len(flex.GetTracks())>0 and all(t.GetLayer()==pcb.F_Cu and not isinstance(t,pcb.PCB_VIA) for t in flex.GetTracks())
assert not flex.Zones()
edge=[x for x in flex.GetDrawings() if x.GetLayer()==pcb.Edge_Cuts]
assert len(edge)==4
points=[pt for line in edge for pt in (line.GetStart(),line.GetEnd())]
def span(vals):
    return (max(vals)-min(vals))/1e6
dims=[span([p.x for p in points]),span([p.y for p in points]),flex.GetDesignSettings().GetBoardThickness()/1e6]
assert dims==[4.0,3.4,.15],dims
with (root/'review/System-parts.csv').open(encoding='utf-8-sig') as stream:
    spec={row['Reference']:row['Candidate'] for row in csv.DictReader(stream)}
assert 'B57371V2103H060' in spec['RT1'] and 'RT1-flex' in spec['FLEX1']
print('Both native source and report hashes match. No ignored checks. J3 to J1 to RT1', expected, 'Flex mm',dims)


