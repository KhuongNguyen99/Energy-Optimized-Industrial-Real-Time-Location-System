"""Verify and package the checked R5 engineering quote, including upload copies."""
import csv
import hashlib
import json
import pathlib
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
SOURCE = ROOT.parents[1] / "UWB-Tag-R5"
UPLOAD = ROOT.parent / "Upload"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise SystemExit(message)


stats = json.loads((WORK / "stats.json").read_text(encoding="utf-8"))
bom = json.loads((WORK / "bom.json").read_text(encoding="utf-8"))
changes = json.loads((WORK / "R4-to-R5-review.json").read_text(encoding="utf-8"))
require(not changes["added_refs"] and not changes["removed_refs"] and not changes["moved_or_rotated"] and not changes["changed_pad_nets"], "R5 references, placements, or pad nets changed beyond reviewed scope")
require(len(changes["changed_parts"]) == 1 and changes["changed_parts"][0]["ref"] == "U2" and all(changes["changed_parts"][0]["r4"][k] == changes["changed_parts"][0]["r5"][k] for k in ("Value", "Part or specification")) and changes["changed_parts"][0]["r5"]["Footprint"].endswith("_SolidPad"), "Unexpected R5 part or MPN change")
for name, expected in stats["source_sha256"].items():
    require(sha(SOURCE / name) == expected, f"R5 source changed after export: {name}")
for name in ("drc.json", "erc.json"):
    data = json.loads((WORK / name).read_text())
    require(not data.get("violations") and not data.get("unconnected_items") and not data.get("schematic_parity") and not any(s.get("violations") for s in data.get("sheets", [])), f"KiCad findings: {name}")
require(stats["quantity"] == 10 and stats["fitted_refs"] == 39 and stats["pcb_refs"] == 44, "Unexpected R5 assembly count")
require(stats["route_vias"] == 73 and stats["track_segments"] == 475 and stats["numbered_pad_objects"] == 169 and stats["pad_drills"] == 0 and stats["via_in_pad_centers"] == 0, "Unexpected R5 drill or pad geometry")
require(stats["true_bga"] == 0 and stats["pcbway_bga_qfp_field"] == 1, "Unexpected PCBWay package quote field")
require(len(bom["rows"]) == 26 and sum(r[1] for r in bom["rows"]) == 39, "BOM quantity mismatch")
require(len(bom["excluded"]) == 5 and all(r[1] == 0 for r in bom["excluded"]), "Bare land exclusion mismatch")
refs = {part.strip() for line in bom["rows"] for part in line[0].split(",")}
with (ROOT / "Tag-CPL.csv").open(newline="", encoding="utf-8") as stream:
    pos = list(csv.DictReader(stream))
require(len(pos) == 39 and refs == {p["Designator"] for p in pos}, "BOM/CPL reference mismatch")
require(sum(p["Layer"] == "Top" for p in pos) == 6 and sum(p["Layer"] == "Bottom" for p in pos) == 33, "Placement side count mismatch")
require(all(p["Value"] and p["Package"] for p in pos), "Incomplete CPL entry")
with (ROOT / "Tag-BOM.xlsx").open("rb") as stream:
    require(stream.read(2) == b"PK", "BOM workbook is not XLSX")
ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
with zipfile.ZipFile(ROOT / "Tag-BOM.xlsx") as archive:
    require(archive.testzip() is None, "BOM XLSX CRC failure")
    for file, expected_rows in (("xl/worksheets/sheet1.xml", [bom["headers"], *bom["rows"]]), ("xl/worksheets/sheet2.xml", [bom["headers"], *bom["excluded"]])):
        tree = ET.fromstring(archive.read(file))
        rows = tree.findall(f".//{ns}sheetData/{ns}row")
        require(len(rows) == len(expected_rows), f"BOM sheet row count mismatch: {file}")
        for row, expected in zip(rows, expected_rows):
            actual = []
            for c in row.findall(f"{ns}c"):
                value = c.find(f"{ns}v")
                text = c.find(f"{ns}is/{ns}t")
                actual.append(int(value.text) if value is not None else text.text or "")
            require(actual == expected, f"Saved BOM XLSX content mismatch: {file}, row {row.attrib['r']}")
