"""Publish one isolated, editable STEP per new base from the installed assembly."""
from build import cq, ROOT, STEP, KITS, export, json
from hashlib import sha256

def checksum(p):
    return sha256(p.read_bytes()).hexdigest()

def run():
    checks={}
    for k in KITS:
        if k.cap=='300':continue
        src=STEP/(k.name+'.step')
        dst=STEP/(k.name+'-Base.step')
        solids=cq.importers.importStep(str(src)).solids().vals()
        assert len(solids)==4
        original=min(solids,key=lambda s:s.BoundingBox().zmin)
        assert abs(original.BoundingBox().zmin)<.001
        export(k,dict(Base=original),'-Base')
        new=cq.importers.importStep(str(dst)).solids().vals()
        assert len(new)==1 and new[0].isValid()
        assert abs(original.Volume()-new[0].Volume())<.0001
        assert (original.Center()-new[0].Center()).Length<.0001
        checks[k.name]=dict(assembly=checksum(src),base=checksum(dst),volume_mm3=round(new[0].Volume(),4))
        print(k.name,'single solid',checks[k.name]['volume_mm3'],flush=True)
    (ROOT/'checks'/'anchor-bases.json').write_text(json.dumps(checks,indent=2))

if __name__=='__main__':
    run()

