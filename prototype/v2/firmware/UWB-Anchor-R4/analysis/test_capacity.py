import math
import unittest
from capacity import BENCH, PDOA, LONG, Phy, overlap_flags, simulate, at_least_three, transport_budget


class CapacityTests(unittest.TestCase):
    def test_airtime_independent_sum(self):
        self.assertAlmostEqual(BENCH.seconds*1e6, 136*1.01763 + 21*1.02564 + 192*.12821)
        self.assertAlmostEqual(PDOA.seconds*1e6, 136*1.01763 + 21*1.02564 + 304*.12821 + 130*1.02564)
        self.assertAlmostEqual((LONG.seconds-PDOA.seconds)*1e6, 128*1.02564)

    def test_coding_block_boundary(self):
        self.assertAlmostEqual((Phy('b',42,0).seconds-Phy('a',41,0).seconds)*1e6, 56*.12821)

    def test_overlap_nested_and_touching(self):
        e = [(0,10,'x',0),(1,2,'x',1),(3,4,'x',2),(10,11,'x',3),(10.5,12,'x',4),(12,13,'x',5)]
        self.assertEqual(overlap_flags(e), [True,True,True,True,True,False])

    def test_against_pairwise_oracle(self):
        import random
        rng = random.Random(5)
        e = sorted((t,t+rng.random()*.1,'x',i) for i,t in enumerate(rng.random() for _ in range(100)))
        expected = [any(i!=j and a[0]<b[1] and b[0]<a[1] for j,b in enumerate(e)) for i,a in enumerate(e)]
        self.assertEqual(overlap_flags(e), expected)

    def test_reproducible_and_bounded(self):
        a = simulate(100,.4,duration=10)
        self.assertEqual(a,simulate(100,.4,duration=10))
        self.assertLessEqual(a['eligible_fix_pct'],a['overlap_free_pct'])
        self.assertLessEqual(a['decoded_receiver_pct'],a['overlap_free_pct'])

    def test_random_phase_matches_aloha_approximation(self):
        r = simulate(1000,.4,duration=120,link_loss=0)
        expected = 100*math.exp(-2*400*PDOA.seconds)
        # Beacon overlap and RTC quantization make the simulation slightly worse.
        self.assertLess(abs(r['overlap_free_pct']-expected), 2)

    def test_coincident_start_is_material(self):
        r = simulate(1000,.4,duration=10,coincident=True)
        self.assertLess(r['overlap_free_pct'],5)

    def test_diversity_formula(self):
        self.assertAlmostEqual(at_least_three(.95),.98598125)

    def test_transport_includes_reference_records(self):
        r = transport_budget(400)
        self.assertEqual(r['total_record_pps'],410)
        self.assertEqual(r['queue_record_bytes'],40960)
        self.assertEqual(r['full_udp_bytes'],1192)
        self.assertAlmostEqual(r['queue_stall_seconds'],1024/410)
        self.assertLess(r['full_batch_wire_mbps'],r['one_record_wire_mbps'])

    def test_published_metrics_follow_generated_scenarios(self):
        import csv
        from pathlib import Path
        root=Path(__file__).resolve().parent
        with (root/'capacity-results.csv').open() as f:
            results={r['scenario']:r for r in csv.DictReader(f)}
        with (root/'scheduled-diversity.csv').open() as f:
            ideal={int(r['receivers_per_channel']): float(r['eligible_pct_per_scheduled_blink'])
                   for r in csv.DictReader(f) if float(r['loss_per_reception'])==.05}
        body=(root/'README.md').read_text(encoding='utf-8')
        top=(root.parents[2]/'hardware/UWB-Anchor-R4/README.md').read_text(encoding='utf-8')
        for scenario in ('one_zone_1000','all_5000_audible','future_two_channels_500_each'):
            row=results[scenario]
            free=f"{float(row['overlap_free_pct']):.2f}%"
            eligible=f"{float(row['eligible_fix_pct']):.2f}%"
            self.assertIn(free+' overlap-free',body)
            self.assertIn(eligible+' eligible',body)
            if scenario!='future_two_channels_500_each':
                self.assertIn(eligible,top)
                self.assertIn(f"{float(row['total_offered_airtime_pct']):.3f}%",body)
        for listeners in (4,5,6):
            self.assertIn(f"{ideal[listeners]:.2f}%",top)
        self.assertIn(f"{ideal[4]:.2f}% eligible",body)

    def test_transport_contract_matches_firmware(self):
        from pathlib import Path
        import re
        header = (Path(__file__).parents[1]/'firmware/include/r3_rx.h').read_text()
        expected = dict(R3_QUEUE_CAPACITY=1024,R3_HEADER_BYTES=32,R3_RECORD_BYTES=40,R3_MAX_RECORDS=29)
        for key, value in expected.items():
            self.assertEqual(int(re.search(r'#define '+key+r'\s+(\d+)u',header).group(1)),value)


if __name__ == '__main__':
    unittest.main()
