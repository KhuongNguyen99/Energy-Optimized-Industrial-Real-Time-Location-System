"""Crop the actual STEP for a low-cost, unpowered charger and cable trial."""
import hashlib, json, subprocess, sys
from original import ROOT, STEP, PRINT, cq, box, one, mesh, on_bed
from plate import read_binary_stl, validate_mesh
import slice_check as sc

def run():
    src=STEP/'Anchor-2200-Base.step'
    base=cq.importers.importStep(str(src)).solids().val()
    # Keep the full USB bridge and rear stop. Omit the neighboring W3 clamp.
    crop=box(35.0,43.2,-1.,54.,68.,16.).cut(box(34.,42.,-2.,41.,46.20,17.))
    piece=one(base.intersect(crop).clean())
    p=PRINT/'Anchor-2200-R12-Fit-Sample.stl'
    mesh(on_bed(piece,'Base'),p)
    report=validate_mesh(*read_binary_stl(p),p.name)
    assert abs(1-report['volume_mm3']/piece.Volume())<.001
    report['source_base_sha256']=hashlib.sha256(src.read_bytes()).hexdigest()
    report['slice']=sc.slice_file(p)
    (ROOT/'checks'/'fit-sample.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['size_mm'],report['volume_mm3'],flush=True)

if __name__=='__main__':run()
