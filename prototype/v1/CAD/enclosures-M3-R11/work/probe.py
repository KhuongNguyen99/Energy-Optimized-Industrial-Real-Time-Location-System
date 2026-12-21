import sys
sys.path.insert(0,'source')
from build import *
for k in KITS[1:]:
    print(k.name,flush=True)
    refs,info,items,riser=harness(k)
    refs.update(rear_refs(k))
    keep=min(cq.importers.importStep(str(STEP/(k.name+'-Deck-pair.step'))).solids().vals(),key=lambda s:s.BoundingBox().zmin)
    refs['keeper']=keep
    x,v,w,l,t=k.cell
    refs['gauge']=box(x-.45,v-.45,2.5,x+w+.45,v+l+.45,2.5+t+1.)
    if k.cap=='800':refs['insert']=refs['Charger'].translate((-1.8,0,1.65))
    arr=[i for i in items if i['wire']=='W3']
    for i,j in zip(arr[::2],arr[1::2]):
        p=tapered_pair(i,j,k.cap)
        print(i['x'],i['v'],'vol',round(p.Volume(),3),'valid',p.isValid(),flush=True)
        for n,obj in refs.items():
            d=p.distance(obj)
            if d<1.8:print(n,round(d,5),p.intersect(obj).Volume() if d<.001 else '',flush=True)

