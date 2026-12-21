"""Build portable copy, check test results and compare archived content with the recorded inputs and outputs."""
from pathlib import Path
import json,hashlib,zipfile,csv
import trimesh
root=Path(__file__).resolve().parents[1]
def read(p):return json.loads((root/p).read_text(encoding='utf-8-sig'))
links=read('inputs/records/uwb-cases-r03.json')
checks=read('source/fit-check.json')
wires=read('checks/wire-check.json')
plates=read('source/plate-check.json')
nets=read('checks/connectivity.json')
assert sum(len(d['checks_mm3']) for d in checks.values())==499
for k in checks:
    assert not checks[k]['failures'] and not wires[k]['failures']
    assert plates['variants'][k]['status']=='ok' and nets[k]['erc']=='passed'
    assert checks[k]['step_sha256']==hashlib.sha256((root/'CAD'/(k+'.step')).read_bytes()).hexdigest()
    assert all(hashlib.sha256((root/'CAD'/file).read_bytes()).hexdigest()==h for file,h in wires[k]['files'].items())
    assert all((root/'source'/'scene'/k/('W%d.stl'%i)).is_file() for i in range(1,6))
    for part in ['Base','Deck','Lid']:
        mesh=trimesh.load_mesh(root/'Print'/k/(part+'.stl'))
        assert mesh.is_volume and abs(mesh.bounds[0,2])<.001 and len(mesh.split(only_watertight=False))==1
for item in ['26AWG-fit','M3-joint-sample']:
    m=trimesh.load_mesh(root/'Print'/(item+'.stl'))
    assert m.is_volume and abs(m.bounds[0,2])<.001
    print(item,m.extents,len(m.split(only_watertight=False)))
dest=root/'UWB-Cases-R03-Wired.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for f in sorted(root.rglob('*')):
        if f.is_dir():continue
        p=f.relative_to(root)
        if p.parts[0]=='work' or f.suffix in ('.zip','.kicad_prl','.pyc') or '__pycache__' in p.parts:continue
        if 'viewer-test' in p.parts and f.name not in ('test_viewer.py','desktop.png','base-detail.png','deck-detail.png','mobile.png'):continue
        z.write(f,arcname=p.as_posix())
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    for p,h in {**links['inputs'],**links['outputs']}.items():assert hashlib.sha256(z.read(p)).hexdigest()==h,p
    for path in z.namelist():assert (root/path).read_bytes()==z.read(path)
    print(dest,len(z.namelist()),'files',round(dest.stat().st_size/1024**2,2),'MiB | CRC, records, local byte comparison passed')

