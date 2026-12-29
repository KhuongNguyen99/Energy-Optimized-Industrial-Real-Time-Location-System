"""Local bench operations. Only assigned, backed-up boards are enabled for writes."""
import re,subprocess,sys
from pathlib import Path
from intelhex import IntelHex
import os
root=Path(__file__).resolve().parent
os.chdir(root/'build')
JLINK=r'C:\Program Files\SEGGER\JLink_V818\JLink.exe'
# A800 (formerly T2) is A1. The original T1 is A2 and the former A4 is A3.
# The original A1 is A4. The former A3 is T1 and the previous T1 is T2.
PROBES={1:760230792,2:760228835,3:760229110,4:760228979,5:760230830,6:760230828}
NAMES={1:'A1',2:'A2',3:'A3',4:'A4',5:'T1',6:'T2'}

def run(role, mode, *, current_backup=None):
    if role not in PROBES:
        raise ValueError(f'{NAMES.get(role,role)} has no assigned board')
    sn=PROBES[role]
    addr=re.search(r'(0x[0-9a-f]+) +diag$', Path(f'{role}.map').read_text().strip(),re.M).group(1)
    steps=['exec DisableAutoUpdateFW',f'SelectEmuBySN {sn}','connect','mem32 0x10000100 5']
    if mode=='flash':
        backup_dir=(root.parent/'backups').resolve()
        backup=Path(current_backup).resolve() if current_backup is not None else backup_dir/f'{sn}-flash.bin'
        if not backup.is_relative_to(backup_dir) or not backup.is_file() or backup.stat().st_size!=524288:
            raise ValueError('backup')
        image=IntelHex('softdevice.hex')
        app=IntelHex(f'{role}.hex')
        if app.minaddr()!=0x27000 or app.maxaddr()>=0x80000: raise ValueError('app layout')
        app.start_addr=None
        image.merge(app)
        fn=f'{NAMES[role]}.bin'
        image.tobinfile(fn)
        steps+=['r','h',f'loadfile {fn} 0',f'verifybin {fn} 0','r','g','sleep 2400']
    elif mode!='check':raise ValueError(mode)
    steps+=['mem32 '+addr+' 16','sleep 1200','mem32 '+addr+' 16','exit']
    Path(f'{sn}.jlink').write_text('\n'.join(steps)+'\n')
    job=subprocess.run([JLINK,'-NoGui','1','-ExitOnError','1','-Device','NRF52833_XXAA','-If','SWD','-Speed','4000','-CommandFile',f'{sn}.jlink'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=100)
    log=job.stdout.decode(errors='replace').replace('\r','')
    Path(f'{sn}-{mode}.log').write_text(log)
    print(log[log.find('S/N: '):].splitlines()[0],log[-1200:],flush=True)
    if (job.returncode or not re.search(rf'^S/N: {sn}\s*$', log, re.M)
            or not re.search(r'^10000100 = 00052833\b', log, re.M)
            or (mode=='flash' and 'Verify successful' not in log)):
        raise RuntimeError(f'See {sn}-{mode}.log')
    if mode=='flash':
        expected_id = (0x414e4300 | role) if role <= 4 else (0x54414700 | (role-4))
        # The last read is taken after reset, go, and a settling delay.
        reads = re.findall(rf'^{int(addr,16):08X} = ([0-9A-Fa-f]{{8}})\b', log, re.M)
        if not reads or int(reads[-1], 16) != expected_id:
            raise RuntimeError(f'{NAMES[role]} did not report its firmware ID. See {sn}-{mode}.log')
if __name__=='__main__':
    for r in sys.argv[2:]:run(int(r),sys.argv[1])
