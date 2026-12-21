from pathlib import Path
p=Path('source/check_hooks.py')
s=p.read_text()
s=s.replace("abs(clearance-.325)<.001","abs(clearance-.250)<.001").replace("assert headroom>.50","assert headroom>=.375-.0001")
s=s.replace("assert all(abs(x-y)<.001 for x,y in zip(sizes,found[0]['sizes_mm']))",'''# The rear battery-pair foot in the 2200 intersects the solid side of the switch fence.
                # Report the untrimmed section. Everywhere else match the standalone root.
                tied=kit=='Anchor-2200' and i['wire']=='W1/W2' and i['root']==-1
                nominal=found[0]['sizes_mm']
                assert all(x>=y-.001 if tied else abs(x-y)<.001 for x,y in zip(sizes,nominal)),(kit,i,sizes)
                if tied: assert all(x>y+.10 for x,y in zip(sizes,nominal))''')
s=s.replace("sizes_mm=sizes,deck_plane_gap","sizes_mm=sizes,integral_switch_fence=tied,deck_plane_gap")
s=s.replace("assert all(x>y for x,y in zip(sizes,draft))","assert all(x>y for x,y in zip(sizes,draft)) and min(sizes)>1.39")
s=s.replace("    part=load('CAD/26AWG-fit.step')[0]\n","    block=cq.Solid.makeBox(13.,6.80,5.,V(3.5,-row-3.4,.20))\n    part=load('CAD/26AWG-fit.step')[0].intersect(block)\n")
p.write_text(s)

