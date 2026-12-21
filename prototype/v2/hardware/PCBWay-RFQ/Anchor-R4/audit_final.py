"""Independent coordinate and package audit for the confirmed R4 RFQ build."""
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

import pcbnew

ROOT = Path(__file__).resolve().parent
CHECKS = ROOT / "ChecksFinal"
UPLOAD = ROOT / "UploadFinal"
FAB = ROOT / "WorkFinal/fab"
BOARD = ROOT / "WorkFinal/source/PoE-AoA-Anchor-R4.kicad_pcb"
SOURCE = ROOT.parents[1] / "UWB-Anchor-R4" / "KiCad" / "PoE-AoA-Anchor-R4.kicad_pcb"
EXPECTED = "3d8bca6229ae22ac713544c120c57d3fc8afcbec20876794ef2714e675c4913f"


def check(value, message):
    if not value:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def xy(item):
    p = item.GetPosition()
    return (round(pcbnew.ToMM(p.x), 6), round(-pcbnew.ToMM(p.y), 6))


def drill_xy(item):
    x, y = xy(item)
    return (round(x, 3), round(y, 3))


def gerber_flashes(path):
    text = path.read_text()
    check('%FSLAX46Y46*%' in text and '%MOMM*%' in text, f"Unexpected Gerber units/format: {path}")
    return Counter((int(x)/1_000_000, int(y)/1_000_000)
                   for x,y in re.findall(r'X(-?\d+)Y(-?\d+)D03\*', text))


def drill_hits(path):
    tool, diameters, hits = None, {}, []
    for line in path.read_text().splitlines():
        found = re.fullmatch(r'T(\d+)C([\d.]+)', line)
        if found:
            diameters[found.group(1)] = float(found.group(2))
        elif re.fullmatch(r'T\d+', line):
            tool = line[1:]
        else:
            found = re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)', line)
            if found:
                check(tool in diameters, f"Missing drill tool in {path}")
                hits.append((round(float(found.group(1)), 3), round(float(found.group(2)), 3), diameters[tool]))
    return Counter(hits)


