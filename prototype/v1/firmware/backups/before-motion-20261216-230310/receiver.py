"""Windows BLE receiver and fixed-height 2D TDoA solver for UWB anchors."""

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
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SERVICE_UUID = "9bb10001-731c-4a11-9b8e-52a515bb9401"
NOTIFY_UUID = "9bb10002-731c-4a11-9b8e-52a515bb9401"
PACKET = struct.Struct("<2sBBIIII")
MOTION_PACKET = struct.Struct("<2sBBIbbbBHbbbBH")
TICKS_PER_SECOND = 63_897_600_000
NOMINAL_SYNC_TICKS = 6_389_760_000  # 100 ms
WRAP = 1 << 32
LIGHT_M_PER_S = 299_792_458.0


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

    def event(self) -> dict:
        sensor_valid = bool(self.flags & 0x02)
        peak_valid = bool(self.flags & 0x04)
        return {
            "type": "motion", "anchor": self.anchor, "epoch": self.epoch,
            "tag": self.tag, "flags": self.flags,
            "sensor_valid": sensor_valid,
            "motion": ("moving" if self.flags & 0x01 else "stationary") if sensor_valid else None,
            "x_g": self.x_counts * 0.016 if sensor_valid else None,
            "y_g": self.y_counts * 0.016 if sensor_valid else None,
            "z_g": self.z_counts * 0.016 if sensor_valid else None,
            "peak_valid": peak_valid,
            "peak_g": self.peak_mg / 1000 if peak_valid else None,
            "peak_incomplete": bool(self.flags & 0x08) if peak_valid else None,
        }


