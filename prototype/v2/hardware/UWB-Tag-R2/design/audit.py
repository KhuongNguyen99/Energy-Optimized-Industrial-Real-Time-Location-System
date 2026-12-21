"""Verify the saved board, the independent R1 pin snapshot and the PE result with KiCad Python."""
import pcbnew as p
from pathlib import Path
import hashlib,math,json
from xml.etree import ElementTree as ET
S=Path(__file__).resolve().parent
K=S.parent/'KiCad'
C=S.parent/'checks'
m=json.loads((C/'PE-final/manifest.json').read_text())
assert m['status']=='pass' and all(v==0 for c in m['checks'].values() for v in c.values())
for name,digest in m['source_sha256'].items():
    assert hashlib.sha256((K/name).read_bytes()).hexdigest()==digest,name
def pins(f):
    return {a.get('ref')+'.'+a.get('pin'):net.get('name').lstrip('/') for net in ET.parse(f).findall('nets/net') for a in net.findall('node')}
base=json.loads((S/'R1-pins.json').read_text())
xml=pins(C/'tag.xml')
assert base==xml and len(base)==161
saved=p.LoadBoard(str(K/'Tag.kicad_pcb'))
actual={f.GetReference()+'.'+a.GetNumber():a.GetNetname().lstrip('/') for f in saved.GetFootprints() for a in f.Pads() if a.GetNumber()}
assert actual==xml
thickness=saved.GetDesignSettings().GetBoardThickness()/1e6
assert abs(thickness-1)<0.00001 and saved.GetCopperLayerCount()==4
from placement import top,loc
fpp=list(saved.GetFootprints())
assert len(fpp)==42 and {f.GetReference() for f in fpp if not f.IsFlipped()}==top
for f in fpp:
    ref=f.GetReference()
    x,y,a=loc[ref]
    assert abs(f.GetPosition().x/1e6-100-x)<.00001 and abs(f.GetPosition().y/1e6-70-y)<.00001
    assert abs((f.GetOrientationDegrees()-a+180)%360-180)<.00001
geo=json.loads((S/'shape.json').read_text())
width,length,r=[geo[k] for k in ['W','H','R']]
e=saved.GetBoardEdgesBoundingBox()
assert abs(e.GetWidth()/1e6-width)<.06 and abs(e.GetHeight()/1e6-length)<.06
tr=list(saved.GetTracks())
pads=[a for f in fpp for a in f.Pads()]
zones=[z for z in saved.Zones() if not z.GetIsRuleArea()]
assert len(zones)==4 and all(z.IsFilled() for z in zones)
metal=[*tr,*pads,*zones]
min_y=round(min(it.GetBoundingBox().GetY()/1e6-70 for it in metal),6)
assert min_y>=.619999,min_y
vias=[i for i in tr if isinstance(i,p.PCB_VIA)]
def separation(v,a):
    pos=v.GetPosition()
    box=a.GetBoundingBox()
    return (math.hypot(max(0,box.GetX()-pos.x,pos.x-box.GetRight()),max(0,box.GetY()-pos.y,pos.y-box.GetBottom()))-v.GetWidth(p.F_Cu)/2)/1e6
min_gap=min(separation(v,a) for v in vias for a in pads if a.GetAttribute()==p.PAD_ATTRIB_SMD)
assert min_gap>=.124999,min_gap
area=width*length-(4-math.pi)*(r*r+geo['Rbottom']**2)*.5
overhang=13.55-loc['U1'][1]
result=dict(kicad=p.GetBuildVersion(),verified_project_hashes=len(m['source_sha256']),checks=m['checks'],R1_pin_matches=len(base),footprints=len(fpp),front=len(top),back=len(fpp)-len(top),layers=4,thickness_mm=thickness,zone_count=len(zones),tracks=len(tr)-len(vias),through_vias=len(vias),min_copper_y_mm=min_y,keepout_ends_at_y_mm=.4,minimum_route_via_to_SMD_envelope_mm=round(min_gap,5),carrier_mm=[width,length],carrier_area_mm2=round(area,3),area_drop_percent_vs_R1=round(100*(1-area/2100),3),overhang_mm=round(overhang,3),radio_and_carrier_mm=[width,round(length+overhang,3)],bounding_area_drop_percent_vs_R1=round((1-width*(length+overhang)/2100)*100,3))
(C/'review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))


