"""Windows BLE receiver for UWB TDoA positions and tag motion reports."""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import math
from datetime import datetime, timezone
import struct
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

if __package__:
    from .uplink import UplinkPositionStream, UplinkReport, parse_uplink_packet
    from .fusion import (LIGHT_M_PER_S, NOMINAL_SYNC_TICKS, TICKS_PER_SECOND,
                         PositionTracker, corrected_range_differences, solve_xy)
else:
    from uplink import UplinkPositionStream, UplinkReport, parse_uplink_packet
    from fusion import (LIGHT_M_PER_S, NOMINAL_SYNC_TICKS, TICKS_PER_SECOND,
                        PositionTracker, corrected_range_differences, solve_xy)

SERVICE_UUID = "9bb10001-731c-4a11-9b8e-52a515bb9401"
NOTIFY_UUID = "9bb10002-731c-4a11-9b8e-52a515bb9401"
PACKET = struct.Struct("<2sBBIIII")
MOTION_PACKET = struct.Struct("<2sBBIbbbBHbbbBH")
SECOND_HALF_OFFSET_TICKS = 31_948_800_000  # 500 ms
WRAP = 1 << 32


@dataclass(frozen=True)
class Report:
    anchor: int
    flags: int
    epoch: int
    sync_ticks: int
    t1_ticks: int
    t2_ticks: int

    def has_tag(self, tag: int) -> bool:
        return bool(self.flags & (1 << tag))


@dataclass(frozen=True)
class MotionSample:
    anchor: int
    epoch: int
    tag: int
    x_counts: int
    y_counts: int
    z_counts: int
    flags: int
    peak_mg: int
    protocol: str = "M1"

    def event(self) -> dict:
        sensor_valid = bool(self.flags & 0x02)
        peak_valid = bool(self.flags & 0x04)
        return {
            "type": "motion", "anchor": self.anchor, "epoch": self.epoch,
            "protocol": self.protocol,
            **({"tag_sequence": self.epoch} if self.protocol == "M2" else {}),
            "tag": self.tag, "flags": self.flags,
            "sensor_valid": sensor_valid,
            "motion": ("moving" if self.flags & 0x01 else "stationary") if sensor_valid else None,
            "x_g": self.x_counts * 16 / 1000 if sensor_valid else None,
            "y_g": self.y_counts * 16 / 1000 if sensor_valid else None,
            "z_g": self.z_counts * 16 / 1000 if sensor_valid else None,
            "peak_valid": peak_valid,
            "peak_g": self.peak_mg / 1000 if peak_valid else None,
            "peak_incomplete": bool(self.flags & 0x08) if peak_valid else None,
        }


def parse_motion_packet(data: bytes, expected_anchor: int | None = None) -> tuple[MotionSample, ...]:
    if len(data) != MOTION_PACKET.size:
        raise ValueError(f"expected {MOTION_PACKET.size} bytes, got {len(data)}")
    magic, anchor, present, epoch, *values = MOTION_PACKET.unpack(data)
    if magic not in (b"M1", b"M2") or anchor not in range(1, 5):
        raise ValueError("bad motion magic or anchor ID")
    if expected_anchor is not None and anchor != expected_anchor:
        raise ValueError(f"anchor ID {anchor} received on UWB-A{expected_anchor}")
    if present not in ((1, 2) if magic == b"M2" else (1, 2, 3)):
        raise ValueError(f"invalid motion tag mask {present}")
    return tuple(MotionSample(anchor, epoch, tag, *values[(tag - 1) * 5:tag * 5],
                              protocol=magic.decode("ascii"))
                 for tag in (1, 2) if present & (1 << (tag - 1)))


