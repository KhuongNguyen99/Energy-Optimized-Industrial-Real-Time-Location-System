"""Extract each matching pair from the checked, installed four-piece STEP."""
from build import KITS, STEP, cq, export
from hashlib import sha256
import json

if __name__=='__main__':
    result={}
    for k in KITS:
        source=STEP/(k.name+'.step')
        parts=sorted(cq.importers.importStep(str(source)).solids().vals(),key=lambda s:s.BoundingBox().zmin)
        assert len(parts)==4
        lower,upper=parts[1:3]
        export(k,dict(Deck=upper,Keeper=lower),'-Deck-pair')
        pair=STEP/(k.name+'-Deck-pair.step')
        read=sorted(cq.importers.importStep(str(pair)).solids().vals(),key=lambda s:s.BoundingBox().zmin)
        assert len(read)==2
        for before,after in zip((lower,upper),read,strict=True):
            assert after.isValid() and abs(after.Volume()-before.Volume())<.0001
            assert (after.Center()-before.Center()).Length<.0001
        result[k.name]={'original':sha256(source.read_bytes()).hexdigest(),'pair':sha256(pair.read_bytes()).hexdigest(),
                        'checked_solids':2,'keeper_mm3':round(lower.Volume(),3),'deck_mm3':round(upper.Volume(),3)}
        print(k.name,'paired')
    (STEP.parent/'checks/deck-pairs.json').write_text(json.dumps(result,indent=2))

