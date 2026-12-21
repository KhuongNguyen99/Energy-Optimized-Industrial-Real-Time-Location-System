"""Independent read-back of R11 base clamps; dimensions in mm.

Uses exported STEP BReps and layout data, never the geometry constructors.
The short straight insertion gauges establish only local geometric access.
They do not establish harness flexibility, printed strength or cycle life.
"""
from pathlib import Path
from hashlib import sha256
import json
import math
import cadquery as cq
from cadquery import Vector as V

ROOT = Path(__file__).resolve().parents[1]
HEIGHTS = [.075, .225, .375, .8, 1.2, 1.7, 1.95]
EPS = 1e-5


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def volume(shape):
    return sum(abs(s.Volume()) for s in shape.Solids())


def models(path):
    assembly = cq.Assembly.importStep(str(path))
    return {name.split('/')[-1]: shape.moved(loc)
            for shape, name, loc, color in assembly}


def section(shape, item, height):
    theta = math.radians(item['angle'])
    direction = V(-math.sin(theta), -math.cos(theta), 0) * item['root']
    center = V(item['x'], -item['v'], item['z'] + height)
    center += direction * (item['pair'] / 2)
    # Stop just beyond the intended outside wall; remote ribs are not this foot.
    edges = cq.Edge.makeLine(center - direction * 2, center + direction * (1.025+item['foot_mm']+.15)).intersect(shape).Edges()
    intervals = []
    for edge in edges:
        values = [(v.Center() - center).dot(direction) for v in edge.Vertices()]
        intervals.append([min(values), max(values)])
    return sorted(intervals)


def normalized(shape, first, second):
    midpoint = ((first['x'] + second['x']) / 2, -(first['v'] + second['v']) / 2, first['z'])
    return shape.translate(tuple(-v for v in midpoint)).rotate((0, 0, 0), (0, 0, 1), first['angle'])


def local_motion(base, obstacles, separation, gap, length=7., approach=60.):
    # The gauge crosses the midpoint of both hooks but ends locally.
    assert length > separation
    clip = cq.Solid.makeBox(length + 3, length + 3, 7, V(-(length + 3)/2, -(length + 3)/2, -1.6))
    parts = {'Base': base.intersect(clip)}
    for name, shape in obstacles.items():
        piece = shape.intersect(clip)
        if piece.Solids():
            parts[name] = piece
    environment = cq.Compound.makeCompound(list(parts.values()))

    def probe(angle, rise):
        rad = math.radians(angle)
        axis = V(math.cos(rad), -math.sin(rad), 0)
        return cq.Solid.makeCylinder(.7, length, V(0, 0, rise) - axis * (length / 2), axis)

    stages = []
    for start, end, count in [((approach, 3.8), (approach, .12), 32), ((approach, .12), (0., .12), 48), ((0., .12), (0., 0.), 3)]:
        distances = []
        for index in range(count + 1):
            angle, rise = [a + (b-a)*index/count for a, b in zip(start, end)]
            distances.append(environment.distance(probe(angle, rise)))
        radius = math.hypot(length/2, .7)
        bound = abs(start[1]-end[1])/(2*count) + 2*radius*math.sin(math.radians(abs(start[0]-end[0]))/(4*count))
        worst = distances.index(min(distances))
        worst_pose = [a + (b-a)*worst/count for a,b in zip(start,end)]
        blockers = [name for name,shape in parts.items() if shape.distance(probe(*worst_pose))<1e-6] if min(distances)<1e-6 else []
        stages.append(dict(start_angle_rise=start, end_angle_rise=end, intervals=count,
                           sampled_min_gap_mm=round(min(distances), 6),
                           continuous_gap_lower_bound_mm=round(min(distances)-bound-.0001, 6),
                           minimum_gap_pose_angle_rise=worst_pose, blocking_parts=blockers))
    lifted = probe(0, 1.4)
    blocked = []
    for station in (-separation/2, separation/2):
        window = cq.Solid.makeBox(.5, 10, 4, V(station-.25, -5, 0))
        blocked.append(round(volume(base.intersect(window).intersect(lifted)), 7))
    return dict(probe_diameter_mm=1.4, probe_length_mm=length, approach_angle_degrees=approach, stages=stages,
                seated_gap_mm=round(environment.distance(probe(0, 0)), 6),
                upward_lift_intersection_at_each_hook_mm3=blocked,
                passed=min(v['continuous_gap_lower_bound_mm'] for v in stages)>.04 and min(blocked)>EPS)


