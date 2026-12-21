"""Re-read both STEP models. Check all harness segments with nominal envelopes, retained prints and available STEP components."""
from build import *
from itertools import combinations
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
def vol(a,b):
    return sum(abs(s.Volume()) for s in a.intersect(b).Solids())
def apart(a,b):
    u=a.BoundingBox();v=b.BoundingBox()
    return any(getattr(s,c+'min')>getattr(t,c+'max')+.03 for s,t in ((u,v),(v,u)) for c in 'xyz')
def check(k):
    paths=[STEP/(k.name+suffix+'.step') for suffix in ('','-Wired')]
    bodies=[cq.importers.importStep(str(p)).solids().vals() for p in paths]
    assert all(s.isValid() and s.Volume()>0 for group in bodies for s in group)
    parts=dict(zip(('Base','Keeper','Deck','Lid'),sorted(bodies[0],key=lambda s:s.BoundingBox().zmin)))
    wires,info,items,riser=harness(k)
    nominal={**cdk_refs(k),**rear_refs(k),**hardware(k)}
    failures=[];clearance={};contacts={};physical={};samples={}
    def err(desc,*numbers):
        failures.append([desc,*numbers])
        print(k.name,desc,*numbers,flush=True)
    # Compare the exported solid set by centroid and volume, regardless of STEP order.
    rest=list(bodies[1])
    for n,s in {**parts,**nominal,**wires}.items():
        match=[]
        for q in s.Solids():
            candidates=[j for j in rest if abs(j.Volume()-q.Volume())<max(1.e-5,1.e-6*q.Volume()) and (j.Center()-q.Center()).Length<1.e-4]
            assert candidates,(n,q.Volume())
            match.append(candidates[0]);rest.remove(candidates[0])
        if n in wires:wires[n]=many(*match)
    assert not rest
    for label,s in wires.items():
        for key,o in parts.items():
            d=s.distance(o)
            clearance[label+' / '+key]=round(d,5)
            if d<.10:err(label+' / '+key,'gap',d,'overlap',vol(s,o))
        for n,obj in nominal.items():
            if apart(s,obj):continue
            d=obj.distance(s)
            if d<.15:
                v=vol(obj,s)
                contacts[label+' / '+n]=round(v,6)
                if v>1e-5:err(label+' / '+n,'interference mm3',v)
        if label!='Plugs':
            run=info[int(label[-1])-1]
            L=sum(seg['length_exact'] for seg in run['spans'])
            assert abs(s.Volume()/math.pi/(OD/2)**2-L)<.001
            samples[label]=round(L,5)
    for (key1,s),(key2,q) in combinations(wires.items(),2):
        d=s.distance(q)
        clearance[key1+' / '+key2]=round(d,5)
        if key2=='Plugs':
            if d<.001 and vol(s,q)>1.e-5:err(key1+' / '+key2,'overlap mm3',vol(s,q))
        elif d<.10:err(key1+' / '+key2,'gap',d)
    x,y,w,l=k.charger
    opts=[('qorvo','unofficial_',0,(16.5982235186972,-31.658389416027,k.board))]
    if k.cap=='300':opts.append(('adafruit','4410',90,(x+w,-y-l,3.6)))
    if k.cap=='800':opts.append(('adafruit','6091',-90,(x,-y,3.6)))
    for folder,pre,rot,shift in opts:
        path=next((SURVEY/folder).glob(pre+'*.step'),None)
        if path is None:
            if '--references' in sys.argv:raise FileNotFoundError(pre)
            continue
        ss=cq.importers.importStep(str(path)).solids().vals()
        for label,s in wires.items():
            volume=0
            for i,q in enumerate(ss):
                if rot:q=q.rotate((0,0,0),(0,0,1),rot)
                q=q.translate(shift)
                if apart(q,s):continue
                dv=vol(q,s)
                volume+=dv
                if dv>1.e-5:err(pre+' #'+str(i)+' / '+label,'overlap mm3',round(dv,6))
            physical[pre+' / '+label]=round(volume,6)
    rep=dict(failures=failures,solids=len(bodies[1]),files={p.name:sha256(p.read_bytes()).hexdigest() for p in paths},
        wire_lengths_mm=samples,clearance_mm=clearance,nominal_contacts_mm3=contacts,external_STEP_intersections_mm3=physical)
    print(k.name,'min printed gap',min(v for n,v in clearance.items() if n.split(' / ')[1] in parts),'exceptions',len(failures),flush=True)
    return rep
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:data=dict(zip((k.name for k in KITS),pool.map(check,KITS)))
    (ROOT/'checks').mkdir(exist_ok=True)
    (ROOT/'checks'/'wire-check.json').write_text(json.dumps(data,indent=2))
    assert all(not d['failures'] for d in data.values())
