"""Reproducible, deliberately simple V2 RF and transport sensitivity study."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from math import ceil
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
SEED = 20261221
SECONDS = 60
RTC = 32768
REFERENCE_TX_LEAD_US = 600  # upper bound supplied for reference anchor


def airtime_us(bytes_before_fcs: int) -> float:
    """Channel-5 BPRF PLEN128, 8-SFD, 6.8 Mb/s, standard PHR, STS off.

    Two hardware FCS bytes are added to the supplied application frame length.
    Values use the Qorvo DW3000 timing table as in the R4 study.
    """
    bits = 8 * (bytes_before_fcs + 2)
    return 136 * 1.01763 + 21 * 1.02564 + (bits + 48 * ceil(bits / 330)) * 0.12821


U2_US = airtime_us(16)
U3_US = airtime_us(20)
REF_US = airtime_us(10)


def overlaps(events: list[tuple]) -> list[bool]:
    """Every overlapping interval is marked, including nested intervals."""
    flags = [False] * len(events)
    furthest = -float('inf')
    for i, (start, end, *_) in enumerate(events):
        if start < furthest:
            flags[i] = True
        if i + 1 < len(events) and events[i + 1][0] < end:
            flags[i] = True
        furthest = max(furthest, end)
    return flags


def uart_budget(records_per_second: float) -> dict:
    """One anchor: 1 Mbaud 8N1, 32-byte tag/reference/heartbeat records."""
    total = records_per_second + 10 + 1
    return {
        'offered_records_s': total,
        'uart_util_pct': 100 * total * 32 * 10 / 1_000_000,
        'uart_record_ceiling_s': 1_000_000 / (32 * 10) - 11,
        'udp_payload_bytes_full': 32 + 40 * 32,
        'udp_payload_Bps_min_full_batches': 32 * total + 32 * ceil(total / 40),
        'udp_payload_Bps_max_singletons': 64 * total,
        # IPv4 + UDP 28, Ethernet header 14, FCS 4, preamble 8, gap 12.
        'ethernet_bps_max_singletons': 8 * (64 + 66) * total,
    }


def reference_tx_blank(start_us: float, end_us: float,
                       lead_us: float = REFERENCE_TX_LEAD_US) -> bool:
    """Did an event overlap the local anchor's pre-beacon radio-off interval?"""
    next_mark = ceil(start_us / 100_000) * 100_000
    return start_us < next_mark and end_us > next_mark - lead_us


@dataclass(frozen=True)
class Case:
    name: str
    home_tags: int
    active_rate: float = .4
    moving_fraction: float = 1.0
    bytes_before_fcs: int = 20
    extra_tags: int = 0
    extra_references: int = 0
    rearm_us: int = 100
    link_loss: float = .05
    reference_outage: bool = False
    coincident: bool = False
    bracket_periods: int = 1


def bracket_valid(marks: dict[int, list[bool]], mark: int, anchor: int,
                  max_periods: int) -> bool:
    """Nearest valid marks on each side; never extrapolate from one side.

    The model has exact 100 ms reference TX epochs. A production host must
    match sequence and use measured TX timestamps rather than this shortcut.
    """
    before = next((m for m in range(mark, mark - max_periods, -1)
                   if marks.get(m, [False] * 4)[anchor]), None)
    after = next((m for m in range(mark + 1, mark + max_periods + 1)
                  if marks.get(m, [False] * 4)[anchor]), None)
    return before is not None and after is not None and after - before <= max_periods


