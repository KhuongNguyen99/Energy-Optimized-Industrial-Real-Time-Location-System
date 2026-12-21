import sys
sys.path.insert(0,'source')
from build import *
from slice_check import S,args,DIR
import subprocess
for k in KITS:
 p=DIR/(k.name+'-stencil.stl')
 mesh(on_bed(original.lid(k),'Lid'),p)
 q=subprocess.run([S,*args,'-o',str(p)+'.gcode',str(p)],capture_output=True,text=True)
 print(k.name,q.returncode,q.stdout[170:350])

