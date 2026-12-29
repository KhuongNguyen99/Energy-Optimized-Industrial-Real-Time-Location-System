"""Offline map tests. All simulated measurements use temporary YAML files."""
import asyncio
import json
import math
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from tracking import IDS, TAGS, Session, Tracker, config_form, receiver, save_config
from simulation import DEMO, transmit
from uplink import PACKET, UplinkPositionStream, WRAP
from fusion import LIGHT_M_PER_S, TICKS_PER_SECOND


def setup_form(path):
    return {**config_form(path), "rows": [[0, 0, 2.3, 0], [7, 0, 2.4, .125],
                                          [7, 6, 2.2, -.07], [0, 6, 2.4, 0]], "height": 1.2}


class LayoutTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "geometry.yaml"
        self.path.write_text("tag_height_m: null\nanchors: {}\n")

    def test_blank_then_saved_and_stale_form_rejected(self):
        form = config_form(self.path)
        self.assertIsNone(form["height"])
        self.assertEqual(form["rows"], [[None, None, None, 0]] * 4)
        form = setup_form(self.path)
        save_config(self.path, form)
        self.assertEqual(config_form(self.path)["rows"], form["rows"])
        self.assertEqual(receiver.load_geometry(self.path, list(IDS))[0][1], 1.2)
        with self.assertRaisesRegex(ValueError, "changed"):
            save_config(self.path, form)

    def test_bad_geometry_never_overwrites_layout(self):
        save_config(self.path, setup_form(self.path))
        original = self.path.read_bytes()
        for bad in (None, True, math.nan, math.inf, "", 1234567):
            form = setup_form(self.path)
            form["rows"][2][1] = bad
            with self.assertRaises(ValueError):
                save_config(self.path, form)
        for rows in ([[1, 2, 3, 0]] * 4, [[i, 2*i, 2, 0] for i in IDS]):
            with self.assertRaises(ValueError):
                save_config(self.path, {**setup_form(self.path), "rows": rows})
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_old_reports_are_not_displayed_as_live(self):
        now = 42.
        s = Session("live", DEMO, clock=lambda: now)
        for i in IDS:
            s.link(i, "connected")
        stream = UplinkPositionStream(DEMO, settle_s=0)
        transmit(s, stream, 0, now)
        snap = s.snapshot()
        self.assertTrue(all(t["fix"] and not t["stale"] for t in snap["tags"]))
        now += 5
        snap = s.snapshot()
        self.assertFalse(any(a["sync"] for a in snap["anchors"]))
        self.assertTrue(all(t["stale"] for t in snap["tags"]))
        s.set_geometry(None)
        self.assertTrue(all(not t["fix"] and not t["trail"] for t in s.snapshot()["tags"]))

    def test_resting_tag_sleeps_without_projecting_velocity(self):
        now = 0.
        s = Session("live", DEMO, clock=lambda: now)
        for i in IDS:
            s.link(i, "connected")
        s.emit(dict(type="position", tag=1, initialized=True, x_m=1, y_m=2,
                    speed_m_s=0, sigma_xy_m=.25, mode="stationary"))
        for now, stale in [(60, False), (76, True)]:
            for i in IDS:
                s.emit(dict(type="raw", anchor=i, sync_valid=True, radio_ok=True))
            tag = s.snapshot()["tags"][0]
            self.assertEqual(tag["stale"], stale)
            self.assertEqual(tag["trail"], [[1, 2]])


class BLETests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "geometry.yaml"
        self.tracker = Tracker(self.path)
        self.addAsyncCleanup(self.tracker.switch, "stop")

    async def test_real_receiver_four_fake_clients_to_two_positions(self):
        form = setup_form(self.path)
        await self.tracker.configure(form)
        closed = []
        points = [(1.25, 3.75), (5.1, 2.2)]
        found = {i: (SimpleNamespace(number=i, address=str(i)),
                     SimpleNamespace(local_name=f"UWB-A{i}", rssi=-50-i)) for i in IDS}
        found[9] = (None, SimpleNamespace(local_name="Unrelated"))
        class Client:
            is_connected = True

            def __init__(self, device, timeout):
                self.i = device.number

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                closed.append(self.i)

            async def start_notify(self, uuid, notify):
                if uuid != receiver.NOTIFY_UUID:
                    raise ValueError("wrong BLE characteristic")
                i = self.i
                x, y, z, bias = form["rows"][i-1]
                for tag in TAGS:
                    distance = math.dist((x, y, z), (*points[tag-1], form["height"]))
                    reference = math.dist((x, y, z), form["rows"][0][:3])
                    ticks = round((.02*tag+(distance-reference+bias)/LIGHT_M_PER_S)*TICKS_PER_SECOND)
                    notify(None, PACKET.pack(b"U2", i, 9 | (1 << tag), 88, 125,
                                            TICKS_PER_SECOND//10-WRAP, ticks))

        with patch("bleak.BleakClient", Client), patch("bleak.BleakScanner.discover",
                                                       AsyncMock(return_value=found)):
            await self.tracker.switch("live")
            for _ in range(60):
                await asyncio.sleep(.05)
                snap = self.tracker.session.snapshot()
                if all(t["fix"] for t in snap["tags"]):
                    break
            self.assertEqual([a["rssi"] for a in snap["anchors"]], [-51, -52, -53, -54])
            self.assertTrue(all(a["sync"] and a["phase"] == "connected" for a in snap["anchors"]))
            for tag, point in zip(snap["tags"], points):
                f = tag["fix"]
                self.assertIsNotNone(f)
                self.assertEqual(f["anchors_used"], 4)
                self.assertLess(math.dist((f["x_m"], f["y_m"]), point), .025)
            json.dumps(snap, allow_nan=False)
            await self.tracker.switch("stop")
            self.assertEqual(sorted(closed), list(IDS))
            self.assertFalse(any(t["fix"] for t in self.tracker.session.snapshot()["tags"]))

    async def test_simulation_is_separate_and_bounded(self):
        with patch("bleak.BleakScanner.discover") as scan:
            await self.tracker.switch("demo")
            with self.assertRaisesRegex(ValueError, "Live"):
                await self.tracker.configure(setup_form(self.path))
            await asyncio.sleep(.1)
            self.assertTrue(all(t["fix"] for t in self.tracker.session.snapshot()["tags"]))
            await self.tracker.switch("stop")
            scan.assert_not_called()
        self.assertIsNone(self.tracker.session.layout)
        self.assertFalse(self.path.exists())

    async def test_scan_failure_and_recovery_state(self):
        with patch("bleak.BleakScanner.discover", AsyncMock(side_effect=OSError("adapter busy"))):
            await self.tracker.switch("live")
            await asyncio.sleep(.05)
            s = self.tracker.session
            self.assertIn("adapter busy", s.snapshot()["error"])
            s.link(None, "scanned")
            self.assertIsNone(s.snapshot()["error"])
            self.assertEqual(s.snapshot()["scans"], 1)


if __name__ == "__main__":
    unittest.main()
