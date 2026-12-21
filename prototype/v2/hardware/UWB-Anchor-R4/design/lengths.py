"""Audit saved copper, independently of router inventory. Run with KiCad Python."""
from pathlib import Path
import pcbnew as k, json, math, csv, sys
root=Path(__file__).resolve().parents[1]
def traces(file):
    b=k.LoadBoard(str(file))
    rows={}
    for v in b.GetTracks():
        name=v.GetNetname().strip('/').replace('_HOST','')
        if name not in ('SCK','MISO','MOSI','CS','IRQ','WAKE'):continue
        metric=rows.setdefault(name,[0,0])
        if isinstance(v,k.PCB_VIA):metric[1]+=1
        else:metric[0]+=k.ToMM(v.GetLength())
    return rows
current=traces(root/'KiCad/PoE-AoA-Anchor-R4.kicad_pcb')
prior=traces(Path(sys.argv[1])) if len(sys.argv)>1 else None
if prior:
    with (root/'reports/lengths.csv').open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['signal','R3 planar mm','R4 planar mm','R3 vias','R4 vias','change percent'])
        for n in ('SCK','MISO','MOSI','CS','IRQ','WAKE'):
            new,old=current[n][0],prior[n][0]
            row=[n,round(old,3),round(new,3),prior[n][1],current[n][1],round(100*(new/old-1),1)]
            wr.writerow(row);print(row)
            if n in ('SCK','MISO','IRQ'):assert new<=old+.001
assert all(current[n][0]<32 for n in ['SCK','MISO'])
assert all(current[n][1]==0 for n in ['SCK','MISO','MOSI','CS','WAKE','IRQ'])

