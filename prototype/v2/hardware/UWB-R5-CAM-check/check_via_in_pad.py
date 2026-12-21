"""Independent KiCad X2 CAM geometry check. Requires Python + shapely.

Coordinates are the unmirrored Gerber/drill coordinates in mm. All plated holes
are candidates: this tag has no through-hole components, and ComponentDrill
includes the U2 thermal holes. The original drill classification is preserved.
Every outer-layer SMDPad/HeatsinkPad flash, mask opening and paste opening is
checked. ViaPad copper contact is reported separately from drilled-hole contact.
This deliberately fails closed on unsupported pad/opening geometry.
"""
import argparse, ast, hashlib, json, math, re, sys, tempfile
from pathlib import Path
from shapely import affinity
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union

EPS = 0.00001  # 10 nm acceptance guard, greater than circle tessellation error
RES = 256

def disk(x, y, r):
    return Point(x, y).buffer(r, quad_segs=RES)

def expression(s, variables):
    s = re.sub(r'\$(\d+)', lambda m: str(variables.get(int(m[1]), 0)), s)
    s = s.replace('x', '*').replace('X', '*')
    tree = ast.parse(s, mode='eval')
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (float, int)): return n.value
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            return ev(n.operand) * (-1 if isinstance(n.op, ast.USub) else 1)
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Add): return a+b
            if isinstance(n.op, ast.Sub): return a-b
            if isinstance(n.op, ast.Mult): return a*b
            if isinstance(n.op, ast.Div): return a/b
        raise ValueError('Unsupported macro expression: '+s)
    return ev(tree)

def macro_shape(body, parameters):
    variables = dict(enumerate(parameters, 1)); result = Polygon()
    for line in body:
        if not line or line.startswith('0'): continue
        if line.startswith('$'):
            k, val = line.split('='); variables[int(k[1:])] = expression(val, variables); continue
        p = [expression(v, variables) for v in line.split(',')]
        code = int(p[0]); exposure = p[1]; rotation = 0
        if code == 1:
            g = disk(p[3], p[4], p[2]/2); rotation = p[5] if len(p)>5 else 0
        elif code == 4:
            n = int(p[2]); g = Polygon([(p[3+i*2],p[4+i*2]) for i in range(n+1)])
            rotation = p[5+2*n]
        elif code == 20:
            x1,y1,x2,y2 = p[3:7]; length = math.hypot(x2-x1,y2-y1)
            if not length: raise ValueError('Zero length vector macro')
            nx,ny = -(y2-y1)/length*p[2]/2,(x2-x1)/length*p[2]/2
            g=Polygon([(x1+nx,y1+ny),(x2+nx,y2+ny),(x2-nx,y2-ny),(x1-nx,y1-ny)])
            rotation=p[7]
        elif code in (21,22):
            w,h,x,y=p[2:6]
            g=box(x-w/2,y-h/2,x+w/2,y+h/2) if code==21 else box(x,y,x+w,y+h)
            rotation=p[6]
        elif code == 5:
            n,x,y,d,rotation=p[2:7]
            g=Polygon([(x+d/2*math.cos(i*math.tau/int(n)),y+d/2*math.sin(i*math.tau/int(n))) for i in range(int(n))])
        else: raise ValueError(f'Unsupported aperture macro primitive {code}')
        g=affinity.rotate(g, rotation, origin=(0,0))
        result = result.union(g) if exposure else result.difference(g)
    if not result.is_valid: raise ValueError('Invalid macro geometry')
    return result

