import csv
import io
import json
import struct
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

from receiver import (LIGHT_M_PER_S, NOMINAL_SYNC_TICKS, SECOND_HALF_OFFSET_TICKS,
                      TICKS_PER_SECOND,
                      WRAP, Output, Report, load_geometry, parse_motion_packet,
                      parse_packet, solve_xy)


class ReceiverTests(unittest.TestCase):
    def test_packet(self):
        raw = struct.pack("<2sBBIIII", b"U1", 2, 0x0F, 77,
                          NOMINAL_SYNC_TICKS - WRAP, 1_277_952_000, 3_194_880_000)
        report = parse_packet(raw, 2)
        self.assertEqual(report.sync_ticks, NOMINAL_SYNC_TICKS)
        self.assertTrue(report.has_tag(1))
        self.assertTrue(report.has_tag(2))
        with self.assertRaises(ValueError):
            parse_packet(raw[:-1], 2)
        with self.assertRaises(ValueError):
            parse_packet(raw, 3)
        with self.assertRaises(ValueError):
            parse_packet(raw[:3] + bytes([0x07]) + raw[4:], 2)

    def test_second_half_wire_offsets_restore_present_ticks(self):
        sync_ticks = NOMINAL_SYNC_TICKS - 830_000
        first_actual = SECOND_HALF_OFFSET_TICKS + 1_277_952_000  # 520 ms
        second_actual = SECOND_HALF_OFFSET_TICKS + 3_194_880_000  # 550 ms
        raw = struct.pack("<2sBBIIII", b"U1", 2, 0x1F, 201,
                          sync_ticks - WRAP,
                          first_actual - SECOND_HALF_OFFSET_TICKS,
                          second_actual - SECOND_HALF_OFFSET_TICKS)
        report = parse_packet(raw, 2)
        self.assertEqual(report.epoch, 201)
        self.assertEqual(report.t1_ticks, first_actual)
        self.assertEqual(report.t2_ticks, second_actual)
        self.assertEqual(report.flags, 0x1F)
        self.assertGreater(second_actual - SECOND_HALF_OFFSET_TICKS, WRAP // 2)
        only_t1 = struct.pack("<2sBBIIII", b"U1", 2, 0x1B, 201,
                              sync_ticks - WRAP, 0, 0)
        self.assertEqual(parse_packet(only_t1, 2).t2_ticks, 0)
        first_half = struct.pack("<2sBBIIII", b"U1", 2, 0x0F, 200,
                                 sync_ticks - WRAP, 50, 60)
        self.assertEqual((parse_packet(first_half, 2).t1_ticks,
                          parse_packet(first_half, 2).t2_ticks), (50, 60))

    def test_second_half_tdoa_with_different_anchor_clock_rates(self):
        sites = {1: np.array([0., 0., 2.]), 2: np.array([6., 0., 2.]),
                 3: np.array([0., 6., 2.]), 4: np.array([6., 6., 2.])}
        biases = {1: 0.0, 2: 0.12, 3: -0.08, 4: 0.05}
        clock_ppm = {1: 120, 2: -130, 3: 75, 4: -170}
        geometry = ({a: (sites[a], biases[a]) for a in sites}, 1.4)
        truth = {1: np.array([2., 3., 1.4]), 2: np.array([4., 1., 1.4])}
        reports = {}
        sync_epoch = 100
        epoch = (2 * sync_epoch + 1) & 0xFFFFFFFF
        for anchor in sites:
            sync_ticks = round(NOMINAL_SYNC_TICKS * (1 + clock_ppm[anchor] / 1_000_000))
            sync_distance = np.linalg.norm(sites[anchor] - sites[1])
            actual_ticks = []
            for tag, emission_s in ((1, 0.52), (2, 0.55)):
                travel = np.linalg.norm(sites[anchor] - truth[tag])
                measured_s = emission_s + (travel - sync_distance + biases[anchor]) / LIGHT_M_PER_S
                actual_ticks.append(round(measured_s * TICKS_PER_SECOND * sync_ticks / NOMINAL_SYNC_TICKS))
            wire_ticks = [ticks - SECOND_HALF_OFFSET_TICKS for ticks in actual_ticks]
            raw = struct.pack("<2sBBIIII", b"U1", anchor, 0x1F, epoch,
                              sync_ticks - WRAP, *wire_ticks)
            reports[anchor] = parse_packet(raw, anchor)
            self.assertEqual((reports[anchor].t1_ticks, reports[anchor].t2_ticks),
                             tuple(actual_ticks))
        self.assertGreater(wire_ticks[1], WRAP // 2)  # 550 ms T2 residual is unsigned
        for tag in (1, 2):
            x, y, rms, ambiguous = solve_xy(reports, geometry, tag, [1, 2, 3, 4])
            self.assertLess(np.linalg.norm(np.array([x, y]) - truth[tag][:2]), 0.03)
            self.assertLess(rms, 0.01)
            self.assertFalse(ambiguous)
        motion = struct.pack("<2sBBIbbbBHbbbBH", b"M1", 1, 1, epoch,
                             1, 2, 3, 0x07, 1100, 0, 0, 0, 0, 0)
        self.assertEqual(parse_motion_packet(motion, 1)[0].epoch, epoch)

    def test_motion_packet_two_tags_and_unavailable_fields(self):
        raw = struct.pack("<2sBBIbbbBHbbbBH", b"M1", 3, 3, 91,
                          -64, 0, 63, 0x0F, 2240,
                          42, -2, -5, 0x04, 1700)
        self.assertEqual(len(raw), 20)
        first, second = parse_motion_packet(raw, 3)
        self.assertEqual((first.anchor, first.epoch, first.tag), (3, 91, 1))
        self.assertEqual(first.event()["motion"], "moving")
        self.assertAlmostEqual(first.event()["x_g"], -1.024)
        self.assertAlmostEqual(first.event()["z_g"], 1.008)
        self.assertEqual(first.event()["peak_g"], 2.24)
        self.assertTrue(first.event()["peak_incomplete"])
        self.assertEqual((second.tag, second.event()["peak_g"]), (2, 1.7))
        self.assertIsNone(second.event()["motion"])
        self.assertIsNone(second.event()["x_g"])
        self.assertIsNone(second.event()["y_g"])
        self.assertIsNone(second.event()["z_g"])
        output = Output(None)
        output.live = True
        with redirect_stdout(io.StringIO()) as display:
            output.emit(second.event())
        self.assertIn("XYZ unavailable", display.getvalue())
        self.assertIn("motion unavailable", display.getvalue())
        self.assertEqual(len(parse_motion_packet(raw[:3] + b"\x02" + raw[4:], 3)), 1)
        self.assertEqual(parse_motion_packet(raw[:3] + b"\x02" + raw[4:], 3)[0].tag, 2)
        for invalid in (raw[:-1], raw[:2] + b"\x05" + raw[3:],
                        raw[:3] + b"\x00" + raw[4:]):
            with self.assertRaises(ValueError):
                parse_motion_packet(invalid, 3)
        with self.assertRaises(ValueError):
            parse_motion_packet(raw, 2)
        with self.assertRaises(ValueError):
            parse_packet(raw, 3)

    def test_motion_event_json_csv_and_live(self):
        raw = struct.pack("<2sBBIbbbBHbbbBH", b"M1", 1, 1, 12,
                          10, -20, 62, 0x06, 1350,
                          127, 127, 127, 0xFF, 65535)
        event = parse_motion_packet(raw, 1)[0].event()
        with tempfile.TemporaryDirectory() as directory:
            for suffix in (".jsonl", ".csv"):
                path = Path(directory) / ("events" + suffix)
                output = Output(path)
                with redirect_stdout(io.StringIO()) as display:
                    output.emit(event)
                output.close()
                self.assertEqual(json.loads(display.getvalue())["type"], "motion")
                if suffix == ".jsonl":
                    saved = json.loads(path.read_text(encoding="utf-8"))
                else:
                    with path.open(newline="", encoding="utf-8") as stream:
                        saved = next(csv.DictReader(stream))
                self.assertEqual(str(saved["anchor"]), "1")
                self.assertEqual(str(saved["epoch"]), "12")
                self.assertEqual(str(saved["tag"]), "1")
                self.assertEqual(float(saved["x_g"]), 0.16)
                self.assertEqual(float(saved["peak_g"]), 1.35)
            output = Output(None)
            output.live = True
            with redirect_stdout(io.StringIO()) as display:
                output.emit(event)
            self.assertIn("A1 T1", display.getvalue())
            self.assertIn("X +0.160 g", display.getvalue())
            self.assertIn("motion stationary", display.getvalue())

    def test_geometry_missing_and_collinear(self):
        geometry, message = load_geometry(None, [1, 2, 3])
        self.assertIsNone(geometry)
        self.assertIn("raw packets", message)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "geometry.json"
            path.write_text(json.dumps({"tag_height_m": 1.0, "anchors": {
                "1": {"xyz_m": [0, 0, 2]}, "2": {"xyz_m": [1, 0, 2]},
                "3": {"xyz_m": [2, 0, 2]}}}))
            geometry, message = load_geometry(path, [1, 2, 3])
            self.assertIsNone(geometry)
            self.assertIn("collinear", message)

    def test_two_tags_clock_drift_propagation_and_bias(self):
        sites = {1: np.array([0., 0., 2.]), 2: np.array([6., 0., 2.]),
                 3: np.array([0., 6., 2.]), 4: np.array([6., 6., 2.])}
        biases = {1: 0.0, 2: 0.12, 3: -0.08, 4: 0.05}
        geometry = ({a: (sites[a], biases[a]) for a in sites}, 1.4)
        truth = {1: np.array([2., 3., 1.4]), 2: np.array([4., 1., 1.4])}
        reports = {}
        for anchor in sites:
            sync_ticks = NOMINAL_SYNC_TICKS + (anchor - 2) * 110_000
            sync_distance = np.linalg.norm(sites[anchor] - sites[1])
            tag_ticks = []
            for tag, emission_s in ((1, 0.02), (2, 0.05)):
                travel = np.linalg.norm(sites[anchor] - truth[tag])
                measured_s = emission_s + (travel - sync_distance + biases[anchor]) / LIGHT_M_PER_S
                tag_ticks.append(round(measured_s * TICKS_PER_SECOND * sync_ticks / NOMINAL_SYNC_TICKS))
            reports[anchor] = Report(anchor, 0x0F, 42, sync_ticks, *tag_ticks)
        for tag in (1, 2):
            x, y, rms, ambiguous = solve_xy(reports, geometry, tag, [1, 2, 3, 4])
            self.assertLess(np.linalg.norm(np.array([x, y]) - truth[tag][:2]), 0.03)
            self.assertLess(rms, 0.01)
            self.assertFalse(ambiguous)


if __name__ == "__main__":
    unittest.main()
