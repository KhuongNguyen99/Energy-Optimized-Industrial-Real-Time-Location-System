"""Export the R11 closed-letter lid components as uncolored STLs with a common datum."""
from verify import parts, read3mf, names, labels, out, project, mon, here
from pathlib import Path
import numpy as np
import trimesh, zipfile, hashlib, json
root=project/'Print'/'H2D-STL'
archive=project/'R11-H2D-STL.zip'
root.mkdir(exist_ok=True)
checks=[]
for i,model in enumerate(names):
    project_file=out/'Individual'/('R11-H2D-'+model+'.3mf')
    info,models=read3mf(project_file,[i])[0]
    original=parts(i)
    folder=root/model
    folder.mkdir(exist_ok=True)
    solids=[]
    for k,(source,fname) in enumerate(zip(original,('01-Lid.stl','02-Wireless.stl','03-Name.stl'))):
        f=folder/fname
        data=source.export(file_type='stl')
        assert not f.exists() or f.read_bytes()==data
        f.write_bytes(data)
        saved=trimesh.load_mesh(f)
        assert saved.is_volume and saved.is_watertight
        assert np.array_equal(saved.triangles,source.triangles)
        assert np.isclose(saved.bounds[0,2],0)
        assert len(saved.split())==[1,5,len(labels[i])-1][k]
        assert np.allclose(saved.bounds,models[k].bounds,atol=0.0001,rtol=0)
        assert np.frombuffer(data,dtype=[('facet','<f4',(12,)),('attr','<u2')],offset=84)['attr'].max()==0
        solids.append(mon(saved))
        checks.append(dict(file=f.relative_to(root).as_posix(),sha256=hashlib.sha256(data).hexdigest(),exact_source_match=True,closed=True,triangles=len(saved.faces),reference=project_file.name))
    for a,b in [(0,1),(0,2),(1,2)]:assert abs((solids[a]^solids[b]).volume())<1e-6
    merged=solids[0]+solids[1]+solids[2]
    assert len(merged.decompose())==1 and abs(merged.volume()-sum(s.volume() for s in solids))<0.00001
    print(model, '3 aligned STLs. Single joined volume. Maximum 3MF export difference',info['max_vertex_change_mm'],'mm')
guide=root/'Bambu Studio.txt'
guide.write_text("""R11  /  Manual filament selection in Bambu Studio

Choose ONE device folder. All STL dimensions are in millimeters.
Each set uses the same origin for the lid, wireless symbol and name.

For flush black markings on a white lid

1. In Prepare, select your Bambu Lab H2D and add white and black filaments.
2. Drag all three STL files for ONE lid into the window at the same time.
   Choose Yes when asked to load them as one object with multiple parts.
   If three separate objects appear, undo and import the files together.
3. Under Process > Objects, expand the lid. Right-click each part and
   use Change filament to assign the actual white and black spools.

   01-Lid.stl        White
   02-Wireless.stl   Black
   03-Name.stl       Black

4. Keep the marked face down. Do not arrange or center the parts separately.
   Use 100% scale. Match both filament profiles and plate type to the printer.
   The reference projects use two 0.4 mm nozzles, 0.15 mm first and later
   layers, and no supports. Select Custom Mode in Filament Grouping to
   assign one filament to each nozzle.
5. Slice and inspect layer 1 in Preview with colors shown by filament.
   Check that the lettering has closed black outlines with white centers.
   The lettering appears mirrored when seen from above through the lid.
   Save the project as a 3MF to keep your color choices.

For recessed markings with only one STL

Import just 01-Lid.stl from the chosen folder. Select the white lid, open
Color Painting, select black and use Fill on the recessed faces from below.
Paint the four arcs, the center dot and each character. Keep the small
centers inside A, 8 and 0 white. Check the sliced result. Painting alone
leaves the recesses in place. The older single-color Lid.stl in the
original R11 device folders still has stencil gaps.
""",encoding='utf-8')
members=[guide]+[root/c['file'] for c in checks]
assert not archive.exists()
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
    for p in members:z.write(p,p.relative_to(root).as_posix())
with zipfile.ZipFile(archive) as z:
    assert not z.testzip() and len(z.namelist())==10
    for p in members:assert z.read(p.relative_to(root).as_posix())==p.read_bytes()
(here/'stl-check.json').write_text(json.dumps(checks,indent=2))
print(archive,archive.stat().st_size)
