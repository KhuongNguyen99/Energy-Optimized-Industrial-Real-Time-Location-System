"""Legacy A4 slotted bench only. Uplink tags keep D9 off and ignore A4 timing."""
import argparse
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from power_bench import cmd


def sample(role, epoch, prefix):
    # The reference startup command waits 1.5 seconds before writing its log.
    ref = Path("low-ref-start.log").stat().st_mtime - 1.5
    time.sleep(max(0, ref + epoch - 1.6 - time.time()))
    log = cmd(role, f"{prefix}green-{role}", ["mem32 0x50000504 1", "sleep 2"] * 650)
    values = [int(x, 16) for x in re.findall("50000504 = ([A-F0-9]{8})", log)]
    on = [i for i, v in enumerate(values) if not v & (1 << 4)]
    if any(not v & (1 << 22) for v in values):
        raise RuntimeError("Unexpected D11 pulse")
    print(role, len(values), on)
    if not on or on[0] == 0 or on[-1] == len(values) - 1 or len(on) != on[-1] - on[0] + 1:
        raise RuntimeError(f"Expected one complete D9 pulse on T{role - 4}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epochs", type=int, nargs=2, help="Predicted T1 and T2 cycles")
    parser.add_argument("--flashed", action="store_true", help="Use flash test log names")
    args = parser.parse_args()
    with ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(sample, role, epoch, "flash-" if args.flashed else "")
                for role, epoch in zip((5, 6), args.epochs)]
        for job in jobs:
            job.result()
