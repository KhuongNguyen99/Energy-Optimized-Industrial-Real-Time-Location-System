"""Create clearly synthetic R03 viewer data from the M3/R02 scene.

Run only for the offline UI smoke test. This is not a manufacturing wire schedule.
"""

import json
import math
import shutil
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD_SCENE = HERE.parents[2] / "enclosures-M3" / "source" / "scene"
OUT = HERE / "scene"
LAYOUTS = HERE / "layouts"

ROUTES = [
    ("W1", "Battery factory +", "Charger BAT+", [(10,-20,9),(16,-27,9),(21,-38,9),(28,-44,9)], None, "Factory positive lead; retain the supplied length."),
    ("W2", "Battery factory −", "Charger GND", [(12,-22,9),(18,-28,9),(24,-40,9),(32,-47,9)], None, "Factory negative lead; retain the supplied length."),
    ("W3", "Charger OUT+", "Switch common", [(36,-43,11),(41,-34,11),(43,-24,11),(47,-20,11)], 45.0, "Cut and dress the lower lead into the base saddles."),
    ("W4", "Switch output", "DWM3001CDK VIN", [(47,-20,19),(40,-10,19),(31,-10,19),(25,-20,19)], 43.0, "Route through the deck groove and molded bridges."),
    ("W5", "Charger GND", "DWM3001CDK GND", [(32,-44,19),(27,-41,19),(22,-34,19),(18,-27,19)], 35.0, "Route through the second deck groove and molded bridges."),
]


def box_between(a, b, width=1.4):
    d = [b[i] - a[i] for i in range(3)]
    length = math.sqrt(sum(x*x for x in d))
    forward = [x / length for x in d]
    up = [0, 0, 1] if abs(forward[2]) < .8 else [0, 1, 0]
    side = [forward[1]*up[2]-forward[2]*up[1], forward[2]*up[0]-forward[0]*up[2], forward[0]*up[1]-forward[1]*up[0]]
    norm = math.sqrt(sum(x*x for x in side)); side = [x/norm for x in side]
    up = [side[1]*forward[2]-side[2]*forward[1], side[2]*forward[0]-side[0]*forward[2], side[0]*forward[1]-side[1]*forward[0]]
    corners = []
    for center in (a, b):
        for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1)):
            corners.append(tuple(center[i] + width/2*(sx*side[i]+sy*up[i]) for i in range(3)))
    faces = [(0,2,1),(0,3,2),(4,5,6),(4,6,7)]
    for i in range(4):
        j = (i+1)%4
        faces += [(i,j,j+4),(i,j+4,i+4)]
    return [[corners[i] for i in f] for f in faces]


def write_stl(path, points):
    triangles = [t for a,b in zip(points,points[1:]) for t in box_between(a,b)]
    with path.open("wb") as f:
        f.write(b"R03 TEST WIRE".ljust(80,b" "))
        f.write(struct.pack("<I",len(triangles)))
        for t in triangles:
            f.write(struct.pack("<12fH",0,0,1,*t[0],*t[1],*t[2],0))


for variant in ("Tag-300", "Anchor-800", "Anchor-2200"):
    src = OLD_SCENE / variant
    dst = OUT / variant
    dst.mkdir(parents=True, exist_ok=True)
    for stl in src.glob("*.stl"):
        shutil.copy2(stl, dst / stl.name)
    wires = []
    for ident, start, end, points, cut, notes in ROUTES:
        write_stl(dst / f"{ident}.stl", points)
        length = round(sum(math.dist(a,b) for a,b in zip(points,points[1:])),1)
        wire = {"id":ident,"from":start,"to":end,"length_mm":length,"cut_mm":cut,"notes":notes}
        if variant == "Anchor-2200" and ident in ("W1", "W2"):
            first = round(length / 2, 1)
            wire["segments"] = [{"length_mm":first,"cut_mm":None},{"length_mm":round(length-first,1),"cut_mm":20.0}]
            wire["notes"] = "Synthetic inline connection example: retain battery lead and cut charger pigtail."
        wires.append(wire)
    (LAYOUTS / f"{variant}.json").write_text(json.dumps({"preview_only":True,"wire_od_mm":1.4,"wires":wires},indent=2),encoding="utf-8")

print(f"Synthetic UI fixture ready: {OUT}")
