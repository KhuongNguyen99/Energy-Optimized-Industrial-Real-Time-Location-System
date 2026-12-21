"""Check the two loose 2 mm pitch samples in PrusaSlicer. No machine G-code is distributed."""
from pathlib import Path
import json,sys,subprocess,hashlib
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'enclosures-M3-R06'/'source'))
import slice_check as sc
report={}
for tag in ('A','B'):
    path=root/(tag+'-sample.stl')
    dest=root/'work'/(tag+'.gcode')
    p=subprocess.run([sc.S,*sc.args,'-o',str(dest),str(path)],capture_output=True,text=True,errors='replace')
    assert not p.returncode,p.stdout+p.stderr
    log=dest.read_text(errors='replace')
    layers,types=sc.paths(log)
    warnings=[s for s in (p.stdout+p.stderr).splitlines() if 'warn' in s.lower() or 'error' in s.lower()]
    hooks=[sc.inspect(layers,np.array([90.25+t,90.]),0,L,sgn,5.12,3.03,2.) for t,L,sgn in ((-4.,3.,1),(3.75,2.5,-1))]
    if warnings:print(p.stdout[-750:])
    assert not warnings and min(h['min_lower_crossings'] for h in hooks)>=4
    report[tag]=dict(slicer=log.split(' on 20',1)[0].strip('; '),settings=sc.args,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),warnings=warnings,hooks=hooks)
    print(tag,[(h['layer_count'],h['min_lower_crossings']) for h in hooks],warnings)
(root/'work'/'print.json').write_text(json.dumps(report,indent=2))

