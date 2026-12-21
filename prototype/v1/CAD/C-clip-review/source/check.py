from pathlib import Path
import json
import trimesh
import numpy as np
root=Path(__file__).resolve().parents[1]
m=trimesh.load_mesh(root/'C-clip-test.stl')
assert m.is_watertight and m.is_volume
checks=[]
for x,g in [(7.5,1.3),(18.5,1.2)]:
    for y in [5.6,14.4]:
        pts=trimesh.intersections.mesh_plane(m,[0,1,0],[0,y,0]).reshape(-1,3)
        p=pts[(pts[:,2]>1.84)&(abs(pts[:,0]-x)<2)]
        opening=np.min(p[p[:,0]>x,0])-np.max(p[p[:,0]<x,0])
        assert abs(opening-g)<.002
        rim=pts[(abs(pts[:,0]-x)<=1.026)&(pts[:,2]<1.2)&(pts[:,2]>.1),2]
        assert abs(min(rim)-.86)<.001
        checks.append(dict(x=x,y=y,nominal=g,measured_mm=round(float(opening),5)))
print(checks)
(root/'checks'/'print-sections.json').write_text(json.dumps(checks,indent=2))