def parse_motion_packet(data: bytes, expected_anchor: int | None = None) -> tuple[MotionSample, ...]:
    if len(data) != MOTION_PACKET.size:
        raise ValueError(f"expected {MOTION_PACKET.size} bytes, got {len(data)}")
    magic, anchor, present, epoch, *values = MOTION_PACKET.unpack(data)
    if magic != b"M1" or anchor not in range(1, 5):
        raise ValueError("bad motion magic or anchor ID")
    if expected_anchor is not None and anchor != expected_anchor:
        raise ValueError(f"anchor ID {anchor} received on UWB-A{expected_anchor}")
    if present not in (1, 2, 3):
        raise ValueError(f"invalid motion tag mask {present}")
    return tuple(MotionSample(anchor, epoch, tag, *values[(tag - 1) * 5:tag * 5])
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
    return Report(anchor, flags, epoch, sync_ticks, t1, t2)


def load_geometry(path: Path | None, selected: list[int]):
    if path is None:
        return None, "no geometry config; reporting raw packets"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        anchors = {}
        for anchor in selected:
            entry = data["anchors"][str(anchor)]
            xyz = np.asarray(entry["xyz_m"], dtype=float)
            if xyz.shape != (3,) or not np.all(np.isfinite(xyz)):
                raise ValueError(f"anchor {anchor} xyz_m must contain three finite numbers")
            bias = float(entry.get("bias_m", 0.0))
            if not math.isfinite(bias):
                raise ValueError(f"anchor {anchor} bias_m must be finite")
            anchors[anchor] = (xyz, bias)
        height = float(data["tag_height_m"])
        if not math.isfinite(height):
            raise ValueError("tag_height_m must be finite")
        if 1 not in anchors:
            raise ValueError("anchor 1 is required as sync master")
        xy = np.array([anchors[a][0][:2] for a in selected])
        if np.linalg.matrix_rank(xy[1:] - xy[0]) < 2:
            raise ValueError("anchor positions are collinear in XY")
        return (anchors, height), None
    except (OSError, KeyError, TypeError, ValueError) as exc:
        return None, f"geometry unavailable: {exc}; reporting raw packets"


def corrected_range_differences(reports: dict[int, Report], geometry, tag: int, selected: list[int]):
    """Measured range differences in meters, referenced to anchor 1."""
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
    return np.array([(ticks[a] - ticks[1]) * LIGHT_M_PER_S / TICKS_PER_SECOND
                     for a in selected[1:]], dtype=float)


def solve_xy(reports: dict[int, Report], geometry, tag: int, selected: list[int]):
    """Return (x, y, RMS residual, ambiguous) or raise ValueError."""
    anchors, height = geometry
    measured = corrected_range_differences(reports, geometry, tag, selected)
    sites = np.array([anchors[a][0] for a in selected])
    center = sites[:, :2].mean(axis=0)
    span = max(float(np.ptp(sites[:, 0])), float(np.ptp(sites[:, 1])), 1.0)

    def residual_jacobian(xy):
        delta = sites - np.array([xy[0], xy[1], height])
        distance = np.linalg.norm(delta, axis=1)
        if np.min(distance) < 1e-8:
            distance = np.maximum(distance, 1e-8)
        residual = distance[1:] - distance[0] - measured
        jacobian = -delta[1:, :2] / distance[1:, None] + delta[0, :2] / distance[0]
        return residual, jacobian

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
                          "peak_valid", "peak_g", "peak_incomplete", "message")
                self.writer = csv.DictWriter(self.file, fieldnames=fields)
                self.writer.writeheader()

    def emit(self, item):
        item = {"time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), **item}
        line = json.dumps(item, allow_nan=False)
        if getattr(self, "live", False):
            if item["type"] == "raw":
                tag_state = "  ".join(f"T{tag} " + ("seen" if item["flags"] & (1 << tag) else "----")
                                      for tag in (1, 2))
                print(f"{time.strftime('%H:%M:%S')}   #{item['epoch']:6d}    A{item['anchor']}   "
                      f"sync OK    {tag_state}", flush=True)
            elif item["type"] == "position":
                print(f"T{item['tag']}   X {item['x_m']:.2f} m   Y {item['y_m']:.2f} m   "
                      f"fit {item['rms_m']:.2f} m" + ("   ambiguous" if item["ambiguous"] else ""), flush=True)
            elif item["type"] == "motion":
                axes = (f"X {item['x_g']:+.3f} g   Y {item['y_g']:+.3f} g   "
                        f"Z {item['z_g']:+.3f} g") if item["sensor_valid"] else "XYZ unavailable"
                peak = (f"{item['peak_g']:.3f} g" +
                        (" (incomplete window)" if item["peak_incomplete"] else "")) if item["peak_valid"] else "unavailable"
                print(f"{time.strftime('%H:%M:%S')}   #{item['epoch']:6d}    "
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


async def run(args):
    from bleak import BleakClient, BleakScanner

    selected = sorted(set(args.anchors))
    if 1 not in selected or len(selected) < 3 or any(a not in range(1, 5) for a in selected):
        raise ValueError("--anchors must contain anchor 1 and at least two of 2, 3, 4")
    geometry, warning = load_geometry(args.config, selected)
    out = Output(args.log)
    out.live = args.live
    if args.live:
        print("DWM3001CDK  |  1 Hz Bluetooth monitor  |  Ctrl+C to stop")
        print("Listening for " + ", ".join(f"UWB-A{a}" for a in selected) + ".  ---- means no tag packet.")
        print("Close this window before starting another receiver.\n")
    queue = asyncio.Queue()
    workers = {}
    epochs = {}
    completed = set()
    if warning:
        out.emit({"type": "status", "message": warning})

    async def connection(anchor, device):
        name = f"UWB-A{anchor}"
        try:
            async with BleakClient(device, timeout=12) as client:
                out.emit({"type": "status", "anchor": anchor, "message": f"connected {name}"})

                def on_notify(_sender, data):
                    queue.put_nowait((anchor, bytes(data)))

                await client.start_notify(NOTIFY_UUID, on_notify)
                while client.is_connected:
                    await asyncio.sleep(0.5)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            out.emit({"type": "status", "anchor": anchor, "message": f"{name} disconnected: {exc}"})
        finally:
            out.emit({"type": "status", "anchor": anchor, "message": f"{name} awaiting reconnect"})

    async def scan_loop():
        while True:
            if all(a in workers and not workers[a].done() for a in selected):
                await asyncio.sleep(1)
                continue
            try:
                found = await BleakScanner.discover(timeout=4.0, return_adv=True)
                for device, adv in found.values():
                    name = adv.local_name or device.name or ""
                    if not name.startswith("UWB-A") or name[5:] not in ("1", "2", "3", "4"):
                        continue
                    anchor = int(name[5:])
                    if anchor in selected and (anchor not in workers or workers[anchor].done()):
                        workers[anchor] = asyncio.create_task(connection(anchor, device))
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                out.emit({"type": "status", "message": f"BLE scan failed: {exc}"})
            await asyncio.sleep(2)

    scanner = asyncio.create_task(scan_loop())
    deadline = time.monotonic() + args.seconds if args.seconds else None
    try:
        while deadline is None or time.monotonic() < deadline:
            try:
                anchor, data = await asyncio.wait_for(queue.get(), timeout=0.5)
            except asyncio.TimeoutError:
                continue
            try:
                if data[:2] == b"M1":
                    for sample in parse_motion_packet(data, anchor):
                        out.emit(sample.event())
                    continue
                report = parse_packet(data, anchor)
            except ValueError as exc:
                out.emit({"type": "status", "anchor": anchor, "message": str(exc)})
                continue
            out.emit({"type": "raw", "epoch": report.epoch, "anchor": anchor,
                      "flags": report.flags, "sync_ticks": report.sync_ticks,
                      "t1_ticks": report.t1_ticks, "t2_ticks": report.t2_ticks})
            group = epochs.setdefault(report.epoch, {})
            group[anchor] = report
            if all(a in group for a in selected):
                if report.epoch not in completed:
                    completed.add(report.epoch)
                    for tag in (1, 2):
                        if not all(group[a].has_tag(tag) for a in selected):
                            out.emit({"type": "status", "epoch": report.epoch, "tag": tag,
                                      "message": "tag missing from one or more anchors"})
                        elif geometry:
                            try:
                                x, y, rms, ambiguous = solve_xy(group, geometry, tag, selected)
                                out.emit({"type": "position", "epoch": report.epoch, "tag": tag,
                                          "x_m": x, "y_m": y, "height_m": geometry[1],
                                          "rms_m": rms, "ambiguous": ambiguous})
                            except ValueError as exc:
                                out.emit({"type": "status", "epoch": report.epoch, "tag": tag,
                                          "message": str(exc)})
            if len(epochs) > 8:
                oldest = next(iter(epochs))
                del epochs[oldest]
                completed.discard(oldest)
    finally:
        scanner.cancel()
        for worker in workers.values():
            worker.cancel()
        await asyncio.gather(scanner, *workers.values(), return_exceptions=True)
        out.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--anchors", nargs="+", type=int, default=[1, 2, 3, 4],
                        help="anchor IDs to require for each epoch (include 1 and at least 2 others)")
    parser.add_argument("--live", action="store_true", help="human-readable display instead of JSON")
    parser.add_argument("--config", type=Path, help="JSON geometry and tag height")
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
