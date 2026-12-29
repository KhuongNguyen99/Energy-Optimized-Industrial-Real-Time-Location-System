"""Run R11's original fit, harness and keeper tests on the R12 2200 assembly."""
import json
from pathlib import Path
import sys
import verify, verify_wires, verify_stops
from original import KITS, ROOT

def main():
    out=ROOT/'checks'
    out.mkdir(exist_ok=True)
    k=next(k for k in KITS if k.cap=='2200')
    for name,func in [('housing',verify.check),('harness',verify_wires.check),('keeper',verify_stops.audit)]:
        result=func(k)
        (out/(name+'.json')).write_text(json.dumps(result,indent=2)+'\n')
        assert not result.get('failures'),result.get('failures')

if __name__=='__main__':
    main()
