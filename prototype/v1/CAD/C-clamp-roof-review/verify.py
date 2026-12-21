from roof import *
from concurrent.futures import ProcessPoolExecutor
def trial(k):
    wire,_,items,_=b.harness(k)
    x,y,w,l,t=k.cell
    f,v,z=b.switch_pos(k)
    gauges={**wire,**b.rear_refs(k),**b.hardware(k),'switch_entry':box(f-3.51,v-4.41,z,f+.01,v+4.41,k.split+1.),'pack_margin':box(x-.45,y-.45,2.5,x+w+.45,y+l+.45,2.5+t+1.)}
    data=hooks_for(k.name)
    runs=[]
    for kind,delta in [('A',0.),('B',0.)]+([('A',.85)] if k.cap=='2200' else []):
        pair=[{**i,'gap':i['gap']+delta,'v':i['v']+(delta if i['root']==-1 else 0.)} for i in data]
        # Base, support and exterior contours retained. Measure the whole battery pedestal.
        changed=one(b.support(pair).fuse(*(design(i,kind) for i in pair)).clean())
        refs=dict(gauges)
        other=[s for s in items if s['wire']=='W3']
        for idx,(a,c) in enumerate(zip(other[::2],other[1::2])):
            refs['other_guide_'+str(idx)]=one(b.support((a,c),k.cap=='2200',k.cap=='800' and a['angle']==90).fuse(b.hook(a,a['z']),b.hook(c,c['z'])).clean())
        distances={name:round(obj.distance(changed),5) for name,obj in refs.items()}
        collisions={name:round(sum(abs(s.Volume()) for s in obj.intersect(changed).Solids()),6) for name,obj in refs.items() if distances[name]<.01}
        deck_gap=round(k.split-changed.BoundingBox().zmax,4)
        results=dict(kit=k.name,option=kind,rear_shift_mm=delta,clearances_mm=distances,intersections_mm3=collisions,deck_gap_mm=deck_gap)
        print(k.name,kind,delta,collisions,min(distances.items(),key=lambda a:a[1]),'W1 W2',distances['W1'],distances['W2'],'SW',distances['switch_entry'],flush=True)
        runs.append(results)
    return runs
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p:rows=sum(p.map(trial,b.KITS),[])
    (OUTDIR/'fit.json').write_text(json.dumps(rows,indent=2))

