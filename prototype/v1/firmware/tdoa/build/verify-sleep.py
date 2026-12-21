"""Validate captured DW reports using the PC protocol decoder."""
import sys, csv, re
from pathlib import Path
b=Path(__file__).resolve().parent
sys.path.insert(0,str(b.parent/'pc'))
from receiver import parse_packet
out=[]
for label,fn,start,expected in [('sensor test','sleep-trial.bin',95,[[95,96,97,98,99,159],[98,99,100,101,102,162]]),
                                ('flashed','low-capture.bin',0,[[5,65],[12,72]])]:
    raw=(b/fn).read_bytes()
    for tag in (1,2):
        epochs=[]
        for i in range(start,len(raw)//20):
            frame=raw[i*20:i*20+20]
            if not any(frame):break
            r=parse_packet(frame,1)
            assert r.epoch==i
            if r.has_tag(tag):
                dt=(r.t1_ticks if tag==1 else r.t2_ticks)/63897600
                assert abs(dt-(20 if tag==1 else 50))<2
                epochs.append(i)
                out.append([label,tag,i,round(dt,5)])
        print(label,tag,epochs)
        assert epochs==expected[tag-1]
        prefix='' if label=='sensor test' else 'flash-'
        log=(b/f'{prefix}led-{tag+4}.log').read_text()
        samples=[int(x,16) for x in re.findall('50000504 = ([A-F0-9]{8})',log)]
        lit=[i for i,v in enumerate(samples) if not v&(1<<22)]
        print('D11 on samples',lit)
        assert lit and lit[0]>0 and lit[-1]<len(samples)-1 and lit==list(range(lit[0],lit[-1]+1))
with (b/'tag-sleep-test.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['Run','Tag','A4 temporary reference cycle','Arrival after sync (ms)'])
    w.writerows(out)

