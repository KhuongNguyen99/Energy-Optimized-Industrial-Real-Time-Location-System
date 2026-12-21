"""Bench test both tag slots in A3 RAM. Reset to its persistent anchor firmware afterwards."""
import re,struct,sys,subprocess,time
from pathlib import Path
from probe import JLINK,PROBES,root,IntelHex
sn=PROBES[3]
def command(label,steps):
    path=Path(f'{label}.jlink')
    path.write_text('\n'.join(['exec DisableAutoUpdateFW',f'SelectEmuBySN {sn}','connect','r','h']+steps+['exit'])+'\n')
    run=subprocess.run([JLINK,'-NoGui','1','-ExitOnError','1','-Device','NRF52833_XXAA','-If','SWD','-Speed','4000','-CommandFile',path.name],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=45)
    text=run.stdout.decode(errors='replace').replace('\r','')
    Path(f'{label}.log').write_text(text)
    print(text[-750:],flush=True)
    if run.returncode or f'S/N: {sn}' not in text:raise RuntimeError(label)
    return text
try:
    for role in (5,6):
        name=f'ram{role}'
        h=IntelHex(name+'.hex')
        if h.minaddr()!=0x20000000 or h.maxaddr()>=0x20014000:raise ValueError('SRAM only')
        h.tobinfile(name+'.bin')
        sp,pc=struct.unpack('<II',Path(name+'.bin').read_bytes()[:8])
        if sp!=0x20020000 or not (0x20000000<pc<0x20014000):raise ValueError('vectors')
        addr=re.search(r'(0x[0-9a-f]+) +diag$',Path(name+'.map').read_text(),re.M).group(1)
        command(name,[f'loadfile {name}.bin 0x20000000','w4 0xe000ed08 0x20000000',
                      f'wreg MSP {sp:#x}',f'setpc {pc&~1:#x}','g','sleep 2400',f'mem32 {addr} 10'])
        if role==5:
            receiver=subprocess.Popen([sys.executable,str(root/'pc/receiver.py'),'--anchors','1','2','3','--seconds','29','--log','tag-test.jsonl'], stdout=subprocess.DEVNULL)
            time.sleep(14)
        else:time.sleep(10)
finally:
    log=command('restore-anchor',['verifybin A3.bin 0','r','g','sleep 2300'])
    if 'Verify successful' not in log:raise RuntimeError('verify')

