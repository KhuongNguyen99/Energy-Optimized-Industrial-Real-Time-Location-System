"""Compile the scheduling and anchor C tests, then decode firmware bytes in the PC EKF."""
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "pc"))
from receiver import UplinkPositionStream, parse_motion_packet, parse_uplink_packet


def firmware_packets():
    command = ["bash", "-ec", """
        tmp=$(mktemp -d)
        trap 'rm -f "$tmp/tag" "$tmp/anchor"; rmdir "$tmp"' EXIT
        flags="-std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all"
        cc $flags tests/tag_schedule_test.c -o "$tmp/tag"
        cc $flags tests/anchor_uplink_test.c uplink.c -lm -o "$tmp/anchor"
        "$tmp/tag" >&2
        "$tmp/anchor" >&2
        "$tmp/anchor" --frames
    """]
    if sys.platform == "win32":
        command = ["wsl.exe", "--exec", *command]
    return subprocess.check_output(command, cwd=root)


def check(data, ids):
    sites = ((0., 0.), (6., 0.), (0., 6.), (6., 6.))
    geometry = ({a: (np.array([*sites[a-1], 2.]), 0.) for a in ids}, 1.4)
    stream = UplinkPositionStream(geometry)
    assert len(data) == 4 * 9 * 20
    # BLE delivery order is deliberately opposite to the radio chronology.
    for i in reversed(range(0, len(data), 20)):
        frame = data[i:i + 20]
        if frame[2] not in ids:
            continue
        if frame[:2] == b"M2":
            sample, = parse_motion_packet(frame, frame[2])
            assert sample.x_counts == -3 and sample.peak_mg == 1010
            stream.add(sample, 0.)
        else:
            stream.add(parse_uplink_packet(frame, frame[2]), 0.)
    events = stream.flush(1.)
    assert len(events) == 4 and all(e["type"] == "position" for e in events), events
    for tag, truth in [(1, (2., 3.)), (2, (4., 1.))]:
        fixes = [e for e in events if e["tag"] == tag]
        assert [e["tag_sequence"] for e in fixes] == [0xffffffff, 0]
        assert abs(fixes[1]["sample_time_s"] - fixes[0]["sample_time_s"] - .50325) < 1e-7
        for event in fixes:
            assert event["mode"] == "stationary" and event["anchors_used"] == len(ids)
            assert math.dist((event["x_m"], event["y_m"]), truth) < .02, event
    print(f"PASS: C firmware -> U2/M2 -> EKF, anchors {ids}, two tags, drift and rollover")


if __name__ == "__main__":
    data = firmware_packets()
    check(data, (1, 2, 3, 4))
    check(data, (1, 3, 4))
