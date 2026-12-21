from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json,hashlib
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
mapping={f:Path(f) for f in ['README.md','Review.html','Roof-comparison.png','A-sample.stl','B-sample.stl','A-sample.step','B-sample.step']}
mapping['three-LICENSE.txt']=Path('../enclosures-M3-R06/source/viewer-three.LICENSE.txt')
for rep in ['entry','print','fit']: mapping['checks/'+rep+'.json']=Path('work/'+rep+'.json')
m=json.load(open('work/entry.json')); n=json.load(open('work/print.json'))
for key in ['A','B']:
    assert digest(Path(key+'-sample.stl'))==n[key]['sha256'] and digest(Path(key+'-sample.step'))==m[key]['sample_step_sha256']
    assert not n[key]['warnings'] and m[key]['upward_lift_obstructions']==2
with ZipFile('Clamp-roof-review.zip','w',ZIP_DEFLATED,compresslevel=6) as z:
    for f,p in mapping.items():z.write(p,f)
with ZipFile('Clamp-roof-review.zip') as z:
    assert z.testzip() is None and all(z.read(f)==p.read_bytes() for f,p in mapping.items())
    print('verified',len(mapping))

