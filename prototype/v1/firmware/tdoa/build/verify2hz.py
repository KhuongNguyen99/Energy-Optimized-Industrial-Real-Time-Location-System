import json,csv,math,sys
from pathlib import Path
from intelhex import IntelHex
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'pc'))
from receiver import parse_motion_packet,parse_packet
rows=[json.loads(l) for l in (base/'ble-2hz.jsonl').read_text().splitlines()]
time={}
series={1:[],2:[]}
out=[]
for item in rows:
    if item['type']=='raw':time[item['epoch']]=item
    if item['type']!='motion':continue
    t=item['tag']
    n=item['epoch']
    r=time[n]
    dt=r[f't{t}_ticks']/63897600
    assert abs(dt-(20 if t==1 else 50)-500*(n%2))<2
    assert item['peak_valid'] and not item['peak_incomplete'] and item['sensor_valid']
    assert item['peak_g']+.00051>=math.hypot(*(item[k+'_g'] for k in 'xyz'))
    if item['motion']=='moving':series[t].append(n)
    out.append(['A4 BLE',t,n,round(dt,4),item['motion'],*[round(item[k+'_g'],3) for k in ('x','y','z','peak')]])
for t,epochs in series.items():
    print(t,epochs)
    assert len(epochs)>=8 and epochs==list(range(min(epochs),max(epochs)+1))
for n in ['A4','T1','T2']:
    assert IntelHex(str(base.parent/'images'/(n+'.hex'))).tobinstr()==(base/(n+'.bin')).read_bytes()
for name in ('moving','both-minute'):
    data=(base/(name+'.bin')).read_bytes()
    raw=(base/(name+'-time.bin')).read_bytes()
    samples={1:[],2:[]}
    for i in range(0,len(data),20):
        p=data[i:i+20]
        if not any(p):continue
        r=parse_packet(raw[i:i+20])
        for sample in parse_motion_packet(p):
            event=sample.event()
            assert r.has_tag(sample.tag) and event['flags'] in (6,7)
            assert sample.epoch==r.epoch==i//20
            samples[sample.tag].append(sample.epoch)
            dt=(r.t1_ticks if sample.tag==1 else r.t2_ticks)/63897600
            assert abs(dt-(20 if sample.tag==1 else 50)-500*(r.epoch%2))<2
            assert event['peak_g']+.00051>=math.hypot(*(event[k+'_g'] for k in 'xyz'))
            out.append(['A4 RAM '+name,sample.tag,r.epoch,round(dt,4),event['motion'],*[round(event[k+'_g'],3) for k in ('x','y','z','peak')]])
    for tag,ids in samples.items():
        intervals=[b-a for a,b in zip(ids,ids[1:])]
        print(name,tag,ids)
        if name=='moving':assert intervals.count(1)>=8
        else:assert 120 in intervals
with (base/'verified-2hz.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['Source','Tag','Sample ID','Slot ms','Status','X g','Y g','Z g','Peak g'])
    w.writerows(out)
