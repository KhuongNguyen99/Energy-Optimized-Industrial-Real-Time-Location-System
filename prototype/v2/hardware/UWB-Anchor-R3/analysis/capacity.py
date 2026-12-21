"""Reproducible traffic model. Standard library only. No hardware access."""
from dataclasses import dataclass
from pathlib import Path
import csv
import math
import random

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Phy:
    name: str
    psdu: int
    sts: int
    preamble: int = 128
    sfd: int = 8

    @property
    def seconds(self):
        bits = self.psdu * 8
        coded = bits + 48 * math.ceil(bits / 330)
        us = (self.preamble + self.sfd) * 1.01763
        us += 21 * 1.02564 + coded * 0.12821
        if self.sts:
            us += (self.sts + 2) * 1.02564
        return us * 1e-6


BENCH = Phy('bench_no_STS', 18, 0)
PDOA = Phy('future_STS128', 32, 128)
LONG = Phy('future_STS256', 32, 256)
RTC = 32768


def overlap_flags(events):
    """Events sorted by start, tuples of start, end, kind, identity.

    Every overlapping pair loses both packets. Half-open intervals permit
    packets to touch. Prefix maximum handles nested unequal packet lengths.
    """
    flags = [False] * len(events)
    furthest = -math.inf
    for i, event in enumerate(events):
        if event[0] < furthest:
            flags[i] = True
        if i + 1 < len(events) and events[i + 1][0] < event[1]:
            flags[i] = True
        furthest = max(furthest, event[1])
    return flags


def at_least_three(p):
    return 4 * p**3 * (1-p) + p**4


def transport_budget(tag_pps, sync_pps=10):
    records = tag_pps + sync_pps
    # Wire overhead includes Ethernet, IPv4, UDP, FCS, preamble and IFG.
    record_bytes, header_bytes, max_records, wire_overhead = 40, 32, 29, 66
    return dict(tag_pps=tag_pps, sync_pps=sync_pps, total_record_pps=records,
                queue_records=1024, queue_record_bytes=1024*record_bytes,
                queue_stall_seconds=1024/records,
                full_udp_bytes=header_bytes+max_records*record_bytes,
                full_batch_wire_mbps=records*(record_bytes+(header_bytes+wire_overhead)/max_records)*8/1e6,
                one_record_wire_mbps=records*(record_bytes+header_bytes+wire_overhead)*8/1e6)


def simulate(n, rate, phy=PDOA, duration=120, seed=20261220,
             coincident=False, active_fraction=1.0, link_loss=0.05):
    """One RF collision domain with an external reference and four R3 receivers.

    All receivers hear the same interferers. Independent link erasures are
    applied only after common RF collision losses. Beacon reception must
    bracket the blink. Four-receiver geometry is assumed usable, not solved.
    """
    rng = random.Random(seed)
    events = []
    for tag in range(n):
        freq = rate if tag < round(n * active_fraction) else 1 / 60
        period = 1 / freq
        phase = 0 if coincident else rng.random() * period
        # Pad to eliminate missing-neighbour bias at observation boundaries.
        for k in range(-1, math.ceil((duration + 0.2) / period) + 1):
            t = phase + k * period + rng.uniform(-0.045, 0.045)
            if coincident and k == 0:
                t = rng.uniform(0, 0.020)
            t = round(t * RTC) / RTC
            if -0.2 <= t <= duration + 0.2:
                events.append((t, t + phy.seconds, 'tag', tag))
    sync_phy = Phy('sync', 12 if not phy.sts else 32, phy.sts)
    for mark in range(-2, math.ceil(duration * 10) + 3):
        t = mark / 10
        events.append((t, t + sync_phy.seconds, 'sync', mark))
    events.sort()
    collided = overlap_flags(events)
    marks = {}
    for e, collision in zip(events, collided):
        if e[2] == 'sync':
            # Separate external reference. All four R3 receivers need clean RX marks.
            marks[e[3]] = [not collision and rng.random() >= link_loss
                                   for _ in range(4)]
    offered = clean = eligible = received = 0
    bracket_receivers = 0
    for e, collision in zip(events, collided):
        if e[2] != 'tag' or not 0 <= e[0] < duration:
            continue
        offered += 1
        if collision:
            continue
        clean += 1
        mark = math.floor(e[0] * 10)
        count = 0
        for receiver in range(4):
            decoded = rng.random() >= link_loss
            received += decoded
            bracket = marks[mark][receiver] and marks[mark+1][receiver]
            bracket_receivers += bracket
            count += decoded and bracket
        eligible += count >= 3
    valid_marks = [v for k, v in marks.items() if 0 <= k < duration * 10]
    return dict(tags=n, rate_hz=rate, active_fraction=active_fraction,
                profile=phy.name, airtime_us=phy.seconds*1e6,
                offered_pps=offered/duration,
                offered_airtime_pct=100*offered/duration*phy.seconds,
                sync_airtime_pct=100*10*sync_phy.seconds,
                total_offered_airtime_pct=100*(offered/duration*phy.seconds+10*sync_phy.seconds),
                overlap_free_pct=100*clean/offered,
                decoded_receiver_pct=100*received/(4*offered),
                remote_sync_received_pct=100*sum(sum(v) for v in valid_marks)/(4*len(valid_marks)),
                eligible_fix_pct=100*eligible/offered,
                eligible_fixes_per_tag_s=eligible/(duration*n),
                seed=seed, seconds=duration,
                assumed_link_loss=link_loss)


