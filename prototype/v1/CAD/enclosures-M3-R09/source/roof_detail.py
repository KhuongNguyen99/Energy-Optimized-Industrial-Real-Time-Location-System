"""Compare Tag-300 W3 hook roots from the R07 and R09 print meshes."""

from pathlib import Path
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
OLD = ROOT.parent / "enclosures-M3-R07"
PAPER, INK, MOLD = "#fbfcfc", "#173244", "#286076"
TEAL, MUTED, RULE = "#007d77", "#56707c", "#ccdcdf"
OLD_LINE, RED = "#9c6970", "#de5141"


def metadata(root):
    data = json.loads((root / "source/scene/Tag-300/layout.json").read_text())
    hook = next(h for h in data["retainers"] if h["kind"] == "base"
                and h["wire"] == "W3" and h["root"] == 1)
    mesh = trimesh.load_mesh(root / "Print/Tag-300/Base.stl")
    return data, hook, mesh


def cut(mesh, normal, point, project, clip):
    edges = trimesh.intersections.mesh_plane(mesh, normal, point)
    if len(edges) == 0:
        raise ValueError("No mesh intersection")
    points = project(edges)
    regions = [p.intersection(clip) for p in
               polygonize(LineString(edge) for edge in points.round(5))]
    regions = [p for p in regions if p.area > .05]
    if not regions:
        raise ValueError("Mesh section did not close")
    return max(regions, key=lambda p: p.area)


def transverse(data, hook, mesh):
    # Root-positive arm, through its axial center. Convert the print mesh
    # coordinates to local wire coordinates for the two-way comparison.
    v = data["end"] - hook["v"]
    x = hook["x"] - data["left"]
    return cut(mesh, [0, 1, 0], [0, v, 0],
               lambda e: np.stack((x - e[:, :, 0], e[:, :, 2] - hook["z"]), axis=-1),
               box(-3.65, -2.05, 3.65, 2.45))


def footprint(data, hook, mesh):
    # The cut 1.3 mm below the wire datum exposes the plinth and arm roots.
    # The gap moves by 0.25 mm. Align on the unchanged outside ends.
    ends = [r for r in data["retainers"] if r["kind"] == "base" and r["wire"] == "W3"]
    start = min(i["v"]-i["length"]/2 for i in ends)
    stop = max(i["v"]+i["length"]/2 for i in ends)
    assert (start, stop) == (26., 34.5)
    mid = (start+stop)/2
    x = hook["x"] - data["left"]
    return cut(mesh, [0, 0, 1], [0, 0, hook["z"] - 1.3],
               lambda e: np.stack((data["end"] - e[:, :, 1] - mid,
                                   x - e[:, :, 0]), axis=-1),
               box(-4.65, -3.5, 4.65, 3.5))


def polygon(ax, region):
    ax.fill(*region.exterior.xy, facecolor=MOLD, edgecolor=INK, lw=1.3, zorder=2)
    for hole in region.interiors:
        ax.fill(*hole.xy, facecolor=PAPER, edgecolor=INK, lw=1.1, zorder=3)


def panel(fig, col, root, old_plan=None):
    data, hook, mesh = metadata(root)
    cross = transverse(data, hook, mesh)
    plan = footprint(data, hook, mesh)
    x = .052 + col * .474
    fig.text(x, .865, "R07  /  prior W3" if col == 0 else "R09  /  equal-arm W3",
             color=TEAL, fontsize=17, weight="bold")
    fig.text(x, .822, "Actual Base.stl center cuts", color=MUTED, fontsize=10)

    ax = fig.add_axes([x, .56, .416, .215], facecolor=PAPER)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(-3.65, 3.65)
    ax.set_ylim(-2.05, 2.45)
    ax.axis("off")
    polygon(ax, cross)
    ax.add_patch(Circle((0, 0), data["wire_od_mm"] / 2, fc=RED,
                        ec=PAPER, lw=1.4, zorder=4))
    ax.text(0, 0, "W3", ha="center", va="center", color=PAPER,
            size=9, weight="bold", zorder=5)
    fig.text(x, .536, "A   HOOK AT ARM CENTER  ·  SUPPORT CROPPED BELOW", color=MUTED,
             fontsize=9, weight="bold")

    ax = fig.add_axes([x, .165, .416, .306], facecolor=PAPER)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(-4.65, 4.65)
    ax.set_ylim(-3.5, 3.5)
    ax.axis("off")
    polygon(ax, plan)
    if old_plan is not None:
        ax.plot(*old_plan.exterior.xy, color=OLD_LINE, lw=1.8,
                dashes=(4, 3), zorder=5)
    ax.plot([-4.4, 4.4], [0, 0], color=RED, lw=1.35,
            dashes=(3, 2), zorder=4)
    ax.text(0, .25, "wire axis", color=PAPER, fontsize=8, ha="center", zorder=6)
    fig.text(x, .127, "B   PLATFORM + ARM ROOTS  ·  PLAN CUT", color=MUTED,
             fontsize=9, weight="bold")
    return plan


def main():
    fig = plt.figure(figsize=(15, 8.3), dpi=130, facecolor=PAPER)
    fig.text(.052, .952, "Tag-300 W3  /  root change", color=INK,
             fontsize=25, weight="bold")
    fig.text(.95, .958, "R09  ·  PRINT MESH COMPARISON", color=TEAL,
             fontsize=10.5, weight="bold", ha="right")
    fig.add_artist(Line2D([.052, .95], [.904, .904], transform=fig.transFigure,
                          color=RULE, lw=1))
    old_plan = panel(fig, 0, OLD)
    panel(fig, 1, ROOT, old_plan)
    fig.add_artist(Line2D([.052, .95], [.095, .095], transform=fig.transFigure,
                          color=RULE, lw=1))
    fig.text(.052, .048, "R09   ·   2.75 mm arms · 3.0 mm gap · 1.85 mm flush uprights · tapered platform",
             color=INK, fontsize=10, weight="bold")
    fig.text(.95, .048, "Dashed outline = R07 platform", color=OLD_LINE,
             fontsize=9.5, ha="right")
    output = ROOT / "Roof-detail.png"
    fig.savefig(output, facecolor=PAPER)
    plt.close(fig)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