gerber = ROOT / "Gerber"
expected = {"Tag-F_Cu.gtl", "Tag-In1_Cu.g1", "Tag-In2_Cu.g2", "Tag-B_Cu.gbl", "Tag-F_Mask.gts", "Tag-B_Mask.gbs", "Tag-F_Paste.gtp", "Tag-B_Paste.gbp", "Tag-F_Silkscreen.gto", "Tag-B_Silkscreen.gbo", "Tag-Edge_Cuts.gm1", "Tag.drl"}
require(expected.issubset({p.name for p in gerber.iterdir()}), "Missing Gerber or drill layer")
drill = (gerber / "Tag.drl").read_text()
hits = re.findall(r"^X[-0-9.]+Y[-0-9.]+$", drill, re.M)
require(len(hits) == 73, f"Expected 73 via drill hits, found {len(hits)}")
require("METRIC" in drill and re.search(r"^T1C0\.200$", drill, re.M), "Drill units or 0.20 mm tool missing")
for name in expected - {"Tag.drl"}:
    content = (gerber / name).read_text()
    require("M02*" in content and "%MOMM*%" in content, f"Incomplete metric Gerber: {name}")
notes = (ROOT / "Tag-RFQ.txt").read_text(encoding="utf-8")
require("TAG R5" in notes and "ENGINEERING QUOTATION ONLY" in notes and "NOT RELEASED FOR PRODUCTION" in notes, "Quotation hold missing")
require("22.80 x 23.50 mm" in notes and "22.80 x 32.43 x 5.83 mm" in notes, "Nominal outline or populated envelope missing")
for obsolete in ("R4", "ThermalVias", "filled/capped", "filled, capped", "via-in-pad fill", "73 route vias plus 2", "22.85", "23.55"):
    require(obsolete.lower() not in notes.lower(), f"Obsolete supplier instruction: {obsolete}")
for name in ("Tag-top.svg", "Tag-bottom.svg"):
    require("<svg" in (ROOT / name).read_text(), f"Assembly drawing missing: {name}")

def make_zip(path, members):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for source, arcname in members:
            archive.write(source, arcname)
    with zipfile.ZipFile(path) as archive:
        require(archive.testzip() is None, f"ZIP CRC failure: {path}")
        require(set(archive.namelist()) == {arcname for _,arcname in members}, f"ZIP member mismatch: {path}")


machine = [(gerber / name, name) for name in sorted(expected)]
make_zip(ROOT / "Tag-Gerber.zip", machine + [(ROOT / "Tag-RFQ.txt", "Tag-RFQ.txt")])
make_zip(ROOT / "Tag-Assembly.zip", [(ROOT / name, name) for name in ("Tag-Gerber.zip", "Tag-BOM.xlsx", "Tag-CPL.csv", "Tag-top.svg", "Tag-bottom.svg", "Tag-RFQ.txt")])
make_zip(UPLOAD / "TagR5_10_Gerber.zip", machine + [(ROOT / "Tag-RFQ.txt", "Tag-RFQ.txt")])
make_zip(UPLOAD / "TagR5_10_Notes.zip", [(ROOT / name, name) for name in ("Tag-top.svg", "Tag-bottom.svg", "Tag-RFQ.txt")])
for source, target in (("Tag-BOM.xlsx", "TagR5_10_BOM.xlsx"), ("Tag-CPL.csv", "TagR5_10_CPL.csv")):
    shutil.copyfile(ROOT / source, UPLOAD / target)
    require(sha(ROOT / source) == sha(UPLOAD / target), f"Upload copy mismatch: {target}")
upload_names = ["TagR5_10_Gerber.zip", "TagR5_10_BOM.xlsx", "TagR5_10_CPL.csv", "TagR5_10_Notes.zip"]
report = {"result":"Engineering quotation export checks passed; production release withheld", "source_revision":"R5", "quantity":10, "source_sha256":stats["source_sha256"], "erc_violations":0, "drc_violations":0, "unconnected":0, "schematic_parity":0, "pcb_references":44, "fitted_placements":39, "excluded_bare_land_references":5, "bom_lines":26, "cpl_top":6, "cpl_bottom":33, "numbered_pad_objects":169, "plated_route_vias":73, "pad_drills":0, "via_in_pad_centers":0, "true_bga":0, "pcbway_bga_qfp_field":1, "drill_hits":len(hits), "gerber_machine_files":len(expected), "upload_sha256":{name:sha(UPLOAD/name) for name in upload_names}}
report["nominal_finished_outline_mm"] = stats["nominal_finished_outline_mm"]
report["populated_envelope_mm"] = stats["populated_envelope_mm"]
report["r4_reconciliation"] = {"added_refs":0,"removed_refs":0,"moved_or_rotated":0,"changed_pad_nets":0,"changed_mpn_specs":0,"changed_footprints":["U2: SolidPad"]}
(ROOT / "Verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps({k:v for k,v in report.items() if k not in {"source_sha256", "upload_sha256"}}, indent=2))
print("Upload files:")
for name in upload_names:
    print(UPLOAD / name, report["upload_sha256"][name])