def simulate(case: Case, seconds: int = SECONDS, seed: int = SEED) -> dict:
    """One cell, four receiving anchors (one also transmits its reference).

    A common all-or-nothing RF overlap test precedes independent receiver loss
    and receiver-specific re-arm. External tags consume airtime and transport but are outside home-tag eligibility.
    """
    if case.home_tags <= 0 or seconds <= 0 or not 0 <= case.link_loss <= 1 or case.bracket_periods < 1:
        raise ValueError('invalid population, duration or loss')
    rng = random.Random(seed)
    tag_us = airtime_us(case.bytes_before_fcs)
    events = []  # (start_us, end_us, kind, tag_id, mark_index)
    moving = round(case.home_tags * case.moving_fraction)
    for tag in range(case.home_tags + case.extra_tags):
        is_home = tag < case.home_tags
        rate = case.active_rate if (not is_home or tag < moving) else 1 / 60
        period_us = 1_000_000 / rate
        phase_us = 0 if case.coincident else rng.random() * period_us
        for k in range(-1, ceil((seconds * 1_000_000 + 200_000) / period_us) + 1):
            t = phase_us + k * period_us + rng.uniform(-45_000, 45_000)
            if case.coincident and k == 0:
                t = rng.uniform(0, 20_000)
            t = round(t * RTC / 1_000_000) * 1_000_000 / RTC
            if -200_000 <= t < seconds * 1_000_000 + 200_000:
                events.append((t, t + tag_us, 'home' if is_home else 'extra', tag, -1))
    for mark in range(-3, seconds * 10 + 4):
        t = mark * 100_000
        events.append((t, t + REF_US, 'reference', -1, mark))
        for j in range(case.extra_references):
            # Other cells have unrelated fixed phases; no coordination credit.
            ext_t = t + (j + 1) * 100_000 / (case.extra_references + 1)
            events.append((ext_t, ext_t + REF_US, 'external_reference', -1, mark))
    events.sort()
    collision = overlaps(events)
    # One distribution of processing gaps per anchor, uniform [0.5, 1.5] x
    # the nominal bound. This is a sensitivity assumption, not measured SPI.
    ready = [-float('inf')] * 4
    marks = {}
    attempts = [0] * case.home_tags
    clean_count = 0
    received_count = 0
    reference_count = 0
    active_records = 0
    decoded_records = 0
    tags = []
    for event, hit in zip(events, collision):
        start, end, kind, tag, mark = event
        accepted = [False] * 4
        for anchor in range(4):
            if kind == 'reference' and anchor == 0:
                accepted[anchor] = True  # local TX hardware timestamp
                ready[anchor] = max(ready[anchor], end + case.rearm_us)
            elif anchor == 0 and reference_tx_blank(start, end):
                pass  # radio off before local reference TX
            elif start >= ready[anchor]:
                gap = rng.uniform(.5, 1.5) * case.rearm_us
                ready[anchor] = end + gap
                accepted[anchor] = not hit and rng.random() >= case.link_loss
        if kind == 'reference':
            if case.reference_outage:
                accepted[1] = False
            marks[mark] = accepted
            if 0 <= start < seconds * 1_000_000:
                reference_count += sum(accepted)
        elif kind == 'extra' and 0 <= start < seconds * 1_000_000:
            # Other areas use the same mobile network byte. Their decoded
            # tags also consume serial capacity, even outside the home metric.
            decoded_records += sum(accepted)
        elif kind == 'home' and 0 <= start < seconds * 1_000_000:
            attempts[tag] += 1
            clean_count += not hit
            received_count += sum(accepted)
            decoded_records += sum(accepted)
            tags.append((start, tag, accepted))
    eligible = [0] * case.home_tags
    for start, tag, accepted in tags:
        mark = int(start // 100_000)
        if sum(accepted[a] and bracket_valid(marks, mark, a, case.bracket_periods)
               for a in range(4)) >= 3:
            eligible[tag] += 1
    n = sum(attempts)
    eligible_total = sum(eligible)
    # Fairness over tags with at least one attempt; zero-attempt idle tags are
    # reported separately rather than called unsuccessful.
    ratios = sorted(eligible[i] / attempts[i] for i in range(case.home_tags) if attempts[i])
    def percentile(p):
        return 100 * ratios[int((len(ratios) - 1) * p)] if ratios else 0
    return {
        'scenario': case.name, 'seed': seed, 'seconds': seconds,
        'home_tags': case.home_tags, 'external_tags': case.extra_tags,
        'tag_airtime_us': round(tag_us, 3),
        'offered_home_s': round(n / seconds, 3),
        'offered_interference_s': round(case.extra_tags * case.active_rate, 3),
        'offered_airtime_pct': round(100 * ((n / seconds + case.extra_tags * case.active_rate) * tag_us + (1 + case.extra_references) * 10 * REF_US) / 1_000_000, 3),
        'overlap_free_pct': round(100 * clean_count / n, 3),
        'receiver_decode_pct': round(100 * received_count / (4 * n), 3),
        'reference_rx_pct': round(100 * reference_count / (4 * seconds * 10), 3),
        'eligible_pct': round(100 * eligible_total / n, 3),
        'eligible_per_tag_s': round(eligible_total / (case.home_tags * seconds), 4),
        'zero_attempt_tags': sum(x == 0 for x in attempts),
        'zero_eligible_tags': sum(x == 0 for x in eligible),
        'fairness_p10_pct': round(percentile(.1), 3),
        'fairness_p50_pct': round(percentile(.5), 3),
        'fairness_p90_pct': round(percentile(.9), 3),
        'decoded_records_per_anchor_s': round((decoded_records + reference_count) / (4 * seconds) + 1, 3),
        'uart_decoded_util_pct': round(100 * ((decoded_records + reference_count) / (4 * seconds) + 1) * 320 / 1_000_000, 3),
    }


CASES = [
    Case('isolated_cell_1000_u3', 1000),
    Case('isolated_cell_1000_u3_300ms_bracket', 1000, bracket_periods=3),
    Case('isolated_cell_1000_u2', 1000, bytes_before_fcs=16),
    Case('crowded_1000_u3', 1000),
    Case('leaky_cells_1000_plus_1000', 1000, extra_tags=1000, extra_references=4),
    Case('leaky_cells_1000_plus_1000_300ms_bracket', 1000, extra_tags=1000, extra_references=4, bracket_periods=3),
    Case('all_5000_audible_u3', 5000, extra_references=4),
    Case('all_5000_audible_u3_300ms_bracket', 5000, extra_references=4, bracket_periods=3),
    Case('all_5000_audible_u2', 5000, bytes_before_fcs=16, extra_references=4),
    Case('crowded_1000_2hz_u2', 1000, active_rate=2, bytes_before_fcs=16),
    Case('crowded_1000_2hz_u3', 1000, active_rate=2),
    Case('all_5000_2hz_u3', 5000, active_rate=2, extra_references=4),
    Case('crowded_1000_10pct_moving', 1000, moving_fraction=.1),
    Case('all_5000_idle', 5000, moving_fraction=0),
    Case('crowded_1000_rearm_25us', 1000, rearm_us=25),
    Case('crowded_1000_rearm_250us', 1000, rearm_us=250),
    Case('crowded_1000_ref_receiver_out', 1000, reference_outage=True),
    Case('crowded_1000_coincident', 1000, coincident=True),
]


def main():
    rows = [simulate(case) for case in CASES]
    with (HERE / 'scenarios.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    with (HERE / 'transport.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, ['case', *uart_budget(0).keys()])
        writer.writeheader()
        for name, rate in [('1000_at_0.4Hz', 400), ('5000_at_0.4Hz', 2000),
                           ('1000_at_2Hz', 2000), ('5000_at_2Hz', 10000)]:
            writer.writerow({'case': name, **uart_budget(rate)})
    lines = ['# Reproducible model output', '',
             f'The simulation uses seed {SEED} and {SECONDS} seconds per scenario. Field capacity remains unverified.', '',
             '| Scenario | Offered home/s | RF clean % | Reference reception % | Eligible 3/4 % | Zero eligible tags | Fairness p10/p50/p90 % | Decoded UART % |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for r in rows:
        lines.append(f"| {r['scenario']} | {r['offered_home_s']:.1f} | {r['overlap_free_pct']:.1f} | {r['reference_rx_pct']:.1f} | {r['eligible_pct']:.1f} | {r['zero_eligible_tags']} | {r['fairness_p10_pct']:.0f}/{r['fairness_p50_pct']:.0f}/{r['fairness_p90_pct']:.0f} | {r['uart_decoded_util_pct']:.1f} |")
    lines += ['', 'Fairness measures the eligible fraction for each tag that transmitted. The zero column includes idle tags with no attempt during the observation window. The UART figure uses decoded records and can look low when radio losses are high. See transport.csv for the offered load.', '']
    (HERE / 'Results.md').write_text('\n'.join(lines), encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
