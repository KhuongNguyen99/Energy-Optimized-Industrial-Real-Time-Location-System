"""Read OEM VBA source as inert bytes. Never executes spreadsheet macros."""
from pathlib import Path
import math
import struct
import zipfile

ROOT = Path(__file__).resolve().parent


def decompress(data):
    if not data or data[0] != 1:
        raise ValueError('not compressed VBA')
    out = bytearray()
    pos = 1
    while pos + 2 <= len(data):
        header = int.from_bytes(data[pos:pos+2], 'little')
        if (header >> 12) & 7 != 3:
            raise ValueError('bad chunk')
        end = min(len(data), pos + (header & 4095) + 3)
        pos += 2
        start = len(out)
        if not header & 32768:
            out += data[pos:end]
            pos = end
            continue
        while pos < end:
            flags = data[pos]
            pos += 1
            for bit in range(8):
                if pos >= end:
                    break
                if flags & (1 << bit):
                    token = int.from_bytes(data[pos:pos+2], 'little')
                    pos += 2
                    bits = max(4, (len(out)-start-1).bit_length())
                    mask = 65535 >> bits
                    length = (token & mask) + 3
                    offset = (token >> (16-bits)) + 1
                    if offset > len(out)-start:
                        raise ValueError('bad offset')
                    for _ in range(length):
                        out.append(out[-offset])
                else:
                    out.append(data[pos])
                    pos += 1
                if len(out)-start > 4096:
                    raise ValueError('oversize chunk')
    return bytes(out)


def streams(blob):
    assert blob[:8] == bytes.fromhex('d0cf11e0a1b11ae1')
    sector = 1 << struct.unpack_from('<H', blob, 30)[0]
    mini = 1 << struct.unpack_from('<H', blob, 32)[0]
    def block(n):
        return blob[(n+1)*sector:(n+2)*sector]
    fats = [v for v in struct.unpack_from('<109I', blob, 76) if v < 0xfffffffa]
    assert struct.unpack_from('<I', blob, 72)[0] == 0, 'extended DIFAT unsupported'
    fat = []
    for n in fats:
        fat.extend(struct.unpack('<' + 'I'*(sector//4), block(n)))
    def chain(n, table, get):
        result = bytearray()
        seen = set()
        while n < 0xfffffffa:
            if n in seen:
                raise ValueError('cycle')
            seen.add(n)
            result += get(n)
            n = table[n]
        return bytes(result)
    directory = chain(struct.unpack_from('<I', blob, 48)[0], fat, block)
    entries = []
    for pos in range(0, len(directory), 128):
        row = directory[pos:pos+128]
        name_len = struct.unpack_from('<H', row, 64)[0]
        if not name_len:
            continue
        entries.append((row[:name_len-2].decode('utf-16le'), row[66],
                        struct.unpack_from('<I', row, 116)[0],
                        struct.unpack_from('<Q', row, 120)[0]))
    root = next(e for e in entries if e[1] == 5)
    small = chain(root[2], fat, block)[:root[3]]
    raw_mini_fat = chain(struct.unpack_from('<I', blob, 60)[0], fat, block)
    mini_fat = struct.unpack('<'+'I'*(len(raw_mini_fat)//4), raw_mini_fat)
    for name, kind, first, size in entries:
        if kind == 2:
            data = chain(first, mini_fat, lambda n: small[n*mini:(n+1)*mini]) if size < 4096 else chain(first, fat, block)
            yield name, data[:size]


def main():
    source = ROOT / 'inputs' / 'Battery_calculator_v6.3.xlsm'
    with zipfile.ZipFile(source) as archive:
        blob = archive.read('xl/vbaProject.bin')
    outputs = []
    for name, data in streams(blob):
        for pos, value in enumerate(data):
            if value != 1:
                continue
            try:
                plain = decompress(data[pos:])
            except (ValueError, IndexError, OverflowError):
                continue
            if plain.startswith(b'Attribute VB_Name'):
                outputs.append("' Stream " + name + '\n' + plain.decode('cp1252'))
                break
    assert outputs, 'no source modules found'
    normalized = '\n'.join(line for line in '\n'.join(outputs).splitlines() if line.strip()) + '\n'
    (ROOT / 'inputs' / 'sewio_reference_vba.txt').write_text(normalized, encoding='utf-8')
    print('Extracted', len(outputs), 'inert source modules')


if __name__ == '__main__':
    main()
