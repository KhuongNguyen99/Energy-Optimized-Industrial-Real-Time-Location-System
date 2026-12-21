"""Behavioral tests for position tracking with physically consistent UWB reports."""

import math
import unittest
from dataclasses import replace

import numpy as np

from receiver import (LIGHT_M_PER_S, NOMINAL_SYNC_TICKS, TICKS_PER_SECOND,
                      MotionSample, PositionTracker, Report)


SITES = {1: np.array([0., 0., 2.]), 2: np.array([6., 0., 2.]),
         3: np.array([0., 6., 2.]), 4: np.array([6., 6., 2.])}
BIASES = {1: 0., 2: .12, 3: -.08, 4: .05}
GEOMETRY = ({a: (xyz, BIASES[a]) for a, xyz in SITES.items()}, 1.4)


def reports(epoch, first=(2., 3.), second=(4., 1.), selected=(1, 2, 3, 4)):
    """Encode both tags at one epoch, including sync propagation and clock drift."""
    result = {}
    for anchor in selected:
        sync = NOMINAL_SYNC_TICKS + (anchor - 2) * 110_000
        sync_distance = np.linalg.norm(SITES[anchor] - SITES[1])
        ticks = []
        for xy, emission_s in ((first, .02), (second, .05)):
            emission_s += .5 * (epoch & 1)
            travel = np.linalg.norm(SITES[anchor] - np.array([*xy, 1.4]))
            measured_s = emission_s + (travel - sync_distance + BIASES[anchor]) / LIGHT_M_PER_S
            ticks.append(round(measured_s * TICKS_PER_SECOND * sync / NOMINAL_SYNC_TICKS))
        result[anchor] = Report(anchor, 0x0F | ((epoch & 1) << 4), epoch, sync, *ticks)
    return result


def motion(epoch, tag=1, kind="moving", xyz=(20, 0, 62)):
    flags, peak = {"moving": (0x07, 1450), "stationary": (0x06, 1030),
                   "invalid": (0x00, 0)}[kind]
    return MotionSample(1, epoch, tag, *xyz, flags, peak)


class PositionTrackerTests(unittest.TestCase):
    def assert_position(self, event, tag, epoch, xy, mode=None):
        self.assertEqual((event["type"], event["tag"], event["epoch"]),
                         ("position", tag, epoch))
        if mode is not None:
            self.assertEqual(event["mode"], mode)
        self.assertLess(math.dist((event["x_m"], event["y_m"]), xy), .12)
        for field in ("vx_m_s", "vy_m_s", "speed_m_s", "sigma_xy_m"):
            self.assertTrue(math.isfinite(event[field]), field)
        self.assertGreaterEqual(event["sigma_xy_m"], 0)
        self.assertAlmostEqual(event["speed_m_s"],
                               math.hypot(event["vx_m_s"], event["vy_m_s"]), places=6)

    def test_two_tags_keep_independent_tracks(self):
        tracker = PositionTracker(GEOMETRY)
        both = reports(20)
        first = tracker.update(both, 1, motion(20, 1))
        second = tracker.update(both, 2, motion(20, 2, "stationary", (0, 0, 62)))
        self.assert_position(first, 1, 20, (2., 3.), "moving")
        self.assert_position(second, 2, 20, (4., 1.), "stationary")
        self.assertTrue(first["initialized"])
        self.assertTrue(second["initialized"])
        next_both = reports(21, first=(2.15, 3.), second=(4., 1.))
        first = tracker.update(next_both, 1, motion(21, 1))
        second = tracker.update(next_both, 2, None)
        self.assert_position(first, 1, 21, (2.15, 3.), "moving")
        self.assert_position(second, 2, 21, (4., 1.), "unknown")
        self.assertFalse(first["initialized"])
        self.assertFalse(second["initialized"])

    def test_wrap_order_and_long_gap_reinitialize(self):
        tracker = PositionTracker(GEOMETRY)
        tracker.update(reports(0xFFFFFFFE), 1, motion(0xFFFFFFFE))
        wrapped = tracker.update(reports(0, first=(2.1, 3.)), 1, motion(0))
        self.assert_position(wrapped, 1, 0, (2.1, 3.))
        self.assertFalse(wrapped["initialized"])
        for epoch in (0, 0xFFFFFFFF):
            with self.assertRaises(ValueError):
                tracker.update(reports(epoch), 1, motion(epoch))
        resumed = tracker.update(reports(120, first=(3., 3.)), 1, None)
        self.assert_position(resumed, 1, 120, (3., 3.), "unknown")
        self.assertTrue(resumed["initialized"])
        self.assertLess(resumed["speed_m_s"], .1)

    def test_single_bad_anchor_does_not_poison_next_fix_or_three_anchor_fallback(self):
        tracker = PositionTracker(GEOMETRY)
        tracker.update(reports(30), 1, motion(30))
        corrupt = reports(31, first=(2.1, 3.))
        jump_ticks = round(12 * TICKS_PER_SECOND / LIGHT_M_PER_S)
        corrupt[4] = replace(corrupt[4], t1_ticks=corrupt[4].t1_ticks + jump_ticks)
        with self.assertRaises(ValueError):
            tracker.update(corrupt, 1, motion(31))
        recovered = tracker.update(reports(31, first=(2.1, 3.)), 1, motion(31))
        self.assert_position(recovered, 1, 31, (2.1, 3.))
        fallback = tracker.update(reports(32, first=(2.2, 3.), selected=(1, 2, 3)),
                                  1, motion(32))
        self.assert_position(fallback, 1, 32, (2.2, 3.))
        self.assertFalse(fallback["initialized"])

    def test_motion_validity_changes_velocity_and_rotation_does_not(self):
        quiet, invalid = PositionTracker(GEOMETRY), PositionTracker(GEOMETRY)
        for tracker in (quiet, invalid):
            tracker.update(reports(40), 1, None)
        same_fix = reports(41, first=(2.2, 3.))
        quiet_event = quiet.update(same_fix, 1, motion(41, kind="stationary", xyz=(0, 0, 62)))
        invalid_event = invalid.update(same_fix, 1, motion(41, kind="invalid"))
        self.assertEqual(quiet_event["mode"], "stationary")
        self.assertEqual(invalid_event["mode"], "unknown")
        self.assertLess(quiet_event["speed_m_s"], invalid_event["speed_m_s"])

        x_axis, y_axis = PositionTracker(GEOMETRY), PositionTracker(GEOMETRY)
        for tracker in (x_axis, y_axis):
            tracker.update(reports(50), 1, None)
        same_fix = reports(51, first=(2.2, 3.1))
        x_event = x_axis.update(same_fix, 1, motion(51, xyz=(20, 0, 62)))
        y_event = y_axis.update(same_fix, 1, motion(51, xyz=(0, 20, 62)))
        self.assertAlmostEqual(x_event["speed_m_s"], y_event["speed_m_s"], delta=.01)
        self.assertAlmostEqual(x_event["sigma_xy_m"], y_event["sigma_xy_m"], delta=.01)

    def test_turn_with_four_consistent_anchors(self):
        tracker = PositionTracker(GEOMETRY)
        for i, x in enumerate([5.1, 4.5, 3.9, 3.3, 2.7, 2.1, 1.5, .9, 1.5]):
            sample = replace(motion(100 + i), peak_mg=1200)
            fix = tracker.update(reports(100 + i, first=(x, 3)), 1, sample)
        self.assertTrue(fix["maneuver"])
        self.assertGreater(fix["vx_m_s"], 0)
        self.assert_position(fix, 1, 108, (1.5, 3.0))


if __name__ == "__main__":
    unittest.main()
