"""0.4 mm FFF geometry review only. Local G-code is disposable, never sent to a machine.
Slicer XY coordinates use the center of the bounding box at 90,90.
"""
from pathlib import Path
import re,math,json,hashlib,subprocess,sys
from collections import defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'Print';DIR=ROOT/'work'/'slice';DIR.mkdir(exist_ok=True,parents=True)
S=sys.argv[1] if len(sys.argv)>1 else 'C:/Program Files/Prusa3D/PrusaSlicer/prusa-slicer-console.exe'
args=('--nozzle-diameter 0.4 --layer-height 0.15 --first-layer-height 0.15 --perimeters 4 '
      '--perimeter-generator arachne --fill-density 25% --top-solid-layers 6 --bottom-solid-layers 6 '
      '--extrusion-width 0.45 --external-perimeter-extrusion-width 0.45 --perimeter-extrusion-width 0.45 '
      '--first-layer-extrusion-width 0.45 --skirts 0 --center 90,90 --no-support-material --export-gcode').split()
def paths(text):
    x=y=e=z=0.; typ='';layers=defaultdict(list); roles=set()
    for l in text.splitlines():
        if l.startswith(';Z:'):z=float(l[3:])
        if l.startswith(';TYPE:'):typ=l[6:];roles.add(typ)
        if l.startswith('G92 E'):e=float(l.split()[1][1:]);continue
        if not l.startswith(('G1 ','G0 ')): continue
        p={k:float(v) for k,v in re.findall(r'([XYE])([-.\d]+)',l.split(';')[0])}
        a=p.get('X',x);b=p.get('Y',y);f=p.get('E',e)
        if z>0 and f>e and (a!=x or b!=y): layers[z].append((x,y,a,b))
        x,y,e=a,b,f
    assert len(layers)>10 and not any('Support material' in x for x in roles)
    return layers,sorted(roles)
def bases(paths,origin,hooks):
    return [dict(wire=h['wire'],**inspect(paths,origin+[h['x'],-h['v']],h['angle'],h['length'],h['root'],
                 h['z'],h['height_mm'],h['pair'])) for h in hooks if h['kind']=='base']
def inspect(paths,center,ang,length,root,zero=1.8,height=1.95,pitch=0.):
    # Independently intersect extruding segments with a transverse station at hook midspan.
    t=math.radians(ang); v=np.array([math.cos(t),-math.sin(t)])
    q=root*np.array([-math.sin(t),-math.cos(t)])
    spans=[]
    for z,lines in sorted(paths.items()):
        if z-.075 < zero-1e-6 or z-.075>zero+height-.00001:continue
        lines=np.asarray(lines).reshape(-1,2,2)-center
        X=lines@v;Y=lines@q
        use=(np.min(X,axis=1)<=0)&(np.max(X,axis=1)>0)
        X=X[use];Y=Y[use]
        widths=Y[:,0]-X[:,0]*(Y[:,1]-Y[:,0])/(X[:,1]-X[:,0])
        widths=np.unique(widths[(widths>-.55)&(widths<(4.025 if pitch else 2.875)+pitch*.5)].round(3))
        if len(widths):spans.append(dict(layer_z=z,centers_mm=widths.tolist()))
    # The tiny apex may fall below one extrusion width. Check the layers from the root through the curl.
    first=math.ceil((zero+.075-1.e-6)/.15)*.15
    assert len(spans)>=int(height/.15)-1 and all(abs(r['layer_z']-(first+i*.15))<.001 for i,r in enumerate(spans)),spans
    near=[i for i in spans if i['layer_z']<=first+.46]
    assert all(len(s['centers_mm'])>=2 for s in near),near
    tip=min(min(s['centers_mm']) for s in spans)
    assert tip<.15,spans
    return dict(layer_count=len(spans),min_lower_crossings=min(len(s['centers_mm']) for s in near),
                closest_path_to_open_side_mm=tip,section=spans)
