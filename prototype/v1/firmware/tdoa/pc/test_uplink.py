"""U2/M2 wire and receive-path checks with independent physical simulations."""

import asyncio
import csv
import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import numpy as np
import yaml

from fusion import LIGHT_M_PER_S, NOMINAL_SYNC_TICKS, TICKS_PER_SECOND, solve_xy
from receiver import MOTION_PACKET, MotionSample, Output, parse_motion_packet, parse_packet, run
from uplink import PACKET, WRAP, UplinkPositionStream, parse_uplink_packet


SITES = {1: np.array([0., 0., 2.]), 2: np.array([6., 0., 2.]),
         3: np.array([0., 6., 2.]), 4: np.array([6., 6., 2.])}
BIASES = {1: 0., 2: .12, 3: -.08, 4: .05}
GEOMETRY = ({a: (xyz, BIASES[a]) for a, xyz in SITES.items()}, 1.4)
CLOCK_PPM = {1: 124.5, 2: -201.3, 3: 74.9, 4: -160.2}


def synthetic(sequence, opening, fraction=.81, tag=1, xy=(2., 3.), selected=(1, 2, 3, 4)):
    """Independent TOF and local clock model, quantized through the actual wire."""
    frames = {}
    point = np.array([*xy, GEOMETRY[1]])
    for a in selected:
        clock = 1 + CLOCK_PPM[a] * 1e-6
        span = round(.1 * TICKS_PER_SECOND * clock)
        delay = (np.linalg.norm(point - SITES[a]) - np.linalg.norm(SITES[a] - SITES[1]) +
                 BIASES[a]) / LIGHT_M_PER_S
        dt = round((fraction * .1 + delay) * TICKS_PER_SECOND * clock)
        flags = 9 | (1 << tag) | (0x10 if dt >= WRAP else 0)
        wire = PACKET.pack(b"U2", a, flags, sequence, opening, span - WRAP, dt % WRAP)
        frames[a] = wire
    return frames


def enqueue(stream, sequence, opening, now=0., fraction=.81, tag=1, xy=(2., 3.),
            selected=(1, 2, 3, 4)):
    for a, wire in synthetic(sequence, opening, fraction, tag, xy, selected).items():
        stream.add(parse_uplink_packet(wire, a), now)


def sample(sequence, tag=1, anchor=1, flags=6):
    return MotionSample(anchor, sequence, tag, 0, 0, 62, flags, 1030, "M2")


