"""Deterministic, synthetic U1/M1 benchmark for fixed-height position fusion.

Run with ../../../../../tools/venv/Scripts/python.exe benchmark_fusion.py. No BLE hardware
or recorded measurements are used. The same noise is used in both scenarios;
only the specified positive arrival-time outliers differ.
"""

import math

import numpy as np

from receiver import (LIGHT_M_PER_S, NOMINAL_SYNC_TICKS, TICKS_PER_SECOND,
                      MotionSample, PositionTracker, Report, solve_xy)


ANCHORS = {
    1: (np.array([0.0, 0.0, 2.4]), 0.00),
    2: (np.array([6.0, 0.0, 2.3]), 0.10),
    3: (np.array([0.0, 6.0, 2.2]), -0.06),
    4: (np.array([6.0, 6.0, 2.5]), 0.04),
}
GEOMETRY = (ANCHORS, 1.4)
SELECTED = [1, 2, 3, 4]
CLOCK_PPM = {1: 110, 2: -135, 3: 75, 4: -90}
SEED = 20261216
# Index in the generated sample sequence -> (anchor, positive bias in meters).
OUTLIERS = {7: (2, 2.8), 22: (3, 2.5), 40: (4, 2.5)}


def trajectory():
    """Half-second epochs: east, turn north, stop, 60 s sleep, resume west."""
    for index in range(28):
        if index <= 15:
            xy = (1.2 + 0.24 * index, 1.2)
        else:
            xy = (4.8, 1.2 + 0.24 * (index - 15))
        yield 200 + index, xy, True
    # Last motion at 227, then five quiet seconds and ten stationary reports.
    for index in range(28, 47):
        yield 200 + index, (4.8, 4.08), index < 37
    # Epochs 246 -> 366 are 120 half-second steps, exactly 60 seconds.
    yield 366, (4.8, 4.08), False
    for index in range(1, 13):
        yield 366 + index, (4.8 - 0.24 * index, 4.08), True


def circle():
    """Smooth turns at approximately 1 m/s."""
    for i in range(48):
        angle = math.pi * i / 12
        yield 400+i, (3 + 2*math.cos(angle), 3 + 2*math.sin(angle)), True


def corridor():
    """Walk back and forth with rapid reversals."""
    for i in range(40):
        yield 600+i, (0.9 + 0.6*abs((i % 14)-7), 3.0), True


def samples(with_outliers, route=trajectory, seed=SEED):
    rng = np.random.default_rng(seed)
    master_site = ANCHORS[1][0]
    for index, (epoch, xy, moving) in enumerate(route()):
        truth = np.array([*xy, GEOMETRY[1]])
        # The odd U1 half-second slot has slightly more range-equivalent noise.
        sigma_m = 0.12 if epoch % 2 == 0 else 0.17
        reports = {}
        for anchor in SELECTED:
            site, calibrated_bias_m = ANCHORS[anchor]
            sync_ticks = round(NOMINAL_SYNC_TICKS * (1 + CLOCK_PPM[anchor] / 1e6))
            propagation_m = float(np.linalg.norm(site - master_site))
            range_m = float(np.linalg.norm(site - truth))
            noise_m = rng.normal(0.0, sigma_m)
            if with_outliers and OUTLIERS.get(index, (None,))[0] == anchor:
                noise_m += OUTLIERS[index][1]
            # These are post-parser U1 ticks. The 500 ms offset is already
            # restored for odd epochs, as in receiver.parse_packet().
            emission_s = 0.02 + 0.5 * (epoch & 1)
            arrival_s = emission_s + (range_m - propagation_m
                                      + calibrated_bias_m + noise_m) / LIGHT_M_PER_S
            tag_ticks = round(arrival_s * TICKS_PER_SECOND
                              * sync_ticks / NOMINAL_SYNC_TICKS)
            flags = 0x0B | (0x10 if epoch & 1 else 0)  # sync, T1, radio
            reports[anchor] = Report(anchor, flags, epoch, sync_ticks, tag_ticks, 0)
        if moving and not (route is trajectory and 28 <= index < 37):
            # Small walking vibration around 1 g; flags mark valid motion/peak.
            x_counts = round(4 * math.sin(index * 1.7))
            y_counts = round(3 * math.cos(index * 1.4))
            z_counts = round(62 + 2 * math.sin(index * 2.1))
            peak_mg = 1200 + 20 * (index % 4)
        else:
            x_counts = y_counts = 0
            z_counts, peak_mg = 62, 1000
        motion = MotionSample(4, epoch, 1, x_counts, y_counts, z_counts,
                              0x07 if moving else 0x06, peak_mg)
        yield reports, truth[:2], motion


def rmse(squared_errors):
    return math.sqrt(sum(squared_errors) / len(squared_errors)) if squared_errors else float("nan")


def benchmark(with_outliers, route=trajectory, seed=SEED):
    tracker = PositionTracker(GEOMETRY)
    baseline_errors = []
    baseline_matched = []
    fused_errors = []
    total = baseline_dropped = fused_dropped = 0
    for reports, truth, motion in samples(with_outliers, route, seed):
        total += 1
        try:
            bx, by, _rms, _ambiguous = solve_xy(reports, GEOMETRY, 1, SELECTED)
        except ValueError:
            baseline_dropped += 1
            baseline_error = None
        else:
            baseline_error = (bx - truth[0]) ** 2 + (by - truth[1]) ** 2
            baseline_errors.append(baseline_error)
        try:
            event = tracker.update(reports, 1, motion)
        except ValueError:
            fused_dropped += 1
            continue
        fx, fy = float(event["x_m"]), float(event["y_m"])
        if not math.isfinite(fx) or not math.isfinite(fy):
            raise ValueError("PositionTracker returned a non-finite position")
        if baseline_error is not None:
            baseline_matched.append(baseline_error)
            fused_errors.append((fx - truth[0]) ** 2 + (fy - truth[1]) ** 2)
    label = "gross positive bias" if with_outliers else route.__name__
    print(f"{label:19} {total:3}  {len(baseline_errors):3}  {len(fused_errors):3} "
          f"{baseline_dropped:3} {fused_dropped:3}   {rmse(baseline_errors):6.3f} "
          f"{rmse(baseline_matched):6.3f} {rmse(fused_errors):6.3f}")


if __name__ == "__main__":
    print("SYNTHETIC U1/M1, 4 anchors, T1 at 1.4 m, 2 Hz, 60 s sleep, "
          f"base seed {SEED}. RMSE in m")
    print("scenario              n  base match dropB dropE  base-all base-match EKF-match")
    benchmark(False)
    benchmark(True)
    benchmark(False, circle, SEED + 1)
    benchmark(False, corridor, SEED + 2)