def main():
    check(sha(SOURCE) == EXPECTED, "Confirmed source board changed")
    check(sha(BOARD) == EXPECTED, "Final RFQ board copy differs from confirmed source")
    board = pcbnew.LoadBoard(str(BOARD))
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    pth = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    npth = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
    smt = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    segments = [t for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
    check((len(pth), len(npth), len(smt), len(vias), len(segments)) == (67,4,26,36,115), "Native geometry count mismatch")
    for suffix, expected_pads in [('F_Mask.gts', pth+smt), ('B_Mask.gbs', pth), ('F_Paste.gtp', smt)]:
        got = gerber_flashes(FAB / f'PoE-AoA-Anchor-R4-{suffix}')
        want = Counter(xy(p) for p in expected_pads)
        check(got == want, f"Gerber flash coordinates differ from native pads on {suffix}: missing {want-got}, extra {got-want}")
    pth_holes = Counter((*drill_xy(p), round(pcbnew.ToMM(p.GetDrillSize().x),3)) for p in pth)
    pth_holes.update((*drill_xy(v), round(pcbnew.ToMM(v.GetDrillValue()),3)) for v in vias)
    npth_holes = Counter((*drill_xy(p), round(pcbnew.ToMM(p.GetDrillSize().x),3)) for p in npth)
    check(drill_hits(FAB/'PoE-AoA-Anchor-R4-PTH.drl') == pth_holes, "PTH drill coordinate/diameter mismatch")
    check(drill_hits(FAB/'PoE-AoA-Anchor-R4-NPTH.drl') == npth_holes, "NPTH drill coordinate/diameter mismatch")
    with zipfile.ZipFile(UPLOAD/'R4-Gerbers.zip') as z:
        check(z.testzip() is None, "Gerber ZIP CRC failure")
        for name in z.namelist():
            if name != 'RFQ_ONLY.txt':
                check(z.read(name) == (FAB/name).read_bytes(), f"ZIP differs from plotted output: {name}")
        gerber_files = z.namelist()
    with zipfile.ZipFile(UPLOAD/'R4-Centroids.zip') as z:
        check(z.testzip() is None, "Centroid ZIP CRC failure")
        native_smt = list(csv.DictReader(io.StringIO(z.read('R4-SMT.csv').decode('utf-8-sig'))))
        tht = list(csv.DictReader(io.StringIO(z.read('R4-THT.csv').decode('utf-8-sig'))))
        check(z.read('R4-SMT.csv') == (CHECKS/'native_smt.csv').read_bytes(), "SMT ZIP differs from native KiCad export")
    check(len(native_smt) == 13 and len(tht) == 8, "Centroid count mismatch")
    old_smt = {r['Ref']:r for r in csv.DictReader((ROOT.parent/'Anchor-R3/assembly/anchor_smt.csv').open())}
    check({r['Ref'] for r in native_smt} == set(old_smt), "SMT refs differ from R3")
    for row in native_smt:
        old = old_smt[row['Ref']]
        check(all(row[key] == old[key] for key in ['Ref','Val','Package','PosX','PosY','Rot','Side']), f"SMT rotation/placement differs from R3: {row['Ref']}")
    old_tht = {r['Ref']:r for r in csv.DictReader((ROOT.parent/'Anchor-R3/assembly/anchor_tht.csv').open())}
    check({r['Ref'] for r in tht} == set(old_tht), "THT refs differ from R3")
    for row in tht:
        old = old_tht[row['Ref']]
        check(row['MPN'] == old['MPN'] and row['Side'] == old['Side'], f"THT MPN/side differs from R3: {row['Ref']}")
        check(all(abs(float(row[new]) - float(old[prior])) < 0.001 for new,prior in
                  [('PosX mm','PosX mm'),('PosY mm','PosY mm'),('Rotation deg','Rotation deg')]),
              f"THT rotation/placement differs from R3: {row['Ref']}")
    with zipfile.ZipFile(UPLOAD/'R4-BOM.xlsx') as z:
        check(z.testzip() is None, "BOM XLSX CRC failure")
        sheet = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        ns = {'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        rows = []
        for row in sheet.findall('.//x:sheetData/x:row',ns):
            values = []
            for cell in row.findall('x:c',ns):
                value = cell.find('x:v',ns)
                string = cell.find('x:is/x:t',ns)
                values.append((value.text or '') if value is not None else (string.text or '') if string is not None else '')
            rows.append(values)
    check(len(rows) == 12 and len(rows[0]) == 10, "BOM XLSX shape mismatch")
    bom = list(csv.DictReader((ROOT.parent/'Anchor-R3/assembly/anchor_bom.csv').open(encoding='utf-8-sig')))
    check([r[4] for r in rows[1:]] == [r['Manufacturer part number'] for r in bom], "BOM MPN mismatch")
    check(all([str(row[0]),str(row[1]),*row[2:9]] == [r['Line'],r['Quantity per PCB'],*[r[k] for k in list(r)[2:9]]]
              and (row[9] == r['Assembly note'] if row[3] != 'Samtec' else row[9] ==
                   'Fit female sockets only. Match the M1/M2 pad groups using R4-SocketMap.svg and R4-PinMap.csv in R4-Notes.zip.')
              for row,r in zip(rows[1:],bom)), "BOM differs from controlled R3 parts or R4 socket instructions")
    check(sum(int(r[1]) for r in rows[1:]) == 21, "BOM fitted quantity mismatch")
    with zipfile.ZipFile(UPLOAD/'R4-Notes.zip') as z:
        check(z.testzip() is None, "Notes ZIP CRC failure")
        check(set(z.namelist()) == {'R4-RFQ.txt','R4-PinMap.csv','R4-SocketMap.svg','R4-AssemblyMap.svg'}, "Notes file set mismatch")
        pin_rows = list(csv.DictReader(io.StringIO(z.read('R4-PinMap.csv').decode('utf-8-sig'))))
        check(len(pin_rows) == 52, "Socket map contact count mismatch")
        check('2 layers' in z.read('R4-RFQ.txt').decode() and '36 vias' in z.read('R4-RFQ.txt').decode(), "R4 quote specs stale")
    drc = json.loads((CHECKS/'drc.json').read_text())
    erc = json.loads((CHECKS/'erc.json').read_text())
    check(not drc['violations'] and not drc['unconnected_items'] and not drc['schematic_parity'], "DRC not clean")
    check(all(not s['violations'] for s in erc['sheets']), "ERC not clean")
    report = {'status':'PASS','source_board_sha256':EXPECTED,'copper_layers':2,'outline_centerline_mm':[126,112],
              'segments':len(segments),'vias':len(vias),'pth_pads':len(pth),'npth_holes':len(npth),'smt_pads':len(smt),
              'gerber_front_mask_flashes':93,'gerber_back_mask_flashes':67,'gerber_paste_flashes':26,
              'pth_drill_hits':sum(pth_holes.values()),'npth_drill_hits':sum(npth_holes.values()),
              'bom_mpns':len(bom),'fitted_parts':21,'smt_centroids':len(native_smt),'tht_centroids':len(tht),
              'socket_contact_map':len(pin_rows),'native_erc_drc_clean':True,
              'uploads':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(UPLOAD.iterdir())}}
    (CHECKS/'final_audit.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
