"""Validate standalone image layout and HEX/BIN consistency; never programs HW."""
from pathlib import Path
import hashlib
import struct

ROOT = Path(__file__).resolve().parents[1]


def verify(role):
    stem = ROOT / "build" / role
    binary = stem.with_suffix(".bin").read_bytes()
    elf = stem.with_suffix(".elf").read_bytes()
    assert elf[:7] == b"\x7fELF\x01\x01\x01", "expected ELF32 little endian"
    assert struct.unpack_from("<H", elf, 18)[0] == 40, "expected ARM ELF"
    assert 512 < len(binary) < 0x80000, "nRF52833 flash bounds"
    stack, reset = struct.unpack_from("<II", binary)
    assert stack == 0x20020000 and reset & 1, "standalone vector table"
    assert 512 <= (reset & ~1) < len(binary), "reset handler must reside in image"
    assert struct.unpack_from("<I", elf, 24)[0] == reset, "ELF entry must match reset vector"
    uart_irq = struct.unpack_from("<I", binary, 4 * (16 + 2))[0]
    default_irq = struct.unpack_from("<I", binary, 4 * (16 + 3))[0]
    assert uart_irq != default_irq and uart_irq & 1, "real UARTE0 IRQ handler"
    image = {}
    base = 0
    eof = False
    for line in stem.with_suffix(".hex").read_text().splitlines():
        assert not eof and line.startswith(":"), "invalid HEX structure"
        record = bytes.fromhex(line[1:])
        length, addr, kind = record[0], int.from_bytes(record[1:3], "big"), record[3]
        assert len(record) == length + 5 and sum(record) % 256 == 0, "HEX record checksum"
        data = record[4:-1]
        if kind == 0:
            for i, byte in enumerate(data):
                address = base + addr + i
                assert address not in image, "overlapping HEX record"
                assert 0 <= address < len(binary), "HEX outside image flash"
                image[address] = byte
        elif kind == 1:
            assert length == 0
            eof = True
        elif kind == 4:
            assert length == 2
            base = int.from_bytes(data, "big") << 16
        elif kind == 2:
            assert length == 2
            base = int.from_bytes(data, "big") << 4
        elif kind == 3:
            assert length == 4  # GNU objcopy may use start segment address.
        elif kind == 5:
            assert length == 4
        else:
            raise AssertionError(f"unexpected HEX record type {kind}")
    assert eof and image[0] == binary[0]
    # objcopy fills any alignment holes in BIN with zeroes; HEX omits those.
    rebuilt = bytes(image.get(i, 0) for i in range(len(binary)))
    assert rebuilt == binary, "HEX and BIN differ"
    print(f"{role}: standalone vectors/ARM ELF/HEX checksum/BIN parity pass; "
          f"flash image {len(binary)} bytes; SHA256 {hashlib.sha256(binary).hexdigest()}")


if __name__ == "__main__":
    for name in ("reference", "listener"):
        verify(name)