def aperture(kind, p, macros):
    if kind in macros: return macro_shape(macros[kind],p)
    if kind=='C': g=disk(0,0,p[0]/2); hole=p[1:]
    elif kind=='R': g=box(-p[0]/2,-p[1]/2,p[0]/2,p[1]/2); hole=p[2:]
    elif kind=='O':
        w,h=p[:2]; r=min(w,h)/2
        ends=[(-(w-h)/2,0),((w-h)/2,0)] if w>=h else [(0,-(h-w)/2),(0,(h-w)/2)]
        g=LineString(ends).buffer(r,quad_segs=RES); hole=p[2:]
    elif kind=='P':
        n=int(p[1]); rot=p[2] if len(p)>2 else 0
        g=affinity.rotate(Polygon([(p[0]/2*math.cos(i*math.tau/n),p[0]/2*math.sin(i*math.tau/n)) for i in range(n)]),rot,origin=(0,0)); hole=p[3:]
    else: raise ValueError('Unsupported aperture '+kind)
    if hole:
        h=disk(0,0,hole[0]/2) if len(hole)==1 else box(-hole[0]/2,-hole[1]/2,hole[0]/2,hole[1]/2)
        g=g.difference(h)
    return g

def gerber(path, copper=False):
    source=path.read_text(); macros={}; aps={}; flashes=[]; function=''; attrs={}
    x=y=0; selected=None; op=2; decimals=None; angle=0; mirror='N'; scale=1; region=False; polarity='D'; interpolation=1
    tokens=re.findall(r'%[^%]*%|[^%*]+\*',source,re.S)
    for raw in tokens:
        t=raw.strip().strip('%').strip().rstrip('*')
        if t.startswith('AM'):
            bits=t.split('*'); macros[bits[0][2:]]=[v.strip() for v in bits[1:] if v.strip()]; continue
        if t.startswith('G04 #@! '): t=t[8:]
        if t.startswith('G04'): continue
        if t.startswith('TA.AperFunction,'): function=t.split(',',1)[1]; continue
        if t.startswith('TO.'):
            key,_,value=t.partition(','); attrs[key]=value; continue
        if t.startswith('TD'):
            if t=='TD': function=''; attrs={}
            elif t=='TD.AperFunction': function=''
            else: attrs.pop('TO.'+t[3:],None)
            continue
        if t.startswith('TF.'): continue
        if t.startswith('FS'):
            m=re.fullmatch(r'FSLAX(\d)(\d)Y\1\2',t)
            if not m: raise ValueError('Unsupported coordinate format '+t)
            decimals=int(m[2]); continue
        if t.startswith('MO'):
            if t!='MOMM': raise ValueError('Only metric Gerbers supported')
            continue
        if t.startswith('ADD'):
            m=re.fullmatch(r'ADD(\d+)([^,]+)(?:,(.*))?',t)
            if not m: raise ValueError('Bad aperture '+t)
            aps[int(m[1])]=(aperture(m[2],[float(v) for v in m[3].split('X')] if m[3] else [],macros),function); continue
        if t.startswith('LP'): polarity=t[2:]; continue
        if t.startswith('LR'): angle=float(t[2:]); continue
        if t.startswith('LM'): mirror=t[2:]; continue
        if t.startswith('LS'): scale=float(t[2:]); continue
        if t in ('G36','G37'):
            region=t=='G36'
            if not copper: raise ValueError('Region openings require a full CAM renderer')
            continue
        if t in ('G01','G02','G03'): interpolation=int(t[1:]); continue
        if t in ('G74','G75','M02'): continue
        m=re.fullmatch(r'D(\d+)',t)
        if m and int(m[1])>=10: selected=int(m[1]); continue
        if re.match(r'G0[123]',t): interpolation=int(t[1:3]); t=t[3:]
        if re.match(r'[XYDIJ]',t):
            data=dict(re.findall(r'([XYDIJ])([+-]?\d+)',t))
            if decimals is None: raise ValueError('Missing coordinate format')
            x=float(data['X'])/10**decimals if 'X' in data else x
            y=float(data['Y'])/10**decimals if 'Y' in data else y
            op=int(data['D']) if 'D' in data else op
            if selected is None: continue
            g,af=aps[selected]
            relevant=not copper or af.startswith(('SMDPad','HeatsinkPad','ViaPad'))
            if region or not relevant: continue
            if op==1: raise ValueError(f'Unsupported stroked pad/opening in {path.name}: {t}')
            if op==3:
                if polarity!='D': raise ValueError('Clear pad/opening needs a full CAM renderer')
                if mirror not in ('N','X','Y','XY'): raise ValueError('Bad mirror '+mirror)
                shape=affinity.scale(g,xfact=-scale if 'X' in mirror else scale,yfact=-scale if 'Y' in mirror else scale,origin=(0,0))
                shape=affinity.rotate(shape,angle,origin=(0,0)); shape=affinity.translate(shape,x,y)
                flashes.append(dict(x=x,y=y,aperture=selected,function=af,attrs=dict(attrs),shape=shape))
            continue
        if t: raise ValueError(f'Unsupported Gerber command {t[:100]}')
    if not flashes: raise ValueError('No pad/opening flashes: '+str(path))
    return flashes

