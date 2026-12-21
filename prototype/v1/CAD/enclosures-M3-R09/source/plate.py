"""Validate enclosure print STLs and assemble one millimeter 3MF per kit.

Run: python enclosures/source/plate.py
Optional --root points to an alternate enclosures directory for verification.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import os
from pathlib import Path
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import manifold3d
import numpy as np
import trimesh

from filaments import filaments


VARIANTS = ("Tag-300", "Anchor-800", "Anchor-2200")
PARTS = ("Base", "Deck", "Lid")
NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
ET.register_namespace("", NS)


class CheckError(ValueError):
    pass


def demand(condition: bool, message: str) -> None:
    if not condition:
        raise CheckError(message)


def rounded(values) -> list[float]:
    return [round(float(x), 5) for x in values]


def read_binary_stl(path: Path) -> tuple[np.ndarray, np.ndarray]:
    data = path.read_bytes()
    demand(len(data) >= 84, f"{path.name}: binary STL header is incomplete")
    count = struct.unpack_from("<I", data, 80)[0]
    demand(count > 0, f"{path.name}: empty STL")
    demand(len(data) == 84 + 50 * count, f"{path.name}: binary STL length/facet count mismatch")
    facets = np.frombuffer(
        data, dtype=np.dtype([("normal", "<f4", (3,)), ("vertices", "<f4", (3, 3)), ("attribute", "<u2")]), offset=84, count=count
    )
    triangles = np.ascontiguousarray(facets["vertices"].reshape(-1, 3), dtype=np.float32)
    demand(bool(np.isfinite(triangles).all()), f"{path.name}: nonfinite coordinates")
    vertices, inverse = np.unique(triangles, axis=0, return_inverse=True)
    faces = np.ascontiguousarray(inverse.reshape(-1, 3), dtype=np.int64)
    return vertices, faces


def validate_mesh(vertices: np.ndarray, faces: np.ndarray, label: str) -> dict:
    demand(len(vertices) >= 4 and len(faces) >= 4, f"{label}: too few vertices or facets")
    demand(bool(np.isfinite(vertices).all()), f"{label}: nonfinite coordinates")
    demand(bool((faces >= 0).all()) and bool((faces < len(vertices)).all()), f"{label}: invalid face index")
    triangles = vertices[faces].astype(np.float64)
    area2 = np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1)
    demand(bool((area2 > 2e-10).all()), f"{label}: degenerate or near-zero-area facet")
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False, validate=False)
    demand(mesh.is_watertight, f"{label}: open or nonmanifold edges")
    demand(mesh.is_winding_consistent, f"{label}: inconsistent facet winding")
    demand(mesh.is_volume, f"{label}: not a closed, outward-wound positive-volume solid")
    volume = float(mesh.volume)
    demand(math.isfinite(volume) and volume > 1e-9, f"{label}: zero or nonfinite volume")

    # An independent manifold kernel also rejects invalid edge incidence. A large
    # volume change flags geometry that the kernel had to reinterpret.
    try:
        solid = manifold3d.Manifold(manifold3d.Mesh(
            np.ascontiguousarray(vertices, dtype=np.float32),
            np.ascontiguousarray(faces, dtype=np.uint32),
        ))
        status = solid.status()
        demand(status == manifold3d.Error.NoError, f"{label}: manifold3d status {status}")
        demand(not solid.is_empty(), f"{label}: manifold3d returned empty solid")
        demand(len(solid.decompose()) == 1, f"{label}: manifold3d found multiple solids")
        kernel_volume = float(solid.volume())
        demand(abs(kernel_volume - volume) <= max(1e-4, volume * 1e-4),
               f"{label}: manifold kernel volume differs from STL volume")
    except CheckError:
        raise
    except Exception as exc:
        raise CheckError(f"{label}: manifold3d failed: {exc}") from exc

    bounds = np.asarray(mesh.bounds, dtype=np.float64)
    return {
        "vertices": int(len(vertices)), "triangles": int(len(faces)),
        "volume_mm3": round(volume, 5), "bounds_mm": [rounded(bounds[0]), rounded(bounds[1])],
        "size_mm": rounded(bounds[1] - bounds[0]),
    }


def arrange(parts: dict, bed: float, gap: float) -> tuple[dict, dict]:
    # All four quadrant assignments are considered; one quadrant stays vacant.
    # This gives a true 2x2 grid and retains the source print orientation.
    best = None
    for slots in itertools.permutations(range(4), 3):
        by_slot = dict(zip(slots, PARTS))
        column_width = [max((parts[name]["size_mm"][0] for slot, name in by_slot.items() if slot % 2 == col), default=0.0) for col in range(2)]
        row_height = [max((parts[name]["size_mm"][1] for slot, name in by_slot.items() if slot // 2 == row), default=0.0) for row in range(2)]
        span_x = sum(column_width) + gap
        span_y = sum(row_height) + gap
        if span_x > bed + 1e-6 or span_y > bed + 1e-6:
            continue
        score = (span_x * span_y, max(span_x, span_y), span_x + span_y, slots)
        if best is None or score < best[0]:
            best = (score, slots, column_width, row_height, span_x, span_y)
    demand(best is not None, f"three parts cannot fit a {bed:g} x {bed:g} mm bed with {gap:g} mm grid gap")
    _, slots, widths, heights, span_x, span_y = best
    x0 = (bed - span_x) / 2
    y0 = (bed - span_y) / 2
    placements = {}
    for name, slot in zip(PARTS, slots):
        col, row = slot % 2, slot // 2
        center_x = x0 + (widths[0] + gap if col else 0) + widths[col] / 2
        center_y = y0 + (heights[0] + gap if row else 0) + heights[row] / 2
        bounds = np.array(parts[name]["bounds_mm"], dtype=float)
        center = (bounds[0, :2] + bounds[1, :2]) / 2
        tx, ty = np.array([center_x, center_y]) - center
        placed_min = bounds[0].copy(); placed_max = bounds[1].copy()
        placed_min[:2] += [tx, ty]; placed_max[:2] += [tx, ty]
        demand(abs(placed_min[2]) <= 1e-4, f"{name}: STL minimum Z is {placed_min[2]:g} mm, expected 0")
        demand(placed_min[0] >= -1e-5 and placed_min[1] >= -1e-5 and placed_max[0] <= bed + 1e-5 and placed_max[1] <= bed + 1e-5,
               f"{name}: exceeds print bed")
        placements[name] = {"slot": [row, col], "translation_mm": [float(tx), float(ty), 0.0],
                            "bounds_mm": [placed_min.tolist(), placed_max.tolist()]}
    check_clearance(placements, gap)
    return placements, {"bed_mm": [bed, bed], "gap_mm": gap, "layout_bounds_mm":
                        [[round(x0, 5), round(y0, 5)], [round(x0 + span_x, 5), round(y0 + span_y, 5)]]}


def check_clearance(placements: dict, gap: float) -> None:
    for a, b in itertools.combinations(placements, 2):
        amn, amx = np.array(placements[a]["bounds_mm"])
        bmn, bmx = np.array(placements[b]["bounds_mm"])
        dx = max(bmn[0] - amx[0], amn[0] - bmx[0], 0.0)
        dy = max(bmn[1] - amx[1], amn[1] - bmx[1], 0.0)
        demand(dx >= gap - 1e-5 or dy >= gap - 1e-5,
               f"{a}/{b}: less than {gap:g} mm XY clearance or intersecting")


def arrange_grid(objects: list[dict], bed: float, gap: float) -> tuple[dict, dict]:
    """Center the given print order in a two-column grid without rotating parts."""
    demand(2 <= len(objects) <= 4, "single-color plate needs two to four objects")
    widths = [max((o["info"]["size_mm"][0] for i, o in enumerate(objects) if i % 2 == col), default=0.0)
              for col in range(2)]
    rows = (len(objects) + 1) // 2
    heights = [max(o["info"]["size_mm"][1] for i, o in enumerate(objects) if i // 2 == row)
               for row in range(rows)]
    span_x, span_y = sum(widths) + gap, sum(heights) + gap * (rows - 1)
    demand(span_x <= bed + 1e-5 and span_y <= bed + 1e-5,
           f"{len(objects)} objects cannot fit {bed:g} x {bed:g} mm bed with {gap:g} mm grid gap")
    x0, y0 = (bed - span_x) / 2, (bed - span_y) / 2
    placements = {}
    for i, entry in enumerate(objects):
        col, row = i % 2, i // 2
        center_x = x0 + (widths[0] + gap if col else 0) + widths[col] / 2
        center_y = y0 + sum(heights[:row]) + gap * row + heights[row] / 2
        bounds = np.asarray(entry["info"]["bounds_mm"], dtype=float)
        tx, ty = np.array([center_x, center_y]) - bounds[:, :2].mean(axis=0)
        placed = bounds.copy()
        placed[:, :2] += [tx, ty]
        demand(abs(placed[0, 2]) <= 1e-4, f"{entry['name']}: STL minimum Z is not 0")
        demand((placed[0, :2] >= -1e-5).all() and (placed[1, :2] <= bed + 1e-5).all(),
               f"{entry['name']}: exceeds print bed")
        placements[entry["name"]] = {"slot": [row, col], "translation_mm": [float(tx), float(ty), 0.0],
                                      "bounds_mm": placed.tolist()}
    check_clearance(placements, gap)
    return placements, {"bed_mm": [bed, bed], "gap_mm": gap, "layout_bounds_mm":
                        [[round(x0, 5), round(y0, 5)], [round(x0 + span_x, 5), round(y0 + span_y, 5)]]}


def fmt(value: float) -> str:
    return format(float(value), ".9g")


def model_xml(objects: list[dict], colors: list[dict]) -> bytes:
    root = ET.Element(f"{{{NS}}}model", {"unit": "millimeter", "xml:lang": "en-US"})
    resources = ET.SubElement(root, f"{{{NS}}}resources")
    materials = ET.SubElement(resources, f"{{{NS}}}basematerials", {"id": "1"})
    for color in colors:
        ET.SubElement(materials, f"{{{NS}}}base", {"name": color["name"], "displaycolor": color["hex"].upper()})
    for object_id, entry in enumerate(objects, 2):
        vertices, faces = entry["mesh"]
        tx, ty, _ = entry["placement"]["translation_mm"]
        obj = ET.SubElement(resources, f"{{{NS}}}object", {"id": str(object_id), "type": "model",
            "name": entry["name"], "pid": "1", "pindex": str(entry["color_index"])})
        mesh = ET.SubElement(obj, f"{{{NS}}}mesh")
        vs = ET.SubElement(mesh, f"{{{NS}}}vertices")
        for x, y, z in vertices:
            ET.SubElement(vs, f"{{{NS}}}vertex", {"x": fmt(float(x) + tx), "y": fmt(float(y) + ty), "z": fmt(z)})
        ts = ET.SubElement(mesh, f"{{{NS}}}triangles")
        for a, b, c in faces:
            ET.SubElement(ts, f"{{{NS}}}triangle", {"v1": str(int(a)), "v2": str(int(b)), "v3": str(int(c))})
    build = ET.SubElement(root, f"{{{NS}}}build")
    for object_id, entry in enumerate(objects, 2):
        # PrusaSlicer's console import can ignore build-item XY transforms.
        # Store plate coordinates directly in each mesh so CLI and UI agree.
        ET.SubElement(build, f"{{{NS}}}item", {"objectid": str(object_id),
            "transform": "1 0 0 0 1 0 0 0 1 0 0 0"})
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def write_3mf(path: Path, objects: list[dict], colors: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    contents = ET.Element(f"{{{CT_NS}}}Types")
    ET.SubElement(contents, f"{{{CT_NS}}}Default", {"Extension": "rels", "ContentType": "application/vnd.openxmlformats-package.relationships+xml"})
    ET.SubElement(contents, f"{{{CT_NS}}}Default", {"Extension": "model", "ContentType": "application/vnd.ms-package.3dmanufacturing-3dmodel+xml"})
    rels = ET.Element(f"{{{REL_NS}}}Relationships")
    ET.SubElement(rels, f"{{{REL_NS}}}Relationship", {"Target": "/3D/3dmodel.model", "Id": "rel0", "Type": "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"})
    payloads = {"[Content_Types].xml": ET.tostring(contents, encoding="utf-8", xml_declaration=True),
                "_rels/.rels": ET.tostring(rels, encoding="utf-8", xml_declaration=True),
                "3D/3dmodel.model": model_xml(objects, colors)}
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(prefix=path.stem + "-", suffix=".3mf", dir=path.parent, delete=False) as temp:
            temp_path = Path(temp.name)
        with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as package:
            for name, data in payloads.items():
                package.writestr(name, data)
        os.replace(temp_path, path)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def verify_3mf(path: Path, objects_expected: list[dict], colors_expected: list[dict], bed: float, gap: float) -> dict:
    with zipfile.ZipFile(path) as package:
        demand(package.testzip() is None, f"{path.name}: corrupt ZIP member")
        names = set(package.namelist())
        demand({"[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model"} <= names,
               f"{path.name}: missing required 3MF package member")
        root = ET.fromstring(package.read("3D/3dmodel.model"))
    demand(root.get("unit") == "millimeter", f"{path.name}: 3MF unit is not millimeter")
    objects = root.findall(f"./{{{NS}}}resources/{{{NS}}}object")
    items = root.findall(f"./{{{NS}}}build/{{{NS}}}item")
    demand(len(objects) == len(items) == len(objects_expected), f"{path.name}: wrong object/build-item count")
    materials = root.findall(f"./{{{NS}}}resources/{{{NS}}}basematerials")
    demand(len(materials) == 1 and materials[0].get("id") == "1", f"{path.name}: missing basematerials resource")
    colors = [{"name": x.get("name"), "hex": x.get("displaycolor")} for x in materials[0].findall(f"{{{NS}}}base")]
    demand(colors == [{"name": c["name"], "hex": c["hex"].upper()} for c in colors_expected],
           f"{path.name}: material names or display colors changed")
    by_id = {o.get("id"): o for o in objects}
    expected_by_name = {o["name"]: o for o in objects_expected}
    demand(len(expected_by_name) == len(objects_expected), f"{path.name}: expected object names are not unique")
    seen = set()
    reloaded = {}
    for item in items:
        object_id = item.get("objectid")
        demand(object_id in by_id, f"{path.name}: build references missing object")
        obj = by_id[object_id]
        name = obj.get("name")
        demand(name in expected_by_name and name not in seen, f"{path.name}: missing or duplicate part name")
        seen.add(name)
        entry = expected_by_name[name]
        demand(obj.get("pid") == "1" and obj.get("pindex") == str(entry["color_index"]),
               f"{path.name}/{name}: material assignment changed")
        vals = [float(x) for x in item.get("transform", "").split()]
        demand(vals == [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0],
               f"{path.name}/{name}: build transform is not identity")
        verts = np.array([[float(v.get(axis)) for axis in "xyz"] for v in obj.findall(f"./{{{NS}}}mesh/{{{NS}}}vertices/{{{NS}}}vertex")], dtype=np.float32)
        faces = np.array([[int(t.get(axis)) for axis in ("v1", "v2", "v3")] for t in obj.findall(f"./{{{NS}}}mesh/{{{NS}}}triangles/{{{NS}}}triangle")], dtype=np.int64)
        info = validate_mesh(verts, faces, f"{path.name}/{name}")
        source_v, source_f = entry["mesh"]
        expected = np.array(entry["placement"]["translation_mm"], dtype=np.float64)
        demand(faces.shape == source_f.shape and np.array_equal(faces, source_f) and verts.shape == source_v.shape and np.allclose(verts.astype(np.float64) - expected, source_v, rtol=0, atol=1e-5),
               f"{path.name}/{name}: source geometry or baked placement changed during 3MF round trip")
        bounds = np.array(info["bounds_mm"])
        demand(abs(bounds[0, 2]) <= 1e-4 and (bounds[0, :2] >= -1e-5).all() and (bounds[1, :2] <= bed + 1e-5).all(),
               f"{path.name}/{name}: saved mesh is off the bed or above Z=0")
        reloaded[name] = {"bounds_mm": bounds.tolist()}
    demand(seen == set(expected_by_name), f"{path.name}: part set is incomplete")
    check_clearance(reloaded, gap)
    external = "unavailable"
    try:
        scene = trimesh.load(path, force="scene")
        demand(set(scene.geometry) == set(expected_by_name) and len(scene.graph.nodes_geometry) == len(objects_expected),
               f"{path.name}: independent 3MF loader found wrong object set")
        for name in expected_by_name:
            loaded = scene.geometry[name]
            loaded_info = validate_mesh(np.asarray(loaded.vertices), np.asarray(loaded.faces),
                                        f"{path.name}/{name} (independent reader)")
            demand(loaded_info["triangles"] == len(expected_by_name[name]["mesh"][1]),
                   f"{path.name}/{name}: independent reader changed triangle count")
        expected_min = np.min([o["placement"]["bounds_mm"][0] for o in objects_expected], axis=0)
        expected_max = np.max([o["placement"]["bounds_mm"][1] for o in objects_expected], axis=0)
        demand(np.allclose(scene.bounds, [expected_min, expected_max], rtol=0, atol=1e-3),
               f"{path.name}: independent reader sees different plate bounds")
        external = "trimesh scene: valid named solids and matching plate bounds"
    except ModuleNotFoundError as exc:
        external = f"unavailable ({exc.name})"
    except CheckError:
        raise
    except Exception as exc:
        raise CheckError(f"{path.name}: independent 3MF reader failed: {exc}") from exc
    return {"zip_valid": True, "objects": len(objects), "build_items": len(items), "meshes_revalidated": True,
            "source_geometry_matches": True, "clearance_rechecked": True, "materials_rechecked": True,
            "materials": colors, "independent_reader": external}


def run(root: Path, bed: float, gap: float) -> dict:
    report = {"status": "ok", "bed_mm": [bed, bed], "required_gap_mm": gap, "variants": {}, "by_color": {}}
    all_meshes = {}
    for variant in VARIANTS:
        kit = {"status": "ok", "parts": {}}
        report["variants"][variant] = kit
        try:
            meshes = {}
            for name in PARTS:
                path = root / "Print" / variant / f"{name}.stl"
                demand(path.is_file(), f"missing {path}")
                vertices, faces = read_binary_stl(path)
                kit["parts"][name] = validate_mesh(vertices, faces, f"{variant}/{name}.stl")
                meshes[name] = (vertices, faces)
                all_meshes[(variant, name)] = (vertices, faces)
            placements, layout = arrange(kit["parts"], bed, gap)
            for name in PARTS:
                kit["parts"][name]["placement"] = {"slot": placements[name]["slot"],
                    "translation_mm": rounded(placements[name]["translation_mm"]),
                    "bounds_mm": [rounded(row) for row in placements[name]["bounds_mm"]]}
            kit["layout"] = layout
            output = root / "Print" / variant / f"{variant}.3mf"
            filament_map = filaments(variant)
            colors = [filament_map[name] for name in PARTS]
            objects = [{"name": name, "mesh": meshes[name], "placement": placements[name], "color_index": i}
                       for i, name in enumerate(PARTS)]
            write_3mf(output, objects, colors)
            kit["round_trip"] = verify_3mf(output, objects, colors, bed, gap)
            kit["output"] = str(output)
            kit["bytes"] = output.stat().st_size
        except (CheckError, OSError, ValueError, zipfile.BadZipFile) as exc:
            kit["status"] = "failed"
            kit["error"] = str(exc)
            report["status"] = "failed"

    # The black and white plates each hold one complete set and are printed twice.
    # Blue and red each contain the required two physical deck copies on one plate.
    plates = (
        ("Black-bases-print-twice", "Base", "Black", [(v, 1) for v in VARIANTS], 2),
        ("White-lids-print-twice", "Lid", "White", [(v, 1) for v in VARIANTS], 2),
        ("Blue-decks-print-once", "Deck", "Blue", [(v, c) for v in VARIANTS[1:] for c in (1, 2)], 1),
        ("Red-decks-print-once", "Deck", "Red", [(VARIANTS[0], c) for c in (1, 2)], 1),
    )
    for plate_name, part, color_name, instances, print_count in plates:
        plate = {"status": "ok", "print_count": print_count, "parts": {}}
        report["by_color"][plate_name] = plate
        try:
            entries = []
            for variant, copy in instances:
                demand((variant, part) in all_meshes, f"{plate_name}: missing checked {variant}/{part}.stl")
                color = filaments(variant)[part]
                demand(color["name"] == color_name, f"{plate_name}: inconsistent filament assignment")
                name = f"{variant} {part} copy {copy}"
                entries.append({"name": name, "variant": variant, "part": part, "copy": copy,
                                "mesh": all_meshes[(variant, part)],
                                "info": report["variants"][variant]["parts"][part], "color_index": 0})
            placements, layout = arrange_grid(entries, bed, gap)
            for entry in entries:
                name = entry["name"]
                entry["placement"] = placements[name]
                plate["parts"][name] = {"variant": entry["variant"], "part": part, "copy": entry["copy"],
                                         "placement": {"slot": placements[name]["slot"],
                                             "translation_mm": rounded(placements[name]["translation_mm"]),
                                             "bounds_mm": [rounded(row) for row in placements[name]["bounds_mm"]]}}
            plate["layout"] = layout
            plate["color"] = color
            output = root / "Print" / "By-color" / f"{plate_name}.3mf"
            write_3mf(output, entries, [color])
            plate["round_trip"] = verify_3mf(output, entries, [color], bed, gap)
            plate["output"] = str(output)
            plate["bytes"] = output.stat().st_size
        except (CheckError, OSError, ValueError, zipfile.BadZipFile) as exc:
            plate["status"] = "failed"
            plate["error"] = str(exc)
            report["status"] = "failed"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="enclosures directory (default: parent of source)")
    parser.add_argument("--bed", type=float, default=180.0, help="square bed dimension in mm")
    parser.add_argument("--gap", type=float, default=5.0, help="minimum XY part clearance in mm")
    args = parser.parse_args()
    if not (math.isfinite(args.bed) and math.isfinite(args.gap) and args.bed > 0 and args.gap > 0):
        parser.error("--bed and --gap must be finite positive numbers")
    result = run(args.root.resolve(), args.bed, args.gap)
    report_path = args.root.resolve() / "source" / "plate-check.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summary = {"status": result["status"], "report": str(report_path),
               "variants": {name: {"status": info["status"],
                                   **({"error": info["error"]} if "error" in info else {"output": info["output"]})}
                            for name, info in result["variants"].items()},
               "by_color": {name: {"status": info["status"],
                                   **({"error": info["error"]} if "error" in info else {"output": info["output"]})}
                            for name, info in result["by_color"].items()}}
    print(json.dumps(summary, indent=2))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
