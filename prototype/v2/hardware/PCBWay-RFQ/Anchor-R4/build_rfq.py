"""Build the Anchor R4 quotation package after the owner confirms final source.

Run with KiCad 10's bundled python.exe and --confirmed. All writes stay in this
directory. No network or supplier submission is performed.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pcbnew

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "UWB-Anchor-R4" / "KiCad"
STEM = "PoE-AoA-Anchor-R4"
R3 = HERE.parent / "Anchor-R3"
KICAD = Path(sys.executable).parent / "kicad-cli.exe"
WORK = HERE / "WorkFinal"
CHECKS = HERE / "ChecksFinal"
UPLOAD = HERE / "UploadFinal"
EXPECTED_BOARD_SHA256 = "3d8bca6229ae22ac713544c120c57d3fc8afcbec20876794ef2714e675c4913f"
BUILD_STARTED = False
GROUPS = [
    ("M1_EXT1", "M1", 1, 10, "SSQ-110-01-G-S"),
    ("M1_EXT2", "M1", 11, 20, "SSQ-110-01-G-S"),
    ("M2_POWER", "M2", 1, 8, "SSQ-108-01-G-S"),
    ("M2_ANALOG", "M2", 9, 14, "SSQ-106-01-G-S"),
    ("M2_DIGLO", "M2", 15, 22, "SSQ-108-01-G-S"),
    ("M2_DIGH", "M2", 23, 32, "SSQ-110-01-G-S"),
]
SMT = {*(f"C{i}" for i in range(1, 6)), *(f"R{i}" for i in range(1, 8)), "D1"}
THT = {"SW1", "SW2"}


def require(test, message):
    if not test:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_file(path):
    return (path.is_file() and path.suffix.lower() not in {'.kicad_prl', '.lck', '.bak'}
            and not any(part.endswith('-backups') or part.startswith('_autosave-') for part in path.parts))


def run(*args):
    command = [str(KICAD), *map(str, args)]
    result = subprocess.run(command, cwd=WORK / "source", capture_output=True, text=True)
    (CHECKS / "commands.log").open("a", encoding="utf-8").write(
        f"$ {' '.join(command)}\nexit={result.returncode}\n{result.stdout}\n{result.stderr}\n"
    )
    require(result.returncode == 0, f"KiCad command failed: {' '.join(command[1:])}")


def pad_data(fp):
    return {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), p.GetNetname()) for p in fp.Pads()}


def geometry(board):
    bb = board.GetBoardEdgesBoundingBox()
    return [pcbnew.ToMM(v) for v in (bb.GetX(), bb.GetY(), bb.GetWidth(), bb.GetHeight())]


def board_check(board, r3):
    require(board.GetCopperLayerCount() == 2, "R4 board is not two copper layers")
    require(abs(pcbnew.ToMM(board.GetDesignSettings().GetBoardThickness()) - 1.6) < 0.001, "R4 thickness is not 1.6 mm")
    r4box, r3box = geometry(board), geometry(r3)
    require(all(abs(a - b) < 0.01 for a, b in zip(r4box, r3box)), f"Outline differs from R3: R4 {r4box}, R3 {r3box}")
    # KiCad's edge bounding box includes the 0.05 mm Edge.Cuts stroke.
    require(abs(r4box[2] - 126.05) < 0.01 and abs(r4box[3] - 112.05) < 0.01, f"Outline centreline is not 126 x 112 mm: {r4box}")
    f4 = {f.GetReference(): f for f in board.GetFootprints()}
    f3 = {f.GetReference(): f for f in r3.GetFootprints()}
    expected = SMT | THT | {"M1", "M2"} | {*(f"TP{i}" for i in range(1, 8))} | {*(f"H{i}" for i in range(1, 5))}
    require(set(f4) == expected, f"Unexpected R4 footprint references: missing {expected-set(f4)}, extra {set(f4)-expected}")
    require(all(f.IsOnLayer(pcbnew.F_Cu) for f in f4.values()), "An R4 footprint is on the back")
    for ref in ["M1", "M2", "H1", "H2", "H3", "H4"]:
        p4, p3 = pad_data(f4[ref]), pad_data(f3[ref])
        require(set(p4) == set(p3), f"{ref} pad numbers differ from R3")
        for number in p3:
            a, b = p4[number], p3[number]
            require(abs(a[0]-b[0]) < 0.01 and abs(a[1]-b[1]) < 0.01, f"{ref} pad {number} moved from R3")
            if ref in ("M1", "M2"):
                require(a[2] == b[2], f"{ref} pad {number} net changed: {b[2]} to {a[2]}")
    for ref in SMT | THT:
        require(f4[ref].GetValue() == f3[ref].GetValue(), f"{ref} value changed from R3")
    pads = [p for fp in f4.values() for p in fp.Pads()]
    pth = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    npth = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
    smd = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    require((len(pth), len(npth), len(smd)) == (67, 4, 26), f"Pad counts differ: PTH {len(pth)}, NPTH {len(npth)}, SMT {len(smd)}")
    return f4, pth


def fix_masks(copy_board):
    board = pcbnew.LoadBoard(str(copy_board))
    pth = [p for f in board.GetFootprints() for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    require(len(pth) == 67, "Expected exactly 67 PTH pads")
    missing = sum(not (p.IsOnLayer(pcbnew.F_Mask) and p.IsOnLayer(pcbnew.B_Mask)) for p in pth)
    text = copy_board.read_text(encoding="utf-8")
    # Stop at the next pad declaration so a corrected pad cannot consume a
    # missing-mask pad later in the same footprint.
    pattern = re.compile(r'(\(pad\s+"[^"]*"\s+thru_hole\b(?:(?!\(pad\s+")[\s\S])*?\(layers )"\*\.Cu"(\))')
    corrected, count = pattern.subn(r'\1"*.Cu" "*.Mask"\2', text)
    require(count == missing, f"Mask source pattern count {count} does not match missing PTH pads {missing}")
    if count:
        copy_board.write_text(corrected, encoding="utf-8")
    check = pcbnew.LoadBoard(str(copy_board))
    require(all(p.IsOnLayer(pcbnew.F_Mask) and p.IsOnLayer(pcbnew.B_Mask)
                for f in check.GetFootprints() for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH), "PTH mask correction failed")
    return count, check


def csv_bytes(header, rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(header)
    writer.writerows(rows)
    return output.getvalue().encode("utf-8-sig")


def xlsx(rows):
    """Small valid XLSX with inline text; no external spreadsheet dependency."""
    def sheet_xml():
        cells = []
        for i, row in enumerate(rows, 1):
            parts = []
            for j, value in enumerate(row):
                col = ""
                n = j + 1
                while n:
                    n, rem = divmod(n - 1, 26)
                    col = chr(65 + rem) + col
                address = f"{col}{i}"
                if isinstance(value, int):
                    parts.append(f'<c r="{address}"><v>{value}</v></c>')
                else:
                    parts.append(f'<c r="{address}" t="inlineStr"><is><t>{escape(str(value))}</t></is></c>')
            cells.append(f'<row r="{i}">{"".join(parts)}</row>')
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
                '<cols><col min="1" max="1" width="7" customWidth="1"/><col min="2" max="2" width="13" customWidth="1"/>'
                '<col min="3" max="3" width="31" customWidth="1"/><col min="4" max="4" width="18" customWidth="1"/>'
                '<col min="5" max="5" width="28" customWidth="1"/><col min="6" max="6" width="42" customWidth="1"/>'
                '<col min="7" max="10" width="26" customWidth="1"/></cols>'
                f'<sheetData>{"".join(cells)}</sheetData></worksheet>')
    files = {
        '[Content_Types].xml': '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
        '_rels/.rels': '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        'xl/workbook.xml': '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="BOM" sheetId="1" r:id="rId1"/></sheets></workbook>',
        'xl/_rels/workbook.xml.rels': '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        'xl/worksheets/sheet1.xml': sheet_xml(),
    }
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in files.items():
            z.writestr(name, content)
    return output.getvalue()


def zip_upload(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in files.items():
            z.writestr(name, content if isinstance(content, bytes) else content.encode("utf-8"))
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, f"ZIP CRC failure: {path}")


def socket_data(fps):
    aliases, pins, tht = [], [], []
    for alias, ref, start, end, mpn in GROUPS:
        pads = pad_data(fps[ref])
        seq = [pads[str(n)] for n in range(start, end+1)]
        require(len(seq) == end-start+1, f"Missing contacts for {alias}")
        require(all(abs(abs(seq[i+1][0]-seq[i][0])-2.54) < 0.01 and abs(seq[i+1][1]-seq[i][1]) < 0.01 for i in range(len(seq)-1)), f"Pitch error in {alias}")
        x = sum(p[0] for p in seq)/len(seq)
        y = sum(p[1] for p in seq)/len(seq)
        rot = 0 if seq[-1][0] > seq[0][0] else 180
        aliases.append((alias, ref, start, end, mpn, x, y, rot, seq))
        tht.append([alias, mpn, f"{x:.6f}", f"{-y:.6f}", rot, "top", f"{ref} pads {start}-{end}"])
        for i, p in enumerate(seq, start):
            pins.append([alias, i-start+1, ref, i, f"{p[0]:.6f}", f"{-p[1]:.6f}", p[2]])
    for ref in ("SW1", "SW2"):
        fp = fps[ref]
        pads = list(fp.Pads())
        require(len(pads) == 4, f"{ref} switch should have four physical leads")
        x = sum(pcbnew.ToMM(p.GetPosition().x) for p in pads)/4
        y = sum(pcbnew.ToMM(p.GetPosition().y) for p in pads)/4
        tht.append([ref, "B3F-1000", f"{x:.6f}", f"{-y:.6f}", f"{fp.GetOrientationDegrees():.6f}", "top", "Switch body centroid, not CAD footprint origin"])
    require(len(pins) == 52 and len(tht) == 8, "Socket/through-hole count failed")
    return aliases, pins, tht


def socket_svg(aliases):
    s, ox, oy = 3.5, 25, 45
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="480" viewBox="0 0 720 480">',
             '<rect width="720" height="480" fill="white"/>',
             '<text x="25" y="22" font-family="Arial" font-size="17">Anchor R4 socket map — top view, RFQ only</text>',
             f'<rect x="{ox}" y="{oy}" width="{126*s}" height="{112*s}" fill="#f7fbff" stroke="#334155" stroke-width="2"/>',
             '<text x="490" y="65" font-family="Arial" font-size="13">5 custom carrier boards</text>',
             '<text x="490" y="91" font-family="Arial" font-size="12">Six female socket strips only</text>',
             '<text x="490" y="111" font-family="Arial" font-size="12">No plug-in modules or male plugs</text>',
             '<text x="490" y="137" font-family="Arial" font-size="12">21 parts: 13 SMT + 8 THT</text>',
             '<text x="490" y="157" font-family="Arial" font-size="12">Top assembly, 52 socket leads</text>',
             '<text x="490" y="183" font-family="Arial" font-size="12">Origin: upper-left corner</text>',
             '<text x="490" y="203" font-family="Arial" font-size="12">X right; Y up in CSVs</text>',
             '<text x="490" y="229" font-family="Arial" font-size="12">Not a fit template.</text>',
             '<text x="490" y="249" font-family="Arial" font-size="12">Verify module/socket fit</text>',
             '<text x="490" y="269" font-family="Arial" font-size="12">before production release.</text>']
    colors = ["#007f77", "#007f77", "#315ca7", "#8b4f9c", "#a15a22", "#b43c60"]
    for a, color in zip(aliases, colors):
        alias, ref, start, end, mpn, x, y, rot, seq = a
        x0 = min(p[0] for p in seq)*s+ox-5
        y0 = y*s+oy-5
        width = (max(p[0] for p in seq)-min(p[0] for p in seq))*s+10
        lines.append(f'<rect x="{x0:.2f}" y="{y0:.2f}" width="{width:.2f}" height="10" fill="none" stroke="{color}" stroke-width="2"/>')
        for px, py, _ in seq:
            lines.append(f'<circle cx="{ox+px*s:.2f}" cy="{oy+py*s:.2f}" r="2.5" fill="{color}"/>')
        label_y = y0+24 if alias in {"M2_ANALOG", "M2_DIGLO"} or ref == "M1" else y0-8
        lines.append(f'<text x="{x0:.2f}" y="{label_y:.2f}" font-family="Arial" font-size="10" fill="{color}">{escape(alias)} ({start}–{end})</text>')
    lines.append('</svg>')
    return '\n'.join(lines)


def assembly_svg(aliases, fps):
    """Top view location drawing; numbered markers avoid crowded CAD labels."""
    base = socket_svg(aliases).replace('Anchor R4 socket map', 'Anchor R4 assembly map')
    base = re.sub(r'<text[^>]*>(?:M1_EXT[12]|M2_(?:POWER|ANALOG|DIGLO|DIGH))[^<]*</text>', '', base)
    extra = ['<rect x="480" y="45" width="235" height="410" fill="white"/>',
             '<text x="490" y="65" font-family="Arial" font-size="13">Fitted part locations</text>']
    refs = sorted(SMT) + ['SW1', 'SW2']
    for index, ref in enumerate(refs, 1):
        fp = fps[ref]
        x = 25 + pcbnew.ToMM(fp.GetPosition().x) * 3.5
        y = 45 + pcbnew.ToMM(fp.GetPosition().y) * 3.5
        color = '#204c91' if ref in SMT else '#a65311'
        extra.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="7" fill="{color}" stroke="white" stroke-width="1"/>')
        extra.append(f'<text x="{x:.2f}" y="{y+2.4:.2f}" text-anchor="middle" font-family="Arial" font-size="7" fill="white">{index}</text>')
        extra.append(f'<text x="490" y="{87+(index-1)*20}" font-family="Arial" font-size="11" fill="{color}">{index:02d}  {ref}  {"SMT" if ref in SMT else "THT"}</text>')
    extra.extend(['<text x="490" y="402" font-family="Arial" font-size="11">Colored rows = female sockets.</text>',
                  '<text x="490" y="422" font-family="Arial" font-size="11">See socket map for row IDs.</text>',
                  '<text x="490" y="442" font-family="Arial" font-size="11">TP/mounting holes remain empty.</text>'])
    return base.replace('</svg>', '\n'.join(extra) + '\n</svg>')


def assembly_bom():
    rows = list(csv.DictReader((R3 / "assembly/anchor_bom.csv").open(encoding="utf-8-sig", newline="")))
    for row in rows:
        if row["Manufacturer"] == "Samtec":
            row["Assembly note"] = ("Fit female sockets only. Match the M1/M2 pad groups using "
                                    "R4-SocketMap.svg and R4-PinMap.csv in R4-Notes.zip.")
    return rows


def main():
    global BUILD_STARTED
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirmed", action="store_true", help="Owner confirmed final R4 source")
    args = parser.parse_args()
    require(args.confirmed, "Waiting for explicit owner signal; rerun with --confirmed only then")
    require(KICAD.is_file(), f"KiCad CLI missing: {KICAD}")
    require((SOURCE / f"{STEM}.kicad_pro").is_file(), f"Final project not present: {SOURCE / (STEM+'.kicad_pro')}")
    require((SOURCE / f"{STEM}.kicad_pcb").is_file() and (SOURCE / f"{STEM}.kicad_sch").is_file(), "Final PCB/schematic missing")
    require(sha(SOURCE / f"{STEM}.kicad_pcb") == EXPECTED_BOARD_SHA256, "Confirmed final board SHA-256 does not match")
    require((R3 / "source/KiCad/PoE-AoA-Anchor-R3.kicad_pcb").is_file(), "R3 reference PCB missing")
    for path in (WORK, CHECKS, UPLOAD):
        require(not path.exists() or path.is_dir(), f"Not a directory: {path}")
        path.mkdir(exist_ok=True)
    require(not any(UPLOAD.iterdir()), "Upload already has files; review/remove them before another build")
    original_hashes = {p.relative_to(SOURCE).as_posix(): sha(p) for p in SOURCE.rglob('*') if source_file(p)}
    shutil.copytree(SOURCE, WORK / "source", dirs_exist_ok=False,
                    ignore=shutil.ignore_patterns("*.kicad_prl", "*.lck", "*.bak", "*-backups", "_autosave-*"))
    require(all(sha(WORK / 'source' / rel) == original_hashes[rel]
                for rel in original_hashes if (WORK / 'source' / rel).is_file()), "Copied project differs from source")
    BUILD_STARTED = True
    board_file = WORK / "source" / f"{STEM}.kicad_pcb"
    original = pcbnew.LoadBoard(str(board_file))
    r3 = pcbnew.LoadBoard(str(R3 / "source/KiCad/PoE-AoA-Anchor-R3.kicad_pcb"))
    board_check(original, r3)
    corrected_count, board = fix_masks(board_file)
    fps, pth = board_check(board, r3)
    run("pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "--exit-code-violations", "-o", CHECKS / "drc.json", board_file)
    run("sch", "erc", "--format", "json", "--severity-all", "--exit-code-violations", "-o", CHECKS / "erc.json", WORK / "source" / f"{STEM}.kicad_sch")
    fab = WORK / "fab"
    fab.mkdir()
    run("pcb", "export", "gerbers", "--check-zones", "-l", "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts", "-o", fab, board_file)
    run("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute", "--excellon-units", "mm", "--excellon-separate-th", "-o", fab, board_file)
    plots = CHECKS / "svg"
    plots.mkdir()
    run("pcb", "export", "svg", "--check-zones", "--mode-multi", "--fit-page-to-board", "--exclude-drawing-sheet", "-l", "F.Cu,B.Cu,F.Mask,B.Mask,Edge.Cuts", "-o", plots, board_file)
    native_pos = CHECKS / "native_smt.csv"
    run("pcb", "export", "pos", "--side", "front", "--format", "csv", "--units", "mm", "--smd-only", "-o", native_pos, board_file)
    native = list(csv.DictReader(native_pos.open(encoding="utf-8-sig", newline="")))
    require({r['Ref'] for r in native} == SMT and len(native) == 13, f"Native SMT placement mismatch: {[r['Ref'] for r in native]}")
    for r in native:
        fp = fps[r['Ref']]
        require(abs(float(r['PosX']) - pcbnew.ToMM(fp.GetPosition().x)) < 0.001 and
                abs(float(r['PosY']) + pcbnew.ToMM(fp.GetPosition().y)) < 0.001 and
                abs(float(r['Rot']) - fp.GetOrientationDegrees()) < 0.001 and r['Side'] == 'top', f"SMT origin/rotation mismatch: {r['Ref']}")
    aliases, pins, tht = socket_data(fps)
    via_count = sum(isinstance(t, pcbnew.PCB_VIA) for t in board.GetTracks())
    bom = assembly_bom()
    require(len(bom) == 11 and sum(int(r['Quantity per PCB']) for r in bom) == 21, "R3 BOM reference is not 11 MPN / 21 parts")
    refs = {x.strip() for row in bom for x in row['Reference designators'].split(',')}
    require(refs == SMT | {r[0] for r in tht}, "BOM refs do not match R4 populated locations")
    require({r['Manufacturer part number'] for r in bom} == {r['Manufacturer part number'] for r in bom if r['Manufacturer part number']}, "Blank MPN")
    header = list(bom[0])
    bom_rows = [header] + [[int(row['Line']), int(row['Quantity per PCB']), *[row[k] for k in header[2:]]] for row in bom]
    front = (fab / f"{STEM}-F_Mask.gts").read_text()
    back = (fab / f"{STEM}-B_Mask.gbs").read_text()
    paste = (fab / f"{STEM}-F_Paste.gtp").read_text()
    flashes = [len(re.findall(r'D03\*', content)) for content in (front, back, paste)]
    require(flashes == [93, 67, 26], f"Gerber mask/paste flash counts: {flashes}, expected 93/67/26")
    files = {p.name: p.read_bytes() for p in fab.iterdir() if p.suffix.lower() in {'.gtl','.gbl','.gts','.gbs','.gto','.gbo','.gtp','.gm1','.drl'}}
    require(len(files) == 10 and sum(name.endswith('.drl') for name in files) == 2, f"Expected 8 Gerbers + 2 drills, got {sorted(files)}")
    require(all(content.rstrip().endswith(b'M30') if name.endswith('.drl') else content.rstrip().endswith(b'M02*') for name, content in files.items()), "Incomplete Gerber/drill output")
    spec = ("ANCHOR R4 — RFQ ONLY — QUOTE 5 FABRICATED AND ASSEMBLED BOARDS\n"
            "This is a quotation request, not a purchase order or production release.\n"
            "126 x 112 mm, 2 layers (F.Cu/B.Cu), nominal 1.6 mm FR-4 TG150, 1 oz copper.\n"
            "Lead-free HASL, green soldermask, white silkscreen. Top-side assembly.\n"
            "21 fitted parts per PCB: 13 SMT and 8 THT, 11 unique MPNs.\n"
            "THT: two switches and six female Samtec socket strips, 60 solder joints.\n"
            f"67 PTH pads (52 socket + 8 switch + 7 unpopulated test), {via_count} vias, four NPTH mounting holes.\n"
            "Do not fit TP1–TP7. No mounting hardware. No plug-in modules or male headers.\n"
            "Exclude Olimex ESP32-POE-ISO, Qorvo QM33120WDK1/QM33120WEVB/JL359, antenna, cables, enclosure.\n"
            "All CSV positions are in mm, absolute board origin at upper-left outline corner, X right, Y up.\n"
            "Socket rotations are first CAD pad to last, 0 right / 180 left. Follow pin map.\n"
            "Do not bridge the gaps between the six socket groups. D1 cathode is pad 1 / GND.\n"
            "Quote listed MPNs; seek approval for substitutions. Physical fit and final DFM remain on hold.\n"
            f"All 67 PTH pads have top/bottom mask openings. RFQ copy corrected {corrected_count}; original files untouched.\n")
    pin_csv = csv_bytes(['Socket alias','Socket contact sequence','CAD reference','CAD pad','X mm','Y mm','Net'], pins)
    tht_csv = csv_bytes(['Ref','MPN','PosX mm','PosY mm','Rotation deg','Side','CAD mapping'], tht)
    zip_upload(UPLOAD / "R4-Gerbers.zip", {**files, 'RFQ_ONLY.txt': spec})
    (UPLOAD / "R4-BOM.xlsx").write_bytes(xlsx(bom_rows))
    zip_upload(UPLOAD / "R4-Centroids.zip", {'R4-SMT.csv': native_pos.read_bytes(), 'R4-THT.csv': tht_csv})
    zip_upload(UPLOAD / "R4-Notes.zip", {'R4-RFQ.txt': spec, 'R4-PinMap.csv': pin_csv,
                                         'R4-SocketMap.svg': socket_svg(aliases),
                                         'R4-AssemblyMap.svg': assembly_svg(aliases, fps)})
    require({p.name for p in UPLOAD.iterdir()} == {'R4-Gerbers.zip','R4-BOM.xlsx','R4-Centroids.zip','R4-Notes.zip'}, "Wrong upload file set")
    require(all(sha(SOURCE / rel) == digest for rel, digest in original_hashes.items()), "Original source changed during build")
    report = {'source': str(SOURCE), 'source_sha256': original_hashes, 'r4_outline_mm': geometry(board),
              'layers': 2, 'thickness_mm': 1.6, 'mask_pth_pads_corrected_in_copy': corrected_count,
              'gerber_mask_paste_flashes': flashes, 'smt': len(native), 'tht': len(tht),
              'vias': via_count,
              'bom_parts': sum(int(r['Quantity per PCB']) for r in bom), 'bom_mpns': len(bom),
              'uploads': {p.name: {'bytes': p.stat().st_size, 'sha256': sha(p)} for p in UPLOAD.iterdir()},
              'visual_review_required': [p.name for p in plots.iterdir()]}
    (CHECKS / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        if BUILD_STARTED and UPLOAD.exists():
            for file in UPLOAD.iterdir():
                if file.is_file():
                    file.unlink()
        print(f"BLOCKED: {error}", file=sys.stderr)
        raise