def drills(path):
    tools={}; kind=None; selected=None; holes=[]
    for line in path.read_text().splitlines():
        if 'TA.AperFunction' in line: kind=line.rsplit(',',1)[1]
        m=re.fullmatch(r'T(\d+)C([\d.]+)',line)
        if m: tools[int(m[1])]=(float(m[2]),kind); continue
        m=re.fullmatch(r'T(\d+)',line)
        if m: selected=int(m[1]); continue
        m=re.fullmatch(r'X([+-]?[\d.]+)Y([+-]?[\d.]+)',line)
        if m:
            d,k=tools[selected]
            if k not in ('ViaDrill','ComponentDrill'): raise ValueError('Unclassified drill tool')
            holes.append(dict(x=float(m[1]),y=float(m[2]),diameter=d,kind=k)); continue
        if line.startswith(('X','Y','G85','G00','G01','G02','G03')): raise ValueError('Unsupported drill motion '+line)
    if 'METRIC' not in path.read_text(): raise ValueError('Only metric decimal drill supported')
    if not holes: raise ValueError('No drills')
    return holes

def clearance(x,y,r,shape):
    p=Point(x,y)
    d=p.distance(shape.boundary) if shape.contains(p) else p.distance(shape)
    return (-d if shape.contains(p) else d)-r

