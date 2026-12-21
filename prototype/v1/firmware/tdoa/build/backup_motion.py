from power_bench import cmd,PROBES,NAMES,Path
import sys
d=Path("../../backups/before-motion-20261216-230310")
for role in map(int,sys.argv[1:]):
    n=NAMES[role]
    path=d/(n+"-read.bin")
    if path.exists(): raise RuntimeError("already saved")
    log=cmd(role,"pre-motion-"+n,[f"verifybin {(d/(n+'.bin')).as_posix()} 0",f"savebin {path.as_posix()} 0 0x80000"])
    assert 'Verify successful' in log and path.stat().st_size==524288 and path.read_bytes().startswith((d/(n+'.bin')).read_bytes())