def slice_file(p):
    point=p.stem
    key=str(p.relative_to(P)).replace('\\','/')
    dest=DIR/(key.replace('/','_')+'.gcode')
    q=subprocess.run([S,*args,'-o',str(dest),str(p)],capture_output=True,text=True,errors='replace')
    assert not q.returncode,(p,q.stdout,q.stderr)
    txt=dest.read_text(errors='replace')
    layers,roles=paths(txt)
    res={'input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'layers':len(layers),'last_z':max(layers),
         'slicer':txt.split(' on 20',1)[0].strip('; '),'roles':roles,
         'warnings':[l for l in (q.stdout+q.stderr).splitlines() if 'warn' in l.lower() or 'error' in l.lower()]}
    if point=='Deck':
        info=json.loads((ROOT/'source'/'scene'/p.parent.name/'layout.json').read_text())
        hooks=[r for r in info['retainers'] if r['kind']=='deck']
        assert len(hooks)==6
        origin=np.array([90-(info['left']+info['right'])/2,90+(info['top']+info['end'])/2])
        res['sections']=[inspect(layers,origin+[r['x'],-r['v']],r['angle'],r['length'],r['root']) for r in hooks]
    if point=='Base':
        info=json.loads((ROOT/'source'/'scene'/p.parent.name/'layout.json').read_text())
        origin=np.array([90-(info['left']+info['right'])/2,90+(info['top']+info['end'])/2])
        res['base_sections']=bases(layers,origin,info['retainers'])
    if p.suffix=='.3mf':
        # Test both the original per-case plates and the single-spool runs.
        kit=p.stem
        single=p.parent.name=='By-color'
        boxes=json.loads((ROOT/'source'/'plate-check.json').read_text())['by_color' if single else 'variants'][kit]['parts']
        xy=np.asarray([v for layer in layers.values() for v in layer]).reshape(-1,2,2)
        counts={}
        for name,box in boxes.items():
            low,high=np.array(box['placement']['bounds_mm'])[:,:2]
            use=((xy>=low-.001)&(xy<=high+.001)).all(axis=(1,2))
            assert use.sum()>500
            counts[name]=int(use.sum())
        assert sum(counts.values())==len(xy),counts
        res['extrusions_in_each_footprint']=counts
        for label,box in boxes.items():
            variant=box['variant'] if single else kit
            part=box['part'] if single else label
            if part=='Lid':continue
            info=json.loads((ROOT/'source'/'scene'/variant/'layout.json').read_text())
            origin=np.array(box['placement']['translation_mm'][:2])+[-info['left'],info['end']]
            if part=='Base':
                sections=bases(layers,origin,info['retainers'])
                field='base_sections'
            else:
                sections=[inspect(layers,origin+[r['x'],-r['v']],r['angle'],r['length'],r['root']) for r in info['retainers'] if r['kind']=='deck']
                field='sections'
            res.setdefault(field,[]).extend(dict(g,object=label,variant=variant) for g in sections)
    if point=='26AWG-fit':
        test=json.loads((ROOT/'checks/coupon-layout.json').read_text())
        res['base_sections']=bases(layers,np.array([80,118.5]),test)
        res['sections']=[inspect(layers,np.array([90+t,118.5-v]),0,ln,s)
                         for v,t,ln,s in [(4,-3,3,-1),(4,2.75,2.5,1),(11,-2.15,1.8,-1),(11,2.15,1.8,1)]]
    print(key,res['layers'],res['warnings'],[(r['layer_count'],r['min_lower_crossings'],r['closest_path_to_open_side_mm']) for r in res.get('base_sections',[])],flush=True)
    return res
if __name__=='__main__':
    files=[P/'26AWG-fit.stl',*sorted(P.glob('*/Deck.stl')),*sorted(P.glob('*/Base.stl')),*sorted(P.glob('*/Lid.stl')),*sorted(P.glob('*/*.3mf'))]
    results={p.relative_to(P).as_posix():slice_file(p) for p in files}
    assert len(results)==17 and all(not v['warnings'] for v in results.values())
    (ROOT/'checks'/'slice-check.json').write_text(json.dumps(dict(scope='PrusaSlicer toolpath continuity at hook midspan, no structural or print-strength prediction. Centers are coordinates, not bead boundaries.',arguments=args,files=results),indent=2))