def write_csv(name, rows):
    with (ROOT / name).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v
                             for k, v in row.items()})


def main():
    cases = [
        ('five_isolated_zones_each_1000', 1000, .4, PDOA, False, 1),
        ('one_zone_1000', 1000, .4, PDOA, False, 1),
        ('one_zone_1000_coincident', 1000, .4, PDOA, True, 1),
        ('all_5000_audible', 5000, .4, PDOA, False, 1),
        ('all_5000_coincident', 5000, .4, PDOA, True, 1),
        ('future_two_channels_500_each', 500, .4, PDOA, False, 1),
        ('future_two_channels_2500_each', 2500, .4, PDOA, False, 1),
        ('bench_extrapolation_1000', 1000, 2, BENCH, False, 1),
        ('bench_extrapolation_5000', 5000, 2, BENCH, False, 1),
        ('bench_1000_coincident', 1000, 2, BENCH, True, 1),
        ('STS256_1000', 1000, .4, LONG, False, 1),
        ('ten_percent_moving_1000', 1000, .4, PDOA, False, .1),
        ('all_idle_5000', 5000, .4, PDOA, False, 0),
    ]
    rows = []
    for label, n, rate, phy, coincident, fraction in cases:
        result = simulate(n, rate, phy, coincident=coincident, active_fraction=fraction)
        rows.append(dict(scenario=label, **result))
    write_csv('capacity-results.csv', rows)
    sensitivity = []
    for n in (500, 1000, 2500, 5000):
        for rate in (.1, .4, 1, 2):
            load = n * rate
            survival = math.exp(-2 * load * PDOA.seconds)
            sensitivity.append(dict(tags=n, rate_hz=rate, offered_pps=load,
                offered_airtime_pct=100*load*PDOA.seconds,
                total_offered_airtime_pct=100*(load+10)*PDOA.seconds,
                poisson_overlap_free_pct=100*survival,
                ideal_3of4_with_5pct_erasure_pct=100*survival*at_least_three(.95),
                queue_stall_seconds=1024/(load+10)))
    write_csv('load-sensitivity.csv', sensitivity)
    write_csv('transport-budget.csv', [transport_budget(rate) for rate in (200,400,1000,2000,10000)])
    slots = []
    diversity=[]
    for loss in [.01,.05,.10,.20]:
        q=(1-loss)**3
        for n in [3,4,5,6,7,8]:
            valid=sum(math.comb(n,j)*q**j*(1-q)**(n-j) for j in range(3,n+1))
            diversity.append(dict(loss_per_reception=loss,receivers_per_channel=n,
                eligible_pct_per_scheduled_blink=100*valid,eligible_per_tag_s=.4*valid))
    write_csv('scheduled-diversity.csv',diversity)
    # 1 ms protected reference interval every 100 ms, 0.5 ms blink slots.
    for n, channels in ((1000, 1), (5000, 1), (5000, 2)):
        per_channel = n * .4 / channels
        capacity = math.floor((.1-.001)/.0005) / .1
        slots.append(dict(tags=n, channels=channels, requested_pps_per_channel=per_channel,
                          slots_pps_per_channel=capacity, fits=per_channel<=capacity,
                          utilization_pct=100*per_channel/capacity))
    write_csv('coordinated-slots.csv', slots)
    lines = ['# Capacity model results', '',
             'Generated with Python standard library and seed 20261220. Each scenario observes 120 s.', '',
             'All percentages and rates below are model outputs. No crowded-zone hardware measurement is claimed.', '',
             '| Scenario | Offered per s | Overlap free % | Remote sync % | Eligible fixes % | Eligible fixes per tag per s |',
             '| --- | --- | --- | --- | --- | --- |']
    for row in rows:
        lines.append(f"| {row['scenario']} | {row['offered_pps']:.1f} | {row['overlap_free_pct']:.2f} | {row['remote_sync_received_pct']:.2f} | {row['eligible_fix_pct']:.2f} | {row['eligible_fixes_per_tag_s']:.3f} |")
    lines += ['', 'A five-zone result is per isolated zone. Total offered load is five times that row. The repeated single-zone row deliberately demonstrates that total facility population is irrelevant only under perfect RF isolation.', '',
              'Eligible fixes need at least three of four receivers with a decoded blink and two valid reference marks. Geometry, angle validity, multipath, receiver processing time and backend filtering can reduce actual position output further.', '',
              'Read README.md for assumptions, source provenance and deployment limits.']
    (ROOT/'Results.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
