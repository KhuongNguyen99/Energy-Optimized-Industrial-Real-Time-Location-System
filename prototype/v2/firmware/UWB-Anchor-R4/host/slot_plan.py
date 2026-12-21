"""Prospective admission plan for a single clock domain across two RF channels.
No tag, anchor or external equipment is configured by this script.
"""
from pathlib import Path
import csv,math
FLEET=5000
CYCLE_US=2500000
SYNC_US=100000
START_US=2000
STEP_US=950
BEACONS=25
SLOTS=100
def allocate(count=FLEET):
    if count<1 or count>2*BEACONS*SLOTS:
        raise ValueError('No additional scheduled capacity, refuse admission')
    for i in range(count):
        # Adjacent IDs alternate channels. Every block of 1,000 occupies 20 slots per channel per epoch.
        j=i//2
        epoch=j%BEACONS
        slot=j//BEACONS
        yield (i+1,(5,9)[i%2],epoch,slot,epoch*SYNC_US+START_US+STEP_US*slot)

def check(rows,air_us=332.245,rearm_us=300,error_us=100):
    if not all(math.isfinite(x) and x>=0 for x in (air_us,rearm_us,error_us)) or air_us==0:
        raise ValueError('invalid timing')
    if not rows or len({t[0] for t in rows})!=len(rows):raise ValueError('missing or duplicate IDs')
    limits=[]
    for ch in (5,9):
        # Reserve all 10 Hz timing broadcasts even when a channel has no active tags.
        times=[i*SYNC_US for i in range(BEACONS)]
        for ident,c,epoch,slot,t in rows:
            if not (0<ident<2**32 and c in (5,9) and 0<=slot<SLOTS and 0<=epoch<BEACONS and
                    t==epoch*SYNC_US+START_US+slot*STEP_US):
                raise ValueError('invalid row')
            if c==ch:times.append(t)
        times.sort()
        gaps=[b-a for a,b in zip(times,times[1:]+[times[0]+CYCLE_US])]
        limits.append(min(gaps)-air_us-rearm_us-2*error_us)
    if min(limits)<0:raise ValueError('timing budget exceeded')
    return min(limits)

if __name__=='__main__':
    rows=list(allocate())
    print('worst residual us',round(check(rows),3))
    with (Path(__file__).parent/'proposed-5000.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['example_tag_id','channel','epoch_0_to_24','slot_0_to_99','start_us_in_2500ms_cycle'])
        w.writerows(rows)

