"""Distance checks for the separate coupon. Bound centerline motion between CAD samples."""
from model import *
from time import time
start=time()
part=solid(cq.importers.importStep(str(ROOT/'Alternating-hooks-test.step')).val()).translate((-WIDTH/2,0,-THICK))
summary=[]
checks=[]
for step,N in enumerate([80,200,8]):
    # At any intermediate position, the nearest endpoint is <= half a step away.
    # The furthest point of the centred wire is at most hypot(10,0.7) from pivot.
    if step==0:bound=(3.25-LEVEL)/2/N
    if step==1:bound=2*math.hypot(10,OD/2)*math.sin(math.radians(TURN)/4/N)
    if step==2:bound=LEVEL/2/N
    gaps=[]
    for i in range(N+1):
        t=step+i/N
        a,z=path(t)
        d=part.distance(wire(a,z))
        gaps.append(d)
        checks.append([round(t,6),round(a,6),round(z,6),round(d,6)])
    record=dict(stage=['lower','rotate','settle'][step],intervals=N,min_sampled_gap_mm=round(min(gaps),6),max_shift_mm=round(bound,6),
                conservative_gap_mm=math.floor((min(gaps)-bound-.0001)*1000)/1000)
    assert record['conservative_gap_mm']>.09
    summary.append(record)
    print(record,flush=True)
# A lift at fixed alignment is obstructed by both hook crowns.
blocked=wire(0,R+TIP)
collisions=part.intersect(blocked).Solids()
assert len(collisions)==2 and all(s.Volume()>.05 for s in collisions)
report=dict(scope='20 mm long rigid 1.40 mm cylinder and isolated 12 mm coupon. Board removed. No harness constraints or material deflection.',
  vertical_lift_blocked_at_two_hooks=True,stages=summary,unique_positions=len(set(r[0] for r in checks)),columns=['stage_index','angle_deg','z_mm','clearance_mm'],samples=checks)
(CHECKS/'motion.json').write_text(json.dumps(report,indent=1))
print('elapsed',time()-start)
