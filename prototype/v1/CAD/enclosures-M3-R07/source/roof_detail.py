"""Compare R07 C-hook roofs with R06 using actual STL center sections.

Run with the UWB CAD Python environment after R07 Print STLs and layouts exist.
The optional --preview-r06 flag writes a layout proof to work/ while R07 builds.
"""

from pathlib import Path
import argparse
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.lines import Line2D
import numpy as np
import trimesh
from shapely.geometry import LineString, box
from shapely.ops import polygonize


ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent / "enclosures-M3-R06"
PAPER = "#fbfcfc"
INK = "#173244"
MOLD = "#286076"
TEAL = "#007d77"
MUTED = "#56707c"
RULE = "#ccdcdf"
OLD_LINE = "#9c6970"
RED = "#de5141"
BLACK = "#25333f"


def section(root, part, wire):
    """Cut at a retainer's axial center, in the wire's local cross-section."""
    data = json.loads((root / "source/scene/Tag-300/layout.json").read_text())
    hook = next(h for h in data["retainers"] if h["kind"].lower() == part.lower()
                and h["wire"] == wire and h["root"] == 1)
    mesh = trimesh.load_mesh(root / "Print/Tag-300" / f"{part}.stl")
    if part == "Deck":
        edges = trimesh.intersections.mesh_plane(
            mesh, [1, 0, 0], [hook["x"] - data["left"], 0, 0])
        points = np.stack((data["end"] - hook["v"] - edges[:, :, 1],
                           edges[:, :, 2] - (hook["z"] - data["split"])), axis=-1)
    else:
        edges = trimesh.intersections.mesh_plane(
            mesh, [0, 1, 0], [0, data["end"] - hook["v"], 0])
        points = np.stack((hook["x"] - data["left"] - edges[:, :, 0],
                           edges[:, :, 2] - hook["z"]), axis=-1)
    if len(edges) == 0:
        raise ValueError(f"No {root.name} {part} / {wire} section")
    clip = box(-5.45, -1.42, 5.45, 3.55)
    polygons = [p.intersection(clip) for p in
                polygonize(LineString(edge) for edge in points.round(5))]
    if not polygons:
        raise ValueError(f"Open {root.name} {part} / {wire} section")
    region = max(polygons, key=lambda p: p.area)
    # W3 has a separate neighboring shelf in this plane. Keep the component
    # carrying the wire so the comparison is about the hook roof itself.
    if region.geom_type == "MultiPolygon":
        region = max(region.geoms, key=lambda p: p.area)
    return region, hook, data


def draw_polygon(ax, polygon):
    areas = polygon.geoms if polygon.geom_type == "MultiPolygon" else [polygon]
    for area in areas:
        ax.fill(*area.exterior.xy, facecolor=MOLD, edgecolor=INK, lw=1.05, zorder=2)
        for hole in area.interiors:
            ax.fill(*hole.xy, facecolor=PAPER, edgecolor=INK, lw=1.05, zorder=3)


def draw_changed_old(ax, old, new):
    """Only the superseded R06 contour: omit shared edges to keep the cut clear."""
    changed = old.boundary.difference(new.boundary.buffer(.065)).intersection(
        box(-5.45, .35, 5.45, 3.55))
    lines = changed.geoms if changed.geom_type == "MultiLineString" else [changed]
    for line in lines:
        if line.geom_type == "LineString" and line.length > .09:
            x, y = line.xy
            ax.plot(x, y, color=OLD_LINE, lw=1.7, dashes=(3, 2.5), zorder=7)


def add_wires(ax, wire, hook, data):
    radius = data["wire_od_mm"] / 2
    if wire == "W1/W2":
        wires = [(-hook["pair"] / 2, "W1", RED),
                 (hook["pair"] / 2, "W2", BLACK)]
    else:
        wires = [(0, wire, RED)]
    for x, label, color in wires:
        ax.add_patch(Circle((x, 0), radius, fc=color, ec=PAPER,
                            lw=1.5, zorder=5))
        ax.text(x, 0, label, ha="center", va="center", color=PAPER,
                size=8.5, weight="bold", zorder=6)


def main(preview=False):
    current = OLD if preview else ROOT
    cards = [("W1 / W2", "Base · paired wires", "Base", "W1/W2"),
             ("W3", "Base · single wire", "Base", "W3"),
             ("Deck", "W4 · representative deck hook", "Deck", "W4")]
    fig = plt.figure(figsize=(15.0, 6.0), dpi=130, facecolor=PAPER)
    fig.text(.036, .912, "Option B  /  soft bevel", color=INK,
             fontsize=24, fontweight="bold")
    fig.text(.964, .919, "R07  ·  ACTUAL STL CENTER SECTIONS",
             color=TEAL, fontsize=10.5, fontweight="bold", ha="right")
    fig.text(.036, .855, "The shallow slope joins two rounded edges across the C-hook family.",
             color=MUTED, fontsize=11)
    fig.add_artist(Line2D([.036, .964], [.816, .816], transform=fig.transFigure,
                          color=RULE, lw=1))

    for index, (title, subtitle, part, wire) in enumerate(cards):
        x = .036 + index * .318
        current_section, hook, data = section(current, part, wire)
        old_section, _, _ = section(OLD, part, wire)
        fig.text(x, .754, title, color=TEAL, fontsize=15, fontweight="bold")
        fig.text(x, .704, subtitle, color=MUTED, fontsize=10)
        ax = fig.add_axes([x, .185, .294, .473], facecolor=PAPER)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlim(-5.45, 5.45)
        ax.set_ylim(-1.42, 3.55)
        ax.axis("off")
        draw_polygon(ax, current_section)
        if not preview:
            draw_changed_old(ax, old_section, current_section)
        add_wires(ax, wire, hook, data)
        fig.text(x, .144, "CENTER CUT", color=MUTED, fontsize=8.5,
                 fontweight="bold")

    fig.add_artist(Line2D([.036, .964], [.113, .113], transform=fig.transFigure,
                          color=RULE, lw=1))
    fig.text(.036, .057, "Solid  R07 cut", color=INK, fontsize=10, fontweight="bold")
    fig.text(.215, .057, "Dashed  R06 roof", color=OLD_LINE, fontsize=10)
    fig.text(.964, .057, "Ø1.40 mm wire   ·   same scale in every view",
             color=MUTED, fontsize=10, ha="right")
    output = ROOT / ("work/drawing-preview.png" if preview else "Roof-detail.png")
    fig.savefig(output, facecolor=PAPER)
    plt.close(fig)
    print(f"Wrote {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview-r06", action="store_true")
    main(parser.parse_args().preview_r06)