def main():
    errors = []
    output = dict(scope='Actual R11 exported base and Wired STEP. Lower widths and inner profiles are compared to the tag; anchor widths/lengths may be reduced. W1/W2 base pairs are checked for unchanged layout and local STEP geometry against R10. W3 insertion is a local 1.40 mm diameter straight gauge with the deck removed and nearby installed components present. Full terminated harness motion, print tolerance, force, stiffness and fatigue are unverified.',
                  sample_heights_above_wire_mm=HEIGHTS, kits={})
    reference = None
    for kit in ('Tag-300', 'Anchor-800', 'Anchor-2200'):
        path = ROOT/'CAD'/f'{kit}.step'
        wired_path = ROOT/'CAD'/f'{kit}-Wired.step'
        layout_path = ROOT/'source'/'scene'/kit/'layout.json'
        layout = json.loads(layout_path.read_text())
        shell = models(path)
        components = models(wired_path)
        base = shell['Base']
        data = dict(step_sha256=digest(path), wired_step_sha256=digest(wired_path),
                    layout_sha256=digest(layout_path), base_valid=base.isValid(), pairs=[])
        output['kits'][kit] = data
        if layout['revision']!='R11-M3':
            errors.append(f'{kit}: layout is not R11')
        if volume(base.cut(components['Base']))>EPS or volume(components['Base'].cut(base))>EPS:
            errors.append(f'{kit}: Base differs between housing and Wired STEP')
        items = [r for r in layout['retainers'] if r['kind']=='base']
        previous_layout = json.loads((ROOT.parent/'enclosures-M3-R10'/'source'/'scene'/kit/'layout.json').read_text())
        previous_base = models(ROOT.parent/'enclosures-M3-R10'/'CAD'/f'{kit}.step')['Base']
        previous_bundle = [r for r in previous_layout['retainers'] if r['kind']=='base' and r['wire']=='W1/W2']
        for index, (a, b) in enumerate(zip(items[::2], items[1::2])):
            label = f'{kit} pair {index+1} {a["wire"]}'
            separation = math.hypot(b['x']-a['x'], b['v']-a['v'])
            gap = separation - (a['length']+b['length'])/2
            paired = a['root']==-b['root'] and a['angle']==b['angle'] and a['wire']==b['wire'] and abs(gap-a['gap'])<1e-6
            result = dict(wire=a['wire'], hook_length_mm=[a['length'], b['length']],
                          center_separation_mm=separation, axial_gap_mm=gap, opposite_roots=paired,
                          foot_width_mm=a['foot_mm'], sections=[], nominal_deck_headroom_mm=layout['split']-a['z']-a['height_mm'])
            data['pairs'].append(result)
            if not paired:
                errors.append(label+': stagger/layout mismatch')
            local = normalized(base, a, b)
            if a['wire']=='W1/W2':
                crop = cq.Solid.makeBox(separation+5, a['width']+1, a['height_mm']+1,
                                           V(-separation/2-2.5, -a['width']/2-.5, -.5))
                old = normalized(previous_base, a, b).intersect(crop)
                current = local.intersect(crop)
                differences = [volume(old.cut(current)), volume(current.cut(old))]
                result.update(unchanged_layout=[a,b]==previous_bundle,
                              r10_to_r11_local_missing_added_mm3=differences)
                if [a,b]!=previous_bundle or max(differences)>EPS:
                    errors.append(label+': battery clamp changed from R10')
                continue
            if not a.get('flush') or not b.get('flush'):
                errors.append(label+': W3 is not flush tag style')
            for item in (a,b):
                spans = [section(base, item, h) for h in HEIGHTS]
                lower = section(base, item, -.25)
                result['sections'].append(dict(root=item['root'], intervals_mm=spans, below_datum_interval_mm=lower))
                if any(len(v)!=1 for v in spans) or len(lower)!=1:
                    errors.append(label+': unexpected section topology')
                    continue
                if abs(lower[0][1]-lower[0][0]-item['foot_mm'])>.001:
                    errors.append(label+': foot not full width')
                if abs(item['wall_mm']-item['foot_mm'])>.001:
                    errors.append(label+': nominal wall does not meet foot')
                for h, spans_at_height in zip(HEIGHTS[:3],spans[:3]):
                    expected = .125+math.sqrt(.9**2-h**2)
                    if abs(spans_at_height[0][0]-expected)>.001 or abs(spans_at_height[0][1]-(1.025+item['foot_mm']))>.001:
                        errors.append(label+': low section does not match flush inner arc/full-width foot')
                if reference is not None and any(abs(x[0][0]-y[0][0])>.001 for x,y in zip(spans,reference)):
                    errors.append(label+': inner C profile differs from tag')
                # The outside must slope inward approaching its rounded crown.
                if spans[-1][0][1]>=spans[3][0][1]-.3:
                    errors.append(label+': missing outside bevel')
            if reference is None:
                reference = result['sections'][0]['intervals_mm']
            extent = separation/2+a['length']/2
            # The free-side corners recede below the wire seat; full rectangular ribs fail.
            relief_points = [V(-extent+.25, a['width']/2-.35, -1.1), V(extent-.25,-a['width']/2+.35,-1.1)]
            result['free_corner_relief'] = [not local.isInside(p) for p in relief_points]
            if not all(result['free_corner_relief']):
                errors.append(label+': pedestal free corner is rectangular')
            crop = cq.Solid.makeBox(separation+a['length']+2.4, a['width']+1., a['z']+3.,
                                   V(-extent-1.2,-a['width']/2-.5,2.001-a['z']))
            local_support = local.intersect(crop)
            near = {}
            obstructions = {}
            for name, shape in components.items():
                if name=='Base':
                    continue
                s = normalized(shape,a,b)
                distance = local_support.distance(s)
                if distance<3.:
                    overlap = volume(local_support.intersect(s))
                    near[name] = dict(gap_mm=round(distance,6), overlap_mm3=round(overlap,7))
                    if overlap>EPS:
                        errors.append(label+f': local support intersects {name}: {overlap:.6f} mm3')
                if name not in ('Base','Keeper','Deck','Lid','W3'):
                    obstructions[name] = s
            result['nearby_exported_components'] = near
            result['local_wire_entry'] = local_motion(local,obstructions,separation,gap)
            if not result['local_wire_entry']['passed']:
                result['entry_before_battery_and_plug'] = local_motion(local,{n:s for n,s in obstructions.items() if n not in ('Battery','Plugs')},separation,gap)
                result['entry_before_battery_with_plug_present'] = local_motion(local,{n:s for n,s in obstructions.items() if n!='Battery'},separation,gap)
                result['entry_6_3mm_53deg_all_components'] = local_motion(local,obstructions,separation,gap,length=6.3,approach=53.)
                result['installation_note'] = 'Seat W3 with charger and switch installed, before the battery, loose battery connections, deck wires W4/W5, UWB assembly and cover hardware. Diagnostic paths with those later-installed parts present are preserved. Full harness movement is not represented by these local gauges.'
            assembly_obstacles = {n:s for n,s in obstructions.items() if n in ('Charger','Switch','Stem','Ports')}
            result['entry_during_base_wiring'] = local_motion(local,assembly_obstacles,separation,gap)
            result['entry_during_base_wiring']['components_present'] = ['Base'] + sorted(assembly_obstacles)
            if not result['entry_during_base_wiring']['passed']:
                errors.append(label+': realistic base-wiring entry or retention gauge failed')
            print(label, 'motion', result['local_wire_entry']['passed'], 'near', near, flush=True)
        print(kit, 'completed', flush=True)
    output['failures'] = errors
    output['passed'] = not errors
    (ROOT/'checks'/'base-clamps.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(dict(passed=not errors, failures=errors), indent=2), flush=True)
    if errors:
        raise SystemExit(1)


if __name__=='__main__':
    main()
