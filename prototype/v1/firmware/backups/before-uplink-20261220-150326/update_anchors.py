"""Install firmware on assigned A1-A3 boards, or on T1 and T2 with --tags."""
from datetime import datetime
from pathlib import Path
import argparse
import re
import subprocess

from probe import IntelHex, JLINK, NAMES, PROBES, root, run
from power_bench import cmd


def update(role, program):
    name = NAMES[role]
    expected = IntelHex(str(root / 'images' / f'{name}.hex')).tobinstr()
    image = IntelHex('softdevice.hex')
    app = IntelHex(f'{role}.hex')
    app.start_addr = None
    image.merge(app)
    if image.tobinstr() != expected:
        raise RuntimeError(f'{name} build differs from packaged firmware')
    if not program:
        print(f'{name} image ready for serial {PROBES[role]}')
        return
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    backup = Path('../../backups') / f'{name}-{PROBES[role]}-{stamp}.bin'
    if backup.exists():
        raise FileExistsError(backup)
    log = cmd(role, f'backup-{name}', ['mem32 0x10000100 1',
                                     f'savebin {backup.as_posix()} 0 0x80000'])
    if '00052833' not in log or backup.stat().st_size != 524288:
        raise RuntimeError(f'{name} backup or part check failed')
    if backup.read_bytes().startswith(expected):
        print(f'{name} is already up to date')
        return
    run(role, 'flash')
    print(f'{name} programmed and verified')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tags', action='store_true', help='select T1 and T2 instead of anchors')
    parser.add_argument('--program', action='store_true', help='write connected boards in the selected group')
    args = parser.parse_args()
    listing = subprocess.check_output([JLINK, '-NoGui', '1', '-CommandFile',
                                      str(root.parent / 'tools/list.jlink')], text=True)
    connected = {int(n) for n in re.findall(r'Serial number: (\d+)', listing)}
    for role in ((5, 6) if args.tags else (1, 2, 3)):
        if role not in PROBES:
            print(f'{NAMES[role]} has no assigned board. Skipping.')
            continue
        present = PROBES[role] in connected
        update(role, args.program and present)
        if not present:
            print(f'{NAMES[role]} disconnected. Connect via USB and run again.')
