"""Build portable copy, check test results and compare archived content with the recorded inputs and outputs."""
from pathlib import Path
import json,hashlib,zipfile,csv
import trimesh
root=Path(__file__).resolve().parents[1]
def read(p):return json.loads((root/p).read_text(encoding='utf-8-sig'))
links=read('inputs/records/uwb-cases-r08.json')
checks=read('source/fit-check.json')
wires=read('checks/wire-check.json')
plates=read('source/plate-check.json')
nets=read('checks/connectivity.json')
assert sum(len(d['checks_mm3']) for d in checks.values())==499
inspected=read('checks/plugin/verified/report.json')
assert inspected['status']=='pass' and len(inspected['inputs'])==7
sha=lambda path:hashlib.sha256((root/path).read_bytes()).hexdigest()
bevels=read('checks/R07-compatible.json')
approval=read('checks/W3-approval.json')
assert approval['approved_step_sha256']==sha('inputs/Approved-W3.step')
assert approval['page4_matches_R07_after_relabel'] and approval['pdf_sha256']==sha('Wire-guide.pdf')
assert set(approval['placements'])=={'CAD/Tag-300.step','CAD/26AWG-fit.step'}
for path,comparison in approval['placements'].items():
    assert comparison['sha256']==sha(path)
    assert max(comparison['missing_mm3'],comparison['added_mm3'],abs(comparison['measured_mm3']-approval['reference_mm3']))<1e-5
assert set(bevels['updated_sha256'])=={'Print/Tag-300/Base.stl','Print/26AWG-fit.stl'}
for group in ('unchanged_sha256','updated_sha256'):
    for f,checksum in bevels[group].items():assert sha(f)==checksum
assert {k:len(v) for k,v in bevels['sections'].items()}=={'Tag-300':10,'Anchor-800':12,'Anchor-2200':10,'coupon':12}
assert all(max(entry['max_profile_deviation_mm'])<.01 for rows in bevels['sections'].values() for entry in rows)
for item in inspected['inputs']:
    name=Path(item['path'].replace(chr(92),'/')).name
    assert sha('CAD/'+name)==sha('checks/plugin/verified/inputs/'+name)==item['sha256']
hooks=read('checks/hook-check.json')
assert hooks['draft_sha256']==sha('inputs/Alternating-hooks-test.step')
assert hooks['sample_sha256']==sha('CAD/26AWG-fit.step')
sliced=read('checks/slice-check.json')['files']
assert len(sliced)==13
for obj,record in sliced.items():
    assert sha('Print/'+obj)==record['input_sha256'] and record['warnings']==[]
    coupon=obj=='26AWG-fit.stl'
    if obj.endswith('Base.stl') or obj.endswith('.3mf') or coupon:
        assert len(record['base_sections'])==(8 if coupon else 6 if '800' in obj else 4)
        for index,g in enumerate(record['base_sections']):
            assert (g['layer_count']==14 if g['wire']=='W3' else g['layer_count'] in (20,22))
            updated=(obj.startswith('Tag-300/') and index in (2,3)) or (coupon and index in (4,5))
            if updated:assert g['wire']=='W3'
            assert g['min_lower_crossings']>=(4 if g['wire']=='W1/W2' or updated else 3) and g['closest_path_to_open_side_mm']<0
    if obj.endswith('Deck.stl') or obj.endswith('.3mf') or coupon:
        assert len(record['sections'])==(4 if coupon else 6)
        assert all(g['layer_count']==13 and g['min_lower_crossings']>=3 and g['closest_path_to_open_side_mm']<0 for g in record['sections'])
for k in checks:
    assert hooks['assemblies'][k]['step_sha256']==sha('CAD/'+k+'.step')
    assert len(hooks['assemblies'][k]['hooks'])==6
    base=hooks['assemblies'][k]['base_hooks']
    assert len(base)==(6 if k=='Anchor-800' else 4)
    assert all(i['deck_plane_gap']>=.375 and min(i['sizes_mm'])>=1.4 for i in base)
    battery=[i for i in base if i['wire']=='W1/W2']
    assert len(battery)==2
    assert all(abs(i['nominal_foot_mm']-3.)<1.e-6 and min(i['sizes_mm'])>=3 and i['width_at_0_25_below_mm']>=3 for i in battery)
    for i in read('source/scene/'+k+'/layout.json')['retainers']:
        flush=k=='Tag-300' and i['wire']=='W3'
        assert i.get('flush',False)==flush and i['wall_mm']==(1.85 if flush else 1.40)
        if flush:assert i['length']==2.75 and i['gap']==3.0
    assert min(v for n,v in wires[k]['clearance_mm'].items() if n.endswith(' / Base'))>=.26
    assert all(abs(i['board_plane_gap']-.250)<1e-5 for i in hooks['assemblies'][k]['hooks'])
    assert min(v for n,v in wires[k]['clearance_mm'].items() if n.split(' / ')[1] in ('Base','Deck','Lid'))>=.24
    assert read('source/scene/'+k+'/layout.json')['revision']=='R08-M3'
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
assert len(hooks['base'])==4 and len(read('checks/coupon-layout.json'))==8
assert all(f['upward_lift_obstructions']==2 and min(i['conservative_gap_mm'] for i in f['stages'])>.04 for f in hooks['base'])
dest=root/'UWB-Cases-R08-Wired.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    def files(folder):
        for item in sorted(folder.iterdir()):
            if item.name in ('work','__pycache__'):continue
            if item.is_dir():yield from files(item)
            else:yield item
    for f in files(root):
        if f.is_dir():continue
        p=f.relative_to(root)
        if 'work' in p.parts or f.suffix in ('.zip','.kicad_prl','.pyc') or '__pycache__' in p.parts:continue
        if 'viewer-test' in p.parts and f.name not in ('test_viewer.py','desktop.png','base-detail.png','deck-detail.png','mobile.png'):continue
        z.write(f,arcname=p.as_posix())
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    for p,h in {**links['inputs'],**links['outputs']}.items():assert hashlib.sha256(z.read(p)).hexdigest()==h,p
    for path in z.namelist():assert (root/path).read_bytes()==z.read(path)
    print(dest,len(z.namelist()),'files',round(dest.stat().st_size/1024**2,2),'MiB | CRC, records, local byte comparison passed')


# R07 users only need the Tag-300 base. The matching wire sample is optional.
updates={'Tag-300-Base.stl':root/'Print'/'Tag-300'/'Base.stl'}
updates['26AWG-fit.stl']=root/'Print'/'26AWG-fit.stl'
dest=root/'R08-Tag-300-update.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    assert len(updates)==2
    for name,f in updates.items():z.write(f,arcname=name)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None and set(z.namelist())==set(updates)
    for name,path in updates.items():assert path.read_bytes()==z.read(name)
    print(dest,len(updates),'STLs verified')
