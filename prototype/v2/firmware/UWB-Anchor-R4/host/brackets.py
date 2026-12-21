"""Forward-only 10 Hz clock bracketing for R3RX captures. Python 3.10+."""
import argparse, json
from collector import REFERENCE, PHASE, BENCH, MASK, SequenceMonitor, stream
MOD=1<<40
PERIOD=6_389_760_000  # 100 ms in nominal DW ticks

def bracket(packets,master):
    """Reject late datagrams, reference gaps, mismatched clocks and implausible intervals."""
    monitor=SequenceMonitor()
    states={}
    for p in packets:
        order,_=monitor.observe(p)
        if order=='late_or_duplicate':continue
        if order in ('gap','first'):
            states.pop((p.anchor,p.session),None)
        key=p.anchor,p.session
        # Evict inactive sessions in step with the monitor, bounding scratch space.
        if len(states)>len(monitor.sessions) or len(states)>=monitor.limit:
            states={k:v for k,v in states.items() if k in monitor.sessions}
        clocks=states.setdefault(key,{})
        for r in p.records:
            clock=r.channel,bool(r.flags & BENCH)
            start,pending=clocks.get(clock,(None,[]))
            if not r.flags & REFERENCE:
                if start is not None:
                    if len(pending)>=1024:clocks.pop(clock,None)
                    else:pending.append(r)
                continue
            if r.source!=master:continue
            clocks[clock]=r,[]
            if start is None or r.seq!=((start.seq+1)&MASK):continue
            span=(r.ticks-start.ticks)%MOD
            if abs(span-PERIOD)*100>PERIOD:continue
            for item in pending:
                dt=(item.ticks-start.ticks)%MOD
                if dt>=span:continue
                yield dict(anchor=p.anchor,session=p.session,channel=clock[0],legacy=clock[1],
                           tag=item.source,seq=item.seq,ref=start.seq,elapsed_ticks=dt,
                           span_ticks=span,nominal_offset_ns=dt*100_000_000/span,
                           phase_q11=item.phase_q11 if item.flags&PHASE else None)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('capture')
    ap.add_argument('--master',type=int,required=True)
    args=ap.parse_args()
    with open(args.capture,'rb') as f:
        for row in bracket(stream(f),args.master):print(json.dumps(row))