def run(folder, prefix, output):
    drill_file=folder/(prefix+'-PTH.drl')
    if not drill_file.exists(): drill_file=folder/(prefix+'.drl')
    holes=drills(drill_file); vias=holes
    if not vias: raise ValueError('No ViaDrill holes; cannot certify')
    results=[]; summary={}; errors=[]
    for side,exts in [('F',('gtl','gts','gtp')),('B',('gbl','gbs','gbp'))]:
        copper=gerber(folder/f'{prefix}-{side}_Cu.{exts[0]}',True)
        pads=[f for f in copper if f['function'].startswith(('SMDPad','HeatsinkPad'))]
        lands=[f for f in copper if f['function'].startswith('ViaPad')]
        layers={'copper_pad':pads,'mask':gerber(folder/f'{prefix}-{side}_Mask.{exts[1]}'),'paste':gerber(folder/f'{prefix}-{side}_Paste.{exts[2]}')}
        for h in vias:
            candidates=lands if h['kind']=='ViaDrill' else [f for f in copper if f['function'].startswith('HeatsinkPad')]
            matched=[v for v in candidates if math.hypot(v['x']-h['x'],v['y']-h['y'])<EPS]
            if len(matched)!=1: errors.append(f'{side} via {h["x"]},{h["y"]} has {len(matched)} matching copper lands')
            for layer,layer_flashes in layers.items():
                # A component thermal hole's own circular land is not an SMT
                # surface pad. Retain the larger overlapping exposed pad.
                fs=[f for f in layer_flashes if layer!='copper_pad' or all(f is not m for m in matched)]
                if not fs: raise ValueError(f'No {side} {layer} geometry')
                distances=[clearance(h['x'],h['y'],h['diameter']/2,f['shape']) for f in fs]
                minimum=min(distances)
                for i,(f,d) in enumerate(zip(fs,distances)):
                    if d>EPS and d!=minimum: continue
                    row=dict(side=side,layer=layer,via_x=h['x'],via_y=h['y'],drill_diameter=h['diameter'],drill_kind=h['kind'],pad_x=f['x'],pad_y=f['y'],aperture=f['aperture'],clearance_mm=round(d,7),contact=d<=EPS,pad_attributes=f['attrs'])
                    results.append(row)
            if matched:
                land=matched[0]['shape']
                other_pads=[f for f in pads if all(f is not m for m in matched)]
                land_distances=[land.distance(f['shape']) for f in other_pads]
                for f,gap in zip(other_pads,land_distances):
                    if gap<=EPS or gap==min(land_distances):
                        drill_gap=clearance(h['x'],h['y'],h['diameter']/2,f['shape'])
                        results.append(dict(side=side,layer='via_land_to_copper_pad',via_x=h['x'],via_y=h['y'],drill_diameter=h['diameter'],drill_kind=h['kind'],pad_x=f['x'],pad_y=f['y'],aperture=f['aperture'],clearance_mm=round(gap,7),contact=gap<=EPS,pad_attributes=f['attrs'],contact_type=('drill_overlap' if drill_gap<=EPS else 'annular_only') if gap<=EPS else 'clear',drill_clearance_mm=round(drill_gap,7),overlap_area_mm2=round(land.intersection(f['shape']).area,8)))
        summary[side]={'copper_pads':len(pads),'via_lands':len(lands),'mask_openings':len(layers['mask']),'paste_openings':len(layers['paste'])}
    findings=[r for r in results if r['contact']]
    report={'pass':not findings and not errors,'units':'mm','coordinates':'Gerber absolute; bottom is not mirrored','plated_holes_checked':len(vias),'via_drills':sum(h['kind']=='ViaDrill' for h in holes),'component_drills_checked':sum(h['kind']=='ComponentDrill' for h in holes),'geometry_guard_mm':EPS,'layers':summary,'errors':errors,'findings':findings,'nearest_per_via_and_layer':results,'limitations':['This tag has no THT components: ComponentDrill thermal holes are deliberately included. On other boards genuine component leads need separate classification.','No net attributes in many KiCad CAM exports; all vias are checked regardless of power/ground/signal net.','Polygonized curves at 256 segments per quadrant, with 0.00001 mm guard.','This tests geometric nominal extents, not fabrication registration or drill wander.','Unsupported pad/opening constructs cause an error rather than a pass.']}
    inputs=[drill_file]+[folder/f'{prefix}-{side}_{layer}.{ext}' for side,exts in [('F',('gtl','gts','gtp')),('B',('gbl','gbs','gbp'))] for layer,ext in zip(('Cu','Mask','Paste'),exts)]
    report['input_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs}
    report['checker_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    output.parent.mkdir(parents=True,exist_ok=True); output.write_text(json.dumps(report,indent=2))
    for side in ('F','B'):
        for layer in ('copper_pad','mask','paste','via_land_to_copper_pad'):
            rs=[r for r in results if r['side']==side and r['layer']==layer]; near=min(rs,key=lambda r:r['clearance_mm'])
            print(f'{side} {layer}: {sum(r["contact"] for r in rs)} contacts; min {near["clearance_mm"]:.6f} mm at via ({near["via_x"]}, {near["via_y"]}) / opening ({near["pad_x"]}, {near["pad_y"]})')
    for r in findings:
        print(f'{r["side"]} {r["layer"]} via ({r["via_x"]},{r["via_y"]}) pad ({r["pad_x"]},{r["pad_y"]}) gap={r["clearance_mm"]} {r.get("contact_type", "")}')
    print(f'{len(vias)} plated holes checked (including {report["component_drills_checked"]} ComponentDrill thermal holes); {"PASS" if report["pass"] else "FAIL"}; {output}')
    if errors: print('\n'.join(errors))
    return 0 if report['pass'] else 1

def self_test():
    rect=aperture('R',[2,1],{})
    assert abs(clearance(1.2,0,.1,rect)-.1)<1e-9
    assert clearance(.95,0,.1,rect)<0
    assert clearance(1.1,0,.1,rect)<EPS
    # The drill clears but its 0.45 mm copper land touches the 2 x 1 pad.
    assert clearance(1.2,0,.1,rect)>0 and disk(1.2,0,.225).intersects(rect)
    macro=macro_shape(['21,1,2,1,0,0,90'],[])
    assert abs(clearance(0,1.2,.1,macro)-.1)<1e-9
    assert clearance(.9,0,.1,macro)>.29
    rounded=macro_shape(['4,1,4,-.4,-.9,.4,-.9,.4,.9,-.4,.9,-.4,-.9,0','1,1,.2,-.4,-.9','1,1,.2,.4,-.9','1,1,.2,.4,.9','1,1,.2,-.4,.9','20,1,.2,-.4,-.9,.4,-.9,0','20,1,.2,.4,-.9,.4,.9,0','20,1,.2,.4,.9,-.4,.9,0','20,1,.2,-.4,.9,-.4,-.9,0'],[])
    assert rounded.bounds==(-.5,-1.,.5,1.)
    assert clearance(.49,.99,.005,rounded)>0  # bounding-box false positive avoided
    # Exercise the actual RS274X parser, transforms and X2 attributes as well.
    with tempfile.TemporaryDirectory(prefix='cam-test-',dir=Path(__file__).parent) as td:
        gp=Path(td)/'fault.gbr'
        gp.write_text('%FSLAX46Y46*%\n%MOMM*%\n%AMRot*21,1,$1,$2,0,0,$3*%\n%TA.AperFunction,SMDPad,CuDef*%\n%ADD10Rot,2X1X90*%\n%TD*%\n%LPD*%\nD10*\nX0Y0D03*\n%LR90*%\nX3000000Y3000000D03*\nM02*\n')
        ff=gerber(gp,True)
        assert len(ff)==2 and ff[0]['function']=='SMDPad,CuDef'
        assert clearance(0,1.05,.1,ff[0]['shape'])<0
        assert clearance(.9,0,.1,ff[0]['shape'])>.29
        assert clearance(4.2,3,.1,ff[1]['shape'])>.09
        assert disk(4.2,3,.225).intersects(ff[1]['shape'])
        dp=Path(td)/'fault.drl'
        dp.write_text('M48\nMETRIC\n; #@! TA.AperFunction,Plated,PTH,ViaDrill\nT1C0.2\n; #@! TA.AperFunction,Plated,PTH,ComponentDrill\nT2C0.2\n%\nT1\nX0.0Y1.05\nT2\nX3.0Y3.0\nM30\n')
        hh=drills(dp)
        assert len(hh)==2 and hh[1]['kind']=='ComponentDrill'
        assert clearance(hh[1]['x'],hh[1]['y'],hh[1]['diameter']/2,ff[1]['shape'])<0
    print('Synthetic tests PASS: drill overlap, tangent, clear, annular-only, rotation, macro rounded corner, Gerber parser, ComponentDrill classification')

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__); a.add_argument('gerber_dir',type=Path,nargs='?'); a.add_argument('--prefix',default='Tag'); a.add_argument('--output',type=Path,default=Path('via_in_pad_report.json')); a.add_argument('--self-test',action='store_true'); args=a.parse_args()
    try:
        if args.self_test: self_test()
        if args.gerber_dir: sys.exit(run(args.gerber_dir,args.prefix,args.output))
        if not args.self_test: a.error('gerber_dir or --self-test required')
    except Exception as e:
        print('ERROR (not certified): '+str(e),file=sys.stderr); sys.exit(2)
