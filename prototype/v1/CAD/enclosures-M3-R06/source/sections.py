"""Scaled sections of Tag-300 retainers from STL and slicer paths."""

from pathlib import Path

import json

import math



import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

import numpy as np

import trimesh

from matplotlib.lines import Line2D

from matplotlib.patches import Circle, Rectangle

from shapely.geometry import LineString, box

from shapely.ops import polygonize





ROOT = Path(__file__).resolve().parents[1]

KIT = "Tag-300"

data = json.loads((ROOT / "source" / "scene" / KIT / "layout.json").read_text())

checks = json.loads((ROOT / "checks" / "slice-check.json").read_text())["files"]

INK, MOLD, TEAL, MUTED = "#173244", "#23566a", "#047a76", "#5b7180"

RULE, PAPER, GOLD = "#cadcdd", "#ffffff", "#f4c363"

RED, BLACK = "#da5245", "#27333c"





def text(fig, x, y, value, size=10, color=INK, weight="normal", align="left"):

    fig.text(x, y, value, ha=align, va="center", size=size, color=color, weight=weight)





def rule(fig, y):

    fig.add_artist(Line2D([.038, .962], [y, y], transform=fig.transFigure,

                          lw=1, color=RULE))





def profile(mesh, hook, part, limits):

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

    if not len(edges):

        raise ValueError(f"No {part} mesh intersection for {hook['wire']}")

    polys = [p.intersection(box(*limits)) for p in

             polygonize(LineString(edge) for edge in points.round(5))]

    if not polys:

        raise ValueError(f"Open {part} mesh section for {hook['wire']}")

    return max(polys, key=lambda p: p.area)





def draw_profile(ax, polygon):

    areas = polygon.geoms if polygon.geom_type == "MultiPolygon" else [polygon]

    for area in areas:

        ax.fill(*area.exterior.xy, facecolor=MOLD, edgecolor=INK, lw=.75, zorder=2)

        for hole in area.interiors:

            ax.fill(*hole.xy, facecolor=PAPER, edgecolor=INK, lw=.75, zorder=3)





def draw_paths(ax, rows, hook, part):

    heights = [row["layer_z"] for row in rows]

    layer = min(np.diff(heights)) if len(heights) > 1 else .15

    offset = hook["z"] - data["split"] if part == "Deck" else hook["z"]

    for row in rows:

        z = row["layer_z"] - offset - layer / 2

        for distance in row["centers_mm"]:

            ax.scatter([hook["root"] * distance], [z], s=12, fc=GOLD,

                       ec=INK, lw=.18, zorder=5)





def wire(ax, x, color, label):

    ax.add_patch(Circle((x, 0), data["wire_od_mm"] / 2, fc=color,

                        ec=PAPER, lw=1.5, zorder=4))

    ax.text(x, 0, label, ha="center", va="center", size=9,

            color=PAPER, weight="bold", zorder=6)





def card(fig, mesh, part, hook, cut, index, limits):

    x = .038 + index * .477

    s = hook["root"]

    text(fig, x, .738, f"0{index + 1}    OPENS {'LEFT' if s == 1 else 'RIGHT'}",

         12, TEAL, "bold")

    text(fig, x + .447, .738, f"{hook['length']:g} mm along wire", 10, MUTED,

         align="right")

    ax = fig.add_axes([x, .273, .447, .416])

    ax.set_aspect("equal")

    ax.axis("off")

    draw_profile(ax, profile(mesh, hook, part, limits))

    draw_paths(ax, cut["section"], hook, part)

    if part == "Deck":

        wire(ax, 0, RED, "Ø1.4")

        ax.annotate("", xy=(-s * 1.0, .24), xytext=(-s * 2.45, .24),

                    arrowprops=dict(arrowstyle="-|>", lw=1.8, color=TEAL), zorder=7)

        ax.text(-s * 2.45, .53, "SIDE ENTRY", ha="center", va="center",

                color=TEAL, size=8.5, weight="bold")

        ax.add_patch(Rectangle((-3.30, 2.20), 6.60, .30,

                               fc="#e3eeee", ec="none", zorder=0))

        ax.text(0, 2.35, "PCB underside", ha="center", va="center", size=8,

                color=MUTED)

        ax.set(xlim=(-3.3, 3.3), ylim=(-1.42, 2.58))

    else:

        # Printer X is reversed here: W1 is left and W2 is right.

        wire(ax, -hook["pair"] / 2, RED, "W1")

        wire(ax, hook["pair"] / 2, BLACK, "W2")

        ax.annotate("", xy=(-s * 1.83, .31), xytext=(-s * 3.82, .31),

                    arrowprops=dict(arrowstyle="-|>", lw=1.8, color=TEAL), zorder=7)

        ax.text(-s * 2.8, .79, "SIDE ENTRY", ha="center", va="center",

                color=TEAL, size=8.5, weight="bold")

        ax.text(0, -1.45, "raised shelf", ha="center", va="center",

                color=PAPER, size=8.5, weight="bold", zorder=6)

        ax.set(xlim=(-5.36, 5.36), ylim=(-2.85, 4.02))

    text(fig, x, .241, "PRINTED SECTION", 8, MUTED, "bold")

    text(fig, x + .447, .241, "GOLD  /  SLICER PATH CENTERS", 8, MUTED,

         "bold", "right")