def parse_packet(data: bytes, expected_anchor: int | None = None) -> Report:
    if len(data) != PACKET.size:
        raise ValueError(f"expected {PACKET.size} bytes, got {len(data)}")
    magic, anchor, flags, epoch, sync_low, t1, t2 = PACKET.unpack(data)
    if magic != b"U1" or anchor not in range(1, 5):
        raise ValueError("bad magic or anchor ID")
    if expected_anchor is not None and anchor != expected_anchor:
        raise ValueError(f"anchor ID {anchor} received on UWB-A{expected_anchor}")
    if not flags & 0x08:
        raise ValueError("radio not initialized")
    if not flags & 0x01:
        raise ValueError("sync pair invalid")
    sync_ticks = sync_low + WRAP
    if abs(sync_ticks - NOMINAL_SYNC_TICKS) > NOMINAL_SYNC_TICKS * 0.05:
        raise ValueError(f"implausible sync interval {sync_ticks} ticks")
    if flags & 0x10:
        # The second-half wire fields are unsigned residuals above nominal 500 ms.
        if flags & 0x02:
            t1 += SECOND_HALF_OFFSET_TICKS
        if flags & 0x04:
            t2 += SECOND_HALF_OFFSET_TICKS
    return Report(anchor, flags, epoch, sync_ticks, t1, t2)


def load_geometry(path: Path | None, selected: list[int]):
    if path is None:
        return None, "no geometry config; reporting raw packets"
    try:
        text = path.read_text(encoding="utf-8-sig")
        data = json.loads(text) if path.suffix.lower() == ".json" else yaml.safe_load(text)
        if not isinstance(data, dict) or not isinstance(data.get("anchors"), dict):
            raise ValueError("expected an anchors mapping")
        entries = data["anchors"]
        anchors = {}
        for anchor in selected:
            entry = entries.get(f"A{anchor}", entries.get(str(anchor), entries.get(anchor)))
            if not isinstance(entry, dict):
                raise ValueError(f"missing anchor A{anchor}")
            values = entry.get("xyz_m")
            if (not isinstance(values, list) or len(values) != 3 or
                    not all(type(v) in (int, float) and math.isfinite(v) for v in values)):
                raise ValueError(f"fill in A{anchor} xyz_m with three numbers in meters")
            xyz = np.asarray(values, dtype=float)
            bias = entry.get("bias_m", 0.0)
            if type(bias) not in (int, float) or not math.isfinite(bias):
                raise ValueError(f"A{anchor} bias_m must be finite")
            anchors[anchor] = (xyz, bias)
        height = data.get("tag_height_m")
        if type(height) not in (int, float) or not math.isfinite(height):
            raise ValueError("fill in tag_height_m in meters")
        if 1 not in anchors:
            raise ValueError("anchor 1 is required as sync master")
        xy = np.array([anchors[a][0][:2] for a in selected])
        if len({tuple(xyz) for xyz, _ in anchors.values()}) != len(anchors):
            raise ValueError("two anchors have identical XYZ coordinates")
        if np.linalg.matrix_rank(xy[1:] - xy[0]) < 2:
            raise ValueError("anchor positions are collinear in XY")
        return (anchors, height), None
    except (OSError, TypeError, ValueError, OverflowError, yaml.YAMLError, np.linalg.LinAlgError) as exc:
        return None, f"{path.name} unavailable ({exc}). Reporting raw packets only."


@dataclass
class _Batch:
    due: float
    reports: dict[int, dict[int, Report]] = field(default_factory=dict)
    motion: dict[tuple[int, int], dict[int, MotionSample]] = field(default_factory=dict)