class UplinkWireTests(unittest.TestCase):
    def test_arbitrary_transmit_phases_clock_drift_and_33bit_delta(self):
        rng = np.random.default_rng(807)
        for tag in (1, 2):
            for fraction in [.00001, .5, .68, .99999, *rng.uniform(.001, .999, 7)]:
                xy = rng.uniform(1, 5, 2)
                frames = synthetic(0xE41D001B, 0xFFFFFFFD, fraction, tag, xy)
                reports = {a: parse_uplink_packet(data, a) for a, data in frames.items()}
                for a, report in reports.items():
                    self.assertEqual(report.tag, tag)
                    self.assertEqual(report.tag_sequence, 0xE41D001B)
                    self.assertEqual(report.opening_beacon_index, 0xFFFFFFFD)
                    expected_high = fraction*.1*TICKS_PER_SECOND*(1+CLOCK_PPM[a]*1e-6) >= WRAP
                    self.assertEqual(bool(report.flags & 0x10), expected_high)
                x, y, rms, ambiguous = solve_xy(reports, GEOMETRY, tag, list(reports))
                self.assertLess(math.dist((x, y), xy), .025)
                self.assertLess(rms, .015)
                self.assertFalse(ambiguous)

    def test_strict_validation_and_legacy_wire_separation(self):
        def frame(flags=11, seq=4, span=NOMINAL_SYNC_TICKS-WRAP, dt=100, anchor=1):
            return PACKET.pack(b"U2", anchor, flags, seq, 123, span, dt)
        for bad in [frame()[:-1], frame(anchor=5), frame(flags=15), frame(flags=43),
                    frame(flags=3), frame(span=0), frame(dt=NOMINAL_SYNC_TICKS-WRAP, flags=27),
                    frame(flags=10, span=1, dt=0), frame(flags=26, span=0, dt=0),
                    frame(flags=9, seq=3, dt=0), frame(flags=9, seq=0, dt=1),
                    frame(span=NOMINAL_SYNC_TICKS-WRAP+TICKS_PER_SECOND//1000+1)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_uplink_packet(bad)
        with self.assertRaises(ValueError):
            parse_uplink_packet(frame(), 2)
        with self.assertRaises(ValueError):
            parse_packet(frame())
        with self.assertRaises(ValueError):
            parse_uplink_packet(b"U1" + frame()[2:])

    def test_unsynchronized_and_radio_failed_heartbeats(self):
        for flags, sequence, span in [(9, 0, NOMINAL_SYNC_TICKS-WRAP), (8, 0, 0),
                                      (0, 0, 0), (10, 888, 0), (12, 777, 0)]:
            report = parse_uplink_packet(PACKET.pack(b"U2", 3, flags, sequence, 19, span, 0))
            self.assertEqual(report.valid, bool(flags & 1))
            self.assertEqual(report.sync_ticks, NOMINAL_SYNC_TICKS if flags & 1 else 0)
            stream = UplinkPositionStream(GEOMETRY)
            stream.add(report, 0)
            self.assertEqual(stream.flush(10), [])

    def test_m2_one_tag_mask_and_sequence_namespace(self):
        for tag in (1, 2):
            wire = MOTION_PACKET.pack(b"M2", 3, 1 << (tag-1), 0xFFFF0007,
                                      1, 2, 62, 7, 1800, -3, 4, 61, 6, 1050)
            received, = parse_motion_packet(wire, 3)
            self.assertEqual((received.tag, received.protocol), (tag, "M2"))
            self.assertEqual(received.event()["tag_sequence"], 0xFFFF0007)
            with self.assertRaises(ValueError):
                parse_motion_packet(wire[:3] + b"\x03" + wire[4:])
        stream = UplinkPositionStream(GEOMETRY)
        with self.assertRaises(ValueError):
            stream.add(replace(sample(5), protocol="M1"), 0)


class UplinkStreamTests(unittest.TestCase):
    def test_full_six_observation_batch_per_tag_has_normal_display_delay(self):
        stream = UplinkPositionStream(GEOMETRY)
        for a in (4, 3, 2, 1):
            for i in reversed(range(6)):
                sequence = (WRAP-3+i) % WRAP
                for tag in (2, 1):
                    wire = synthetic(sequence, 700+i, .27 + .08*tag, tag)[a]
                    stream.add(parse_uplink_packet(wire), 100. + .02*(4-a))
        self.assertEqual(stream.flush(100.39), [])
        for i in range(6):
            for tag in (1, 2):
                stream.add(sample((WRAP-3+i) % WRAP, tag), 100.395)
        fixes = stream.flush(100.401)
        self.assertEqual(len(fixes), 12)
        self.assertTrue(all(e["type"] == "position" for e in fixes))
        self.assertEqual([e["opening_beacon_index"] for e in fixes], [700+i for i in range(6) for _ in range(2)])
        self.assertTrue(all(e["mode"] == "stationary" for e in fixes))

    def test_batch_order_two_tags_same_sequence_and_late_motion(self):
        stream = UplinkPositionStream(GEOMETRY)
        # Reverse both sample and anchor arrival order; same sequence on both tags.
        for sequence, opening, fraction in [(900000002, 109, .91), (900000000, 100, .79),
                                             (900000001, 105, .12)]:
            for tag in (2, 1):
                wires = synthetic(sequence, opening, fraction, tag, (2+tag, 2))
                for a in reversed(wires):
                    stream.add(parse_uplink_packet(wires[a]), .02*a)
        self.assertEqual(stream.flush(.3), [])
        for sequence in (900000000, 900000001, 900000002):
            for tag in (1, 2):
                for a in (4, 3, 2, 1):
                    stream.add(sample(sequence, tag, a), .35)
        fixes = stream.flush(.49)
        self.assertEqual([f["tag_sequence"] for f in fixes],
                         [900000000]*2 + [900000001]*2 + [900000002]*2)
        self.assertEqual([f["mode"] for f in fixes], ["stationary"]*6)
        for tag in (1, 2):
            track = [f for f in fixes if f["tag"] == tag]
            self.assertAlmostEqual(track[1]["sample_time_s"]-track[0]["sample_time_s"], .433, places=7)
            self.assertAlmostEqual(track[2]["sample_time_s"]-track[1]["sample_time_s"], .479, places=7)
            self.assertEqual([f["initialized"] for f in track], [True, False, False])

    def test_sequence_wrap_random_restart_and_stationary_gap_never_determine_dt(self):
        stream = UplinkPositionStream(GEOMETRY)
        events = []
        for seq, index, now in [(WRAP-1, 500, 0), (0, 505, 1),
                                (1900800117, 510, 2), (18, 1110, 3)]:
            enqueue(stream, seq, index, now)
            events.extend(stream.flush(now+.41))
        self.assertEqual([e["initialized"] for e in events], [True, False, False, True])
        self.assertAlmostEqual(events[1]["sample_time_s"]-events[0]["sample_time_s"], .5)
        self.assertAlmostEqual(events[-1]["sample_time_s"]-events[-2]["sample_time_s"], 60.)

    def test_beacon_wrap_order_in_one_burst(self):
        stream = UplinkPositionStream(GEOMETRY)
        for seq, index in [(2, 3), (0, WRAP-7), (1, WRAP-2)]:
            enqueue(stream, seq, index)
        events = stream.flush(.41)
        self.assertEqual([e["tag_sequence"] for e in events], [0, 1, 2])
        self.assertEqual([e["initialized"] for e in events], [True, False, False])
        self.assertAlmostEqual(events[-1]["sample_time_s"]-events[0]["sample_time_s"], 1.)

    def test_master_restart_requires_separate_corroborated_batches(self):
        stream = UplinkPositionStream(GEOMETRY)
        enqueue(stream, 100, 9000)
        stream.flush(.41)
        for seq, opening in [(101, 0), (102, 5), (103, 9)]:
            enqueue(stream, seq, opening, 1.)
        self.assertEqual(stream.flush(1.41), [])
        enqueue(stream, 104, 14, 2.)
        events = stream.flush(2.41)
        self.assertIn("restarted", events[0]["message"])
        self.assertTrue(events[1]["initialized"])
        self.assertEqual(events[1]["opening_beacon_index"], 14)

    def test_heartbeat_quorum_recovers_reboot_while_tags_sleep(self):
        stream = UplinkPositionStream(GEOMETRY)
        def heartbeat(opening, now, selected=(1, 2, 3, 4)):
            for a in selected:
                wire = PACKET.pack(b"U2", a, 9, 0, opening, NOMINAL_SYNC_TICKS-WRAP, 0)
                stream.add(parse_uplink_packet(wire), now)
            return stream.flush(now+.41)
        # Observe the same heartbeat indexes both before and after reboot.
        self.assertEqual(heartbeat(9, 0), [])
        self.assertEqual(heartbeat(19, 1), [])
        enqueue(stream, 250, 309, 30.)
        self.assertTrue(stream.flush(30.41)[0]["initialized"])
        self.assertEqual(heartbeat(9, 31, selected=(1,)), [])
        self.assertEqual(heartbeat(9, 32), [])
        reboot = heartbeat(19, 33)
        self.assertIn("restarted", reboot[0]["message"])
        self.assertEqual(len(reboot), 1)  # no heartbeat-generated fixes
        enqueue(stream, 251, 609, 90.)
        self.assertTrue(stream.flush(90.41)[0]["initialized"])

    def test_old_pending_session_is_discarded_after_master_restart(self):
        stream = UplinkPositionStream(GEOMETRY)
        enqueue(stream, 1, 8000)
        stream.flush(.41)
        enqueue(stream, 2, 9, 1.)
        stream.flush(1.41)
        enqueue(stream, 3, 19, 2.)
        enqueue(stream, 4, 8005, 2.)
        events = stream.flush(2.41)
        self.assertEqual([e["type"] for e in events], ["status", "position"])
        self.assertEqual(stream.last_index, 19)

    def test_duplicate_and_late_data_do_not_rewind_tracks(self):
        stream = UplinkPositionStream(GEOMETRY)
        enqueue(stream, 30, 150)
        first = stream.flush(.41)[0]
        enqueue(stream, 30, 150, 1.)
        self.assertEqual(stream.flush(1.41), [])
        enqueue(stream, 29, 145, 2.)
        late = stream.flush(2.41)
        self.assertEqual(late[0]["type"], "status")
        self.assertIn("late", late[0]["message"])
        enqueue(stream, 31, 155, 3.)
        next_event = stream.flush(3.41)[0]
        self.assertAlmostEqual(next_event["sample_time_s"]-first["sample_time_s"], .5)

    def test_exact_identity_and_drop_cannot_mix_anchors(self):
        stream = UplinkPositionStream(GEOMETRY)
        enqueue(stream, 7, 100, selected=(1, 2))
        enqueue(stream, 7, 101, selected=(3, 4))
        enqueue(stream, 8, 100, selected=(3, 4))
        self.assertFalse(any(e["type"] == "position" for e in stream.flush(.41)))
        enqueue(stream, 9, 106, now=1., selected=(1, 3, 4))
        event, = stream.flush(1.41)
        self.assertEqual(event["anchors_used"], 3)
        self.assertAlmostEqual(event["x_m"], 2, delta=.03)

    def test_motion_only_conflict_and_invalid_radio_reports(self):
        stream = UplinkPositionStream(GEOMETRY)
        stream.add(sample(500), 0.)
        self.assertEqual(stream.flush(.5), [])
        enqueue(stream, 500, 10, now=.6)
        event, = stream.flush(1.01)
        self.assertEqual(event["mode"], "stationary")
        enqueue(stream, 501, 15, now=2.)
        stream.add(sample(501), 2.1)
        stream.add(replace(sample(501, anchor=2), peak_mg=1900), 2.2)
        self.assertEqual(stream.flush(2.41)[0]["mode"], "unknown")
        for a in SITES:
            stream.add(parse_uplink_packet(PACKET.pack(b"U2", a, 10, 502, 20, 0, 0)), 3.)
        self.assertEqual(stream.flush(3.41), [])

    def test_geometry_noise_uses_actual_fraction_not_sequence_or_tag(self):
        results = []
        for tag, seq in [(1, 0), (1, 1), (2, 180051)]:
            stream = UplinkPositionStream(GEOMETRY)
            enqueue(stream, seq, 900, fraction=.5, tag=tag)
            results.append(stream.flush(.41)[0])
        self.assertAlmostEqual(results[0]["sigma_xy_m"], results[1]["sigma_xy_m"], places=10)
        self.assertAlmostEqual(results[0]["sigma_xy_m"], results[2]["sigma_xy_m"], places=10)
        stream = UplinkPositionStream(GEOMETRY)
        enqueue(stream, 0, 900, fraction=.99)
        self.assertGreater(stream.flush(.41)[0]["sigma_xy_m"], results[0]["sigma_xy_m"])

    def test_bad_receiver_conflict_and_range_outlier_do_not_poison_following_fix(self):
        stream = UplinkPositionStream(GEOMETRY)
        enqueue(stream, 1, 0)
        stream.flush(.41)
        bad = {a: parse_uplink_packet(w) for a, w in synthetic(2, 5).items()}
        bad[4] = replace(bad[4], dt_ticks=bad[4].dt_ticks + round(20*TICKS_PER_SECOND/LIGHT_M_PER_S))
        for r in bad.values():
            stream.add(r, 1.)
        self.assertEqual(stream.flush(1.41)[0]["type"], "status")
        enqueue(stream, 3, 10, 2.)
        self.assertFalse(stream.flush(2.41)[0]["initialized"])
        enqueue(stream, 4, 15, 3.)
        other = parse_uplink_packet(synthetic(4, 15)[4])
        stream.add(replace(other, dt_ticks=other.dt_ticks+10), 3.1)
        self.assertEqual(stream.flush(3.41)[0]["anchors_used"], 3)

    def test_moving_speed_is_invariant_to_ble_arrival_delays(self):
        def trace(arrivals):
            stream = UplinkPositionStream(GEOMETRY)
            events = []
            for i, now in enumerate(arrivals):
                # Nonuniform transmission phase and dropped attempt numbers.
                radio_time = .5*i + [.011, .063, .094][i % 3]
                opening = int(radio_time / .1)
                frac = radio_time / .1 - opening
                seq = (0xE1000050 + 13*i) % WRAP
                enqueue(stream, seq, opening, now, frac, xy=(2+.3*radio_time, 3.))
                stream.add(sample(seq, flags=7), now+.12)
                events.extend(stream.flush(now+.41))
            return events
        immediate = trace(np.arange(9)*.5)
        delayed = trace([0, 1, 3, 8, 9, 10, 12, 19, 25])
        for a, b in zip(immediate, delayed):
            self.assertEqual(a, b)
        self.assertAlmostEqual(immediate[-1]["vx_m_s"], .3, delta=.06)

    def test_bounded_caches_and_empty_conflicted_group(self):
        stream = UplinkPositionStream(GEOMETRY)
        for seq in range(1100):
            stream.add(sample(seq), 0)
        self.assertLessEqual(len(stream.motion), 1024)
        stream.flush(3.)
        self.assertEqual(len(stream.motion), 0)
        wire = synthetic(1, 0)[1]
        report = parse_uplink_packet(wire)
        stream.add(report, 4.)
        stream.add(replace(report, dt_ticks=report.dt_ticks+1), 4.)
        self.assertEqual(stream.flush(4.41)[0]["type"], "status")


class UplinkReceiveTests(unittest.TestCase):
    def test_live_heartbeat_and_single_tag_are_unambiguous(self):
        out = Output(None)
        out.live = True
        heartbeat = parse_uplink_packet(PACKET.pack(b"U2", 1, 9, 0, 329,
                                                   NOMINAL_SYNC_TICKS-WRAP, 0))
        with redirect_stdout(io.StringIO()) as display:
            out.emit(heartbeat.event())
            out.emit(parse_uplink_packet(synthetic(8000, 329)[1]).event())
        first, second = display.getvalue().splitlines()
        self.assertIn("U2 A1", first)
        self.assertIn("beacon 329", first)
        self.assertNotIn("#0", first)
        self.assertNotIn("T1", first)
        self.assertIn("T1 #8000", second)
        self.assertNotIn("T2", second)
        self.assertNotIn("----", display.getvalue())

    def test_actual_ble_path_selected_anchors_burst_and_csv_jsonl_logging(self):
        class Client:
            is_connected = True

            def __init__(self, device, timeout):
                self.anchor = device

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                pass

            async def start_notify(self, uuid, callback):
                for seq, opening in [(100, 29), (99, 24)]:
                    for tag in (2, 1):
                        raw = synthetic(seq, opening, .87, tag, (2+tag, 2))[self.anchor]
                        motion = MOTION_PACKET.pack(b"M2", self.anchor, 1 << (tag-1), seq,
                                                    0, 0, 62, 6, 1030, 0, 0, 62, 7, 1100)
                        callback(None, raw)
                        callback(None, motion)
                # Reception and motion remain visible without synchronization.
                callback(None, PACKET.pack(b"U2", self.anchor, 10, 101, 30, 0, 0))
                callback(None, MOTION_PACKET.pack(b"M2", self.anchor, 1, 101,
                                                  0, 0, 62, 6, 1030, 0, 0, 0, 0, 0))

        fake = {a: (a, SimpleNamespace(local_name=f"UWB-A{a}")) for a in (1, 3, 4)}
        with tempfile.TemporaryDirectory() as tmp:
            for ext in (".csv", ".jsonl"):
                config = Path(tmp)/"room.yaml"
                config.write_text(yaml.safe_dump({"tag_height_m": 1.4, "anchors": {
                    f"A{a}": {"xyz_m": SITES[a].tolist(), "bias_m": BIASES[a]} for a in fake}}))
                args = SimpleNamespace(config=config, anchors=list(fake), live=True,
                                       seconds=.6, log=Path(tmp)/("events"+ext))
                with patch("bleak.BleakClient", Client), redirect_stdout(io.StringIO()) as display, \
                        patch("bleak.BleakScanner.discover", AsyncMock(return_value=fake)):
                    asyncio.run(run(args))
                self.assertIn("T1 EKF", display.getvalue())
                self.assertIn("sync unavailable", display.getvalue())
                with args.log.open(encoding="utf-8", newline="") as file:
                    events = list(csv.DictReader(file)) if ext == ".csv" else [json.loads(s) for s in file]
                fixes = [e for e in events if e["type"] == "position"]
                self.assertEqual(len(fixes), 4)
                self.assertEqual([str(e["tag_sequence"]) for e in fixes], ["99", "99", "100", "100"])
                self.assertTrue(all(e["protocol"] == "U2" for e in fixes))
                motion = [e for e in events if e["type"] == "motion" and str(e["tag_sequence"]) == "101"]
                self.assertEqual(len(motion), 3)
                self.assertTrue(all(e["protocol"] == "M2" for e in motion))

    def test_motion_only_output_without_geometry(self):
        event = sample(0xE1111111, tag=2).event()
        out = Output(None)
        with redirect_stdout(io.StringIO()) as display:
            out.emit(event)
        decoded = json.loads(display.getvalue())
        self.assertEqual(decoded["protocol"], "M2")
        self.assertEqual(decoded["tag_sequence"], 0xE1111111)
        self.assertEqual(decoded["motion"], "stationary")

    def test_actual_unsynced_single_anchor_without_geometry(self):
        wire = MOTION_PACKET.pack(b"M2", 4, 2, 989001,
                                  0, 0, 0, 0, 0, 0, 0, 62, 6, 1030)
        class Client:
            is_connected = True
            def __init__(self, *_args, **_kwargs):
                pass
            async def __aenter__(self):
                return self
            async def __aexit__(self, *_args):
                pass
            async def start_notify(self, uuid, callback):
                callback(None, PACKET.pack(b"U2", 4, 12, 989001, 0, 0, 0))
                callback(None, wire)
        fake = {4: (4, SimpleNamespace(local_name="UWB-A4"))}
        args = SimpleNamespace(config=None, anchors=[4], live=False, seconds=.05, log=None)
        with patch("bleak.BleakClient", Client), redirect_stdout(io.StringIO()) as display, \
                patch("bleak.BleakScanner.discover", AsyncMock(return_value=fake)):
            asyncio.run(run(args))
        events = [json.loads(line) for line in display.getvalue().splitlines()]
        raw, = [e for e in events if e["type"] == "raw"]
        motion, = [e for e in events if e["type"] == "motion"]
        self.assertFalse(raw["sync_valid"])
        self.assertEqual(motion["protocol"], "M2")
        self.assertEqual(motion["tag"], 2)
        self.assertFalse(any(e["type"] == "position" for e in events))


if __name__ == "__main__":
    unittest.main()
