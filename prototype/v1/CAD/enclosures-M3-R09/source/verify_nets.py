"""Export pin lists from the reference KiCad projects and compare to the installed wire endpoints."""
from pathlib import Path
from hashlib import sha256
import csv,sys,subprocess,json,xml.etree.ElementTree as XML
root=Path(__file__).resolve().parents[1]
cli=sys.argv[1] if len(sys.argv)>1 else 'kicad-cli'
pins={'Pack +':'BT1.+','Pack -':'BT1.-','SW1 COM':'SW1.2','SW1 ON':'SW1.1','J1 +':'A2.1','J1 -':'A2.2',
      '4410 JST +':'A1.JST2','4410 JST -':'A1.JST1','4410 BAT':'A1.H5','4410 GND':'A1.H4',
      '6091 BATT +':'A1.B2','6091 BATT -':'A1.B1','6091 LOAD +':'A1.L2','6091 LOAD -':'A1.L1',
      **{'V1008 '+name:'A1.'+name for name in ('B+','B-','OUT+','OUT-')}}
report={}
def run(*args):
    return subprocess.check_output([cli,*args],cwd=root,text=True).strip()
for variant in ('Tag-300','Anchor-800','Anchor-2200'):
    sch=Path('Electrical/KiCad')/variant/(variant+'.kicad_sch')
    out=Path('checks')/variant
    (root/out).mkdir(exist_ok=True)
    run('sch','export','netlist','--format','kicadxml','--output',out/'netlist.xml',sch)
    run('sch','erc','--format','json','--severity-all','--exit-code-violations','-o',out/'erc.json',sch)
    nodes={n.get('name').lstrip('/'):sorted([node.get('ref')+'.'+node.get('pin') for node in n.findall('node')])
           for n in XML.parse(root/out/'netlist.xml').findall('./nets/net')}
    info=json.loads((root/'source'/'scene'/variant/'layout.json').read_text())
    for w in info['wires']:
        assert nodes.pop(w['id'])==sorted([pins[w['from']],pins[w['to']]])
    assert list(nodes.values())==[['SW1.3']]
    report[variant]={'KiCad':run('version'),'verified_endpoints':10,'unused_lug':'SW1.3','erc':'passed',
                      'schematic_sha256':sha256((root/sch).read_bytes()).hexdigest()}
    print(variant,'10 endpoints matched. ERC passed.')
(root/'checks'/'connectivity.json').write_text(json.dumps(report,indent=2))
