"""Make complete Intel HEX files, including the Nordic S140 boot and BLE stack."""
from pathlib import Path
import argparse
from intelhex import IntelHex
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only',action='store_true',
                    help='Generate HEX files for offline boards without checking the last flashed binaries')
args=parser.parse_args()
here=Path(__file__).resolve().parent
images=here/'images'
images.mkdir(exist_ok=True)
for role,name in enumerate(('A1','A2','A3','A4','T1','T2'),1):
    image=IntelHex(str(here/'build/softdevice.hex'))
    app=IntelHex(str(here/f'build/{role}.hex'))
    if app.minaddr()!=0x27000 or app.maxaddr()>=0x80000:
        raise ValueError('Unexpected image layout')
    app.start_addr=None
    image.merge(app)
    image.write_hex_file(str(images/f'{name}.hex'))
    check=IntelHex(str(images/f'{name}.hex'))
    if image.tobinstr()!=check.tobinstr():
        raise ValueError('image conversion failed')
    if not args.build_only and (here/f'build/{name}.bin').read_bytes()!=check.tobinstr():
        raise ValueError(f'{name} differs from the flashed binary')
    print(name, len(check.tobinstr()), 'bytes')
