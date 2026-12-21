import sys
sys.path.insert(0,'source')
from check_hooks import *
sh=sorted(load('CAD/Anchor-2200.step'),key=lambda s:s.BoundingBox().zmin)[0]
for i in json.load(open('source/scene/Anchor-2200/layout.json'))['retainers']:
 if i['kind']=='deck':continue
 t=math.radians(i['angle'])
 d=V(-math.sin(t),-math.cos(t),0)*i['root']
 u=V(i['x'],-i['v'],i['z'])+d*(i['pair']/2.)
 print(i['wire'],i['x'],i['v'],i['root'],[width(sh,u+V(0,0,h),d) for h in [.075,.225,.375]])

