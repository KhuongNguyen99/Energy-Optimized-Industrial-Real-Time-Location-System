"""Transmit-only tag protocol and bounded, radio-time ordered BLE assembly.

Tag sequence numbers identify attempts, never elapsed time. Arrival time is used
only for settling BLE batches, expiring caches and corroborating master restarts.
"""

from __future__ import annotations

from collections import Counter, OrderedDict
from dataclasses import dataclass, field
import math
import struct

import numpy as np

if __package__:
    from .fusion import (LIGHT_M_PER_S, NOMINAL_SYNC_TICKS, TICKS_PER_SECOND,
                         PositionTracker)
else:
    from fusion import (LIGHT_M_PER_S, NOMINAL_SYNC_TICKS, TICKS_PER_SECOND,
                        PositionTracker)

WRAP = 1 << 32
PACKET = struct.Struct("<2sBBIIII")
SYNC_TOLERANCE_TICKS = TICKS_PER_SECOND // 1000


@dataclass(frozen=True)
class UplinkReport:
    anchor: int
    flags: int
    tag_sequence: int
    opening_beacon_index: int
    sync_ticks: int
    dt_ticks: int

    @property
    def tag(self):
        return 1 if self.flags & 2 else 2 if self.flags & 4 else None

    @property
    def valid(self):
        return bool(self.flags & 1)

    @property
    def epoch(self):
        # Compatibility with the geometric solver; not a time coordinate.
        return self.tag_sequence

    @property
    def t1_ticks(self):
        return self.dt_ticks if self.tag == 1 else 0

    @property
    def t2_ticks(self):
        return self.dt_ticks if self.tag == 2 else 0

    def has_tag(self, tag):
        return self.valid and self.tag == tag

    def event(self):
        return {"type": "raw", "protocol": "U2", "anchor": self.anchor,
                "flags": self.flags, "epoch": self.tag_sequence,
                "tag_sequence": self.tag_sequence, "tag": self.tag,
                "opening_beacon_index": self.opening_beacon_index,
                "sync_valid": self.valid, "radio_ok": bool(self.flags & 8),
                "sync_ticks": self.sync_ticks, "dt_ticks": self.dt_ticks}


def parse_uplink_packet(data: bytes, expected_anchor: int | None = None) -> UplinkReport:
    if len(data) != PACKET.size:
        raise ValueError(f"expected {PACKET.size} bytes, got {len(data)}")
    magic, anchor, flags, sequence, opening, span_low, dt_low = PACKET.unpack(data)
    if magic != b"U2" or anchor not in range(1, 5):
        raise ValueError("bad uplink magic or anchor ID")
    if expected_anchor is not None and expected_anchor != anchor:
        raise ValueError(f"anchor ID {anchor} received on UWB-A{expected_anchor}")
    if flags & ~0x1F or flags & 6 == 6:
        raise ValueError("invalid uplink flags")
    dt = dt_low + (WRAP if flags & 0x10 else 0)
    span = span_low + WRAP if flags & 1 else 0
    if flags & 1:
        if not flags & 8:
            raise ValueError("valid uplink bracket without initialized radio")
        if abs(span - NOMINAL_SYNC_TICKS) > SYNC_TOLERANCE_TICKS:
            raise ValueError("uplink sync interval outside 100 ms +/- 1 ms")
        if dt >= span:
            raise ValueError("uplink outside its sync bracket")
    elif span_low or dt:
        raise ValueError("invalid uplink bracket must have zero span and delta")
    if not flags & 6 and (sequence or dt):
        raise ValueError("uplink heartbeat must have zero sequence and delta")
    if flags & 6 and not flags & 8:
        raise ValueError("uplink reception without initialized radio")
    return UplinkReport(anchor, flags, sequence, opening, span, dt)


