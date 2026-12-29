"""Single-owner BLE session, surveyed geometry and bounded display state."""
from __future__ import annotations

import asyncio
import hashlib
import math
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import yaml

PC = Path(__file__).resolve().parents[1] / "firmware" / "tdoa" / "pc"
sys.path.insert(0, str(PC))
import receiver  # noqa: E402
from uplink import UplinkPositionStream  # noqa: E402

IDS = (1, 2, 3, 4)
TAGS = (1, 2)
PIXEL_M = 0.1


def valid_number(x):
    return type(x) in (int, float) and math.isfinite(x) and abs(x) <= 100000


def config_form(path):
    raw = path.read_bytes() if path.exists() else b""
    try:
        data = yaml.safe_load(raw.decode("utf-8-sig"))
    except (ValueError, yaml.YAMLError):
        data = None
    data = data if isinstance(data, dict) else {}
    entries = data.get("anchors")
    entries = entries if isinstance(entries, dict) else {}
    rows = []
    for i in IDS:
        row = entries.get(f"A{i}", entries.get(str(i), entries.get(i)))
        row = row if isinstance(row, dict) else {}
        xyz = row.get("xyz_m")
        if not isinstance(xyz, list) or len(xyz) != 3:
            xyz = [None] * 3
        rows.append([x if valid_number(x) else None for x in [*xyz, row.get("bias_m", 0)]])
    h = data.get("tag_height_m")
    return {"rows": rows, "height": h if valid_number(h) else None,
            "revision": hashlib.sha256(raw).hexdigest()}


def save_config(path, form):
    """Only commit a complete layout accepted by the actual radio solver."""
    rows, height = form.get("rows"), form.get("height")
    if not valid_number(height) or not isinstance(rows, list) or len(rows) != 4:
        raise ValueError("Fill in all four antenna locations and the shared tag height.")
    anchors = {}
    for i, row in zip(IDS, rows):
        if not isinstance(row, list) or len(row) != 4 or not all(map(valid_number, row)):
            raise ValueError(f"Check the measurements for A{i}. Use numbers in meters.")
        anchors[f"A{i}"] = {"xyz_m": row[:3], "bias_m": row[3]}
    data = yaml.safe_dump({"tag_height_m": height, "anchors": anchors}, sort_keys=False)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         suffix=".yaml", delete=False) as f:
            tmp = Path(f.name)
            f.write("# Measured antenna coordinates [X, Y, Z] and timing biases in meters.\n")
            f.write(data)
        geometry, error = receiver.load_geometry(tmp, list(IDS))
        if error:
            raise ValueError(error.split("unavailable (")[-1].split("). Reporting")[0].capitalize())
        if form.get("revision") != config_form(path)["revision"]:
            raise ValueError("The layout changed. Reopen setup to review the latest values.")
        tmp.replace(path)
        return geometry
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def empty_tag():
    return {"motion": None, "heard": None, "fix": None, "trail": [], "reason": None}


def age(now, t):
    return None if t is None else round(max(0, now - t), 2)


