from pathlib import Path
p=Path('source/check_hooks.py')
s=p.read_text(encoding='utf-8-sig')
s=s.replace("        table[kit]=dict(step_sha256=sha(file),hooks=found)",'''        lower=sorted(load(file),key=lambda s:s.BoundingBox().zmin)[0]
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
                sizes=[width(lower,u+V(0,0,h),d) for h in heights]
                assert all(abs(x-y)<.001 for x,y in zip(sizes,found[0]['sizes_mm']))
                assert lower.isInside(u+d*1.45+V(0,0,.28))
                assert not lower.isInside(center-d*(1.45+i['pair']/2.)+V(0,0,.28))
                assert lower.isInside(center+V(0,0,i['height_mm']-.10))
                assert not lower.isInside(center+V(0,0,i['height_mm']+.01))
                headroom=data['split']-i['z']-i['height_mm']
                assert headroom>.50
                samples.append(dict(wire=i['wire'],root=i['root'],midspan_mm=[round(i['x'],4),round(i['v'],4)],
                             sizes_mm=sizes,deck_plane_gap=round(headroom,4),pair_gap_mm=round(gap,4)))
        table[kit]=dict(step_sha256=sha(file),hooks=found,base_hooks=samples)''')
s=s.replace("if __name__=='__main__':",'''def base_motion(row,pitch,datum):
    # Two parallel wires enter together at the installed spacing. W3 enters alone.
    block=cq.Solid.makeBox(14.,8.8,7.,V(3.,-row-4.4,datum-1.7))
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
if __name__=='__main__':''')
s=s.replace("Motion is a 5 mm local straight segment of diameter 1.40 in the test coupon, no board.","Test coupon probes are local straight segments of diameter 1.40, 5 mm on deck and 7 mm on base. The two battery wires move together.").replace("regular=motion(4),compact=motion(11))","regular=motion(4),compact=motion(11),base=[base_motion(19,2.,8.27),base_motion(28.5,2.54,8.27),base_motion(37.5,0.,9.80)])")
p.write_text(s,encoding='utf8')