class PositionStream:
    """Collect the two half-seconds from a BLE burst before advancing the EKFs."""

    def __init__(self, geometry):
        self.tracker = PositionTracker(geometry)
        self.pending: dict[int, _Batch] = {}
        self.last_cycle = None
        self.restart_candidate = None

    def add(self, packet: Report | MotionSample, now: float):
        if (not isinstance(packet, (Report, MotionSample)) or
                isinstance(packet, MotionSample) and packet.protocol != "M1"):
            raise ValueError("legacy stream requires U1/M1")
        cycle = packet.epoch & ~1
        batch = self.pending.setdefault(cycle, _Batch(now + 0.30))
        if isinstance(packet, MotionSample):
            samples = batch.motion.setdefault((packet.epoch, packet.tag), {})
            samples[packet.anchor] = packet
        else:
            batch.reports.setdefault(packet.epoch, {})[packet.anchor] = packet

    @staticmethod
    def _motion(samples, reports, tag):
        # All anchors relay the same six bytes. Conflicting copies are
        # unusable, and identical copies provide just one observation.
        unique = {(s.x_counts, s.y_counts, s.z_counts, s.flags, s.peak_mg): s
                  for a, s in samples.items() if a in reports and reports[a].has_tag(tag)}
        return next(iter(unique.values())) if len(unique) == 1 else None

    def flush(self, now: float):
        events = []
        if not self.pending:
            return events
        first = next(iter(self.pending))
        for cycle in sorted(self.pending, key=lambda c: (c - first + WRAP // 2) % WRAP):
            batch = self.pending[cycle]
            if batch.due > now:
                break
            del self.pending[cycle]
            if not batch.reports:
                continue
            if self.last_cycle is not None:
                delta = (cycle - self.last_cycle) % WRAP
                if not delta:
                    continue
                if delta >= WRAP // 2:
                    # BLE can reconnect long after A1 rebooted. Require two
                    # consecutive, independently corroborated sync cycles.
                    if len(batch.reports.get(cycle, {})) < 3:
                        continue
                    if self.restart_candidate is None or (cycle - self.restart_candidate) % WRAP != 2:
                        self.restart_candidate = cycle
                        continue
                    self.tracker.tracks.clear()
                    events.append({"type": "status", "message": "A1 restarted, resetting positions"})
            self.restart_candidate = None
            self.last_cycle = cycle
            for epoch, reports in sorted(batch.reports.items()):
                for tag in (1, 2):
                    if not any(r.has_tag(tag) for r in reports.values()):
                        continue
                    motion = self._motion(batch.motion.get((epoch, tag), {}), reports, tag)
                    try:
                        events.append(self.tracker.update(reports, tag, motion))
                    except (ValueError, np.linalg.LinAlgError) as exc:
                        events.append({"type": "status", "epoch": epoch, "tag": tag,
                                       "message": f"T{tag} #{epoch} position skipped ({exc})"})
        return events


class GeometryWatch:
    """Changing the room coordinate frame invalidates pending samples and tracks."""

    def __init__(self, path, selected):
        self.path = path
        self.selected = selected
        self.signature = None
        self.next_check = 0.0
        self.stream = None
        self.uplink_stream = None
        self.warning = None

    def check(self, now):
        if now < self.next_check:
            return None
        self.next_check = now + 1.0
        try:
            stat = self.path.stat()
            signature = stat.st_mtime_ns, stat.st_size
        except OSError:
            signature = "missing"
        if signature == self.signature and self.stream is not None:
            return None
        geometry, warning = load_geometry(self.path, self.selected)
        self.stream = PositionStream(geometry) if geometry else None
        self.uplink_stream = UplinkPositionStream(geometry) if geometry else None
        if warning and warning == self.warning:
            return None  # retry next second without flooding the console
        self.warning = warning
        self.signature = signature
        return warning or f"Adaptive EKF active for T1 and T2 using {self.path.name}"


class Output:
    def __init__(self, path: Path | None):
        self.file = None
        self.writer = None
        if path is not None:
            if path.suffix.lower() not in (".csv", ".jsonl"):
                raise ValueError("--log path must end in .csv or .jsonl")
            self.file = path.open("w", encoding="utf-8", newline="")
            if path.suffix.lower() == ".csv":
                fields = ("time", "type", "epoch", "anchor", "tag", "flags", "sync_ticks",
                          "t1_ticks", "t2_ticks", "x_m", "y_m", "height_m", "rms_m",
                          "ambiguous", "sensor_valid", "motion", "x_g", "y_g", "z_g",
                          "peak_valid", "peak_g", "peak_incomplete", "message",
                          "filter", "mode", "initialized", "maneuver", "anchors_used", "vx_m_s",
                          "vy_m_s", "speed_m_s", "sigma_xy_m", "protocol", "tag_sequence",
                          "opening_beacon_index", "sync_valid", "radio_ok", "dt_ticks", "sample_time_s")
                self.writer = csv.DictWriter(self.file, fieldnames=fields)
                self.writer.writeheader()

    def emit(self, item):
        item = {"time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), **item}
        line = json.dumps(item, allow_nan=False)
        if getattr(self, "live", False):
            if item["type"] == "raw":
                sync = "sync OK" if item.get("sync_valid", True) else "sync unavailable"
                protocol = item.get("protocol", "U1")
                if protocol == "U2":
                    tag_state = (f"T{item['tag']} #{item['tag_sequence']}   "
                                 if item.get("tag") is not None else "")
                    print(f"{time.strftime('%H:%M:%S')}   U2 A{item['anchor']}   {tag_state}"
                          f"{sync}   beacon {item['opening_beacon_index']}", flush=True)
                else:
                    tag_state = "  ".join(f"T{tag} " + ("seen" if item["flags"] & (1 << tag) else "----")
                                          for tag in (1, 2))
                    print(f"{time.strftime('%H:%M:%S')}   U1 #{item['epoch']:6d}    A{item['anchor']}   "
                          f"{sync}    {tag_state}", flush=True)
            elif item["type"] == "position":
                speed = "acquiring" if item["initialized"] else f"{item['speed_m_s']:.2f} m/s"
                print(f"{item.get('protocol', 'U1')} #{item['epoch']}   T{item['tag']} EKF   X {item['x_m']:.2f} m   "
                      f"Y {item['y_m']:.2f} m   {speed}   {item['mode']}   "
                      f"{item['anchors_used']} anchors   XY sigma {item['sigma_xy_m']:.2f} m", flush=True)
            elif item["type"] == "motion":
                axes = (f"X {item['x_g']:+.3f} g   Y {item['y_g']:+.3f} g   "
                        f"Z {item['z_g']:+.3f} g") if item["sensor_valid"] else "XYZ unavailable"
                peak = (f"{item['peak_g']:.3f} g" +
                        (" (incomplete window)" if item["peak_incomplete"] else "")) if item["peak_valid"] else "unavailable"
                print(f"{time.strftime('%H:%M:%S')}   {item.get('protocol', 'M1')} #{item['epoch']:6d}    "
                      f"A{item['anchor']} T{item['tag']}   {axes}   "
                      f"peak {peak}   motion {item['motion'] or 'unavailable'}", flush=True)
            elif "tag missing" not in item["message"]:
                label = f"A{item['anchor']}   " if "anchor" in item else ""
                message = item["message"]
                if message == "sync pair invalid" and item.get("anchor") in (2, 3, 4):
                    message = "BLE connected   |   waiting for both UWB sync packets from A1"
                print(label + message, flush=True)
        else:
            print(line, flush=True)
        if self.file:
            if self.writer:
                self.writer.writerow(item)
            else:
                self.file.write(line + "\n")
            self.file.flush()

    def close(self):
        if self.file:
            self.file.close()


async def run(args, *, output=None, on_link=None):
    """Run the receiver. An embedded display can consume events and BLE state."""
    from bleak import BleakClient, BleakScanner

    selected = sorted(set(args.anchors))
    if not selected or any(a not in range(1, 5) for a in selected):
        raise ValueError("select at least one anchor from 1 to 4")
    if args.config and (1 not in selected or len(selected) < 3):
        raise ValueError("positioning requires anchor 1 and at least two of 2, 3, 4")
    path = args.config
    if path is None and 1 in selected and len(selected) >= 3:
        path = Path(__file__).with_name("geometry.yaml")
        if not path.exists() and path.with_suffix(".json").exists():
            path = path.with_suffix(".json")
    watch = GeometryWatch(path, selected) if path else None
    out = Output(args.log) if output is None else output
    out.live = args.live
    if args.live:
        print("DWM3001CDK  |  UWB and motion BLE monitor  |  Ctrl+C to stop")
        print("Listening for " + ", ".join(f"UWB-A{a}" for a in selected) + ".  ---- means no tag packet.")
        print("Close this window before starting another receiver.\n")
    queue = asyncio.Queue()
    workers = {}
    positions = None
    uplink_positions = None
    if args.live and watch:
        print(f"Watching {path.resolve()} for measured coordinates.", flush=True)

    async def connection(anchor, device):
        name = f"UWB-A{anchor}"
        failure = None
        try:
            async with BleakClient(device, timeout=12) as client:
                out.emit({"type": "status", "anchor": anchor, "message": f"connected {name}"})

                def on_notify(_sender, data):
                    queue.put_nowait((anchor, bytes(data)))

                await client.start_notify(NOTIFY_UUID, on_notify)
                if on_link:
                    on_link(anchor, "connected")
                while client.is_connected:
                    await asyncio.sleep(0.5)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            failure = str(exc)
            out.emit({"type": "status", "anchor": anchor, "message": f"{name} disconnected: {exc}"})
        finally:
            if on_link:
                on_link(anchor, "retrying", error=failure)
            out.emit({"type": "status", "anchor": anchor, "message": f"{name} awaiting reconnect"})

    async def scan_loop():
        while True:
            if all(a in workers and not workers[a].done() for a in selected):
                await asyncio.sleep(1)
                continue
            try:
                found = await BleakScanner.discover(timeout=4.0, return_adv=True)
                if on_link:
                    on_link(None, "scanned")
                for device, adv in found.values():
                    name = adv.local_name or device.name or ""
                    if not name.startswith("UWB-A") or name[5:] not in ("1", "2", "3", "4"):
                        continue
                    anchor = int(name[5:])
                    if anchor in selected and (anchor not in workers or workers[anchor].done()):
                        if on_link:
                            on_link(anchor, "connecting", rssi=getattr(adv, "rssi", None),
                                    address=getattr(device, "address", None))
                        workers[anchor] = asyncio.create_task(connection(anchor, device))
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                if on_link:
                    on_link(None, "failed", error=str(exc))
                out.emit({"type": "status", "message": f"BLE scan failed: {exc}"})
            await asyncio.sleep(2)

    scanner = asyncio.create_task(scan_loop())
    deadline = time.monotonic() + args.seconds if args.seconds else None
    try:
        while deadline is None or time.monotonic() < deadline:
            if watch:
                message = watch.check(time.monotonic())
                if message:
                    positions = watch.stream
                    uplink_positions = watch.uplink_stream
                    if on_link:
                        on_link(None, "geometry", geometry=positions.tracker.geometry if positions else None)
                    out.emit({"type": "status", "message": message})
            if positions:
                for event in positions.flush(time.monotonic()):
                    out.emit(event)
            if uplink_positions:
                for event in uplink_positions.flush(time.monotonic()):
                    out.emit(event)
            try:
                anchor, data = await asyncio.wait_for(queue.get(), timeout=0.05 if positions else 0.5)
            except asyncio.TimeoutError:
                continue
            try:
                if data[:2] in (b"M1", b"M2"):
                    for sample in parse_motion_packet(data, anchor):
                        out.emit(sample.event())
                        stream = uplink_positions if sample.protocol == "M2" else positions
                        if stream:
                            stream.add(sample, time.monotonic())
                    continue
                if data[:2] == b"U2":
                    report = parse_uplink_packet(data, anchor)
                    out.emit(report.event())
                    if uplink_positions:
                        uplink_positions.add(report, time.monotonic())
                    continue
                report = parse_packet(data, anchor)
            except ValueError as exc:
                out.emit({"type": "status", "anchor": anchor, "message": str(exc)})
                continue
            out.emit({"type": "raw", "protocol": "U1", "epoch": report.epoch, "anchor": anchor,
                      "flags": report.flags, "sync_ticks": report.sync_ticks,
                      "t1_ticks": report.t1_ticks, "t2_ticks": report.t2_ticks})
            if positions:
                positions.add(report, time.monotonic())
    finally:
        scanner.cancel()
        for worker in workers.values():
            worker.cancel()
        await asyncio.gather(scanner, *workers.values(), return_exceptions=True)
        if positions:
            for event in positions.flush(math.inf):
                out.emit(event)
        if uplink_positions:
            for event in uplink_positions.flush(math.inf):
                out.emit(event)
        out.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--anchors", nargs="+", type=int, default=[1, 2, 3, 4],
                        help="anchor IDs to monitor (positioning requires 1 and at least 2 others)")
    parser.add_argument("--live", action="store_true", help="human-readable display instead of JSON")
    parser.add_argument("--config", type=Path, help="YAML or JSON geometry, defaults to pc/geometry.yaml")
    parser.add_argument("--seconds", type=float, default=0, help="run duration; 0 means until Ctrl+C")
    parser.add_argument("--log", type=Path, help="write .csv or .jsonl event log")
    args = parser.parse_args()
    if args.seconds < 0:
        parser.error("--seconds must be nonnegative")
    try:
        asyncio.run(run(args))
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
