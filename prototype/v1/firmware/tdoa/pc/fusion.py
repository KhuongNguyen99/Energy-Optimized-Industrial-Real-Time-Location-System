"""Fixed-height TDoA solver and accelerometer-aided XY tracking, in SI units."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from receiver import MotionSample, Report

TICKS_PER_SECOND = 63_897_600_000
NOMINAL_SYNC_TICKS = TICKS_PER_SECOND // 10
LIGHT_M_PER_S = 299_792_458.0


def corrected_range_differences(reports: dict[int, Report], geometry, tag: int, selected: list[int]):
    """Measured range differences in meters, referenced to the first receiving anchor."""
    anchors, _height = geometry
    master_xyz = anchors[1][0]
    ticks = {}
    for anchor in selected:
        report = reports[anchor]
        dt = report.t1_ticks if tag == 1 else report.t2_ticks
        sync_propagation_m = float(np.linalg.norm(anchors[anchor][0] - master_xyz))
        bias_m = anchors[anchor][1]
        ticks[anchor] = (dt * NOMINAL_SYNC_TICKS / report.sync_ticks
                         + (sync_propagation_m - bias_m) * TICKS_PER_SECOND / LIGHT_M_PER_S)
    return np.array([(ticks[a] - ticks[selected[0]]) * LIGHT_M_PER_S / TICKS_PER_SECOND
                     for a in selected[1:]], dtype=float)


def _observation(xy, sites, height):
    """Hyperbolic range differences and their derivatives with respect to XY."""
    delta = np.array([*xy, height]) - sites
    distance = np.maximum(np.linalg.norm(delta, axis=1), 1e-8)
    gradient = delta[:, :2] / distance[:, None]
    return distance[1:] - distance[0], gradient[1:] - gradient[0]


def solve_xy(reports: dict[int, Report], geometry, tag: int, selected: list[int]):
    """Return (x, y, RMS residual, ambiguous) or raise ValueError."""
    anchors, height = geometry
    measured = corrected_range_differences(reports, geometry, tag, selected)
    sites = np.array([anchors[a][0] for a in selected])
    center = sites[:, :2].mean(axis=0)
    span = max(float(np.ptp(sites[:, 0])), float(np.ptp(sites[:, 1])), 1.0)

    def residual_jacobian(xy):
        prediction, jacobian = _observation(xy, sites, height)
        return prediction - measured, jacobian

    solutions = []
    for sx in (-2, -1, 0, 1, 2):
        for sy in (-2, -1, 0, 1, 2):
            xy = center + np.array([sx, sy]) * span
            damping = 1e-3
            for _ in range(100):
                residual, jacobian = residual_jacobian(xy)
                step = np.linalg.solve(jacobian.T @ jacobian + damping * np.eye(2),
                                       -jacobian.T @ residual)
                candidate = xy + step
                if np.linalg.norm(step) < 1e-9:
                    break
                if np.linalg.norm(residual_jacobian(candidate)[0]) < np.linalg.norm(residual):
                    xy = candidate
                    damping = max(damping / 3, 1e-10)
                    if np.linalg.norm(step) < 1e-8:
                        break
                else:
                    damping = min(damping * 10, 1e12)
            rms = float(np.sqrt(np.mean(residual_jacobian(xy)[0] ** 2)))
            if math.isfinite(rms):
                solutions.append((rms, xy))
    if not solutions:
        raise ValueError("solver failed")
    solutions.sort(key=lambda item: item[0])
    rms, xy = solutions[0]
    ambiguous = any(other_rms <= max(rms + 0.02, 0.05)
                    and np.linalg.norm(other_xy - xy) > 0.5
                    for other_rms, other_xy in solutions[1:])
    return float(xy[0]), float(xy[1]), rms, ambiguous


def _activity(sample: MotionSample | None):
    """Return motion evidence and a bounded acceleration noise scale in m/s²."""
    if sample is None or not sample.flags & 2:
        return "unknown", 1.0
    # Body-frame XYZ includes gravity. A swinging tag has no observable yaw.
    magnitude = math.hypot(sample.x_counts, sample.y_counts, sample.z_counts) * 0.016
    deviation = abs(magnitude - 1.0)
    peak = sample.peak_mg / 1000 if (sample.flags & 12) == 4 else None
    if not sample.flags & 1:
        if deviation <= 0.15 and peak is not None and 0.85 <= peak <= 1.20:
            return "stationary", 0.25
        return "unknown", 1.0
    activity = max(deviation, (peak or 0) - 1.0)
    return "moving", min(2.5, 0.5 + 1.8 * activity)


def _innovation_cost(residual, jac, cov, noise):
    return float(residual @ np.linalg.solve(jac @ cov @ jac.T + noise, residual))


def _correct(state, cov, residual, jac, noise):
    innovation = jac @ cov @ jac.T + noise
    gain = np.linalg.solve(innovation, jac @ cov).T
    # Joseph form retains symmetry and nonnegative variances through repeated updates.
    left = np.eye(4) - gain @ jac
    posterior = left @ cov @ left.T + gain @ noise @ gain.T
    return state + gain @ residual, (posterior + posterior.T) * 0.5


@dataclass
class _Track:
    epoch: int
    state: np.ndarray
    cov: np.ndarray
    sample_time_s: float | None = None


class PositionTracker:
    """One adaptive extended Kalman filter per tag, state [x, y, vx, vy]."""

    def __init__(self, geometry, range_sigma_m=0.20, sync_sigma_m=0.04):
        self.geometry = geometry
        self.tracks: dict[int, _Track] = {}
        if (not math.isfinite(range_sigma_m) or range_sigma_m <= 0 or
                not math.isfinite(sync_sigma_m) or sync_sigma_m < 0):
            raise ValueError("invalid measurement noise")
        self.range_sigma_m = range_sigma_m
        self.sync_sigma_m = sync_sigma_m

    def update(self, reports: dict[int, Report], tag: int, motion: MotionSample | None,
               *, sample_time_s: float | None = None, sync_fractions=None):
        """Uplink callers supply a time derived solely from the master radio clock.

        Legacy callers retain their doubled-epoch timing and slot noise model.
        Separate tracker instances are required for the two wire protocols.
        """
        anchors, height = self.geometry
        used = sorted(a for a, r in reports.items() if a in anchors and r.has_tag(tag))
        if len(used) < 3:
            raise ValueError("fewer than three synchronized anchors")
        epoch = reports[used[0]].epoch
        if any(reports[a].epoch != epoch or reports[a].anchor != a for a in used):
            raise ValueError("mismatched TDoA reports")
        sites = np.array([anchors[a][0] for a in used])
        if np.linalg.matrix_rank(sites[1:, :2] - sites[0, :2]) < 2:
            raise ValueError("receiving anchors are collinear")
        previous = self.tracks.get(tag)
        if sample_time_s is None:
            dt = ((epoch - previous.epoch) % (1 << 32)) * 0.5 if previous else 0.0
        else:
            if not math.isfinite(sample_time_s):
                raise ValueError("invalid radio sample time")
            if previous and previous.sample_time_s is None:
                raise ValueError("mixed legacy and uplink tracks")
            dt = sample_time_s - previous.sample_time_s if previous else 0.0
        if previous and (dt <= 0 or dt >= (1 << 30)):
            raise ValueError("duplicate or late tag sample")
        if motion and (motion.epoch != epoch or motion.tag != tag):
            raise ValueError("mismatched motion sample")
        mode, accel_sigma = _activity(motion)
        measured = corrected_range_differences(reports, self.geometry, tag, used)

        # Clock correction uses open and close timestamps 100 ms apart.
        # Their linearized error coefficients are (q-1) and -q. Extrapolation
        # to the 520/550 ms slots amplifies sync jitter. All differences
        # share one reference so off-diagonal covariance is nonzero.
        if sync_fractions is None:
            q = (0.2 if tag == 1 else 0.5) + 5 * (epoch & 1)
            variance = self.range_sigma_m**2 + ((q - 1)**2 + q**2) * self.sync_sigma_m**2
            noise = variance * (np.eye(len(measured)) + 1.0)
        else:
            q = np.array([sync_fractions[a] for a in used], dtype=float)
            if not np.isfinite(q).all() or np.any(q < 0) or np.any(q >= 1):
                raise ValueError("uplink outside its sync bracket")
            variances = self.range_sigma_m**2 + ((q - 1)**2 + q**2) * self.sync_sigma_m**2
            noise = np.diag(variances[1:]) + variances[0]
            variance = float(np.max(variances))
        relative = np.r_[0., measured]
        separation = np.linalg.norm(sites[:, None] - sites[None, :], axis=2)
        if np.any(np.abs(relative[:, None] - relative) > separation + 4 * math.sqrt(2 * variance)):
            raise ValueError("range difference exceeds the anchor separation tolerance")

        # After sleep or an outage, an old walking velocity is no longer meaningful.
        initialize = previous is None or dt > 3.0
        maneuver = False
        if initialize:
            x, y, _, ambiguous = solve_xy(reports, self.geometry, tag, used)
            if ambiguous:
                raise ValueError("ambiguous initial position")
            state = np.array([x, y, 0., 0.])
            predicted, jac = _observation(state[:2], sites, height)
            residual = measured - predicted
            information = jac.T @ np.linalg.solve(noise, jac)
            if (np.linalg.eigvalsh(information)[0] < 1 / 3.0**2 or
                    residual @ np.linalg.solve(noise, residual) > 10.83):
                raise ValueError("initial position poorly constrained")
            cov = np.diag([0., 0., 1.5**2, 1.5**2])
            cov[:2, :2] = np.linalg.solve(information, np.eye(2))
        else:
            transition = np.eye(4)
            transition[:2, 2:] = np.eye(2) * dt
            drive = np.vstack((np.eye(2) * (0.5 * dt**2), np.eye(2) * dt))
            state = transition @ previous.state
            cov = transition @ previous.cov @ transition.T + accel_sigma**2 * (drive @ drive.T)
            predicted, jac = _observation(state[:2], sites, height)
            h = np.column_stack((jac, np.zeros_like(jac)))
            residual = measured - predicted
            cost = _innovation_cost(residual, h, cov, noise)
            # A sudden turn can violate constant velocity. Only relax the
            # velocity prior when four anchors independently fit one location.
            # With three anchors there is no redundant difference to check.
            if mode == "moving" and len(used) == 4 and cost > 7.81:
                x, y, _, ambiguous = solve_xy(reports, self.geometry, tag, used)
                point = np.array([x, y])
                expected, jac = _observation(point, sites, height)
                error = measured - expected
                if not ambiguous and error @ np.linalg.solve(noise, error) < 3.84:
                    maneuver = True
                    state = np.r_[previous.state[:2], 0., 0.]
                    prior_cov = np.diag([0., 0., 1.5**2, 1.5**2])
                    prior_cov[:2, :2] = previous.cov[:2, :2]
                    cov = transition @ prior_cov @ transition.T + accel_sigma**2 * (drive @ drive.T)
                    # Linearize at the candidate, applying the radio data once.
                    h = np.column_stack((jac, np.zeros_like(jac)))
                    residual = error + jac @ (point - state[:2])
                    cost = _innovation_cost(residual, h, cov, noise)
            # 99.5% chi-square gate for two or three range differences.
            if cost > (10.60 if len(measured) == 2 else 12.84):
                raise ValueError("TDoA innovation rejected")
            state, cov = _correct(state, cov, residual, h, noise)

        if mode == "stationary":
            state, cov = _correct(state, cov, -state[2:], np.eye(4)[2:], 0.10**2 * np.eye(2))
        fit = measured - _observation(state[:2], sites, height)[0]
        if not np.isfinite(state).all() or not np.isfinite(cov).all():
            raise ValueError("invalid filter state")
        self.tracks[tag] = _Track(epoch, state, cov, sample_time_s)
        return {
            "type": "position", "epoch": epoch, "tag": tag, "height_m": height,
            "protocol": "U2" if sample_time_s is not None else "U1",
            "x_m": float(state[0]), "y_m": float(state[1]),
            "vx_m_s": float(state[2]), "vy_m_s": float(state[3]),
            "speed_m_s": math.hypot(*state[2:]),
            "sigma_xy_m": math.sqrt(float(np.trace(cov[:2, :2]))),
            "rms_m": float(np.sqrt(np.mean(fit**2))), "ambiguous": False,
            "filter": "adaptive_ekf", "mode": mode, "initialized": initialize,
            "anchors_used": len(used), "maneuver": maneuver,
        }


