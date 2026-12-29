"""Installed pair, in mm. Run with PE_PLUGIN set. See Design.md for assumptions."""
import json, os, sys
from pathlib import Path
from hashlib import sha256
import build123d as bd
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(os.environ["PE_PLUGIN"])/"scripts"))
import assembly_fit as pe

base=Path(__file__).resolve().parents[1]
source=base.parents[2]/'v1/CAD/component-review/inputs/qorvo/unofficial_Qorvo_DWM3001CDK_C2_v1.step'
out=base/'checks'
out.mkdir(exist_ok=True)
cad=base.parents[1]/'CAD/anchor-v2'
cad.mkdir(parents=True,exist_ok=True)

def save(name,report):
    (out/name).write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')

def box(name,xyz,dim,color):
    part=bd.Pos(*xyz)*bd.Box(*dim,align=(bd.Align.MIN,)*3)
    part.label=name
    part.color=bd.Color(color)
    return part

def verify(path):
    report=pe.inventory(path)
    save(path.stem+'.json',report)
    if report['issues']: raise ValueError(report['issues'])
    return report

# Qorvo community CAD, component side +Z. PCB upper left (0,0), Y extends down the page toward -Y.
raw=verify(source)
radio=bd.Pos(16.5982235186972,-31.658389416027,0)*bd.import_step(source)
radio.label="A1_CDK_community_model"
# X=56, Y=0 top left. Main PCB and metal jack outline from Waveshare drawing.
# Additional height/underside allowances and daughterboard are explicit estimates.
bridge=bd.Compound(label='A2_PoE_planning_envelope',children=[
    box('Main_board',(56,-63,0),(21,63,1.6),'royalblue'),
    box('Ethernet_jack',(58.45,-65.88,1.6),(16,22,14),'silver'),
    box('PoE_module_and_components',(56,-43.88,1.6),(21,43.88,24),'darkslategray'),
    box('Underside_solder_allowance',(56,-63,-4),(21,63,4),'grey'),
    box('USB_C_tip',(62.025,0,1.6),(8.95,2,3.6),'silver')])
for item,name in [(radio,'CDK'),(bridge,'Bridge')]:
    path=cad/(name+'.step')
    if not bd.export_step(item,path): raise ValueError(name)
    verify(path)
if not bd.export_step(bd.Compound(label='Anchor_V2',children=[radio,bridge]),cad/'Anchor-V2.step'):
    raise ValueError("STEP assembly failed")
verify(cad/'Anchor-V2.step')
summaries={}
for case,offset in [('nominal',0),('assembly_tolerance',-2),('deliberate_overlap',-14)]:
    settings=dict(min_mm=10,translate_mm=[offset,0,0])
    dest=out/case
    dest.mkdir(exist_ok=True)
    files=[cad/'CDK.step',cad/'Bridge.step']
    check=pe.inspect(*files,settings,dest if offset==-14 else None)
    check['sha256']={p.name:sha256(p.read_bytes()).hexdigest() for p in files}
    save(case+'/fit.json',check)
    summaries[case]=check['summary']
    print(case,check['summary'])
    if (offset==-14) != (check['summary']['status']=='fail'): raise ValueError(case)
assert abs(summaries['nominal']['measured_mm']-12.87)<0.02
assert summaries['deliberate_overlap']['overlap_count']>0
save('clearance.json',summaries)
