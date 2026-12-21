import time,sys
from concurrent.futures import ThreadPoolExecutor
from power_bench import run,cmd,sym,Path
from led_check import sample
sys.path.insert(0,str(Path('../pc').resolve()))
from receiver import parse_motion_packet
def capture(label):
    name='both-'+label
    cmd(4,name,[f'savebin {name}.bin {sym("low-ref","readings"):#x} 0x1c70',f'savebin {name}-time.bin {sym("low-ref","captured"):#x} 0x1c70'])
    raw=Path(name+'.bin').read_bytes()
    readings={1:[],2:[]}
    for i in range(364):
        packet=raw[i*20:i*20+20]
        if not any(packet):continue
        for m in parse_motion_packet(packet):
            print(m.event(),flush=True)
            readings[m.tag].append(m.epoch)
    return readings
def reset(role):
    cmd(role,f'boot-{role}',['r','g','sleep 1900'])
try:
    run('start',4)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(reset,[5,6]))
        time.sleep(1)
        first=capture('boot')
        print('first',first,flush=True)
        done=first
        verified=set()
        for attempt in range(3):
            jobs={}
            for tag in (1,2):
                if tag in verified:continue
                target=done[tag][-1]/2+60
                if target>175:break
                jobs[tag]=pool.submit(sample,tag+4,target,'flash-')
            if not jobs:break
            for tag,job in jobs.items():
                print('D9',tag,job.exception())
            time.sleep(1)
            done=capture('minute')
            for tag in jobs:
                if any(b-a==120 for a,b in zip(done[tag],done[tag][1:])):
                    verified.add(tag)
            print('minute',done,'verified',verified,flush=True)
            if len(verified)==2:break
        assert len(verified)==2
finally:
    run('restore',4)
