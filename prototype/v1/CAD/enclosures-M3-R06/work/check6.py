from pathlib import Path
p=Path('source/check_hooks.py')
s=p.read_text().replace('def width(s,start,d):','def width(s,start,d,limit=3.):').replace('start+3*d','start+limit*d')
s=s.replace("                sizes=[width(lower,u+V(0,0,h),d) for h in heights]\n","")
s=s.replace("                # Analytic inner arc", """                # The far end of the 2200 switch fence is part of the outside wall.
                limit=9.5 if tied else 4.30 if i['pair'] else 3.
                sizes=[width(lower,u+V(0,0,h),d,limit) for h in heights]
                below=width(lower,u+V(0,0,-.25),d,limit)
                assert abs(below-i['foot_mm'])<.001 if not tied else below>=i['foot_mm']-.001
                # Analytic inner arc""")
s=s.replace("                assert min(sizes)>1.39","""                if i['pair']:
                    nominal=[4.025-(.125+math.sqrt(.90**2-h**2)) for h in heights]
                    assert min(sizes)>=3. and abs(i['foot_mm']-3.)<1e-6
                    # A solid core at the full width spans the joint. Test a thin slab on both sides.
                    er=.005
                    ax=V(math.cos(t),-math.sin(t),0)
                    length=i['length']-.32
                    points=[u+d*dv+ax*dx+V(0,0,-.32) for dv,dx in [(1.025+er,-length/2),(4.025-er,-length/2),(4.025-er,length/2),(1.025+er,length/2)]]
                    core=cq.Solid.extrudeLinear(cq.Wire.makePolygon(points,close=True),[],V(0,0,.81))
                    assert not core.cut(lower).Solids(),(kit,i)
                assert min(sizes)>1.39""")
s=s.replace('sizes_mm=sizes,integral_switch_fence','sizes_mm=sizes,width_at_0_25_below_mm=below,nominal_foot_mm=i["foot_mm"],integral_switch_fence')
s=s.replace('14.,8.8,7.,V(3.,-row-4.4','14.,11.0,7.,V(3.,-row-5.5')
s=s.replace('base_motion(19,','base_motion(20.5,').replace('base_motion(28.5,','base_motion(32.5,').replace('base_motion(37.5,','base_motion(42.5,').replace('base_motion(46.5,','base_motion(51.5,')
p.write_text(s)

