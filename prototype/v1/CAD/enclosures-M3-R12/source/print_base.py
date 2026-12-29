"""Single-object 3MF round-trip, no-support trial slice and path checks at both returns."""
from pathlib import Path
import json, shutil, sys, hashlib, subprocess
import numpy as np
import plate
import slice_check as sc
from filaments import filaments

ROOT=Path(__file__).resolve().parents[1]
STL=ROOT/'Print'/'Anchor-2200'/'Base.stl'
NAME='Anchor-2200-R12-Base'
MF=ROOT/'Print'/(NAME+'.3mf')

def plate_job():
    vertices,faces=plate.read_binary_stl(STL)
    info=plate.validate_mesh(vertices,faces,NAME)
    assert np.allclose(info['size_mm'],[62.7,79.2,14.6],atol=1e-4)
    bounds=np.array(info['bounds_mm'])
    shift=np.r_[90-bounds.mean(axis=0)[:2],0.]
    job=[dict(name=NAME,mesh=(vertices,faces),color_index=0,
              placement=dict(translation_mm=shift.tolist(),bounds_mm=(bounds+shift).tolist()))]
    colors=[filaments('Anchor-2200')['Base']]
    plate.write_3mf(MF,job,colors)
    info['round_trip']=plate.verify_3mf(MF,job,colors,180.,5.)
    info['3mf_sha256']=hashlib.sha256(MF.read_bytes()).hexdigest()
    return info

def check_paths(p):
    # Keep the original profile and center used to validate the R11 family.
    dest=sc.DIR/(p.name+'.gcode')
    proc=subprocess.run([sc.S,*sc.args,'-o',str(dest),str(p)],capture_output=True,text=True,errors='replace')
    assert proc.returncode==0,proc.stderr
    text=dest.read_text(errors='replace')
    layers,roles=sc.paths(text)
    islands=sc.unsupported_islands(layers)
    bridges=sc.bridge_review(text)
    bridges['backing']=sc.bridge_backing(layers,bridges)
    layout=json.loads((ROOT/'source'/'scene'/'Anchor-2200'/'layout.json').read_text())
    origin=np.array([90-(layout['left']+layout['right'])/2,90+(layout['top']+layout['end'])/2])
    clamps=sc.bases(layers,origin,layout['retainers'])
    assert len(clamps)==4
    checks={}
    for key,x in [('left',37.40),('right',49.50)]:
        section=[]
        for z,extrusions in sorted(layers.items()):
            if not 2.25<=z<=6.0:continue
            lines=np.asarray(extrusions).reshape(-1,2,2)-origin
            u=lines[:,:,0]-x
            mask=(u.min(axis=1)<=0)&(u.max(axis=1)>0)
            u=u[mask]
            v=-lines[mask,:,1]
            cross=v[:,0]-u[:,0]*(v[:,1]-v[:,0])/(u[:,1]-u[:,0])
            rows=sorted(set(np.round(cross[(cross>63.79)&(cross<64.76)],3).tolist()))
            section.append([z,rows])
        checks[key]=dict(layer_count=len(section),min_roads=min(len(r) for z,r in section),paths_x_v=[x,section])
        print(p.name,key,len(section),checks[key]['min_roads'],flush=True)
        assert len(section)==26 and checks[key]['min_roads']>=2,(key,section)
    return dict(slicer=text.split(' on 20',1)[0].strip('; '),profile=sc.args,layers=len(layers),
                last_z=max(layers),roles=roles,unsupported_islands=islands,bridges=bridges,
                input_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                warnings=[s for s in (proc.stdout+proc.stderr).splitlines() if 'warn' in s.lower() or 'error' in s.lower()],
                clamp_count=len(clamps),stops=checks)

if __name__=='__main__':
    info=plate_job()
    print(info,flush=True)
    for p in [STL,MF]:
        info[p.name]=check_paths(p)
    (ROOT/'checks'/'print.json').write_text(json.dumps(info,indent=2)+'\n')
