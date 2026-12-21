"""Build a fully offline wired review page for the three enclosure variants.

Run: python source/viewer.py
Intermediate output in work/Model-source.html
The HTML embeds Three.js and the scene meshes for offline use.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import struct
from pathlib import Path


HERE = Path(__file__).resolve().parent
VARIANTS = ["Tag-300", "Anchor-800", "Anchor-2200"]
PARTS = ["Base", "Deck", "Lid", "Battery", "Switch", "Charger", "UWB", "Antenna", "Metal", "Details", "Ports", "Stem", "Bolts", "Nuts", "Plugs", "Clamps", "W1", "W2", "W3", "W4", "W5"]
WIRE_IDS = {f"W{i}" for i in range(1, 6)}
PRINTED = {"Base", "Deck", "Lid","Keeper"}
LABELS = {
    "Tag-300": ("Tag · 300 mAh", "Micro-Lipo #4410"),
    "Anchor-800": ("Anchor · 800 mAh", "bq25185 #6091"),
    "Anchor-2200": ("Anchor · 2200 mAh", "V1008"),
}


def stl_vertices(path: Path) -> bytes:
    data = path.read_bytes()
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if count and 84 + count * 50 <= len(data):
            out = bytearray(count * 36)
            for i in range(count):
                out[i * 36:(i + 1) * 36] = data[84 + i * 50 + 12:84 + i * 50 + 48]
            return bytes(out)
    # ASCII STL fallback. Each facet contains exactly three vertex records.
    matches = re.findall(rb"\bvertex\s+([-+\deE.]+)\s+([-+\deE.]+)\s+([-+\deE.]+)", data, re.I)
    if not matches or len(matches) % 3:
        raise ValueError(f"Invalid or empty STL: {path}")
    return b"".join(struct.pack("<fff", *(float(v) for v in row)) for row in matches)


def bounds(vertices: bytes) -> list[float]:
    vals = struct.iter_unpack("<fff", vertices)
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    for row in vals:
        for i, value in enumerate(row):
            lo[i] = min(lo[i], value)
            hi[i] = max(hi[i], value)
    return [*lo, *hi]


def read_wiring(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Missing wiring layout: {path}")
    layout = json.loads(path.read_text(encoding="utf-8"))
    filaments = layout.get("filaments")
    if not isinstance(filaments, dict) or set(filaments) != PRINTED:
        raise ValueError(f"{path}: filaments must specify Base, Deck and Lid")
    for part, filament in filaments.items():
        if (not isinstance(filament, dict)
                or not isinstance(filament.get("name"), str)
                or not filament["name"].strip()
                or not isinstance(filament.get("hex"), str)
                or not re.fullmatch(r"#[0-9a-fA-F]{6}", filament["hex"])):
            raise ValueError(f"{path}: {part} filament needs a name and six-digit hex color")
    od = layout.get("wire_od_mm")
    if not isinstance(od, (int, float)) or isinstance(od, bool) or od <= 0:
        raise ValueError(f"{path}: wire_od_mm must be positive")
    battery_od = layout.get("battery_od_mm", od)
    if not isinstance(battery_od, (int, float)) or isinstance(battery_od, bool) or battery_od <= 0:
        raise ValueError(f"{path}: battery_od_mm must be positive")
    if abs(battery_od - od) > 1e-6:
        raise ValueError(f"{path}: battery_od_mm must match wire_od_mm for the all-26-AWG design")
    wires = layout.get("wires")
    if not isinstance(wires, list) or {w.get("id") for w in wires if isinstance(w, dict)} != WIRE_IDS or len(wires) != 5:
        raise ValueError(f"{path}: wires must contain W1–W5 exactly once")
    for w in wires:
        if not all(isinstance(w.get(k), str) and w[k].strip() for k in ("from", "to", "notes")):
            raise ValueError(f"{path}: {w['id']} needs from, to and notes")
        for k in ("length_mm", "cut_mm"):
            v = w.get(k)
            if v is None and k == "cut_mm":
                continue
            if not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0:
                raise ValueError(f"{path}: {w['id']} {k} must be positive (or null for factory leads)")
        segments = w.get("segments")
        if segments is not None:
            if not isinstance(segments, list) or not segments:
                raise ValueError(f"{path}: {w['id']} segments must be a nonempty list")
            for segment in segments:
                if not isinstance(segment, dict) or not isinstance(segment.get("length_mm"), (int, float)) or segment["length_mm"] <= 0:
                    raise ValueError(f"{path}: {w['id']} segment needs a positive length_mm")
                cut = segment.get("cut_mm")
                if cut is not None and (not isinstance(cut, (int, float)) or cut <= 0):
                    raise ValueError(f"{path}: {w['id']} segment cut_mm must be positive or null")
            if abs(sum(s["length_mm"] for s in segments) - w["length_mm"]) > 0.11:
                raise ValueError(f"{path}: {w['id']} segment lengths do not add up to length_mm")
    retainers = layout.get("retainers", [])
    if not isinstance(retainers, list):
        raise ValueError(f"{path}: retainers must be a list")
    for r in retainers:
        if not isinstance(r, dict):
            raise ValueError(f"{path}: each retainer must be an object")
        if r.get("kind") not in ("base", "deck") or r.get("wire") not in ("W1/W2", "W3", "W4", "W5") or "root" not in r:
            continue
        if r["root"] not in (-1, 1) or isinstance(r["root"], bool):
            raise ValueError(f"{path}: hook root must be -1 or 1")
        if any(not isinstance(r.get(k), (int, float)) or isinstance(r.get(k), bool) for k in ("x", "v", "angle", "length", "z")):
            raise ValueError(f"{path}: hook needs numeric position, angle, length and z")
    return {"wire_od_mm": od, "battery_od_mm": battery_od, "wires": wires, "retainers": retainers, "filaments": filaments, "preview_only": bool(layout.get("preview_only", False))}


def build(scene: Path, output: Path, layout_dir: Path | None = None) -> None:
    three_path = HERE / "viewer-three.min.js"
    if not three_path.is_file():
        raise FileNotFoundError(f"Missing vendored Three.js: {three_path}")
    models = {}
    for variant in VARIANTS:
        meshes = []
        for part in PARTS:
            path = scene / variant / f"{part}.stl"
            if not path.is_file():
                continue
            raw = stl_vertices(path)
            meshes.append({"name": part, "data": base64.b64encode(raw).decode("ascii"), "bounds": bounds(raw), "triangles": len(raw) // 36})
        if not meshes:
            raise FileNotFoundError(f"No STL files found for {variant} in {scene / variant}")
        by_name = {mesh["name"]: mesh for mesh in meshes}
        base = by_name.get("Base")
        lid = by_name.get("Lid")
        if not base or not lid or not by_name.get("Bolts") or not by_name.get("Nuts"):
            raise FileNotFoundError(f"{variant} requires Base.stl, Lid.stl, Bolts.stl and Nuts.stl")
        bb = base["bounds"]
        lb = lid["bounds"]
        size = [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(lb[5] - bb[2], 1)]
        wiring = read_wiring((layout_dir or scene) / variant / "layout.json" if layout_dir is None else layout_dir / f"{variant}.json")
        models[variant] = {"meshes": meshes, "size": size, "baseBounds": bb, "lidBounds": lb, "boltBounds": by_name["Bolts"]["bounds"], "nutBounds": by_name["Nuts"]["bounds"], "label": LABELS[variant][0], "charger": LABELS[variant][1], **wiring}
    three_js = three_path.read_text(encoding="utf-8")
    page = PAGE.replace("/*__THREE__*/", three_js).replace("/*__MODELS__*/", json.dumps(models, separators=(",", ":")))
    license_info = (HERE / "viewer-three.LICENSE.txt").read_text(encoding="utf-8")
    page = page.replace("<head>", "<head>\n<!-- " + license_info + " -->")
    docs = {v: {"cad": HERE.parent / "CAD" / f"{v}-Wired.step", "print": HERE.parent / "Print" / v / f"{v}.3mf"} for v in VARIANTS}
    docs["csv"] = HERE.parent / "Wire-lengths.csv"
    links = {k: {kind: Path(os.path.relpath(path, output.parent)).as_posix() for kind, path in group.items() if path.is_file()} if isinstance(group, dict) else Path(os.path.relpath(group, output.parent)).as_posix() if group.is_file() else None for k, group in docs.items()}
    page = page.replace("/*__FILES__*/", json.dumps(links, separators=(",", ":")))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    print(f"Built {output} ({output.stat().st_size / 1024 / 1024:.1f} MiB)")
    for variant, model in models.items():
        present = sum(m["name"] in WIRE_IDS for m in model["meshes"])
        print(f"  {variant}: {len(model['meshes'])} meshes, {present}/5 wire meshes, {model['size'][0]} × {model['size'][1]} × {model['size'][2]} mm")


PAGE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>UWB Wired Enclosure Review · M3 R11</title>
<style>
  :root { color-scheme: light; --ink:#17242b; --muted:#6e7a7f; --line:#dce4e4; --paper:#f6f8f7; --teal:#087c79; --teal-soft:#e4f3f0; }
  *{box-sizing:border-box} html,body{height:100%;margin:0} body{font:14px/1.45 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--paper)}
  button{font:inherit;cursor:pointer} button:focus-visible{outline:3px solid #51b8b2;outline-offset:2px}
  .app{display:grid;grid-template-columns:280px minmax(0,1fr) 300px;height:100%;min-height:620px}
  aside{background:#fff;border-right:1px solid var(--line);display:flex;flex-direction:column;min-height:0;z-index:2}
  .brand{padding:29px 25px 25px;border-bottom:1px solid var(--line)} .eyebrow{font-size:11px;letter-spacing:.19em;text-transform:uppercase;font-weight:750;color:var(--teal)}
  h1{font-size:25px;letter-spacing:-.055em;line-height:1.12;margin:10px 0 8px;font-weight:690} .sub{color:var(--muted);font-size:12px;margin:0}
  .side-body{padding:25px;overflow:auto;flex:1} .section{margin-bottom:28px}.section-title{font-size:11px;letter-spacing:.13em;text-transform:uppercase;color:#76868a;font-weight:740;margin:0 0 11px}
  .stack{display:grid;gap:7px}.choice{width:100%;text-align:left;background:#fff;color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:11px 12px;display:flex;align-items:center;justify-content:space-between;transition:.18s}
  .choice:hover,.mode:hover{border-color:#87bcb7;background:#f9fdfc}.choice.active,.mode.active{border-color:var(--teal);background:var(--teal-soft);color:#075f5b}.choice .name{font-weight:650}.choice .kind{font-size:11px;color:#70848a}
  .mode-grid{display:grid;grid-template-columns:1fr 1fr;gap:7px}.mode{border:1px solid var(--line);border-radius:9px;background:#fff;color:var(--ink);padding:10px 7px;font-size:12px;font-weight:610}
  .spec{border-top:1px solid var(--line);padding-top:18px}.spec-row{display:flex;justify-content:space-between;gap:10px;padding:6px 0;font-size:12px}.spec-row span:first-child{color:var(--muted)}.spec-row strong{font-weight:660;text-align:right}
  .case-hardware{margin:5px 0;padding:6px 10px 9px;background:#f0f8f7;border-radius:8px}
  .case-hardware .spec-row{flex-wrap:wrap;gap:2px 8px}.case-hardware strong{color:var(--teal);white-space:nowrap}
  .case-hardware p{margin:1px 0 0;font-size:11px;line-height:1.45;color:#3e595c}
  @media(max-width:900px){.side-body .spec{display:block;grid-column:1/-1;padding:0;border:0}.spec>:not(.case-hardware){display:none}.case-hardware{margin:0 0 10px}.case-hardware .spec-row{padding:3px 0}}
  .note{font-size:11px;color:#7a8789;line-height:1.5;margin:14px 0 0}.aside-foot{border-top:1px solid var(--line);padding:14px 25px;color:#879395;font-size:10px;letter-spacing:.02em}
  main{min-width:0;display:flex;flex-direction:column;padding:24px 28px 22px;gap:16px;min-height:0}
  .top{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}.top h2{font-size:20px;letter-spacing:-.035em;margin:0 0 3px;font-weight:670}.top p{font-size:12px;color:var(--muted);margin:0}.top-right{display:flex;gap:7px;flex-wrap:wrap;justify-content:flex-end}
  .pill{border:1px solid var(--line);background:#fff;border-radius:100px;padding:7px 11px;font-size:11px;color:#506267;white-space:nowrap}.pill b{color:var(--teal)}
  .viewport{position:relative;flex:1;min-height:360px;background:radial-gradient(ellipse at 48% 35%,#e5ebed 0%,#d4dee2 65%,#c6d3d8 100%);border:1px solid #c1cfd4;border-radius:17px;overflow:hidden;box-shadow:0 10px 28px rgba(26,59,63,.08)}
  canvas{display:block;width:100%;height:100%;touch-action:none}.viewport:after{content:"";pointer-events:none;position:absolute;inset:0;border:1px solid rgba(255,255,255,.8);border-radius:17px}
  .view-badge{position:absolute;top:18px;left:19px;display:flex;align-items:center;gap:8px;background:rgba(255,255,255,.85);border:1px solid #e5ecea;border-radius:8px;padding:7px 9px;color:#536d70;font-size:11px;font-weight:650;backdrop-filter:blur(5px)}.dot{width:7px;height:7px;background:#1aa59e;border-radius:50%}
  .tools{position:absolute;right:17px;top:17px;display:flex;gap:6px}.tool{border:1px solid #d5e1df;background:rgba(255,255,255,.88);border-radius:8px;height:34px;min-width:34px;padding:0 9px;font-size:17px;color:#365257}.tool:hover{background:#fff;border-color:#74b1aa}.tool.reset{font-size:11px;font-weight:680;padding:0 12px}
  .axis-label{position:absolute;bottom:19px;left:21px;font-size:10px;color:#829295;letter-spacing:.11em;text-transform:uppercase}.hint{position:absolute;bottom:18px;right:19px;background:rgba(255,255,255,.78);padding:7px 10px;border-radius:7px;color:#688083;font-size:11px}
  .bottom{display:flex;justify-content:space-between;gap:15px;align-items:start}.legend{display:flex;gap:13px;flex-wrap:wrap}.legend-item{font-size:11px;color:#465b60;display:flex;align-items:center;gap:7px;font-weight:600}.swatch{width:13px;height:13px;border:1px solid #93a3a8;border-radius:3px;flex:none}.caption{font-size:11px;color:#53676a;text-align:right;max-width:300px}
  @media(max-width:900px){.app{display:flex;flex-direction:column;height:auto;min-height:100vh}aside{display:block;border-right:0;border-bottom:1px solid var(--line)}.brand{padding:16px 18px 12px}.brand h1{font-size:20px;margin:4px 0}.side-body{padding:13px 18px;display:grid;grid-template-columns:1fr 1fr;gap:14px}.section{margin:0}.spec,.aside-foot{display:none}.stack{gap:5px}.choice{padding:8px}.mode{padding:7px 5px}main{padding:16px 18px;flex:1}.viewport{flex:none;height:55vh;min-height:400px}.bottom{flex-direction:column}.caption{text-align:left}.top-right{display:flex}}
  @media(max-width:530px){.side-body{display:block}.section{margin-bottom:12px}.stack{grid-template-columns:repeat(3,1fr)}.choice{min-height:47px;font-size:11px;line-height:1.15}.choice .kind{display:none}.mode-grid{grid-template-columns:repeat(3,1fr)}.viewport{height:52vh;min-height:340px}.view-badge{top:12px;left:12px}.tools{top:12px;right:12px}.axis-label{display:none}.hint{font-size:10px}.top h2{font-size:18px}}
.caption a{color:#056b67;font-weight:600}.top-right a{display:inline-block;cursor:pointer;text-decoration:none;border-radius:8px;background:white;color:#29434a;border:1px solid #d4e1df;padding:10px 13px;font-size:12px;font-weight:630}
.top-right a[hidden]{display:none}.top-right a:hover{border-color:var(--teal);color:var(--teal)}#plate{background:#006e69;color:white;border-color:#006e69}#plate:hover{background:#00534f}
.note,.caption,.aside-foot,.choice .kind,.sub,.section-title,.spec-row span:first-child,.top p{color:#53676a}
@media(max-width:1000px){.top-right a{font-size:11px;padding:9px 8px}}
@media(max-width:800px){.top{display:block}.top-right{display:flex;justify-content:flex-start;margin-top:8px}.top-right a{padding:8px 7px;font-size:11px}.top p{font-size:11px}.sub{font-size:11px}.brand h1 br{display:none}.brand h1{font-size:18px}.app{min-width:0}.section-title{font-size:10px}.axis-label{display:none}}
@media(min-width:801px) {
 .brand{padding:18px 23px}.side-body{padding:18px 23px}.section{margin-bottom:17px}
 .section-title{margin-bottom:8px}.mode:last-child{grid-column:1/-1}
 .spec{padding-top:13px}.spec-row{padding:4px 0}.choice,.mode{padding:8px 10px}
 .note{margin-top:9px}.aside-foot{padding:10px 23px}
}
.wire-panel{background:#fff;border-left:1px solid var(--line);padding:23px 18px;overflow:auto}.wire-panel h2{font-size:18px;margin:3px 0 3px;letter-spacing:-.04em}.wire-panel .intro{font-size:11px;color:var(--muted);margin:0 0 17px}.wire-list{display:grid;gap:7px}.wire{border:1px solid var(--line);background:#fff;border-radius:10px;padding:10px 11px;text-align:left;width:100%;color:var(--ink)}.wire:hover{border-color:#76aaa7}.wire.active{border:2px solid var(--teal);background:#f0f9f7;padding:9px 10px}.wire-top{display:flex;align-items:center;justify-content:space-between;gap:7px}.wire-id{font-weight:800}.wire-length{font-size:12px;font-weight:720}.wire-route{display:block;color:#567076;font-size:11px;margin-top:4px;line-height:1.35}.wire-cut{display:block;color:#6b7b7e;font-size:10px;margin-top:4px}.wire-swatch{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}.wire-detail{border-top:1px solid var(--line);margin-top:16px;padding-top:13px}.wire-detail h3{font-size:12px;margin:0 0 8px}.terminal{display:grid;grid-template-columns:47px 1fr;gap:6px;margin:6px 0;font-size:11px}.terminal span{color:var(--muted)}.terminal strong{font-weight:650}.wire-detail p{font-size:11px;color:#53676a;line-height:1.5}.toggle-grid{display:flex;gap:6px;flex-wrap:wrap}.toggle{border:1px solid var(--line);border-radius:7px;background:#fff;padding:6px 9px;font-size:11px}.toggle[aria-pressed=true]{background:#e4f3f0;border-color:var(--teal);color:#075f5b}.availability{font-size:10px;color:#a36625;margin:8px 0 0}.top-right a:not([href]){display:none}.top-right a{white-space:nowrap}@media(max-width:900px){.wire-panel{border-left:0;border-top:1px solid var(--line);padding:17px 18px}.wire-list{grid-template-columns:repeat(5,minmax(0,1fr))}}@media(max-width:600px){.wire-list{grid-template-columns:repeat(2,minmax(0,1fr))}.wire-panel{padding:15px 18px}.viewport{min-height:360px}.top-right{flex-wrap:wrap}}
.hook-controls{display:none;align-items:center;gap:7px;flex-wrap:wrap}.hook-controls.active{display:flex}.hook-controls .toggle:disabled{opacity:.42;cursor:default}.hook-label{font-size:11px;color:#53676a;font-weight:650}.hook-note{font-size:11px;color:#53676a;line-height:1.45;margin:8px 0 0}.hook-note[hidden]{display:none}
</style>
</head>
<body><div class="app">
  <aside><div class="brand"><div class="eyebrow">M3 edition / Revision R11</div><h1>Wired enclosure <br>review</h1><p class="sub">Three enclosure variants · routed harness · 32 alternating C-hooks with soft bevels</p></div>
<div class="side-body"><section class="section"><h3 class="section-title">01 / Variant</h3><div class="stack" id="variants"></div></section>
<section class="section"><h3 class="section-title">02 / View</h3><div class="mode-grid" id="modes"></div></section>
<section class="spec"><h3 class="section-title">Design notes · M3 R11</h3><div class="spec-row"><span>Envelope</span><strong id="size">—</strong></div><div class="spec-row"><span>Quantity</span><strong>2 copies</strong></div><div class="case-hardware"><div class="spec-row"><span>4 screws per case</span><strong>M3 × 20 mm</strong></div><p>Use hex socket head cap screws and 4 plain M3 hex nuts. Insert screws through the lid. No washers.</p></div><div class="spec-row"><span>Charger</span><strong id="charger">—</strong></div><div class="spec-row"><span>Nominal jacket OD</span><strong id="wireOD">—</strong></div><p class="note" id="finishNote"></p><p class="note">26 AWG throughout. Use red for W1, W3 and W4, black for W2 and W5. Keep the factory leads intact. Dry-fit before trimming.</p></section></div>
<div class="aside-foot">OFFLINE 3D REVIEW · DRAG TO ORBIT</div></aside>
<main><div class="top"><div><h2 id="title">—</h2><p id="subtitle">Wiring view</p></div><div class="top-right"><a id="cad">Wired STEP</a><a id="plate">Print 3MF</a><a id="csv">Wire CSV</a><a href="Wire-guide.pdf" target="_blank" rel="noopener">Cut guide</a></div></div>
<div class="viewport" id="viewport"><div class="view-badge"><i class="dot"></i><span id="badge">ASSEMBLED</span></div><div class="tools"><button class="tool" id="zoomIn" aria-label="Zoom in" title="Zoom in">+</button><button class="tool" id="zoomOut" aria-label="Zoom out" title="Zoom out">−</button><button class="tool reset" id="reset">Reset view</button></div><div class="axis-label">X → right &nbsp; · &nbsp; +Y → antenna &nbsp; · &nbsp; Z ↑</div><div class="hint">Drag to orbit · Scroll to zoom</div></div>
<div class="bottom"><div class="legend" id="legend"></div><div class="caption"><a href="Filament-plan.png" target="_blank">Filament plan</a> &nbsp;·&nbsp; <a href="Print/By-color/" target="_blank">Single-color plates</a> &nbsp;·&nbsp; Right drag to pan</div></div></main>
<section class="wire-panel" aria-label="Wire routing"><div class="eyebrow">Harness / 05 routes</div><h2>Wire schedule</h2><p class="intro">Select a route to reveal its terminals and length.</p><div class="toggle-grid"><button id="wiresToggle" class="toggle" aria-pressed="true">Wires visible</button><div id="hookControls" class="hook-controls"><button id="hookPrev" class="toggle">Previous pair</button><span id="hookLabel" class="hook-label"></span><button id="hookNext" class="toggle">Next pair</button></div></div><p id="hookNote" class="hook-note" hidden></p><div class="wire-list" id="wires"></div><div class="wire-detail" id="wireDetail"></div></section></div>
<script>/*__THREE__*/</script>
<script>
const MODELS=/*__MODELS__*/;
const FILES=/*__FILES__*/;
function setFile(id,path) { const el=document.getElementById(id);el.removeAttribute('href');el.removeAttribute('download');if(path){el.href=path;el.title=path;el.download=path.split('/').pop()} }
const COLORS={Battery:0xf1d984,Switch:0x28353c,Charger:0x2775af,UWB:0xf6f7f3,Antenna:0xd5a33e,Metal:0xaebbc0,Details:0x39454c,Ports:0x68767c,Stem:0x303940,Bolts:0x3a444b,Nuts:0xa8b7bf,Plugs:0x547d85,Clamps:0x86b9ad,W1:0xd8574e,W2:0x38434b,W3:0xc8453e,W4:0xea6154,W5:0x26343b};
function partColor(name){return MODELS[variant].filaments[name]?.hex||COLORS[name]||0x718e94}
const WIRE_IDS=['W1','W2','W3','W4','W5'];const MODES={wiring:'All wiring',base:'Base · W1–3',hooksW12:'W1/W2 C-hooks',hooksW3:'W3 C-hooks',deck:'Deck · W4–5',hooksW4:'W4 C-hooks',hooksW5:'W5 C-hooks',assembled:'Full model',underside:'Underside',lid:'Lid off',exploded:'Exploded'};
const HOOK_VIEWS={hooksW12:{part:'Base',wire:'W1/W2',wires:['W1','W2']},hooksW3:{part:'Base',wire:'W3',wires:['W3']},hooksW4:{part:'Deck',wire:'W4',wires:['W4']},hooksW5:{part:'Deck',wire:'W5',wires:['W5']}};
const variantOrder=['Tag-300','Anchor-800','Anchor-2200'];let variant=variantOrder[0],mode='exploded',selected=null,wiresVisible=true,hookPreviousWires=true,hookPair=0,root=new THREE.Group(),baseRadius=100,fitRadius=100,radius=100,az=-Math.PI/4,el=.58,target=new THREE.Vector3(),pan=new THREE.Vector3();
const viewport=document.getElementById('viewport');const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'});renderer.localClippingEnabled=true;renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.25;viewport.prepend(renderer.domElement);
const scene=new THREE.Scene();scene.add(root);scene.add(new THREE.HemisphereLight(0xffffff,0xc5d4d5,2.1));const key=new THREE.DirectionalLight(0xffffff,2.6);key.position.set(100,-120,180);scene.add(key);const fill=new THREE.DirectionalLight(0xc4e4e9,1.3);fill.position.set(-110,100,100);scene.add(fill);
const camera=new THREE.PerspectiveCamera(35,1,.1,10000);camera.up.set(0,0,1);
function decodeMesh(item){const binary=atob(item.data),bytes=new Uint8Array(binary.length);for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);const count=bytes.length/4;const view=new DataView(bytes.buffer);const vertices=new Float32Array(count);for(let i=0;i<count;i++)vertices[i]=view.getFloat32(i*4,true);const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(vertices,3));geo.computeVertexNormals();const color=item.name==='Charger'&&variant!=='Tag-300'?0x22292c:partColor(item.name);const hardware=['Bolts','Nuts'].includes(item.name);const wire=WIRE_IDS.includes(item.name);const mat=new THREE.MeshStandardMaterial({color,metalness:hardware?.78:['Battery','Metal','Antenna'].includes(item.name)?.28:.04,roughness:hardware?.36:wire?.54:['Battery','Metal','Antenna'].includes(item.name)?.64:.84,side:THREE.DoubleSide,flatShading:!wire,emissive:wire?color:0x000000,emissiveIntensity:wire?.14:0});const mesh=new THREE.Mesh(geo,mat);mesh.name=item.name;return mesh}
function hookView(){return HOOK_VIEWS[mode]||null}
function hookPairs(view){const hooks=(MODELS[variant].retainers||[]).filter(r=>r.kind===view.part.toLowerCase()&&r.wire===view.wire&&(r.root===1||r.root===-1));const pairs=[];for(let i=0;i+1<hooks.length;i+=2)if(hooks[i].root===-hooks[i+1].root)pairs.push(hooks.slice(i,i+2));return pairs}
function hookWindow(pair,view){const xs=pair.map(r=>r.x),ys=pair.map(r=>-r.v),zs=pair.map(r=>r.z),height=Math.max(...pair.map(r=>Number(r.height_mm)||0));const rim=Math.max(5,Math.max(...pair.map(h=>h.width/2))+.30),tight=variant==='Tag-300'&&view.wire==='W3',mx=tight?3.2:pair[0].angle===90?rim:5,my=tight?3.2:pair[0].angle===0?rim:5,x0=Math.min(...xs)-mx,x1=Math.max(...xs)+mx,y0=Math.min(...ys)-my,y1=Math.max(...ys)+my,z0=view.part==='Base'?2.1:Math.min(...zs)-4,z1=Math.max(...zs)+Math.max(5,height+3);return {center:new THREE.Vector3((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),size:new THREE.Vector3(x1-x0,y1-y0,z1-z0),planes:[new THREE.Plane(new THREE.Vector3(1,0,0),-x0),new THREE.Plane(new THREE.Vector3(-1,0,0),x1),new THREE.Plane(new THREE.Vector3(0,1,0),-y0),new THREE.Plane(new THREE.Vector3(0,-1,0),y1),new THREE.Plane(new THREE.Vector3(0,0,1),-z0),new THREE.Plane(new THREE.Vector3(0,0,-1),z1)]}}
function updateVariant(){const model=MODELS[variant];setFile('cad',FILES[variant]?.cad);setFile('plate',FILES[variant]?.print);setFile('csv',FILES.csv);while(root.children.length){const o=root.children[0];root.remove(o);o.geometry.dispose();o.material.dispose()}model.meshes.forEach(m=>root.add(decodeMesh(m)));selected=null;hookPair=0;document.getElementById('title').textContent=model.label;document.getElementById('size').textContent=model.size.join(' × ')+' mm';document.getElementById('charger').textContent=model.charger;document.getElementById('wireOD').textContent=Number(model.wire_od_mm).toFixed(2)+' mm';document.getElementById('legend').innerHTML=['Base','Deck','Lid'].map(part=>`<div class="legend-item"><i class="swatch" style="background:${model.filaments[part].hex}"></i>${part} · ${safe(model.filaments[part].name)}</div>`).join('');document.getElementById('finishNote').textContent=`Printed parts · ${['Base','Deck','Lid'].map(part=>`${part.toLowerCase()} ${model.filaments[part].name.toLowerCase()}`).join(' · ')}.`;document.querySelector('.wire-panel .intro').textContent=model.preview_only?'TEST ROUTES ONLY · synthetic UI fixture, not fabrication lengths.':'Select a route to reveal its terminals and length.';updateMode()}
function updateMode(){const model=MODELS[variant],h=model.size[2],gap=Math.max(6,h*.18),baseShift=-h*.6,lidShift=h*2.65,view=hookView(),pairs=view?hookPairs(view):[];if(view&&!pairs.length)mode=view.part==='Base'?'base':'deck';hookPair=Math.min(hookPair,Math.max(0,pairs.length-1));const hook=view&&pairs.length?hookWindow(pairs[hookPair],view):null;for(const mesh of root.children){const n=mesh.name,isWire=WIRE_IDS.includes(n);mesh.visible=true;mesh.position.set(0,0,0);mesh.material.opacity=1;mesh.material.transparent=false;mesh.material.depthWrite=true;mesh.material.depthTest=true;mesh.material.clippingPlanes=hook?hook.planes:null;mesh.renderOrder=0;if(mode==='wiring'){if(['Lid','Bolts'].includes(n))mesh.visible=false;if(['Deck','UWB','Antenna','Metal','Details'].includes(n)){mesh.material.opacity=n==='Deck' ? .19 : .28;mesh.material.transparent=true;mesh.material.depthWrite=false}}
if(mode==='base')mesh.visible=['Base','Battery','Switch','Charger','Ports','Stem','Nuts','Plugs','W1','W2','W3'].includes(n);
if(mode==='deck'){mesh.visible=['Deck','W4','W5'].includes(n);}
if(hook){mesh.visible=n===view.part||(view.wires.includes(n)&&wiresVisible);}
if(mode==='lid'&&['Lid','Bolts'].includes(n))mesh.visible=false;
if(mode==='exploded'){if(n==='Base')mesh.position.z=baseShift;else if(n==='Nuts')mesh.position.z=baseShift+model.baseBounds[2]-model.nutBounds[5]-gap;else if(['Battery','Switch','Charger','Ports','Stem','Plugs','W1','W2','W3'].includes(n))mesh.position.z=h*.34;else if(n==='Deck')mesh.position.z=h*.95;else if(['UWB','Antenna','Metal','Details','W4','W5'].includes(n))mesh.position.z=h*1.60;else if(n==='Lid')mesh.position.z=lidShift;else if(n==='Bolts')mesh.position.z=lidShift+model.lidBounds[5]-model.boltBounds[2]+gap}
if(isWire){mesh.visible=mesh.visible&&wiresVisible;mesh.renderOrder=selected===n?6:4;mesh.material.emissiveIntensity=selected===n?.85:.24;if(selected&&selected!==n){mesh.material.opacity=.50;mesh.material.transparent=true;mesh.material.depthWrite=false}if((selected===n||mode==='wiring')&&!hook){mesh.material.depthTest=false;mesh.material.depthWrite=false}if(mode==='wiring')mesh.material.transparent=true}}
const framed=new THREE.Box3();for(const mesh of root.children){if(mesh.visible)framed.expandByObject(mesh)}if(framed.isEmpty())framed.setFromObject(root);target=hook?hook.center:framed.getCenter(new THREE.Vector3());const extent=hook?hook.size:framed.getSize(new THREE.Vector3());baseRadius=Math.max(extent.x,extent.y,extent.z)*(hook&&variant==='Tag-300'&&view.wire==='W3'?2.3:hook?2.0:2.45);fitRadius=baseRadius*Math.max(1,.9/camera.aspect);radius=fitRadius;pan.set(0,0,0);if(hook){az=view.part==='Base'?-0.8-THREE.MathUtils.degToRad(pairs[hookPair][0].angle):-.8;el=view.part==='Base'?.58:1.05}else if(mode==='exploded'){az=-.95;el=.27}else if(mode==='underside'){az=-.9;el=-.9}else{az=-Math.PI/2;el=mode==='wiring'||mode==='base'||mode==='deck'?1.16:.58}document.getElementById('subtitle').textContent='M3 R11 · '+model.size.join(' × ')+' mm · '+model.charger+' · 2 copies';document.getElementById('badge').textContent=(hook?`${view.wire} C-HOOKS · PAIR ${hookPair+1}/${pairs.length}`:MODES[mode]).toUpperCase();const controls=document.getElementById('hookControls'),note=document.getElementById('hookNote');controls.classList.toggle('active',!!hook);note.hidden=!hook;if(hook){document.getElementById('hookLabel').textContent=`Pair ${hookPair+1} of ${pairs.length}`;document.getElementById('hookPrev').disabled=hookPair===0;document.getElementById('hookNext').disabled=hookPair===pairs.length-1;const pair=pairs[hookPair],opening=pair.map(r=>r.root===1?'−v':'+v').join(' / '),flushW3=variant==='Tag-300'&&view.wire==='W3'&&pair.every(r=>r.flush);const dimensions=flushW3?` ${pair[0].length.toFixed(2)} + ${pair[0].gap.toFixed(2)} + ${pair[1].length.toFixed(2)} mm along wire · ${pair[0].wall_mm.toFixed(2)} mm flush uprights · tapered support.`:'';note.textContent=`Actual ${view.part} mesh · soft-beveled entries · opposite openings ${opening}.${dimensions} ${wiresVisible?'Wire shown':'Wire hidden for an unobstructed view of both hooks'}. Drag to orbit.`}renderButtons();renderWires();render()}
function renderButtons(){document.getElementById('variants').innerHTML=variantOrder.map(v=>`<button class="choice ${v===variant?'active':''}" data-variant="${v}" aria-pressed="${v===variant}"><span class="name">${MODELS[v].label}</span><span class="kind">${v.startsWith('Tag')?'TAG':'ANCHOR'}</span></button>`).join('');document.getElementById('modes').innerHTML=Object.entries(MODES).filter(([k])=>!HOOK_VIEWS[k]||hookPairs(HOOK_VIEWS[k]).length).map(([k,v])=>`<button class="mode ${k===mode?'active':''}" data-mode="${k}" aria-pressed="${k===mode}">${v}</button>`).join('')}
function safe(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function cutText(w){if(w.segments?.length>1)return w.segments.map((s,i)=>s.cut_mm==null?'Retain '+(i===0?'battery lead':'segment '+(i+1)):'Cut '+Number(s.cut_mm).toFixed(1)+' mm '+(i===1?'pigtail':'segment '+(i+1))).join(' · ');return w.cut_mm==null?'Retain factory lead':'Cut '+Number(w.cut_mm).toFixed(1)+' mm'}
function segmentRows(w){if(!w.segments||w.segments.length<2)return '';return w.segments.map((s,i)=>`<div class="terminal"><span>${i===0?'LEAD':i===1?'PIGTAIL':'SPAN '+(i+1)}</span><strong>${Number(s.length_mm).toFixed(1)} mm modeled · ${s.cut_mm==null?'retain':Number(s.cut_mm).toFixed(1)+' mm cut'}</strong></div>`).join('')}
function renderWires(){const model=MODELS[variant];document.getElementById('wiresToggle').setAttribute('aria-pressed',wiresVisible);document.getElementById('wiresToggle').textContent=wiresVisible?'Wires visible':'Wires hidden';document.getElementById('wires').innerHTML=model.wires.map(w=>{const hasMesh=root.children.some(m=>m.name===w.id),active=selected===w.id,color='#'+COLORS[w.id].toString(16).padStart(6,'0');return `<button class="wire ${active?'active':''}" data-wire="${w.id}" aria-pressed="${active}"><span class="wire-top"><span class="wire-id"><i class="wire-swatch" style="background:${color}"></i>${w.id}</span><span class="wire-length">${Number(w.length_mm).toFixed(1)} mm</span></span><span class="wire-route">${safe(w.from)} → ${safe(w.to)}</span><span class="wire-cut">${cutText(w)}${hasMesh?'':' · mesh pending'}</span></button>`}).join('');const w=model.wires.find(x=>x.id===selected);document.getElementById('wireDetail').innerHTML=w?`<h3>${w.id} · terminal detail</h3><div class="terminal"><span>FROM</span><strong>${safe(w.from)}</strong></div><div class="terminal"><span>TO</span><strong>${safe(w.to)}</strong></div><div class="terminal"><span>ROUTE</span><strong>${Number(w.length_mm).toFixed(1)} mm modeled total</strong></div>${segmentRows(w)}<div class="terminal"><span>CUT</span><strong>${cutText(w)}</strong></div><p>${safe(w.notes)}</p>${root.children.some(m=>m.name===w.id)?'':'<p class="availability">3D wire mesh pending in this preview.</p>'}`:'<p>Select W1–W5 for the routed length and both terminals.</p>'}
document.getElementById('wires').addEventListener('click',e=>{const b=e.target.closest('[data-wire]');if(!b)return;selected=selected===b.dataset.wire?null:b.dataset.wire;wiresVisible=true;if(hookView()&&selected&&!hookView().wires.includes(selected)||mode==='base'&&['W4','W5'].includes(selected)||mode==='deck'&&['W1','W2','W3'].includes(selected))mode='wiring';updateMode()});
document.getElementById('wiresToggle').addEventListener('click',()=>{wiresVisible=!wiresVisible;if(!wiresVisible)selected=null;updateMode()});
document.getElementById('hookPrev').addEventListener('click',()=>{hookPair=Math.max(0,hookPair-1);updateMode()});document.getElementById('hookNext').addEventListener('click',()=>{hookPair++;updateMode()});
document.getElementById('variants').addEventListener('click',e=>{const b=e.target.closest('[data-variant]');if(b){variant=b.dataset.variant;updateVariant()}});document.getElementById('modes').addEventListener('click',e=>{const b=e.target.closest('[data-mode]');if(b){const wasHook=!!hookView();mode=b.dataset.mode;if(hookView()){if(!wasHook)hookPreviousWires=wiresVisible;hookPair=0;wiresVisible=false;selected=null}else if(wasHook)wiresVisible=hookPreviousWires;updateMode()}});
function render(){const r=Math.max(5,radius);const c=Math.cos(el),s=Math.sin(el);camera.position.set(target.x+pan.x+r*c*Math.cos(az),target.y+pan.y+r*c*Math.sin(az),target.z+pan.z+r*s);camera.lookAt(target.clone().add(pan));renderer.render(scene,camera)}
function resize(){const b=viewport.getBoundingClientRect();renderer.setSize(b.width,b.height);camera.aspect=b.width/b.height;camera.updateProjectionMatrix();const nextFit=baseRadius*Math.max(1,.9/camera.aspect);radius*=nextFit/fitRadius;fitRadius=nextFit;render()}new ResizeObserver(resize).observe(viewport);
let drag=null;renderer.domElement.addEventListener('pointerdown',e=>{renderer.domElement.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,px:e.clientX,py:e.clientY,pan:e.button===2||e.shiftKey,moved:false};});renderer.domElement.addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.x=e.clientX;drag.y=e.clientY;if(Math.abs(e.clientX-drag.px)+Math.abs(e.clientY-drag.py)>5)drag.moved=true;if(drag.pan){const scale=radius*.0017;pan.x-=dx*scale*Math.sin(az)+dy*scale*Math.cos(az)*Math.sin(el);pan.y+=dx*scale*Math.cos(az)-dy*scale*Math.sin(az)*Math.sin(el);pan.z+=dy*scale*Math.cos(el)}else{az-=dx*.008;el=Math.max(-1.25,Math.min(1.25,el+dy*.008))}render()});renderer.domElement.addEventListener('pointerup',e=>{if(drag&&!drag.moved){const rect=renderer.domElement.getBoundingClientRect(),mouse=new THREE.Vector2((e.clientX-rect.left)/rect.width*2-1,-(e.clientY-rect.top)/rect.height*2+1),ray=new THREE.Raycaster();ray.setFromCamera(mouse,camera);const hit=ray.intersectObjects(root.children.filter(m=>m.visible&&WIRE_IDS.includes(m.name)),false)[0];if(hit){selected=hit.object.name;updateMode()}}drag=null});renderer.domElement.addEventListener('pointercancel',()=>drag=null);renderer.domElement.addEventListener('contextmenu',e=>e.preventDefault());renderer.domElement.addEventListener('wheel',e=>{e.preventDefault();radius=Math.max(fitRadius*.25,Math.min(fitRadius*5,radius*Math.exp(e.deltaY*.001)));render()},{passive:false});
document.getElementById('zoomIn').onclick=()=>{radius=Math.max(fitRadius*.25,radius*.8);render()};document.getElementById('zoomOut').onclick=()=>{radius=Math.min(fitRadius*5,radius*1.25);render()};document.getElementById('reset').onclick=updateMode;
updateVariant();resize();
</script></body></html>'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, default=HERE / "scene")
    parser.add_argument("--layout-dir", type=Path, help="Optional directory containing <variant>.json wiring layouts for previews")
    parser.add_argument("--output", type=Path, default=HERE.parent / "work" / "Model-source.html")
    args = parser.parse_args()
    build(args.scene, args.output, args.layout_dir)






