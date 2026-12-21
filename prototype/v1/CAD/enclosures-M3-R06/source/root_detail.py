"""R05/R06 first W1/W2 base-hook root, sectioned from the exported STLs.

Run from any directory. The R05 release must sit beside this R06 release.
"""

from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from matplotlib.patches import Circle, Polygon as PolygonPatch
from shapely.geometry import LineString, box
from shapely.ops import polygonize


R06 = Path(__file__).resolve().parents[1]
R05 = R06.parent / "enclosures-M3-R05"
PAPER = "#fbfcfc"
INK = "#173244"
MOLD = "#24596b"
RED = "#d7443b"
BLACK = "#27333c"
MUTED = "#5a7180"
RULE = "#c6d9dc"
TEAL = "#007e79"


def section(root):
    """Use the same mesh-plane and local-x convention as R05 sections.py."""
    data = json.loads((root / "source/scene/Tag-300/layout.json").read_text())
    hook = next(r for r in data["retainers"] if r["kind"] == "base"
                and r["wire"] == "W1/W2" and r["root"] == 1)
    mesh = trimesh.load_mesh(root / "Print/Tag-300/Base.stl")
    edges = trimesh.intersections.mesh_plane(
        mesh, [0, 1, 0], [0, data["end"] - hook["v"], 0])
    if not len(edges):
        raise ValueError(f"No section through the first W1/W2 hook in {root}")
    points = np.stack((hook["x"] - data["left"] - edges[:, :, 0],
                       edges[:, :, 2] - hook["z"]), axis=-1)
    clip = box(-5.38, -2.75, 5.70, 4.15)
    polygons = [p.intersection(clip) for p in
                polygonize(LineString(edge) for edge in points.round(5))]
    if not polygons:
        raise ValueError(f"Open mesh section in {root}")
    return max(polygons, key=lambda p: p.area), data, hook


def add_section(ax, polygon):
    areas = polygon.geoms if polygon.geom_type == "MultiPolygon" else [polygon]
    for area in areas:
        ax.add_patch(PolygonPatch(np.asarray(area.exterior.coords), closed=True,
                                  facecolor=MOLD, edgecolor=INK, linewidth=1.0,
                                  zorder=2))
        for hole in area.interiors:
            ax.add_patch(PolygonPatch(np.asarray(hole.coords), closed=True,
                                      facecolor=PAPER, edgecolor=INK,
                                      linewidth=1.0, zorder=3))


def add_wire(ax, x, color, label, radius):
    ax.add_patch(Circle((x, 0), radius, facecolor=color, edgecolor=PAPER,
                        linewidth=2.0, zorder=4))
    ax.text(x, 0, label, color=PAPER, ha="center", va="center",
            fontsize=13, fontweight="bold", zorder=5)


def add_dimension(ax, width):
    inner = 2.025
    outside = inner + width
    # The bold top line lies on the actual horizontal root at wire Z = 0.
    marker="#ff5748"
    ax.plot([inner, outside], [0, 0], color=marker, linewidth=4.2,
            solid_capstyle="butt", zorder=8)
    for x in (inner, outside):
        ax.plot([x, x], [-0.18, 0.18], color=marker, linewidth=2.3, zorder=9)
    ax.text((inner + outside) / 2, -.50, f"{width:.2f} mm",
            ha="center", va="center", color=PAPER, fontsize=13.6,
            fontweight="bold", zorder=10)


def main():
    sections = [("R05  /  ORIGINAL", *section(R05), 1.85),
                ("R06  /  WIDER ROOT", *section(R06), 3.00)]
    fig = plt.figure(figsize=(15.8, 8.0), dpi=108, facecolor=PAPER)
    fig.text(.05, .945, "TAG-300  /  FIRST W1–W2 BASE C-HOOK", color=TEAL,
             fontsize=12, fontweight="bold")
    fig.text(.05, .872, "Wider hook-to-support joint", color=INK,
             fontsize=27, fontweight="bold")
    fig.text(.95, .882, "Actual STL cross sections · dimensions in mm",
             color=MUTED, fontsize=11, ha="right")
    fig.add_artist(plt.Line2D([.05, .95], [.832, .832], transform=fig.transFigure,
                              color=RULE, linewidth=1.2))

    for index, (title, polygon, data, hook, width) in enumerate(sections):
        left = .05 + index * .465
        fig.text(left, .785, title, color=TEAL, fontsize=14,
                 fontweight="bold")
        fig.text(left, .738, "Root width at wire centerline", color=MUTED,
                 fontsize=10.5)
        ax = fig.add_axes([left, .215, .435, .50], facecolor=PAPER)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlim(-5.38, 5.70)
        ax.set_ylim(-2.75, 4.15)
        ax.axis("off")
        add_section(ax, polygon)
        add_wire(ax, -hook["pair"] / 2, RED, "W1", data["wire_od_mm"] / 2)
        add_wire(ax, hook["pair"] / 2, BLACK, "W2", data["wire_od_mm"] / 2)
        measured = polygon.intersection(LineString([(-.5,0),(5.4,0)])).length
        assert abs(width - measured)<.003, measured
        add_dimension(ax, measured)
        ax.text(-3.65, -2.42, "RAISED SUPPORT", color=PAPER,
                fontsize=9, fontweight="bold", zorder=6)

    fig.add_artist(plt.Line2D([.05, .95], [.182, .182], transform=fig.transFigure,
                              color=RULE, linewidth=1.2))
    fig.text(.05, .115, "+1.15 mm at the marked joint", color=INK,
             fontsize=17, fontweight="bold")
    fig.text(.51, .115, "62% wider  ·  same wire space", color=TEAL,
             fontsize=17, fontweight="bold")
    fig.text(.05, .055,
             "Red line marks the horizontal hook-to-support joint at the wire centerline. Both views use the same scale.",
             color=MUTED, fontsize=10.5)
    output = R06 / "Root-detail.png"
    fig.savefig(output, facecolor=PAPER)
    plt.close(fig)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
