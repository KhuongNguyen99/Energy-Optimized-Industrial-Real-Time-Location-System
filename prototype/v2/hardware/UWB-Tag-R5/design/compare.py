"""KiCad 10 Python. Compare saved native sources to R4, or to a second R5 regeneration."""
from pathlib import Path
from collections import Counter
import math, csv, json, hashlib, sys
import pcbnew as k
root=Path(__file__).resolve().parents[1]
old=root.parent/'UWB-Tag-R4'
peer=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else old
baseline=peer==old
def xy(v): return (v.x,v.y)
def b(p): return k.LoadBoard(str(p/'KiCad/Tag.kicad_pcb'))
x,y=b(peer),b(root)
def routes(board):
    a=[]
    for t in board.GetTracks():
        net=t.GetNetname().lstrip('/')
        if isinstance(t,k.PCB_VIA):
            a.append(('via',net,*xy(t.GetPosition()),t.GetWidth(k.F_Cu),t.GetDrillValue(),t.TopLayer(),t.BottomLayer()))
        else:
            a.append(('track',net,t.GetLayer(),t.GetWidth(),*sorted([xy(t.GetStart()),xy(t.GetEnd())])))
    return Counter(a)
def mm(t): return round(t*1e6)
def pv(x,y): return (mm(x+100),mm(y+70))
u=routes(x); v=routes(y)
new=Counter([('via','GND',*pv(a,b),450000,200000,k.F_Cu,k.B_Cu) for a,b in [(8.05,12.4),(8.5,15)]])
for w,p,q in [(0.5,(8.5,13.65),(8.5,12.85)),(0.5,(8.5,12.85),(8.05,12.4)),(.55,(8.5,13.65),(8.5,15))]:
    new.update([('track','GND',k.B_Cu,mm(w),*sorted([pv(*p),pv(*q)]))])
assert u+(new if baseline else Counter())==v, (u-v,v-u)
def edges(board):
    return sorted((xy(d.GetStart()), xy(d.GetEnd()), xy(d.GetArcMid()) if d.GetShape()==k.SHAPE_T_ARC else (),d.GetWidth()) for d in board.GetDrawings() if d.GetLayer()==k.Edge_Cuts)
def placement(board):
    return {f.GetReference():(f.GetValue(),xy(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer(),f.GetFieldText('Part')) for f in board.GetFootprints()}
def land_pattern(board):
    return Counter((f.GetReference(),p.GetNumber(),p.GetNetname(),xy(p.GetPosition()),xy(p.GetSize()),p.GetOrientationDegrees(),p.GetShape(),p.GetAttribute(),p.GetLayerSet().FmtHex(),xy(p.GetDrillSize()),p.GetRoundRectRadiusRatio()) for f in board.GetFootprints() for p in f.Pads())
assert edges(x)==edges(y) and len(edges(x))==8
assert x.GetDesignSettings().GetBoardThickness()==y.GetDesignSettings().GetBoardThickness()==1000000
assert x.GetCopperLayerCount()==y.GetCopperLayerCount()==4
assert placement(x)==placement(y) and len(placement(y))==44
lx,ly=land_pattern(x),land_pattern(y)
assert not ly-lx and sum((lx-ly).values())==(3 if baseline else 0)
assert all(i[:2]==('U2','9') for i in lx-ly)
ep=[p for f in y.GetFootprints() if f.GetReference()=='U2' for p in f.Pads() if p.GetNumber()=='9']
assert len(ep)==1 and ep[0].GetNetname()=='/GND' and ep[0].GetDrillSize().x==0
assert xy(ep[0].GetSize())==(900000,1600000)
assert (root/'review/System-parts.csv').read_bytes()==(peer/'review/System-parts.csv').read_bytes()
def bom(p):
    return {r.pop('Ref'):r for r in csv.DictReader((p/'review/PCB-parts.csv').open(encoding='utf-8-sig'))}
before,after=bom(peer),bom(root)
if baseline:
    assert before['U2']['Footprint'].endswith('_ThermalVias')
    before['U2']['Footprint']=before['U2']['Footprint'].replace('_ThermalVias','_SolidPad')
assert before==after and len(after)==44
assert all((root/'RT1-flex'/f).read_bytes()==(peer/'RT1-flex'/f).read_bytes() for f in json.loads((root/'checks/PE-flex/manifest.json').read_text())['source_sha256'])
def sha(q):return hashlib.sha256(q.read_bytes()).hexdigest()
r=dict(source='R4' if baseline else 'R5 regeneration',pass_checks=True,baseline_board_sha256=sha(peer/'KiCad/Tag.kicad_pcb'),R5_board_sha256=sha(root/'KiCad/Tag.kicad_pcb'),unchanged_edges=8,unchanged_placements=44,unchanged_BOM_except_U2_land_name=True,unchanged_flex=True,old_route_entries=sum(u.values()),extra_ground_entries=sum((v-u).values()),retained_pad_primitives=sum(ly.values()),removed_U2_pad_primitives=sum((lx-ly).values()))
if not baseline:
    for f in ['KiCad/Tag.kicad_sch','design/pads.json','review/PCB-parts.csv','checks/electrical.json']:
        assert sha(root/f)==sha(peer/f),f
    r['rebuild_identical_schematic_pads_BOM_and_budget']=True
out=root/'checks'/('R4-comparison.json' if baseline else 'rebuild.json')
out.write_text(json.dumps(r,indent=2));print(r)

