"""Check that the A, 8, and 0 counters are white in each H2D slice.

Run with .venv/Scripts/python.exe check_centers.py from this directory.
Coordinates are the print-frame version of source/original.py's face_mark.
"""
from pathlib import Path
import re
import sys
import zipfile

from shapely.geometry import LineString, box


HERE = Path(__file__).resolve().parent
NAMES = ("Tag-300", "Anchor-800", "Anchor-2200")
LABELS = ("T 300", "A 800", "A 2200")
JOB_NAMES = {
    "R11-H2D-Three-lids": (0, 1, 2),
    "R11-H2D-Six-lids": (0, 1, 2, 0, 1, 2),
    **{f"R11-H2D-{name}": (i,) for i, name in enumerate(NAMES)},
}
FIELD = re.compile(r"([XYE])(-?(?:\d+(?:\.\d*)?|\.\d+))")
MARGIN = 0.35  # mm inside the modeled counter walls


def position(object_index, count, kind):
    xc = 175 if count == 1 else (102, 175, 248)[object_index % 3]
    yc = 148 if count <= 3 else (104, 197)[object_index // 3]
    return xc - 31.35, yc - (74.8, 82.7, 79.2)[kind] / 2


def counters(kind):
    """Yield (glyph, ordinal, layer count, local print-frame rectangle)."""
    letter_index = 0
    for original_index, glyph in enumerate(LABELS[kind]):
        if glyph == " ":
            continue
        x = 13.7 + 5.65 * letter_index + (0.9 if letter_index else 0)
        letter_index += 1
        if glyph not in "A80":
            continue
        layers = (1, 2) if original_index in (0, 3) else (1, 2, 3)
        # X[1:3] and the blank rows of the 3-by-5 stencil, in print frame.
        spans = ((56.4, 58.2), (59.1, 60.9)) if glyph == "8" else (
            ((56.4, 60.9),) if glyph == "0" else ((56.4, 58.2),)
        )
        for hole_number, (bottom, top) in enumerate(spans, 1):
            yield glyph, letter_index, hole_number, layers, box(
                x + 0.9 + MARGIN, bottom + MARGIN,
                x + 3.4 - MARGIN, top - MARGIN,
            )


def check_job(job, input_kinds):
    path = HERE / job / "sliced.3mf"
    if not path.is_file():
        raise FileNotFoundError(path)
    with zipfile.ZipFile(path) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise ValueError(f"{path}: corrupt member {bad_member}")
        gcode = archive.read("Metadata/plate_1.gcode").decode("utf-8")

    targets = {}
    for obj, kind in enumerate(input_kinds):
        ox, oy = position(obj, len(input_kinds), kind)
        for glyph, ordinal, number, layers, local in counters(kind):
            minx, miny, maxx, maxy = local.bounds
            region = box(minx + ox, miny + oy, maxx + ox, maxy + oy)
            for layer in layers:
                targets[(obj, glyph, ordinal, number, layer)] = (region, False, False)

    layer = 0
    obj = None
    tool = None
    absolute_xy = True
    x = y = None
    width = 0.45
    for raw in gcode.splitlines():
        line = raw.strip()
        if line.startswith("; CHANGE_LAYER"):
            layer += 1
            if layer > 3:
                break
        elif line == "G90":
            absolute_xy = True
        elif line == "G91":
            absolute_xy = False
        elif line.startswith("T0 ") or line.startswith("T1 "):
            tool = int(line[1])
        elif len(input_kinds) == 1 and line.startswith("; OBJECT_ID:"):
            obj = int(line.split(":", 1)[1]) - 1
        elif line.startswith("; start printing object,"):
            obj = int(line.rsplit(" ", 1)[-1]) - 1
            if not 0 <= obj < len(input_kinds):
                raise ValueError(f"{job}: unexpected object {obj + 1}")
        elif line.startswith(("; stop printing object,", "; FEATURE: Prime tower")):
            obj = None
        elif line.startswith("; LINE_WIDTH:"):
            width = float(line.split(":", 1)[1])
        elif line.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
            command = line.split(" ", 1)[0]
            values = {key: float(value) for key, value in FIELD.findall(line.split(";", 1)[0])}
            prior = (x, y)
            if "X" in values:
                x = values["X"] + (x if not absolute_xy and x is not None else 0)
            if "Y" in values:
                y = values["Y"] + (y if not absolute_xy and y is not None else 0)
            if not (layer in (1, 2, 3) and obj is not None and tool in (0, 1)
                    and values.get("E", 0) > 0 and None not in (*prior, x, y)
                    and ("X" in values or "Y" in values)):
                continue
            segment = LineString((prior, (x, y)))
            for key, (region, white, black) in targets.items():
                if key[0] != obj or key[4] != layer:
                    continue
                if tool == 0:
                    if segment.intersects(region):
                        targets[key] = (region, True, black)
                elif segment.distance(region) <= width / 2:
                    targets[key] = (region, white, True)
            if command in ("G2", "G3"):
                # The chord is insufficient to prove an arc stays outside a counter.
                raise ValueError(f"{job}: positive extrusion arc on checked layer")

    failures = []
    for (obj, glyph, ordinal, number, checked_layer), (_, white, black) in targets.items():
        if not white or black:
            failures.append(
                f"object {obj + 1} {glyph}{ordinal} hole {number} layer {checked_layer}: "
                f"white={'yes' if white else 'NO'}, black={'YES' if black else 'no'}"
            )
    if failures:
        raise AssertionError(f"{job}:\n  " + "\n  ".join(failures))
    print(f"{job}: PASS {len(targets)} counter/layer checks", flush=True)


def main():
    failed = []
    for job, kinds in JOB_NAMES.items():
        try:
            check_job(job, kinds)
        except (AssertionError, OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
            print(f"{job}: FAIL\n  {error}", file=sys.stderr, flush=True)
            failed.append(job)
    if failed:
        raise AssertionError(f"{len(failed)} job(s) failed: {', '.join(failed)}")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(1)
