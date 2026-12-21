"""R09 local hook checks on imported BReps, no stiffness or fatigue model.
Reference and candidate widths are actual intersections at the first three layer centres.
"""
from pathlib import Path
import json,hashlib,math
import cadquery as cq
from cadquery import Vector as V
root=Path(__file__).resolve().parents[1]
def load(p):return cq.importers.importStep(str(root/p)).solids().vals()
def sha(p):return hashlib.sha256((root/p).read_bytes()).hexdigest()
def width(s,start,d,limit=3.):
    e=cq.Edge.makeLine(start,start+limit*d)
    lines=e.intersect(s).Edges()
    assert len(lines)==1,(len(lines),start)
    return round(lines[0].Length(),5)
def sections():
    sample=load('inputs/Alternating-hooks-test.step')[0]
    heights=[.075,.225,.375]
    draft=[width(sample,V(2.8,3.5,1.8+h),V(1,0,0)) for h in heights]
    table={}
    for kit in ('Tag-300','Anchor-800','Anchor-2200'):
        file='CAD/'+kit+'.step'
        sh=sorted(load(file),key=lambda s:s.BoundingBox().zmin)[1]
        data=json.loads((root/'source/scene'/kit/'layout.json').read_text())
        D=data['landing'];A=[r for r in data['retainers'] if r['kind']=='deck']
        assert len(A)==6
        found=[]
        for a,b in zip(A[::2],A[1::2]):
            assert a['wire']==b['wire'] and a['root']==-b['root'] and a['angle']==b['angle']
            gap=math.hypot(b['x']-a['x'],b['v']-a['v'])-(a['length']+b['length'])/2
            assert round(gap,5)==(2.5 if a['compact'] else 3)
            for i in (a,b):
                t=math.radians(i['angle'])
                d=V(-math.sin(t),-math.cos(t),0)*i['root']
                u=V(i['x'],-i['v'],D)
                sizes=[width(sh,u+V(0,0,h),d) for h in heights]
                assert all(x>y for x,y in zip(sizes,draft)) and min(sizes)>1.39
                # Check a point at the top of the spandrel, an open side point, and the clear PCB plane.
                assert sh.isInside(u+d*1.45+V(0,0,.28)) and not sh.isInside(u-d*1.45+V(0,0,.28))
                face=cq.Face.makePlane(4.0,4.0,(u+V(0,0,2.2)).toTuple(),(0,0,1))
                clearance=sh.distance(face)
                assert abs(clearance-.250)<.001,(kit,i,clearance)
                found.append(dict(wire=i['wire'],root=i['root'],midspan_mm=[round(i['x'],4),round(i['v'],4)],
                    sizes_mm=sizes,board_plane_gap=round(clearance,4),pair_gap_mm=round(gap,4)))
        lower=sorted(load(file),key=lambda s:s.BoundingBox().zmin)[0]
        samples=[]
        B=[r for r in data['retainers'] if r['kind']=='base']
        assert len(B)==(6 if kit=='Anchor-800' else 4)
        for a,b in zip(B[::2],B[1::2]):
            gap=math.hypot(b['x']-a['x'],b['v']-a['v'])-(a['length']+b['length'])/2
            assert a['wire']==b['wire'] and a['root']==-b['root'] and a['pair']==b['pair']
            assert abs(gap-(5 if a['pair'] else 2.5 if a['compact'] else 3.))<1e-5
            for i in (a,b):
                t=math.radians(i['angle'])
                d=V(-math.sin(t),-math.cos(t),0)*i['root']
                center=V(i['x'],-i['v'],i['z'])
                u=center+d*(i['pair']/2.)
                # The rear battery-pair foot in the 2200 intersects the solid side of the switch fence.
                # Report the untrimmed section. Everywhere else match the standalone root.
                tied=kit=='Anchor-2200' and i['wire']=='W1/W2' and i['root']==-1
                # The far end of the 2200 switch fence is part of the outside wall.
                limit=9.5 if tied else 4.30 if i['pair'] else 3.
                sizes=[width(lower,u+V(0,0,h),d,limit) for h in heights]
                below=width(lower,u+V(0,0,-.25),d,limit)
                assert abs(below-i['foot_mm'])<.001 if not tied else below>=i['foot_mm']-.001
                # Analytic inner arc and outside fillet at the three probe levels.
                fillet=i['foot_mm']-1.4
                nominal=[2.425+fillet-math.sqrt(max(0.,fillet**2-max(0.,fillet-h)**2))-
                         (.125+math.sqrt(.90**2-h**2)) for h in heights]
                if i['pair']:
                    nominal=[4.025-(.125+math.sqrt(.90**2-h**2)) for h in heights]
                    assert min(sizes)>=3. and abs(i['foot_mm']-3.)<1e-6
                    # A solid core at the full width spans the joint. Test a thin slab on both sides.
                    er=.005
                    ax=V(math.cos(t),-math.sin(t),0)
                    length=i['length']-.32
                    points=[u+d*dv+ax*dx+V(0,0,-.32) for dv,dx in [(1.025+er,-length/2),(4.025-er,-length/2),(4.025-er,length/2),(1.025+er,length/2)]]
                    core=cq.Solid.extrudeLinear(cq.Wire.makePolygon(points,close=True),[],V(0,0,.81))
                    assert not core.cut(lower).Solids(),(kit,i)
                flush=kit=='Tag-300' and i['wire']=='W3'
                if flush:
                    assert i.get('flush') and abs(i['length']-2.75)<1e-7
                    nominal=[2.875-(.125+math.sqrt(.90**2-h**2)) for h in heights]
                    assert min(sizes)>=1.85 and abs(below-1.85)<.001
                assert min(sizes)>1.39 and abs(i['wall_mm']-(1.85 if flush else 1.40))<.0001
                assert all(x>=y-.001 if tied else abs(x-y)<.001 for x,y in zip(sizes,nominal)),(kit,i,sizes)
                if tied: assert all(x>y+.10 for x,y in zip(sizes,nominal))
                assert lower.isInside(u+d*1.45+V(0,0,.28))
                assert not lower.isInside(center-d*(1.45+i['pair']/2.)+V(0,0,.28))
                assert lower.isInside(center+V(0,0,i['height_mm']-.10))
                assert not lower.isInside(center+V(0,0,i['height_mm']+.01))
                headroom=data['split']-i['z']-i['height_mm']
                assert headroom>=.375-.0001
                samples.append(dict(wire=i['wire'],root=i['root'],midspan_mm=[round(i['x'],4),round(i['v'],4)],
                             sizes_mm=sizes,width_at_0_25_below_mm=below,nominal_foot_mm=i["foot_mm"],integral_switch_fence=tied,deck_plane_gap=round(headroom,4),pair_gap_mm=round(gap,4)))
        table[kit]=dict(step_sha256=sha(file),hooks=found,base_hooks=samples)
        print(kit,len(found),sizes,flush=True)
    return dict(draft_sha256=sha('inputs/Alternating-hooks-test.step'),sample_heights_above_deck_mm=heights,
                draft_width_mm=draft,assemblies=table)