class Session:
    """All callbacks and snapshots run on the same asyncio loop."""

    def __init__(self, mode, geometry=None, clock=time.monotonic):
        self.mode, self.clock = mode, clock
        self.layout = None
        self.scan_error = None
        self.scans = 0
        self.failed = None
        self.anchors = {a: {"phase": "off" if mode == "stop" else "scanning",
                            "report": None, "sync": False, "radio": None, "packets": 0}
                        for a in IDS}
        self.set_geometry(geometry)

    def set_geometry(self, geometry):
        self.layout = None
        if geometry:
            anchors, height = geometry
            self.layout = {"sites": [anchors[i][0].tolist() for i in IDS], "height": height}
        self.tags = {i: empty_tag() for i in TAGS}

    def link(self, anchor, phase, **extra):
        if anchor is None:
            if phase == "geometry":
                self.set_geometry(extra["geometry"])
            else:
                self.scan_error = extra.get("error")
                self.scans += int(phase == "scanned")
            return
        row = self.anchors[anchor]
        row.update(phase=phase, error=None)
        row.update(extra)
        if phase != "connected":
            row.update(sync=False, report=None, radio=None)

    def emit(self, event):
        now = self.clock()
        kind = event["type"]
        tag = self.tags.get(event.get("tag"))
        anchor = self.anchors.get(event.get("anchor"))
        if kind == "raw":
            anchor.update(report=now, sync=event.get("sync_valid", True),
                          radio=event.get("radio_ok", True), packets=anchor["packets"]+1,
                          warning=None)
            if tag is not None:
                tag["heard"] = now
        elif kind == "motion":
            tag.update(heard=now, motion=event["motion"])
        elif kind == "position" and self.layout:
            if not all(math.isfinite(event[k]) for k in ("x_m", "y_m", "sigma_xy_m", "speed_m_s")):
                return
            if event["initialized"]:
                tag["trail"].clear()
            tag["trail"].append([event["x_m"], event["y_m"]])
            del tag["trail"][:-60]
            tag.update(fix={**event, "at": now}, reason=None)
        elif kind == "status":
            msg = event["message"]
            if msg.startswith("A1 restarted"):
                self.tags = {i: empty_tag() for i in TAGS}
            elif tag is not None:
                tag["reason"] = msg.split("skipped (")[-1].rstrip(")")
            elif anchor is not None and not msg.startswith(("connected ", "UWB-A")):
                anchor["warning"] = msg

    def close(self):
        pass  # No output file is open.

    def snapshot(self):
        now = self.clock()
        anchors = []
        for i, a in self.anchors.items():
            elapsed = age(now, a["report"])
            synced = (a["phase"] == "connected" and a["sync"] and
                      elapsed is not None and elapsed < 4)
            anchors.append({**a, "id": i, "sync": synced, "age": elapsed})
        quorum = sum(a["sync"] for a in anchors) >= 3
        tags = []
        for i, t in self.tags.items():
            fix = t["fix"]
            elapsed = age(now, fix["at"]) if fix else None
            ttl = 75 if fix and fix["mode"] == "stationary" and t["motion"] != "moving" else 4
            tags.append({**t, "id": i, "age": elapsed, "heard_at": t["heard"], "heard": age(now, t["heard"]),
                         "stale": bool(fix and (elapsed > ttl or not quorum or t["reason"]))})
        return {"mode": self.mode, "layout": self.layout, "anchors": anchors, "tags": tags,
                "pixel_m": PIXEL_M, "scans": self.scans, "error": self.failed or self.scan_error,
                "failed": bool(self.failed)}


class Tracker:
    def __init__(self, path=PC / "geometry.yaml"):
        self.path = path
        self.task = None
        self.lock = asyncio.Lock()
        self.session = Session("stop", receiver.load_geometry(path, list(IDS))[0])

    async def _collect(self, session):
        try:
            if session.mode == "demo":
                from simulation import play
                await play(session)
            else:
                args = SimpleNamespace(anchors=list(IDS), config=self.path, log=None,
                                       live=False, seconds=0)
                await receiver.run(args, output=session, on_link=session.link)
        except Exception as exc:
            session.failed = f"Receiver stopped. {exc}"
            for i in IDS:
                session.link(i, "off")

    async def switch(self, mode):
        if mode not in ("live", "stop", "demo"):
            raise ValueError("Unknown receiver mode")
        async with self.lock:
            if self.task:
                self.task.cancel()
                await asyncio.gather(self.task, return_exceptions=True)
                self.task = None
            geometry = receiver.load_geometry(self.path, list(IDS))[0] if mode != "demo" else None
            self.session = Session(mode, geometry)
            if mode != "stop":
                self.task = asyncio.create_task(self._collect(self.session))
                await asyncio.sleep(0)

    async def configure(self, form):
        async with self.lock:
            if self.session.mode == "demo":
                raise ValueError("Switch to Live to change real measurements.")
            geometry = save_config(self.path, form)
            # GeometryWatch will reset the filters within one second. Suppress
            # any pending old-frame fixes until it confirms the new frame.
            self.session.set_geometry(geometry if self.session.mode == "stop" else None)
