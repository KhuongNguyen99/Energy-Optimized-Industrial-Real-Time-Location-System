"""Compare the two R08 W3 installations with the approved standalone STEP."""
from pathlib import Path
from hashlib import sha256
import json
import cadquery as cq
from pypdf import PdfReader

root=Path(__file__).resolve().parents[1]
def digest(p):
    return sha256((root/p).read_bytes()).hexdigest()
def bottom(p):
    solids=cq.importers.importStep(str(root/p)).solids().vals()
    return min(solids,key=lambda s:s.BoundingBox().zmin)
def compare(p,x,y,angle):
    # Register the pair midpoint to (0,0), with hooks running along -Y.
    s=bottom(p).translate((-x,-y,0))
    if angle:
        s=s.rotate((0,0,0),(0,0,1),angle)
    # Capture the complete pedestal and both hooks above their shared 2 mm floor.
    clip=cq.Solid.makeBox(6.2,10.8,10.3,(-3.1,-5.4,2.0001))
    part=s.intersect(clip)
    assert len(part.Solids())==1 and part.isValid()
    return part
def difference(a,b):
    diff=a.cut(b)
    assert diff.isValid()
    return sum(abs(s.Volume()) for s in diff.Solids())
def main():
    approved='inputs/Approved-W3.step'
    assert digest(approved)=='8586801cc8bdd2834373e379453a86cc37a1affa22b84d222c17a431829f66d7'
    ref=compare(approved,8,9,0)
    result={'approved_step_sha256':digest(approved),'reference_mm3':ref.Volume(),
            'scope':'W3 support and both hooks in 6.2 x 10.8 mm region above Z=2.0001 mm. Both directional STEP differences must be below 0.00001 mm3. Compare cut template commands after revision label update.',
            'placements':{}}
    for p,x,y,angle in [('CAD/Tag-300.step',40.6,-30.25,0),('CAD/26AWG-fit.step',10,-42.5,-90)]:
        part=compare(p,x,y,angle)
        missing,added=difference(ref,part),difference(part,ref)
        print(p,ref.Volume(),part.Volume(),missing,added,flush=True)
        assert max(missing,added,abs(part.Volume()-ref.Volume()))<1e-5
        result['placements'][p]=dict(sha256=digest(p),measured_mm3=part.Volume(),missing_mm3=missing,added_mm3=added)
    a,b=[PdfReader(f/'Wire-guide.pdf').pages[3].get_contents().get_data() for f in (root.parent/'enclosures-M3-R07',root)]
    assert a.replace(b'R07',b'R08')==b
    result.update(page4_matches_R07_after_relabel=True,pdf_sha256=digest('Wire-guide.pdf'))
    (root/'checks/W3-approval.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    main()
