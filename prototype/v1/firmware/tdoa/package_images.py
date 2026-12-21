"""Make complete Intel HEX files, including the Nordic S140 boot and BLE stack."""
from pathlib import Path
import argparse
import tempfile
from intelhex import IntelHex


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-only', action='store_true',
                        help='Package offline builds without comparing last-flashed binaries')
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    images = here / 'images'
    images.mkdir(exist_ok=True)

    # Validate every role before replacing any published image.
    with tempfile.TemporaryDirectory(dir=images) as temp:
        staged = []
        for role, name in enumerate(('A1', 'A2', 'A3', 'A4', 'T1', 'T2'), 1):
            image = IntelHex(str(here / 'build/softdevice.hex'))
            app = IntelHex(str(here / f'build/{role}.hex'))
            if app.minaddr() != 0x27000 or app.maxaddr() >= 0x80000:
                raise ValueError(f'{name}: unexpected image layout')
            app.start_addr = None
            image.merge(app)
            path = Path(temp) / f'{name}.hex'
            image.write_hex_file(str(path))
            check = IntelHex(str(path))
            binary = image.tobinstr()
            if binary != check.tobinstr():
                raise ValueError(f'{name}: image conversion failed')
            if not args.build_only and (here / f'build/{name}.bin').read_bytes() != binary:
                raise ValueError(f'{name} differs from the flashed binary')
            staged.append((name, path, len(binary)))
        for name, path, size in staged:
            path.replace(images / f'{name}.hex')
            print(name, size, 'bytes')


if __name__ == '__main__':
    main()
