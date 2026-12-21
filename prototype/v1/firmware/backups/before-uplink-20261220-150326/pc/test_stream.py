"""Exercise the actual U1/M1 receive path with simulated BLE notifications."""

import asyncio
import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import yaml

from receiver import (GeometryWatch, MOTION_PACKET, PACKET,
                      PositionStream, SECOND_HALF_OFFSET_TICKS, WRAP, run)
from test_filter import GEOMETRY, motion, reports


def geometry_yaml():
    anchors, height = GEOMETRY
    return yaml.safe_dump({"tag_height_m": height, "anchors": {
        f"A{a}": {"xyz_m": xyz.tolist(), "bias_m": bias}
        for a, (xyz, bias) in anchors.items()}})


class StreamTests(unittest.TestCase):
    def test_config_changes_clear_tracks_and_reject_invalid_values(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "geometry.yaml"
            watch = GeometryWatch(path, [1, 2, 3, 4])
            valid = geometry_yaml()
            for i, text in enumerate([valid.replace("1.4", "null"), valid,
                                      "anchors: [", valid, valid.replace("1.4", ".nan")]):
                path.write_text(text, encoding="utf-8")
                message = watch.check(i)
                self.assertEqual(watch.stream is not None, text == valid)
                self.assertIn("EKF" if text == valid else "raw packets", message)
                self.assertIsNone(watch.check(i + 0.5))
            path.unlink()
            self.assertIn("raw packets", watch.check(10))

    def test_retry_windows_read_error_without_another_config_edit(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "geometry.yaml"
            path.write_text(geometry_yaml(), encoding="utf-8")
            watch = GeometryWatch(path, [1, 2, 3, 4])
            with patch.object(Path, "read_text", side_effect=PermissionError("busy")):
                self.assertIn("busy", watch.check(0))
                self.assertIsNone(watch.check(1))
            self.assertIn("EKF", watch.check(2))

    def test_reboot_after_slow_reconnection_and_normal_wrap(self):
        def cycle(epoch, now):
            for r in reports(epoch).values():
                stream.add(r, now)
            return stream.flush(now + .4)

        stream = PositionStream(GEOMETRY)
        cycle(0xfffffffe, 0)
        self.assertFalse(cycle(0, 1)[0]["initialized"])
        cycle(3000, 2)
        self.assertEqual(cycle(2998, 3), [])
        self.assertFalse(cycle(3002, 4)[0]["initialized"])
        self.assertEqual(cycle(34, 22), [])
        restart = cycle(36, 23)
        self.assertIn("restarted", restart[0]["message"])
        self.assertTrue(restart[1]["initialized"])

    def test_delayed_motion_duplicate_copies_and_missing_receiver(self):
        stream = PositionStream(GEOMETRY)
        for r in reports(100).values():
            stream.add(r, 0)
        self.assertEqual(stream.flush(.1), [])
        for a in (4, 3, 2, 1, 1):
            stream.add(replace(motion(100), anchor=a), .18)
        events = stream.flush(.4)
        self.assertEqual([e["mode"] for e in events], ["moving", "unknown"])
        self.assertEqual(events[0], PositionStream(GEOMETRY).tracker.update(
            reports(100), 1, motion(100)))
        for r in reports(100).values():
            stream.add(r, .6)
        self.assertEqual(stream.flush(1), [])
        for r in reports(102, selected=(2, 3, 4)).values():
            stream.add(r, 1)
        stream.add(replace(motion(102), anchor=2), 1.01)
        stream.add(replace(motion(102), anchor=3, peak_mg=1100), 1.03)
        for event in stream.flush(1.5):
            self.assertEqual(event["anchors_used"], 3)
            self.assertEqual(event["mode"], "unknown")
            self.assertFalse(event["initialized"])
        for r in reports(104, selected=(1, 2)).values():
            stream.add(r, 2)
        self.assertEqual([e["type"] for e in stream.flush(3)], ["status", "status"])

    def test_ten_stationary_updates_per_tag_after_moving(self):
        stream = PositionStream(GEOMETRY)
        events = []
        for cycle in range(6):
            # Start the stationary burst in slot two, finish in slot one.
            for epoch in (2*cycle + 1, 2*cycle):
                if epoch > 10:
                    continue
                for a, report in reports(epoch).items():
                    stream.add(report, cycle)
                    for tag in (1, 2):
                        kind = "stationary" if epoch else "moving"
                        sample = motion(epoch, tag, kind, xyz=(0, 0, 62))
                        stream.add(replace(sample, anchor=a), cycle)
            events.extend(stream.flush(cycle + .4))
        for tag in (1, 2):
            fixes = [e for e in events if e["tag"] == tag]
            self.assertEqual([e["epoch"] for e in fixes], list(range(11)))
            self.assertEqual([e["mode"] for e in fixes], ["moving"] + ["stationary"] * 10)
            self.assertFalse(any(e["initialized"] for e in fixes[1:]))
            self.assertLess(fixes[-1]["sigma_xy_m"], fixes[1]["sigma_xy_m"])

    def test_ble_to_csv_both_halves_reordered_and_two_tags(self):
        class Client:
            is_connected = True

            def __init__(self, device, timeout):
                self.anchor = device

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                pass

            async def start_notify(self, uuid, callback):
                for epoch in (21, 20):
                    r = reports(epoch)[self.anchor]
                    offset = SECOND_HALF_OFFSET_TICKS if epoch & 1 else 0
                    raw = PACKET.pack(b"U1", self.anchor, r.flags, epoch,
                                      r.sync_ticks - WRAP, r.t1_ticks - offset, r.t2_ticks - offset)
                    sample = MOTION_PACKET.pack(b"M1", self.anchor, 3, epoch,
                                                0, 0, 63, 7, 1250, 0, 0, 62, 6, 1020)
                    for packet in ([sample, raw] if self.anchor % 2 else [raw, sample]):
                        callback(None, packet)

        fake = {i: (i, SimpleNamespace(local_name=f"UWB-A{i}")) for i in range(1, 5)}
        with tempfile.TemporaryDirectory() as temp:
            args = SimpleNamespace(config=Path(temp)/"room.yaml", log=Path(temp)/"tags.csv",
                                   live=True, seconds=.65, anchors=list(fake))
            args.config.write_text(geometry_yaml(), encoding="utf-8")
            with patch("bleak.BleakClient", Client), redirect_stdout(io.StringIO()) as display, \
                    patch("bleak.BleakScanner.discover", AsyncMock(return_value=fake)):
                asyncio.run(run(args))
            self.assertIn("T1 EKF", display.getvalue())
            with args.log.open(newline="", encoding="utf-8") as f:
                events = list(csv.DictReader(f))
            fixes = [row for row in events if row["type"] == "position"]
            self.assertEqual([r["epoch"] for r in fixes], ["20", "20", "21", "21"])
            self.assertEqual([r["mode"] for r in fixes], ["moving", "stationary"] * 2)
            self.assertEqual([r["initialized"] for r in fixes], ["True"]*2 + ["False"]*2)
            for r in fixes:
                x, y = (2, 3) if r["tag"] == "1" else (4, 1)
                self.assertAlmostEqual(float(r["x_m"]), x, delta=.03)
                self.assertAlmostEqual(float(r["y_m"]), y, delta=.03)


if __name__ == "__main__":
    unittest.main()
