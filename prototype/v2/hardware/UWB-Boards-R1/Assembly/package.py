"""Build the source and review bundle. Exclude compiler output and superseded checks."""
import zipfile,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
dst=R.parent/(R.name+'.zip')
def wanted(p):
    n=p.relative_to(R).as_posix()
    if any(part.startswith('.') or part=='__pycache__' for part in Path(n).parts):return False
    if p.suffix.lower() in ('.exe','.obj','.kicad_prl','.pyc','.bak','.lck'):return False
    if n.startswith('Tag/checks/'):return n.startswith('Tag/checks/PE-final/') or n=='Tag/checks/tag.xml'
    if n.startswith('Anchor/reports/'):return n.startswith('Anchor/reports/R1-review/') or n=='Anchor/reports/netlist.xml'
    if n.startswith('Anchor/inputs/'):return p.name in ['ESP32-PoE-ISO_Rev_N.kicad_pcb','ESP32-PoE-ISO_Rev_N.pdf','Qorvo-guide.pdf']
    if n.startswith('References/') and p.suffix=='.pdf':return False
    return True
files=[p for p in sorted(R.rglob('*')) if p.is_file() and wanted(p)]
with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
    for p in files:z.write(p,p.relative_to(R.parent))
with zipfile.ZipFile(dst) as z:
    assert z.testzip() is None
    for item in files:
        assert z.read(item.relative_to(R.parent).as_posix())==item.read_bytes()
    for sub,report in [('Tag','checks/PE-final'),('Anchor','reports/R1-review')]:
        manifest=json.loads(z.read(f'{R.name}/{sub}/{report}/manifest.json'))
        assert manifest['status']=='pass'
        for name,h in manifest['source_sha256'].items():
            assert hashlib.sha256(z.read(f'{R.name}/{sub}/KiCad/{name}')).hexdigest()==h
    print(len(files),'files. Hashes and archive readback verified.',dst,dst.stat().st_size)