def drawing(part, wire_id, key, filename, title, subtitle, footer):

    hooks = [h for h in data["retainers"] if h["wire"] == wire_id

             and h["kind"].lower() == part.lower()][:2]

    cuts = checks[f"{KIT}/{part}.stl"][key][:2]

    assert len(hooks) == len(cuts) == 2

    assert {h["root"] for h in hooks} == {-1, 1}

    mesh = trimesh.load_mesh(ROOT / "Print" / KIT / f"{part}.stl")

    fig = plt.figure(figsize=(13.4, 6.65), dpi=150, facecolor=PAPER)

    text(fig, .038, .932, "UWB  /  R06   •   FDM 0.4 mm", 10, TEAL, "bold")

    text(fig, .962, .932, f"TAG 300  /  {wire_id}  •  {part.upper()} SECTION",

         9, MUTED, "bold", "right")

    text(fig, .038, .855, title, 23, INK, "bold")

    text(fig, .962, .851, subtitle, 10, MUTED, align="right")

    rule(fig, .795)

    limits = (-3.3, -1.42, 3.3, 2.58) if part == "Deck" else (-5.36, -2.85, 5.36, 4.02)

    for i, (hook, cut) in enumerate(zip(hooks, cuts)):

        card(fig, mesh, part, hook, cut, i, limits)

    rule(fig, .203)

    for x, heading, detail in footer:

        text(fig, x, .151, heading, 11, INK, "bold")

        text(fig, x, .093, detail, 9.5, MUTED)

    fig.savefig(ROOT / filename, facecolor=PAPER)

    plt.close(fig)

    print(f"Wrote {filename}: {[cut['layer_count'] for cut in cuts]} hook layers")





deck_hook = next(h for h in data["retainers"] if h["wire"] == "W4")

deck_layers = checks[f"{KIT}/Deck.stl"]["sections"][0]["layer_count"]

drawing("Deck", "W4", "sections", "Hook-sections.png",

        "Alternating C-hooks", "Actual W4 deck mesh  ·  dimensions in mm",

        [(.038, "1.40 mm upright wall", "1.85 mm wide at the foot"),

         (.372, f"{deck_layers} layers above deck",

          f"{deck_hook['height_mm']:.3f} mm hook height"),

         (.704, "Loose wire first", "Start at 60° in plan and turn to seat")])



base_hooks = [h for h in data["retainers"] if h["wire"] == "W1/W2"]

base_cuts = checks[f"{KIT}/Base.stl"]["base_sections"]

drawing("Base", "W1/W2", "base_sections", "Base-sections.png",

        "Paired base C-hooks", "Actual W1/W2 base mesh  ·  dimensions in mm",

        [(.038, "2 mm wire pitch", "Angle both wires 70° in plan"),

         (.372, f"{base_hooks[0]['gap']:g} mm axial hook gap",

          "3.00 mm at the support"),

         (.704, f"{base_cuts[0]['layer_count']} layers above wire center",

          f"{base_hooks[0]['height_mm']:.2f} mm hook height  /  Z {base_hooks[0]['z']:.2f}")])

