"""Check or install packaged firmware on assigned UWB boards."""
from datetime import datetime
from pathlib import Path
import argparse
import re
import subprocess

from probe import IntelHex, JLINK, NAMES, PROBES, root, run
from power_bench import cmd


def validated_image(role):
    name = NAMES[role]
    expected = IntelHex(str(root / 'images' / f'{name}.hex')).tobinstr()
    image = IntelHex('softdevice.hex')
    app = IntelHex(f'{role}.hex')
    if app.minaddr() != 0x27000 or app.maxaddr() >= 0x80000:
        raise RuntimeError(f'{name} build has unexpected layout')
    app.start_addr = None
    image.merge(app)
    if image.tobinstr() != expected:
        raise RuntimeError(f'{name} build differs from packaged firmware')
    return expected


def update(role, program):
    name = NAMES[role]
    expected = validated_image(role)
    if not program:
        print(f'{name} image ready for serial {PROBES[role]}')
        return
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    backup_dir = root.parent / 'backups'
    backup_dir.mkdir(exist_ok=True)
    backup = backup_dir / f'{name}-{PROBES[role]}-{stamp}.bin'
    if backup.exists():
        raise FileExistsError(backup)
    # Confirm the selected probe and chip before asking J-Link to read flash.
    identity = cmd(role, f'identify-{name}', ['mem32 0x10000100 1'])
    if not re.search(rf'^S/N: {PROBES[role]}\s*$', identity, re.M) or not re.search(r'^10000100 = 00052833\b', identity, re.M):
        raise RuntimeError(f'{name} part check failed')
    # A relative path avoids spaces in the workspace path in J-Link commands.
    backup_arg = (Path('../../backups') / backup.name).as_posix()
    log = cmd(role, f'backup-{name}', ['mem32 0x10000100 1',
                                     f'savebin {backup_arg} 0 0x80000'])
    if (not re.search(rf'^S/N: {PROBES[role]}\s*$', log, re.M)
            or not re.search(r'^10000100 = 00052833\b', log, re.M)
            or not backup.is_file() or backup.stat().st_size != 524288):
        raise RuntimeError(f'{name} backup or part check failed')
    if backup.read_bytes().startswith(expected):
        print(f'{name} is already up to date')
        return
    run(role, 'flash', current_backup=backup)
    print(f'{name} programmed and verified')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--tags', action='store_true', help='select T1 and T2')
    group.add_argument('--all', action='store_true', help='select A1-A4 and T1-T2')
    parser.add_argument('--program', action='store_true', help='write connected boards in the selected group')
    args = parser.parse_args()
    roles = (1, 2, 3, 4, 5, 6) if args.all else ((5, 6) if args.tags else (1, 2, 3))
    for role in roles:
        if role in PROBES:
            validated_image(role)
    listing = subprocess.check_output([JLINK, '-NoGui', '1', '-CommandFile',
                                      str(root.parents[3] / 'tools/list.jlink')], text=True)
    connected = {int(n) for n in re.findall(r'Serial number: (\d+)', listing)}
    for role in roles:
        if role not in PROBES:
            print(f'{NAMES[role]} has no assigned board. Skipping.')
            continue
        present = PROBES[role] in connected
        update(role, args.program and present)
        if not present:
            print(f'{NAMES[role]} disconnected. Connect via USB and run again.')
