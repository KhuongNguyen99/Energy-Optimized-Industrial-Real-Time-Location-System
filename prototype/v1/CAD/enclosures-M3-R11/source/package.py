"""Build and read back the two R11 archives from already verified exports."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from hashlib import sha256
import json
import os
from verify_print import run as verify_print

root = Path(__file__).resolve().parents[1]
os.chdir(root)
variants = ('Tag-300', 'Anchor-800', 'Anchor-2200')

def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()

def report(name):
    return json.loads(Path(name).read_text(encoding='utf-8-sig'))

def validate():
    checks = report('source/fit-check.json')
    stops = report('checks/stop-check.json')
    pairs = report('checks/deck-pairs.json')
    wires = report('checks/wire-check.json')
    plugin = report('checks/plugin/final/report.json')
    assert plugin['status'] == 'pass'
    clamps = report('checks/base-clamps.json')
    assert clamps['passed'] and not clamps['failures']
    bases = report('checks/anchor-bases.json')
    assert report('checks/print-summary.json')['sliced_jobs']==20
    coupon = report('checks/coupon-slice.json')
    assert coupon['input_sha256']==digest('Print/26AWG-fit.stl')
    assert not coupon['warnings'] and not coupon['islands']['unsupported']
    assert verify_print() == report('checks/print-summary.json')
    for entry in plugin['inputs']:
        name = entry['path'].replace('\\','/').split('/')[-1]
        assert digest('CAD/'+name) == entry['sha256'], name
    for v in variants:
        tested = clamps['kits'][v]
        assert tested['base_valid']
        assert tested['layout_sha256'] == digest(f'source/scene/{v}/layout.json')
        assert tested['step_sha256'] == digest(f'CAD/{v}.step')
        assert tested['wired_step_sha256'] == digest(f'CAD/{v}-Wired.step')
        if v!='Tag-300':
            assert bases[v]['base']==digest(f'CAD/{v}-Base.step')
            assert bases[v]['assembly']==tested['step_sha256']
        assert not checks[v]['failures'] and not wires[v]['failures']
        assert stops[v]['status'] == plugin['fits'][v]['status'] == 'pass'
        assert pairs[v]['checked_solids'] == 2
        assert digest(f'CAD/{v}.step') == pairs[v]['original'] == checks[v]['step_sha256'] == stops[v]['sha256']
        assert digest(f'CAD/{v}-Deck-pair.step') == pairs[v]['pair']
        for name, h in wires[v]['files'].items():
            assert digest('CAD/'+name) == h
    old = root.parent/'enclosures-M3-R10'
    if old.is_dir():
        assert digest('Wire-lengths.csv')==digest(old/'Wire-lengths.csv')
        for v in variants:
            for part in ('Base','Keeper','Deck','Lid'):
                p=Path('Print')/v/(part+'.stl')
                assert (digest(p) != digest(old/p)) == (v!='Tag-300' and part=='Base'), p
    share = root.parent/'UWB-R11-Share'/'UWB-Enclosures-R11.html'
    if share.exists():
        assert digest(share) == digest('Preview.html')
    assert b'Deck underside' in Path('Preview.html').read_bytes()
    print('All CAD, print and wire reports match. Housing checks:',sum(len(x['checks_mm3']) for x in checks.values()))

def archive(dest, files):
    dest = Path(dest)
    tmp = dest.with_suffix('.zip.part')
    sums = {name:digest(p) for name,p in sorted(files.items())}
    with ZipFile(tmp, 'w', compression=ZIP_DEFLATED, compresslevel=5) as z:
        for name in sums:
            z.write(files[name],name)
        z.writestr('SHA256SUMS.txt',''.join(h+'  '+name+'\n' for name,h in sums.items()))
    with ZipFile(tmp) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist())) == len(sums)+1
        for line in z.read('SHA256SUMS.txt').decode().splitlines():
            h,name = line.split('  ',1)
            assert sha256(z.read(name)).hexdigest() == sums[name] == h
            assert not name.lower().endswith(('.gcode','.kicad_prl','.pyc'))
    tmp.replace(dest)
    print(dest,len(sums)+1,'entries',dest.stat().st_size,'bytes',digest(dest))

def build():
    validate()
    upgrade = {'START-HERE.txt':Path('Print/By-color/Anchor-upgrade.txt'),
               'Anchor-clamps.png':Path('Anchor-clamps.png'),
               'Anchor-bases-only.3mf':Path('Print/By-color/Anchor-bases-only.3mf')}
    for v in variants[1:]:
        for f in (f'CAD/{v}-Base.step',f'Print/{v}/Base.stl'):
            upgrade[f]=Path(f)
    archive('R11-Anchor-bases.zip',upgrade)
    full = {}
    for pattern in [
        'README.md','Parts.csv','Wire-lengths.csv','Preview.html','Deck-fit.png','Anchor-clamps.png',
        'CAD/*.step','Print/**/*.stl','Print/**/*.3mf','Print/By-color/*.txt',
        'Electrical/*.pdf','Electrical/*.csv','Electrical/KiCad/*/*.kicad_pro',
        'Electrical/KiCad/*/*.kicad_sch','Electrical/KiCad/*/*.kicad_sym',
        'Electrical/KiCad/*/*.kicad_wks','Electrical/KiCad/*/sym-lib-table',
        'source/*.py','source/*.txt','source/*.js','source/*-check.json',
        'source/scene/*/layout.json','work/viewer/*.py','work/viewer/diagram.*',
        'checks/*/netlist.xml','checks/connectivity.json','checks/deck-pairs.json',
        'checks/base-clamps.json','checks/anchor-bases.json','checks/coupon-layout.json','checks/coupon-slice.json',
        'checks/print-summary.json','checks/slice-check.json','checks/stop-check.json',
        'checks/wire-check.json','checks/plugin/final/README.md','checks/plugin/final/*.json',
        'checks/plugin/final/fits/*/fit.json','checks/plugin/final/fits/*/fit.step',
        'checks/plugin/final/inventories/*.json','checks/plugin/final/known-cases/qualification.json'
    ]:
        paths = list(Path('.').glob(pattern))
        assert paths,pattern
        for p in paths:
            full[p.as_posix()] = p
    assert set(upgrade.values()) <= set(full.values())
    archive('UWB-Cases-R11.zip',full)

if __name__=='__main__':
    build()