def motion(row):
    # The test cylinder is deliberately local to the crossover. It does not model strain in terminated leads.
    block=cq.Solid.makeBox(13.,6.80,5.,V(3.5,-row-3.4,.20))
    part=load('CAD/26AWG-fit.step')[0].intersect(block)
    def probe(ang,z,diameter=1.40):
        a=math.radians(ang)
        axis=V(math.cos(a),math.sin(a),0)
        return cq.Solid.makeCylinder(diameter*.5,5.,V(10,-row,1.80+z)-axis*2.5,axis)
    result=[]
    for start,end,N in [((60.,2.85),(60.,.18),28),((60.,.18),(0.,.18),40),((0.,.18),(0.,0.),5)]:
        distance=[]
        for i in range(N+1):
            a,z=[x+(y-x)*i/N for x,y in zip(start,end)]
            distance.append(part.distance(probe(a,z)))
        bound=abs(start[1]-end[1])/(2*N)+2*math.hypot(2.5,.7)*math.sin(abs(start[0]-end[0])*math.pi/(720*N))
        result.append(dict(start_angle_z=start,end_angle_z=end,intervals=N,
            minimum_sampled_gap_mm=round(min(distance),6),max_displacement_to_nearest_sample_mm=round(bound,6),
            lower_bound_gap_mm=math.floor((min(distance)-bound-.0001)*1000)/1000))
    blocked=part.intersect(probe(0.,1.3)).Solids()
    print(row,result,len(blocked),flush=True)
    assert all(r['lower_bound_gap_mm']>.04 for r in result) and len(blocked)==2
    return dict(stages=result,vertical_lift_obstructed_at_both_hooks=True)
def base_motion(row,pitch,datum):
    # Two parallel wires enter together at the installed spacing. W3 enters alone.
    block=cq.Solid.makeBox(14.,11.0,7.,V(3.,-row-5.5,datum-1.7))
    part=load('CAD/26AWG-fit.step')[0].intersect(block)
    length=7.
    def probe(angle,z):
        a=math.radians(angle)
        axis=V(math.cos(a),-math.sin(a),0)
        across=V(-math.sin(a),-math.cos(a),0)
        centers=[-pitch/2,pitch/2] if pitch else [0.]
        bodies=[cq.Solid.makeCylinder(.70,length,V(10,-row,datum+z)+across*t-axis*length*.5,axis) for t in centers]
        return cq.Compound.makeCompound(bodies)
    angle=70 if pitch else 60
    result=[]
    for start,end,N in [((angle,3.8),(angle,.12),36),((angle,.12),(0.,.12),52),((0.,.12),(0.,0.),3)]:
        samples=[]
        for i in range(N+1):
            values=[x+(y-x)*i/N for x,y in zip(start,end)]
            samples.append(part.distance(probe(*values)))
        radius=math.hypot(length*.5,.7+pitch/2)
        bound=abs(start[1]-end[1])/(2*N)+2*radius*math.sin(abs(start[0]-end[0])*math.pi/(720*N))
        result.append(dict(start_angle_z=start,end_angle_z=end,intervals=N,min_gap_mm=round(min(samples),5),
                       conservative_gap_mm=math.floor((min(samples)-bound-.0001)*1000)/1000))
    blocked=part.intersect(probe(0.,1.4)).Solids()
    print('Base',row, [i['conservative_gap_mm'] for i in result],len(blocked),flush=True)
    assert len(blocked)==2 and min(s['conservative_gap_mm'] for s in result)>.04
    return dict(pitch_mm=pitch,probe_length_mm=length,stages=result,upward_lift_obstructions=len(blocked))
if __name__=='__main__':
    data=sections()
    data.update(scope='CAD width at hook midspan. Test coupon probes are local straight segments of diameter 1.40, 5 mm on deck and 7 mm on base. The two battery wires move together. The rest of a flexible installed harness, connector motion and material strength remain unverified.',
        sample_sha256=sha('CAD/26AWG-fit.step'),regular=motion(4),compact=motion(11),base=[base_motion(20.5,2.,8.27),base_motion(32.5,2.54,8.27),base_motion(42.5,0.,9.80),base_motion(51.5,0.,10.40)])
    (root/'checks/hook-check.json').write_text(json.dumps(data,indent=2))

