"""Prepare an R5 quotation export from the current, complete KiCad source.

Run through export.ps1 only after the R5 source, parts review and aliases are
confirmed. This script never writes to the design source or the R4 RFQ.
"""
import collections
import csv
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys

import pcbnew

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
SOURCE = ROOT.parents[1] / "UWB-Tag-R5"
R4 = ROOT.parents[1] / "UWB-Tag-R4"
KICAD_CLI = pathlib.Path.home() / "AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe"
REQUIRED = ["Tag.kicad_pro", "Tag.kicad_pcb", "Tag.kicad_sch", "fp-lib-table", "sym-lib-table", "Wearable.kicad_sym", "Wearable.pretty/Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm_SolidPad.kicad_mod"]
HEADERS = ["Designators", "Quantity per PCB", "Value", "Package / footprint", "Manufacturer", "Manufacturer part number", "DNP", "Notes"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(message):
    raise SystemExit(message)


def cli(*args):
    result = subprocess.run([str(KICAD_CLI), *map(str, args)], cwd=WORK / "KiCad", text=True, capture_output=True)
    if result.returncode:
        fail(f"KiCad failed ({result.returncode}): {' '.join(map(str,args))}\n{result.stdout}\n{result.stderr}")
    return result.stdout + result.stderr


def read_parts(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    fields = {"Ref", "Value", "Part or specification", "Footprint", "X mm", "Y mm", "Side"}
    if not rows or not fields.issubset(rows[0]):
        fail(f"Missing or incomplete parts review: {path}")
    refs = [r["Ref"] for r in rows]
    if len(set(refs)) != len(refs):
        fail(f"Duplicate references in {path}")
    return {r["Ref"]: r for r in rows}


def netmap(board):
    return {f.GetReference(): {p.GetNumber(): p.GetNetname() for p in f.Pads() if p.GetNumber()} for f in board.GetFootprints()}


def source_files():
    k = SOURCE / "KiCad"
    missing = [str(k / name) for name in REQUIRED if not (k / name).is_file()]
    parts = SOURCE / "review/PCB-parts.csv"
    if not parts.is_file():
        missing.append(str(parts))
    if missing:
        fail("R5 source is not ready; final export withheld. Missing:\n" + "\n".join(missing))
    return k, parts


def check_board(board, rows):
    footprints = {f.GetReference(): f for f in board.GetFootprints()}
    if set(footprints) != set(rows):
        fail(f"PCB and parts-review references differ: PCB-only {sorted(set(footprints)-set(rows))}; review-only {sorted(set(rows)-set(footprints))}")
    excluded, fitted, pad_drills = [], [], []
    for ref, row in rows.items():
        fp = footprints[ref]
        if fp.GetValue() != row["Value"] or fp.GetFPIDAsString() != row["Footprint"]:
            fail(f"Value or footprint mismatch at {ref}: PCB {fp.GetValue()} / {fp.GetFPIDAsString()}; review {row['Value']} / {row['Footprint']}")
        xy = fp.GetPosition()
        if abs(pcbnew.ToMM(xy.x) - float(row["X mm"]) - 100) > .001 or abs(pcbnew.ToMM(xy.y) - float(row["Y mm"]) - 70) > .001:
            fail(f"Placement discrepancy at {ref}; confirm R5 review coordinates and origin")
        if ("B" if fp.IsFlipped() else "F") != row["Side"]:
            fail(f"Side discrepancy at {ref}")
        if fp.IsDNP():
            fail(f"DNP footprint {ref}; quote variant requires explicit review")
        for pad in fp.Pads():
            if pad.GetDrillSize().x or pad.GetDrillSize().y:
                pad_drills.append([ref, pad.GetNumber(), pcbnew.ToMM(pad.GetDrillSize().x)])
        if ref in {"J1", "J2", "J3", "J4", "J5"}:
            if not any(x in row["Footprint"] for x in ("WirePair", "Pogo5")):
                fail(f"{ref} is no longer known bare PCB lands; review assembly classification")
            excluded.append(ref)
        elif ref.startswith("J"):
            fail(f"New connector reference {ref}; review assembly classification")
        else:
            fitted.append(ref)
    if pad_drills:
        fail(f"Through-hole pad drills found, including possible U2 thermal holes: {pad_drills}")
    vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    if not vias:
        fail("No vias detected; confirm R5 board geometry")
    in_pad = []
    for via in vias:
        for ref, fp in footprints.items():
            for pad in fp.Pads():
                if pad.HitTest(via.GetPosition()):
                    in_pad.append([ref, pad.GetNumber(), round(pcbnew.ToMM(via.GetPosition().x), 4), round(pcbnew.ToMM(via.GetPosition().y), 4)])
    if in_pad:
        fail(f"Via centers inside pads; no via in pad is allowed: {in_pad}")
    if "U1" not in fitted or "U2" not in fitted:
        fail("U1/U2 component classification changed; review required")
    return footprints, excluded, fitted, vias


def part_info(ref, spec):
    if ref == "U1":
        return "Qorvo", spec, "Irregular module with more than 10 pins; count one in PCBWay BGA/QFP quote field."
    if ref.startswith("U"):
        return ("STMicroelectronics" if ref in {"U4", "U5"} else "Texas Instruments"), spec, ""
    if ref.startswith("D"):
        return "Lite-On", spec, "Confirm LED polarity on assembly drawing."
    if ref == "SW1":
        return "Omron", spec, ""
    if ref in {"C2", "C5", "C6"}:
        return "TDK", spec.split()[0], ""
    if ref == "R1":
        return "Vishay", spec.split()[0], ""
    return "TBD", "TBD - supplier proposal", "Exact manufacturer and MPN require customer approval before purchase or build."


def main():
    source_k, parts_path = source_files()
    if not KICAD_CLI.is_file():
        fail(f"KiCad CLI missing: {KICAD_CLI}")
    rows = read_parts(parts_path)
    source_board = pcbnew.LoadBoard(str(source_k / "Tag.kicad_pcb"))
    fps, excluded, fitted, vias = check_board(source_board, rows)
    old_rows = read_parts(R4 / "review/PCB-parts.csv")
    old_board = pcbnew.LoadBoard(str(R4 / "KiCad/Tag.kicad_pcb"))
    u2 = fps["U2"]
    ep = [p for p in u2.Pads() if p.GetNumber() == "9"]
    if len(ep) != 1 or sorted((round(pcbnew.ToMM(ep[0].GetSize().x), 2), round(pcbnew.ToMM(ep[0].GetSize().y), 2))) != [0.9, 1.6]:
        fail("U2 must have one solid 0.90 x 1.60 mm exposed pad")
    paste = lambda fp: sorted((round(pcbnew.ToMM(p.GetSize().x), 3), round(pcbnew.ToMM(p.GetSize().y), 3)) for p in fp.Pads() if not p.GetNumber())
    if paste(u2) != paste(next(f for f in old_board.GetFootprints() if f.GetReference() == "U2")) or paste(u2) != [(0.83, 0.74), (0.83, 0.74)]:
        fail("U2 split stencil aperture geometry changed")
    via_points = {(round(pcbnew.ToMM(v.GetPosition().x)-100, 2), round(pcbnew.ToMM(v.GetPosition().y)-70, 2), v.GetNetname()) for v in vias}
    if not {(8.05, 12.40, "/GND"), (8.50, 15.00, "/GND")}.issubset(via_points):
        fail("Two expected off-pad U2 thermal ground vias are missing")
    old_nets, new_nets = netmap(old_board), netmap(source_board)
    changes = {"added_refs": sorted(set(rows)-set(old_rows)), "removed_refs": sorted(set(old_rows)-set(rows)), "changed_parts": [], "moved_or_rotated": [], "changed_pad_nets": []}
    for ref in sorted(set(rows) & set(old_rows)):
        old, new = old_rows[ref], rows[ref]
        if any(old[k] != new[k] for k in ("Value", "Part or specification", "Footprint")):
            changes["changed_parts"].append({"ref":ref, "r4":{k:old[k] for k in ("Value","Part or specification","Footprint")}, "r5":{k:new[k] for k in ("Value","Part or specification","Footprint")}})
        if any(old[k] != new[k] for k in ("X mm", "Y mm", "KiCad angle deg", "Side")):
            changes["moved_or_rotated"].append(ref)
        if old_nets[ref] != new_nets[ref]:
            changes["changed_pad_nets"].append({"ref":ref,"r4":old_nets[ref],"r5":new_nets[ref]})
    (WORK / "R4-to-R5-review.json").write_text(json.dumps(changes, indent=2), encoding="utf-8")
    source_hashes = {str(p.relative_to(SOURCE)): digest(p) for p in source_k.rglob("*") if p.is_file() and p.suffix not in {".kicad_prl", ".lck"} and not p.name.startswith("~") and "-backups" not in p.parts}
    source_hashes["review/PCB-parts.csv"] = digest(parts_path)
    target_k = WORK / "KiCad"
    if target_k.exists():
        shutil.rmtree(target_k)
    shutil.copytree(source_k, target_k, ignore=shutil.ignore_patterns("*.kicad_prl", "*-backups", "*.lck"))
    for name, sha in source_hashes.items():
        if name.startswith("KiCad/") and digest(WORK / name) != sha:
            fail(f"Copy hash mismatch: {name}")
    cli("sch", "erc", "--severity-all", "--exit-code-violations", "--format", "json", "-o", WORK / "erc.json", "Tag.kicad_sch")
    cli("pcb", "drc", "--all-track-errors", "--schematic-parity", "--severity-all", "--exit-code-violations", "--format", "json", "-o", WORK / "drc.json", "Tag.kicad_pcb")
    drc, erc = [json.loads((WORK / x).read_text()) for x in ("drc.json", "erc.json")]
    if drc.get("violations") or drc.get("unconnected_items") or drc.get("schematic_parity") or any(s.get("violations") for s in erc.get("sheets", [])):
        fail("R5 ERC/DRC findings; quotation export withheld")
    cli("pcb", "export", "pos", "--side", "both", "--format", "csv", "--units", "mm", "--use-drill-file-origin", "-o", WORK / "Tag-raw-pos.csv", "Tag.kicad_pcb")
    grouped = collections.OrderedDict()
    for ref in fitted:
        row = rows[ref]
        mfr, mpn, note = part_info(ref, row["Part or specification"])
        if ref == "C13":
            note += " 33 pF provisional tuning value; final value unreleased."
        key = (row["Value"], row["Footprint"], mfr, mpn, row["Part or specification"] + ("; " + note if note else ""))
        grouped.setdefault(key, []).append(ref)
    bom = [[", ".join(refs), len(refs), val, fp, mfr, mpn, "NO", note] for (val, fp, mfr, mpn, note), refs in grouped.items()]
    excluded_rows = [[ref, 0, rows[ref]["Value"], rows[ref]["Footprint"], "N/A", "N/A", "YES - no fitted part", "Bare PCB lands only; no connector or external wire included."] for ref in excluded]
    (WORK / "bom.json").write_text(json.dumps({"headers":HEADERS,"rows":bom,"excluded":excluded_rows}, indent=2), encoding="utf-8")
    with (ROOT / "Tag-BOM.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream); writer.writerow(HEADERS); writer.writerows(bom)
    with (WORK / "Tag-raw-pos.csv").open(newline="") as stream:
        pos = {r["Ref"]:r for r in csv.DictReader(stream)}
    if not set(fitted).issubset(pos):
        fail(f"Missing fitted CPL references: {sorted(set(fitted)-set(pos))}")
    with (ROOT / "Tag-CPL.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream); writer.writerow(["Designator", "Mid X (mm)", "Mid Y (mm)", "Rotation (deg)", "Layer", "Value", "Package"])
        for ref in fitted:
            p = pos[ref]
            writer.writerow([ref,p["PosX"],p["PosY"],p["Rot"],"Bottom" if p["Side"] == "bottom" else "Top",p["Val"],p["Package"]])
    bb = source_board.GetBoardEdgesBoundingBox()
    tracks = [t for t in source_board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
    stats = {"revision":"R5", "quantity":10, "pcb_refs":len(rows), "fitted_refs":len(fitted), "excluded_bare_land_refs":excluded, "bom_lines":len(bom), "top_placements":sum(not fps[r].IsFlipped() for r in fitted), "bottom_placements":sum(fps[r].IsFlipped() for r in fitted), "numbered_pad_objects":sum(1 for f in fps.values() for p in f.Pads() if p.GetNumber()), "copper_layers":source_board.GetCopperLayerCount(), "nominal_finished_outline_mm":[22.8,23.5], "edge_stroke_inclusive_bbox_mm":[round(pcbnew.ToMM(bb.GetWidth()),3),round(pcbnew.ToMM(bb.GetHeight()),3)], "populated_envelope_mm":[22.8,32.43,5.83], "board_thickness_mm":pcbnew.ToMM(source_board.GetDesignSettings().GetBoardThickness()), "route_vias":len(vias), "track_segments":len(tracks), "pad_drills":0, "via_in_pad_centers":0, "true_bga":0, "pcbway_bga_qfp_field":1, "irregular_over_10_pin_modules":1, "min_track_mm":min(pcbnew.ToMM(t.GetWidth()) for t in tracks), "min_via_drill_mm":min(pcbnew.ToMM(v.GetDrillValue()) for v in vias), "source_sha256":source_hashes}
    (WORK / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    if stats["copper_layers"] != 4:
        fail("Expected four copper layers; review R5 stack before quotation")
    gerber = ROOT / "Gerber"
    gerber.mkdir(exist_ok=True)
    for p in gerber.iterdir():
        if p.is_file(): p.unlink()
    cli("pcb", "export", "gerbers", "--layers", layers, "--use-drill-file-origin", "--output", gerber, "Tag.kicad_pcb")
    cli("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "plot", "--excellon-units", "mm", "--generate-report", "--report-path", WORK / "Drill-report.txt", "--output", gerber, "Tag.kicad_pcb")
    for side, layers, mirror in (("top", "F.Cu,F.Mask,F.Silkscreen,Edge.Cuts", []), ("bottom", "B.Cu,B.Mask,B.Silkscreen,Edge.Cuts", ["--mirror"])):
        cli("pcb", "export", "svg", "--mode-single", "--layers", layers, *mirror, "--page-size-mode", "2", "--exclude-drawing-sheet", "--output", ROOT / f"Tag-{side}.svg", "Tag.kicad_pcb")
    print(json.dumps({k:v for k,v in stats.items() if k != "source_sha256"},indent=2))


if __name__ == "__main__":
    main()
