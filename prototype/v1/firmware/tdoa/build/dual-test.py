from pathlib import Path
import struct,re
s=Path('tdoa/bench.py').read_text().split('\ntry:\n    for role')[0].replace('sn=PROBES[3]','sn=PROBES[4]')
exec(s)
h=IntelHex('dual-test.hex')
assert h.minaddr()==0x20000000 and h.maxaddr()<0x20014000
h.tobinfile('dual-test.bin')
sp,pc=struct.unpack('<II',Path('dual-test.bin').read_bytes()[:8])
assert sp==0x20020000 and 0x20000000<pc<0x20014000
try:
    command('dual-test',['loadfile dual-test.bin 0x20000000','w4 0xe000ed08 0x20000000',f'wreg MSP {sp:#x}',f'setpc {pc&~1:#x}','g','sleep 11600','mem32 0x20014894 10','savebin dual-capture.bin 0x200148f8 0xf0'])
finally:
    log=command('restore-A4',['verifybin A4.bin 0','r','g','sleep 2400','mem32 0x200068bc 10'])
    assert 'Verify successful' in log
for x in struct.iter_unpack('<2sBBIIII',Path('dual-capture.bin').read_bytes()):
    print(x)
