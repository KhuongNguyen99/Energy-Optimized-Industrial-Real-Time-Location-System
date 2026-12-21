"""0.4 mm R10 FFF review. Local G-code is disposable, never sent to a machine.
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
def bridge_review(text):
    x=y=e=z=0.;role='';spans=[]
    for line in text.splitlines():
        if line.startswith(';Z:'):z=float(line[3:])
        if line.startswith(';TYPE:'):role=line[6:]
        if line.startswith('G92 E'):e=float(line.split()[1][1:]);continue
        if not line.startswith(('G1 ','G0 ')):continue
        p={k:float(v) for k,v in re.findall(r'([XYE])([-.\d]+)',line.split(';')[0])}
        a,b,f=p.get('X',x),p.get('Y',y),p.get('E',e)
        if 'bridge' in role.lower() and f>e and (a!=x or b!=y):
            spans.append({'length_mm':round(math.hypot(a-x,b-y),3),'z':z,'from_mm':[x,y],'to_mm':[a,b],'role':role})
        x,y,e=a,b,f
    longest=max((s['length_mm'] for s in spans),default=0.)
    return {'extrusions':len(spans),'longest_mm':longest,'major_spans':[s for s in spans if s['length_mm']>8.],
            'review_threshold_mm':8.}
def bridge_backing(layers,review):
    """Measure longest bridge interval without a previous-layer extrusion.

    Path centers within 0.45 mm count as backed: two adjacent 0.45 mm beads
    can touch at that centerline separation. This is a toolpath estimate.
    """
    worst=0.;least_backed=1.;free=[]
    cache={}
    for span in review['major_spans']:
        z=round(span['z']-.15,3)
        if z not in cache:
            previous=np.asarray(layers.get(z,[]),dtype=float).reshape(-1,2,2)
            cache[z]=(previous,previous[:,1]-previous[:,0])
        previous,delta=cache[z]
        n=int(math.ceil(span['length_mm']/.2))+1
        start=np.asarray(span['from_mm']);end=np.asarray(span['to_mm'])
        sample=start+np.linspace(0,1,n)[:,None]*(end-start)
        if len(previous):
            q=sample[:,None,:]-previous[None,:,0,:]
            length2=np.maximum((delta*delta).sum(axis=1),1e-10)
            t=np.clip((q*delta[None,:,:]).sum(axis=2)/length2[None,:],0,1)
            distance=np.linalg.norm(q-t[:,:,None]*delta[None,:,:],axis=2).min(axis=1)
            unbacked=distance>.45
        else:unbacked=np.ones(n,dtype=bool)
        change=np.diff(np.r_[0,unbacked.astype(int),0])
        first=np.where(change==1)[0];last=np.where(change==-1)[0]
        length=max((b-a for a,b in zip(first,last)),default=0)*span['length_mm']/(n-1)
        worst=max(worst,length);least_backed=min(least_backed,1-float(unbacked.mean()))
        if length>8.:free.append({**span,'longest_unbacked_mm':round(length,3)})
    return {'longest_unbacked_mm':round(worst,3),'least_backed_fraction':round(least_backed,3),
            'spans_over_8_mm_unbacked':free,'contact_tolerance_mm':.45}
def unsupported_islands(layers):
    """Find extrusion islands with no contact to the preceding layer.

    A 0.5 mm raster and one-cell tolerance account for 0.45 mm bead width and
    layer-to-layer perimeter shifts. The first layer is supported by the bed.
    """
    previous=None; unsupported=[]; checked_components=0
    def expanded(a):
        b=a.copy()
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if dx or dy:
                    ys=slice(max(0,dy),min(361,361+dy))
                    xs=slice(max(0,dx),min(361,361+dx))
                    src_y=slice(max(0,-dy),min(361,361-dy))
                    src_x=slice(max(0,-dx),min(361,361-dx))
                    b[ys,xs]|=a[src_y,src_x]
        return b
    for z,lines in sorted(layers.items()):
        segments=np.asarray(lines,dtype=float).reshape(-1,2,2)
        lengths=np.linalg.norm(segments[:,1]-segments[:,0],axis=1)
        samples=np.maximum(2,np.ceil(lengths/.35).astype(int)+1)
        indexes=np.repeat(np.arange(len(segments)),samples)
        starts=np.repeat(np.cumsum(samples)-samples,samples)
        fractions=(np.arange(len(indexes))-starts)/(samples[indexes]-1)
        xy=segments[indexes,0]+fractions[:,None]*(segments[indexes,1]-segments[indexes,0])
        cells=np.rint(xy*2).astype(int)
        assert ((cells>=0)&(cells<361)).all(), (z,cells.min(axis=0),cells.max(axis=0))
        occupied=np.zeros((361,361),dtype=bool)
        occupied[cells[:,1],cells[:,0]]=True
        occupied=expanded(occupied)
        if previous is not None:
            candidates=occupied & ~previous
            visited=np.zeros_like(occupied)
            for sy,sx in zip(*np.nonzero(candidates)):
                if visited[sy,sx]:continue
                stack=[(int(sy),int(sx))];visited[sy,sx]=True
                supported=False;size=0;sum_y=0;sum_x=0
                while stack:
                    y,x=stack.pop();size+=1;sum_y+=y;sum_x+=x
                    supported|=bool(previous[y,x])
                    for ny in range(max(0,y-1),min(361,y+2)):
                        for nx in range(max(0,x-1),min(361,x+2)):
                            if occupied[ny,nx] and not visited[ny,nx]:
                                visited[ny,nx]=True;stack.append((ny,nx))
                checked_components+=1
                if not supported:
                    unsupported.append({'layer_z':z,'center_mm':[round(sum_x/size/2,2),round(sum_y/size/2,2)],'area_cells':size})
        previous=expanded(occupied)
    assert not unsupported, f'unsupported extrusion islands: {unsupported[:12]}'
    return {'checked':True,'candidate_components':checked_components,'unsupported':unsupported,'raster_mm':0.5}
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
def slice_file(p,cli_args=args,tag=''):
    point=p.stem
    key=str(p.relative_to(P)).replace('\\','/')
    dest=DIR/(key.replace('/','_')+tag+'.gcode')
    q=subprocess.run([S,*cli_args,'-o',str(dest),str(p)],capture_output=True,text=True,errors='replace')
    assert not q.returncode,(p,q.stdout,q.stderr)
    txt=dest.read_text(errors='replace')
    layers,roles=paths(txt)
    bridge=bridge_review(txt)
    res={'input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'layers':len(layers),'last_z':max(layers),
         'slicer':txt.split(' on 20',1)[0].strip('; '),'roles':roles,
         'warnings':[l for l in (q.stdout+q.stderr).splitlines() if 'warn' in l.lower() or 'error' in l.lower()],
         'bridges':{**bridge,'backing':bridge_backing(layers,bridge)}}
    if point=='Deck':
        info=json.loads((ROOT/'source'/'scene'/p.parent.name/'layout.json').read_text())
        hooks=[r for r in info['retainers'] if r['kind']=='deck']
        assert len(hooks)==6
        origin=np.array([90-(info['left']+info['right'])/2,90+(info['top']+info['end'])/2])
        res['sections']=[inspect(layers,origin+[r['x'],-r['v']],r['angle'],r['length'],r['root'],zero=1.35) for r in hooks]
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
            if part in ('Lid','Keeper'):continue
            info=json.loads((ROOT/'source'/'scene'/variant/'layout.json').read_text())
            origin=np.array(box['placement']['translation_mm'][:2])+[-info['left'],info['end']]
            if part=='Base':
                sections=bases(layers,origin,info['retainers'])
                field='base_sections'
            else:
                sections=[inspect(layers,origin+[r['x'],-r['v']],r['angle'],r['length'],r['root'],zero=1.35) for r in info['retainers'] if r['kind']=='deck']
                field='sections'
            res.setdefault(field,[]).extend(dict(g,object=label,variant=variant) for g in sections)
    res['islands']=unsupported_islands(layers)
    print(key,res['layers'],res['warnings'],[(r['layer_count'],r['min_lower_crossings'],r['closest_path_to_open_side_mm']) for r in res.get('base_sections',[])],flush=True)
    return res
if __name__=='__main__':
    files=[*sorted(P.glob('*/Base.stl')),*sorted(P.glob('*/Deck.stl')),*sorted(P.glob('*/Keeper.stl')),
           *sorted(P.glob('*/Lid.stl')),*sorted(P.glob('*/*.3mf'))]
    results={p.relative_to(P).as_posix():slice_file(p) for p in files}
    assert len(results)==19 and all(not v['warnings'] for v in results.values())
    extra=list(args)
    for option in ('--top-solid-layers','--bottom-solid-layers'):
        extra[extra.index(option)+1]='8'
    alternatives={p.relative_to(P).as_posix():slice_file(p,extra,'-solid8') for p in
                  (P/'Tag-300'/'Keeper.stl',P/'By-color'/'Red-deck-keepers-print-once.3mf')}
    (ROOT/'checks'/'slice-check.json').write_text(json.dumps(dict(scope='PrusaSlicer 0.4 mm toolpath continuity, unsupported islands, bridge backing, and hook midspans. No structural or print-strength prediction. Centers are coordinates, not bead boundaries.',arguments=args,files=results,
        alternatives={'top_bottom_8':{'arguments':extra,'files':alternatives}}),indent=2))


