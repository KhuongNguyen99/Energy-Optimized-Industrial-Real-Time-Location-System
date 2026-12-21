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
        jobs=[pool.submit(sample,tag+4,first[tag][-1]//2+60,'flash-') for tag in (1,2)]
        for job in jobs:print(job.exception())
        time.sleep(1)
        done=capture('minute')
        print('minute',done,flush=True)
        for tag in (1,2):
            assert done[tag][-1]-first[tag][-1]==120
finally:
    run('restore',4)

