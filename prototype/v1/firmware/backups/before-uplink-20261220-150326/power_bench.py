"""Run temporary reference or sensor-self-test code from SRAM. Never program flash."""
import re,struct,subprocess,sys
from pathlib import Path
from probe import PROBES,NAMES,JLINK,IntelHex

def sym(name,symbol):
    return int(re.search(r'(0x[0-9a-f]+) +'+symbol+'$',Path(name+'.map').read_text(),re.M).group(1),16)

def cmd(role,label,steps):
    sn=PROBES[role]
    path=Path(label+'.jlink')
    path.write_text('\n'.join(['exec DisableAutoUpdateFW',f'SelectEmuBySN {sn}','connect']+steps+['exit'])+'\n')
    p=subprocess.run([JLINK,'-NoGui','1','-ExitOnError','1','-Device','NRF52833_XXAA','-If','SWD','-Speed','4000','-CommandFile',path.name],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=45)
    text=p.stdout.decode(errors='replace').replace('\r','')
    path.with_suffix('.log').write_text(text)
    if p.returncode or f'S/N: {sn}' not in text:raise RuntimeError(text[-600:])
    print(NAMES[role],label,text.split('Memory zones:')[-1].split('Cortex-M4 identified.')[-1][-610:],flush=True)
    return text
def run(action,role):
    n='low-ref' if role==4 else 'ram'+str(role)
    if action in ('start','reference'):
        if action=='reference':n='low-ref'
        h=IntelHex(n+'.hex')
        assert h.minaddr()==0x20000000 and h.maxaddr()<0x20014000
        h.tobinfile(n+'.bin')
        sp,pc=struct.unpack('<II',Path(n+'.bin').read_bytes()[:8])
        assert sp==0x20020000 and 0x20000000<pc<0x20014000
        cmd(role,n+'-start',['r','h',f'loadfile {n}.bin 0x20000000','w4 0xe000ed08 0x20000000',f'wreg MSP {sp:#x}',f'setpc {pc&~1:#x}','g','sleep 1500',f'mem32 {sym(n,"diag"):#x} 10'])
    elif action=='restore':
        log=cmd(role,n+'-restore',['r','h',f'verifybin {NAMES[role]}.bin 0','r','g','sleep 1600',f'mem32 {sym(str(role),"diag"):#x} 10'])
        assert 'Verify successful' in log
    elif action in ('inspect','live'):
        if action=='live':n=str(role)
        cmd(role,n+'-inspect',[f'mem32 {sym(n,"diag"):#x} 10','mem32 0x40000418 1','mem32 0x40011504 1','mem32 0x50000510 1','mem32 0x50000504 1'])
    elif action=='capture' and role==4:
        cmd(role,n+'-capture',[f'mem32 {sym(n,"diag"):#x} 10',f'savebin low-capture.bin {sym(n,"captured"):#x} 0xe10'])
        for m,a,f,e,span,t1,t2 in struct.iter_unpack('<2sBBIIII',Path('low-capture.bin').read_bytes()):
            if m==b'U1' and f!=9:print(e,f,round(t1/63897600,4),round(t2/63897600,4))
if __name__=='__main__':
    for role in sys.argv[2:]:
        assert role in ['4','5','6']
        run(sys.argv[1],int(role))

