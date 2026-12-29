"""Use the unmodified Physical Engineering STEP worker directly on Windows."""
from pathlib import Path
from hashlib import sha256
import sys, os, platform, json, tempfile
from importlib.metadata import version

sys.dont_write_bytecode = True
scripts = Path(os.environ['PE_PLUGIN']).resolve() / 'scripts'
sys.path.insert(0,str(scripts))
import assembly_fit as pe
import build123d as bd
assert Path(pe.__file__).resolve() == scripts/'assembly_fit.py'
root = Path(__file__).resolve().parents[1]
out = root/'checks'/'physical-engineering'
out.mkdir(exist_ok=True,parents=True)

def sha(p):
    return sha256(p.read_bytes()).hexdigest()

def save(name, obj):
    (out/(name+'.json')).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')

def measure(name, fixed, moving, minimum, travel=0):
    hashes={p.name:sha(p) for p in (fixed,moving)}
    report=pe.inspect(fixed,moving,dict(min_mm=minimum,translate_mm=[0,-travel,0]))
    assert hashes=={p.name:sha(p) for p in (fixed,moving)}
    save(name,dict(inputs=hashes,**report))
    print(name,report['summary'],flush=True)
    return report

def extract(source, names, dst):
    asm=bd.import_step(source)
    found={}
    for path,part in pe.occurrences(asm,bd.Location(),asm.label):
        key=path.split('/')[-1].split('[')[0]
        if key in names:
            assert key not in found
            pe.checked_solids(key,part)
            part.label=key
            found[key]=part
    assert set(found)==set(names)
    assert bd.export_step(bd.Compound(children=list(found.values()),label=dst.stem),dst)

def qualify(work):
    a,b=work/'cube.step',work/'probe.step'
    assert bd.export_step(bd.Box(10,10,10),a)
    for key,dx,limit,expected in [('gap',12,2,'pass'),('limit',12,2.1,'fail'),('overlap',9,0,'fail')]:
        assert bd.export_step(bd.Pos(dx,0,0)*bd.Box(10,10,10),b)
        r=measure('control-'+key,a,b,limit)['summary']
        assert r['status']==expected and abs(r['measured_mm']-max(0,dx-10))<1e-6
        assert abs(r['pairwise_overlap_mm3']-(100 if dx==9 else 0))<1e-6

def run(work):
    worker=sha(Path(pe.__file__))
    save('environment',dict(system=platform.system(),python=platform.python_version(),
        mode='Direct Windows geometry worker. Standard pinned runtime unavailable.',
        versions={p:version(p) for p in ('build123d','cadquery-ocp')},worker_sha256=worker))
    qualify(work)
    for rev,folder in [('R11',root.parent/'enclosures-M3-R11'),('R12',root)]:
        paths=[folder/'CAD'/('Anchor-2200'+suffix+'.step') for suffix in ('-Base','','-Wired')]
        base,case,assembly=paths
        inv=[pe.inventory(p) for p in paths]
        save(rev+'-inventory',inv)
        assert all(r['status']=='pass' for r in inv)
        assert [r['solid_count'] for r in inv[:2]]==[1,4]
        board=work/(rev+'-board.step')
        extract(assembly,['Charger','Ports'],board)
        seated=measure(rev+'-seated',case,board,.20)
        assert len(seated['pairs'])==12 and seated['summary']['status']=='pass'
        pull=measure(rev+'-pull-0.32',base,board,0,.32)
        # A deliberate overtravel must meet two PCB corners and no metal shell.
        hits=[p for p in pull['pairs'] if p['intersections']]
        if rev=='R11':
            assert not hits
        else:
            assert len(hits)==1 and 'Charger' in hits[0]['moving'] and len(hits[0]['intersections'])==2
            wires=work/'five-wires.step'
            extract(assembly,['W1','W2','W3','W4','W5'],wires)
            fit=measure('R12-harness',case,wires,.10)
            assert len(fit['pairs'])==28 and fit['summary']['status']=='pass'
        assert all(sha(p)==r['sha256'] for p,r in zip(paths,inv))
    assert worker==sha(Path(pe.__file__))
    save('result',dict(status='pass',controls=3,
         interpretation='Overtravel is a contact probe. Two board intersections are required on R12 at 0.32 mm. No intersections allowed at rest.'))

if __name__=='__main__':
    (root/'work').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root/'work') as d:
        run(Path(d))