def _signed_delta(value, reference):
    return (value - reference + WRAP // 2) % WRAP - WRAP // 2


@dataclass
class _Reception:
    first_arrival: float
    reports: dict = field(default_factory=dict)
    conflicts: set = field(default_factory=set)


class UplinkPositionStream:
    """Join identical (tag, attempt, opening beacon) across selected anchors.

    A 400 ms hold gathers notifications emitted at the same 1 Hz master mark.
    Older packets cannot advance a tag filter. A large backwards master jump
    needs quorum observations in two different BLE batches before resetting.
    No boot ID is on the wire: ancient replay and a restart are indistinguishable.
    """

    def __init__(self, geometry, settle_s=0.4):
        if not math.isfinite(settle_s) or settle_s < 0:
            raise ValueError("invalid BLE settlement interval")
        self.tracker = PositionTracker(geometry)
        self.settle_s = settle_s
        self.pending = OrderedDict()
        self.motion = OrderedDict()
        self.seen = OrderedDict()
        self.last_index = None
        self.unwrapped_index = 0
        self.restart_candidate = None

    def add(self, packet, now: float):
        if isinstance(packet, UplinkReport):
            if not packet.valid:
                return
            if packet.anchor not in self.tracker.geometry[0]:
                return
            key = (packet.tag or 0, packet.tag_sequence, packet.opening_beacon_index)
            if key[0] and key in self.seen:
                return
            group = self.pending.setdefault(key, _Reception(now))
            previous = group.reports.get(packet.anchor)
            if previous is not None and previous != packet:
                group.conflicts.add(packet.anchor)
            group.reports[packet.anchor] = packet
            while len(self.pending) > 512:
                self.pending.popitem(last=False)
        else:
            if getattr(packet, "protocol", None) != "M2":
                raise ValueError("uplink stream requires U2/M2")
            key = (packet.tag, packet.epoch)
            entry = self.motion.setdefault(key, _Reception(now))
            previous = entry.reports.get(packet.anchor)
            if previous is not None and previous != packet:
                entry.conflicts.add(packet.anchor)
            entry.reports[packet.anchor] = packet
            while len(self.motion) > 1024:
                self.motion.popitem(last=False)

    def _motion_for(self, key, reports, ambiguous_sequences):
        entry = self.motion.get(key[:2])
        if entry is None:
            return None
        # M2 has no beacon index. Never guess if the same tag/sequence appears
        # at two different radio times inside the settlement window.
        if key[:2] in ambiguous_sequences:
            return None
        copies = {(s.x_counts, s.y_counts, s.z_counts, s.flags, s.peak_mg): s
                  for a, s in entry.reports.items() if a in reports}
        if entry.conflicts.intersection(reports):
            return None
        return next(iter(copies.values())) if len(copies) == 1 else None

    def _sample_time(self, reports, index):
        anchors = self.tracker.geometry[0]
        # Correct the opening-beacon propagation just as in range differences.
        # Averaging receivers makes the time origin independent of BLE order.
        offsets = [r.dt_ticks / r.sync_ticks * .1 +
                   (np.linalg.norm(anchors[a][0] - anchors[1][0]) - anchors[a][1]) /
                   LIGHT_M_PER_S for a, r in reports.items()]
        return index * .1 + float(np.mean(offsets))

    def flush(self, now: float):
        events = []
        if not self.pending:
            self._expire_motion(now)
            return events
        origin = self.last_index if self.last_index is not None else next(iter(self.pending))[2]
        keys = sorted(self.pending, key=lambda k: (
            _signed_delta(k[2], origin),
            self._sample_time(self.pending[k].reports, 0),
            k[0]))
        sequence_counts = Counter(k[:2] for k in keys)
        ambiguous_sequences = {key for key, count in sequence_counts.items() if count > 1}
        for key in keys:
            if key not in self.pending:
                continue  # discarded old-session group after a corroborated restart
            group = self.pending[key]
            if now < group.first_arrival + self.settle_s:
                # Hold later samples too, otherwise the filter cannot consume
                # an earlier group that completes on the next loop iteration.
                break
            reports = {a: r for a, r in group.reports.items() if a not in group.conflicts}
            sample = self._motion_for(key, reports, ambiguous_sequences) if key[0] else None
            del self.pending[key]
            if key[0]:
                self.seen[key] = None
            while len(self.seen) > 2048:
                self.seen.popitem(last=False)
            tag, sequence, opening = key
            delta = _signed_delta(opening, self.last_index) if self.last_index is not None else 0
            if delta < -20 and len(reports) >= 3:
                candidate = self.restart_candidate
                if (candidate is None or not 0 < _signed_delta(opening, candidate[0]) <= 30 or
                        group.first_arrival - candidate[1] < .5):
                    if candidate is None or group.first_arrival - candidate[1] >= .5:
                        self.restart_candidate = (opening, group.first_arrival)
                    continue
                self.tracker.tracks.clear()
                self.seen.clear()
                old_index = self.last_index
                for pending_key in list(self.pending):
                    if abs(_signed_delta(pending_key[2], old_index)) < abs(_signed_delta(pending_key[2], opening)):
                        del self.pending[pending_key]
                self.last_index = None
                self.unwrapped_index = 0
                self.restart_candidate = None
                delta = 0
                events.append({"type": "status", "protocol": "U2",
                               "message": "A1 restarted, resetting uplink positions"})
            index = self.unwrapped_index + delta
            if not tag:
                # Heartbeats keep the radio timeline alive through stationary
                # gaps. They never create or predict a tag position.
                if len(reports) >= 3 and (self.last_index is None or delta >= 0):
                    self.last_index, self.unwrapped_index = opening, index
                    self.restart_candidate = None
                continue
            try:
                if len(reports) < 3:
                    raise ValueError("fewer than three synchronized anchors")
                sample_time = self._sample_time(reports, index)
                event = self.tracker.update(
                    reports, tag, sample, sample_time_s=sample_time,
                    sync_fractions={a: r.dt_ticks / r.sync_ticks for a, r in reports.items()})
            except (ValueError, np.linalg.LinAlgError) as exc:
                events.append({"type": "status", "protocol": "U2", "epoch": sequence,
                               "tag_sequence": sequence, "tag": tag,
                               "opening_beacon_index": opening,
                               "message": f"T{tag} #{sequence} uplink position skipped ({exc})"})
                continue
            event.update(protocol="U2", tag_sequence=sequence,
                         opening_beacon_index=opening, sample_time_s=sample_time)
            events.append(event)
            if self.last_index is None or delta >= 0:
                self.last_index, self.unwrapped_index = opening, index
                self.restart_candidate = None
        self._expire_motion(now)
        return events

    def _expire_motion(self, now):
        # Only BLE cache lifetime uses host time. Never an EKF motion interval.
        active = {key[:2] for key in self.pending}
        for key, entry in list(self.motion.items()):
            if now - entry.first_arrival > max(2.0, self.settle_s * 2) and key not in active:
                del self.motion[key]
