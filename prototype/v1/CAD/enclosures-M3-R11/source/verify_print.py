"""Cross-check R11 plate and 0.4 mm slice reports against current print files."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from plate import PARTS, VARIANTS, read_binary_stl


ROOT = Path(__file__).resolve().parents[1]
PRINT = ROOT / "Print"
JOBS = {
    "Black-bases-print-twice": ("Black", 2, Counter({(v, "Base"): 2 for v in VARIANTS})),
    "Anchor-bases-only": ("Black", 2, Counter({(v, "Base"): 2 for v in VARIANTS[1:]})),
    "White-lids-print-twice": ("White", 2, Counter({(v, "Lid"): 2 for v in VARIANTS})),
    "Red-deck-keepers-print-once": ("Red", 1, Counter({("Tag-300", p): 2 for p in ("Deck", "Keeper")})),
    "Blue-deck-keepers-print-twice": ("Blue", 2, Counter({(v, p): 2 for v in VARIANTS[1:] for p in ("Deck", "Keeper")})),
}
SLICER_ARGS = (
    "--nozzle-diameter 0.4 --layer-height 0.15 --first-layer-height 0.15 --perimeters 4 "
    "--perimeter-generator arachne --fill-density 25% --top-solid-layers 6 --bottom-solid-layers 6 "
    "--extrusion-width 0.45 --external-perimeter-extrusion-width 0.45 --perimeter-extrusion-width 0.45 "
    "--first-layer-extrusion-width 0.45 --skirts 0 --center 90,90 --no-support-material --export-gcode"
).split()


def upper_surface_z(path: Path, x: float, y: float) -> float:
    """Intersect a vertical line with STL triangles at a local XY groove station."""
    vertices, faces = read_binary_stl(path)
    t = vertices[faces].astype(np.float64)
    x0, y0 = t[:, 0, 0], t[:, 0, 1]
    ax, ay = t[:, 1, 0] - x0, t[:, 1, 1] - y0
    bx, by = t[:, 2, 0] - x0, t[:, 2, 1] - y0
    d = ax * by - ay * bx
    valid = np.abs(d) > 1e-10
    u = np.zeros(len(t)); v = np.zeros(len(t))
    u[valid] = ((x - x0[valid]) * by[valid] - (y - y0[valid]) * bx[valid]) / d[valid]
    v[valid] = (ax[valid] * (y - y0[valid]) - ay[valid] * (x - x0[valid])) / d[valid]
    inside = valid & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7)
    heights = t[inside, 0, 2] + u[inside] * (t[inside, 1, 2] - t[inside, 0, 2]) + v[inside] * (t[inside, 2, 2] - t[inside, 0, 2])
    assert len(heights) >= 2, (path, x, y, heights)
    assert abs(heights.min()) < 1e-4, (path, heights.min())
    return float(heights.max())


def run() -> dict:
    plates = json.loads((ROOT / "source" / "plate-check.json").read_text())
    slices = json.loads((ROOT / "checks" / "slice-check.json").read_text())
    assert plates["status"] == "ok"
    assert set(plates["variants"]) == set(VARIANTS)
    assert set(plates["by_color"]) == set(JOBS)
    assert plates["bed_mm"] == [180, 180] and plates["required_gap_mm"] >= 5
    expected_files = {f"{v}/{p}.stl" for v in VARIANTS for p in PARTS}
    expected_files |= {f"{v}/{v}.3mf" for v in VARIANTS}
    expected_files |= {f"By-color/{name}.3mf" for name in JOBS}
    assert set(slices["files"]) == expected_files
    assert slices["arguments"] == SLICER_ARGS
    for name, result in slices["files"].items():
        path = PRINT / name
        assert result["input_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest(), name
        assert not result["warnings"] and not result["islands"]["unsupported"], name
        assert not result["bridges"]["backing"]["spans_over_8_mm_unbacked"], name
        assert result["layers"] > 1 and result["last_z"] > 0, name
    alternate = slices["alternatives"]["top_bottom_8"]
    assert set(alternate["files"]) == {"Tag-300/Keeper.stl", "By-color/Red-deck-keepers-print-once.3mf"}
    for name, result in alternate["files"].items():
        assert result["input_sha256"] == hashlib.sha256((PRINT / name).read_bytes()).hexdigest(), name
        assert not result["warnings"] and not result["islands"]["unsupported"], name
        assert result["bridges"]["longest_mm"] == 0, name
    for variant, kit in plates["variants"].items():
        assert kit["status"] == "ok" and set(kit["parts"]) == set(PARTS)
        assert kit["round_trip"]["objects"] == 4
        for part in PARTS:
            assert abs(kit["parts"][part]["bounds_mm"][0][2]) < 1e-4
    for name, plate in plates["by_color"].items():
        color, count, expected = JOBS[name]
        assert plate["status"] == "ok" and plate["print_count"] == count
        assert plate["color"]["name"] == color
        assert plate["round_trip"]["objects"] == len(plate["parts"])
        actual = Counter()
        for part in plate["parts"].values():
            actual[(part["variant"], part["part"])] += count
        assert actual == expected, (name, actual, expected)
    # The two Anchor bases have four and two W3 clamp sites respectively.
    # Check the individual STLs, complete kits, and both black plates so that
    # every manufactured copy carries a sliced section at each site.
    anchor_w3 = {"Anchor-800": 4, "Anchor-2200": 2}
    w3_sections = {}
    for variant, count in anchor_w3.items():
        for name in (f"{variant}/Base.stl", f"{variant}/{variant}.3mf"):
            sections = slices["files"][name]["base_sections"]
            actual = [s for s in sections if s["wire"] == "W3"]
            assert len(actual) == count and all(s["layer_count"] >= 12 for s in actual), name
            w3_sections[name] = len(actual)
    for job in ("Black-bases-print-twice", "Anchor-bases-only"):
        name = f"By-color/{job}.3mf"
        sections = slices["files"][name]["base_sections"]
        actual = Counter(s["variant"] for s in sections
                         if s["wire"] == "W3" and s["variant"] in anchor_w3)
        assert actual == Counter(anchor_w3), (name, actual)
        w3_sections[name] = dict(actual)
    floors = {}
    w5_floors = {}
    switch_pads = {}
    for variant in VARIANTS:
        layout = json.loads((ROOT / "source" / "scene" / variant / "layout.json").read_text())
        path = PRINT / variant / "Deck.stl"
        # W4 straight run is between x=9.65 and x=38, at v=19.5.
        # x=35 stays clear of the two hook feet on this run.
        x, y = 35 - layout["left"], layout["end"] - 19.5
        z = upper_surface_z(path, x, y)
        assert 0.38 <= z <= 0.44, (variant, "W4 groove floor", z)
        floors[variant] = round(z, 4)
        riser = {"Tag-300": (24.64, 46.43), "Anchor-800": (17.8, 50.72),
                 "Anchor-2200": (49.48, 43.6)}[variant]
        # Sample W5 just past the JX/JM end, clear of the hook roots.
        wx = 11 + .05 * (riser[0] - 11)
        wv = 43.6 + .05 * (riser[1] - 43.6)
        wz = upper_surface_z(path, wx - layout["left"], layout["end"] - wv)
        expected_w5 = .30 if variant == "Anchor-800" else .41
        assert abs(wz - expected_w5) < .02, (variant, "W5 groove floor", wz)
        w5_floors[variant] = round(wz, 4)
        # The Keeper is turned over for printing: y is v - top.
        pad_z = upper_surface_z(PRINT / variant / "Keeper.stl", 49.2 - layout["left"], 19.5 - layout["top"])
        assert abs(pad_z - .60) < .02, (variant, "switch pad", pad_z)
        switch_pads[variant] = round(pad_z, 4)
    layout = json.loads((ROOT / "source" / "scene" / "Anchor-2200" / "layout.json").read_text())
    tips = {}
    for x in (36.685, 50.13):
        for v in (52.0, 58.9):
            z = upper_surface_z(PRINT / "Anchor-2200" / "Keeper.stl", x - layout["left"], v - layout["top"])
            assert abs(z - 9.45) < .03, ("Anchor-2200 edge tip", x, v, z)
            tips[f"x{x:g}_v{v:g}"] = round(z, 4)
    major = {name: {"longest_nominal_mm": info["bridges"]["longest_mm"],
                    "longest_unbacked_mm": info["bridges"]["backing"]["longest_unbacked_mm"],
                    "segments_over_8_mm_nominal": len(info["bridges"]["major_spans"])}
             for name, info in slices["files"].items() if info["bridges"]["major_spans"]}
    for name, info in slices["files"].items():
        if name.endswith(("/Deck.stl", "/Anchor-800/Keeper.stl", "/Anchor-2200/Keeper.stl")):
            assert not info["bridges"]["major_spans"], name
    plate_hashes = {name: hashlib.sha256((PRINT / name).read_bytes()).hexdigest()
                    for name in sorted(expected_files) if name.endswith(".3mf")}
    return {"status": "ok", "sliced_jobs": len(expected_files),
            "jobs": list(JOBS), "w4_groove_floor_mm": floors, "w5_groove_floor_mm": w5_floors,
            "anchor_w3_sliced_sections": w3_sections, "plate_sha256": plate_hashes,
            "print_settings": {"bed_mm": plates["bed_mm"], "gap_mm": plates["required_gap_mm"],
                               "slicer_arguments": slices["arguments"]},
            "keeper_switch_pad_z_mm": switch_pads, "anchor_2200_edge_tip_z_mm": tips,
            "bridges_over_sparse_infill": major,
            "tag_red_8_solid_layers": "sliced cleanly with no bridge infill"}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
