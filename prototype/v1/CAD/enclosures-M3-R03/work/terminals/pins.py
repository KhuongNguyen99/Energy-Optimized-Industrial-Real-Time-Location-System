import cadquery as cq
from pathlib import Path
p=next(Path('component-review/inputs/adafruit').glob('4410*.step'))
ss=cq.importers.importStep(str(p)).solids().vals()
for i in [9,11]:
 print('PIN',i)
 for f in ss[i].Faces():
  b=f.BoundingBox()
  print(f.geomType(),round(f.Area(),4),*[round(t,4) for t in (b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax)])
