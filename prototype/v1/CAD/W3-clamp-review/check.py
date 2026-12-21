from draft import *
import subprocess,numpy as np
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def clearance_and_entry():
    base=cq.importers.importStep(str(out/'proposed-base.step')).solids().val()
    wires,_,items,_=b.harness(kit)
    comparison=sorted(cq.importers.importStep(str(r7/'CAD/Tag-300.step')).solids().vals(),key=lambda s:s.BoundingBox().zmin)
    deck=comparison[1]
    assert base.isValid()
    f,v,z=b.switch_pos(kit)
    entry=b.box(f-3.51,v-4.41,z,f+.01,v+4.41,kit.split+1.)
    refs={**wires,**b.rear_refs(kit),'Switch insertion':entry}
    gaps={n:round(base.distance(s),6) for n,s in refs.items()}
    print('Gaps',gaps,flush=True)
    assert all(gaps['W'+str(i)]>=.10 for i in range(1,6)) and gaps['W3']>=.26
    for n,sh in {**refs,'deck':deck}.items():
        if gaps.get(n,0.)>0:continue
        assert sum(abs(s.Volume()) for s in sh.intersect(base).Solids())<1e-5,n
    local=base.intersect(b.box(X-6,mid-6,D-2,X+6,mid+6,D+6))
    neighborhood=round(local.distance(deck),5)
    # The separate switch fence attains z=split-0.1. Isolate the two W3 roofs
    # for their own 0.375 mm target. Keep the full neighborhood for probe motion.
    clip=local.intersect(b.box(X-3.,a-.02,D-.01,X+3.,e+.02,D+4))
    assert len(clip.Solids())==2
    headroom=round(clip.distance(deck),5)
    print('Deck local',headroom)
    assert headroom>=.375
    def probe(a,h):
        axis=V(-sin(math.radians(a)),-cos(math.radians(a)),0.)
        return cq.Solid.makeCylinder(.7,7.,V(X,-mid,D+h)-axis*3.5,axis)
    stages=[]
    for start,end,n in [((60.,3.8),(60.,.12),36),((60.,.12),(0.,.12),52),((0.,.12),(0.,0.),3)]:
        ds=[local.distance(probe(*s)) for s in np.linspace(start,end,n+1)]
        travel=abs(start[1]-end[1])/(2*n)+2*math.hypot(3.5,.70)*sin(abs(start[0]-end[0])*pi/(720*n))
        stages.append(dict(start=start,end=end,intervals=n,min_sampled_mm=round(min(ds),5),bounded_gap_mm=math.floor((min(ds)-travel-.0001)*1000)/1000))
    obs=len(local.intersect(probe(0,1.4)).Solids())
    print('Local entry',stages,'lift hits',obs,flush=True)
    assert min(s['bounded_gap_mm'] for s in stages)>.04 and obs==2
    return dict(base_to_component_mm=gaps,surroundings_to_deck_mm=neighborhood,hook_to_deck_mm=headroom,insert_7mm_local_probe=stages,lift_intersections=obs)
def slicing():
    import slice_check as sl
    result={}
    for f,offset in [(here/'W3-sample.stl',np.array([90-X,90+mid])),(out/'proposed-base.stl',np.array([90-(kit.right+b.L)/2,90+(kit.end+b.T)/2]))]:
        gc=out/(f.stem+'.gcode')
        q=subprocess.run([sl.S,*sl.args,'-o',str(gc),str(f)],capture_output=True,text=True,errors='replace')
        assert q.returncode==0,(q.stdout,q.stderr)
        warnings=[l for l in (q.stdout+q.stderr).splitlines() if 'warn' in l.lower() or 'error' in l.lower()]
        paths,roles=sl.paths(gc.read_text(errors='replace'))
        secs=sl.bases(paths,offset,new)
        print(f.name,[(s['layer_count'],s['min_lower_crossings']) for s in secs],warnings,flush=True)
        assert all(s['layer_count']==14 and s['min_lower_crossings']>=3 and s['closest_path_to_open_side_mm']<0 for s in secs) and not warnings
        result[f.name]=dict(sha256=sha(f),sections=secs,warnings=warnings)
    return result
if __name__=='__main__':
    r={'scope':'Tag-300 W3 design review only. Local CAD and slicer checks, no printed prototype. Nominal 1.40 mm insulation, 0.4 mm nozzle, 0.15 mm layer, 4 perimeters, 0.45 mm nominal width, supports off.', 'previous':old,'proposal':new,'sample_step_sha256':sha(here/'W3-sample.step'),'source':sha(here/'draft.py'),'print':slicing(),'fit':clearance_and_entry()}
    (here/'Checks.json').write_text(json.dumps(r,indent=2))

