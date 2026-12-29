"""Known answers and deliberate failure cases for the RF budget."""
import random
import unittest

from capacity import (Case, REF_US, U2_US, U3_US, airtime_us, bracket_valid, overlaps,
                      reference_tx_blank,
                      simulate, uart_budget)


class CapacityTests(unittest.TestCase):
    def test_frame_known_answers_and_fcs_boundary(self):
        self.assertAlmostEqual(U2_US, 184.552, places=3)
        self.assertAlmostEqual(REF_US, 178.398, places=3)
        self.assertGreater(U3_US, U2_US)
        self.assertEqual(airtime_us(16), U2_US)
        # Crossing the 330-data-bit coding block must add 48 parity bits.
        self.assertGreater(airtime_us(40) - airtime_us(39), 6)

    def test_overlap_known_answers(self):
        ev = [(0, 10), (1, 2), (2, 3), (10, 11), (10.5, 12)]
        self.assertEqual(overlaps(ev), [True, True, True, True, True])
        self.assertEqual(overlaps([(0, 1), (1, 2)]), [False, False])
        rng = random.Random(7)
        for _ in range(50):
            events = sorted((rng.randrange(20), 0) for _ in range(15))
            events = sorted((s, s + rng.randrange(1, 8)) for s, _ in events)
            oracle = [any(i != j and s < b and a < e
                          for j, (a, b) in enumerate(events))
                      for i, (s, e) in enumerate(events)]
            self.assertEqual(overlaps(events), oracle)

    def test_transport_known_answer_and_overload(self):
        b = uart_budget(400)
        self.assertAlmostEqual(b['uart_util_pct'], 13.152)
        self.assertEqual(b['udp_payload_bytes_full'], 1312)
        self.assertLess(uart_budget(2000)['uart_util_pct'], 100)
        self.assertGreater(uart_budget(10000)['uart_util_pct'], 100)

    def test_bracket_nearest_marks_and_no_extrapolation(self):
        marks = {0: [True] * 4, 1: [False] * 4,
                 2: [True] * 4, 3: [True] * 4}
        self.assertFalse(bracket_valid(marks, 0, 0, 1))
        self.assertTrue(bracket_valid(marks, 0, 0, 3))  # 0 to 2 = 200 ms
        self.assertTrue(bracket_valid(marks, 1, 0, 3))
        self.assertFalse(bracket_valid(marks, 3, 0, 3))  # no later mark
        too_wide = {0: [True] * 4, 4: [True] * 4}
        self.assertFalse(bracket_valid(too_wide, 1, 0, 3))
        self.assertFalse(bracket_valid(marks, 0, 0, 0))

    def test_reference_tx_preblank_boundaries(self):
        self.assertTrue(reference_tx_blank(99_300, 99_500))
        self.assertTrue(reference_tx_blank(99_300, 99_401))
        self.assertFalse(reference_tx_blank(99_300, 99_400))
        self.assertFalse(reference_tx_blank(99_399, 99_400))

    def test_reproducible_bounds_and_faults(self):
        normal = simulate(Case('normal', 100), seconds=20)
        self.assertEqual(normal, simulate(Case('normal', 100), seconds=20))
        self.assertLessEqual(normal['eligible_pct'], normal['overlap_free_pct'])
        self.assertLessEqual(normal['fairness_p10_pct'], normal['fairness_p50_pct'])
        self.assertLessEqual(normal['fairness_p50_pct'], normal['fairness_p90_pct'])
        self.assertEqual(simulate(Case('loss', 100, link_loss=1), seconds=20)['eligible_pct'], 0)
        self.assertEqual(simulate(Case('no_rx', 100, reference_outage=True, link_loss=1), seconds=20)['eligible_pct'], 0)
        self.assertLess(simulate(Case('coincident', 1000, coincident=True), seconds=10)['eligible_pct'], 1)

    def test_wider_bracket_changes_only_eligibility(self):
        strict = simulate(Case('strict', 200), seconds=20)
        wide = simulate(Case('wide', 200, bracket_periods=3), seconds=20)
        self.assertEqual(strict['overlap_free_pct'], wide['overlap_free_pct'])
        self.assertEqual(strict['receiver_decode_pct'], wide['receiver_decode_pct'])
        self.assertGreaterEqual(wide['eligible_pct'], strict['eligible_pct'])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            simulate(Case('bad', 0))
        with self.assertRaises(ValueError):
            simulate(Case('bad', 1, link_loss=-.01))


if __name__ == '__main__':
    unittest.main()
