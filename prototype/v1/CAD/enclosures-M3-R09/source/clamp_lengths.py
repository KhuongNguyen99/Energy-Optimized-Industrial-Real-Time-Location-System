"""Dimension the alternating base C-clamp spans from R09 layout.json files."""

from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D


ROOT = Path(__file__).resolve().parents[1]
PAPER, INK, MUTED = "#fbfcfc", "#173244", "#5b7180"
TEAL, BLUE, RULE = "#007d77", "#286076", "#ccdcdf"
WIRE, WIRE_EDGE = "#e7a99f", "#bd6d62"


def pair(kit, wire, kind="base"):
    data = json.loads((ROOT / "source/scene" / kit / "layout.json").read_text())
    hooks = [h for h in data["retainers"] if h["kind"] == kind and h["wire"] == wire][:2]
    assert len(hooks) == 2 and {h["root"] for h in hooks} == {-1, 1}
    spans = sorted([(h["station"] - h["length"] / 2,
                     h["station"] + h["length"] / 2, h) for h in hooks],
                   key=lambda row: row[0])
    origin = spans[0][0]
    spans = [(lo - origin, hi - origin, h) for lo, hi, h in spans]
    gap = spans[1][0] - spans[0][1]
    assert abs(gap - hooks[0]["gap"]) < 1e-8
    return spans, gap, spans[-1][1], data["wire_od_mm"]


def dimension(ax, x0, x1, y, label, label_y, color=INK):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle="<->",
                                 mutation_scale=9, linewidth=1.1,
                                 color=color, zorder=6))
    ax.text((x0 + x1) / 2, label_y, label, ha="center", va="center",
            size=11, color=color, weight="bold", zorder=7)
    for x in (x0, x1):
        ax.plot([x, x], [y - .25, y + .25], color=color, lw=.9, zorder=5)


def card(fig, index, title, subtitle, kit, wire, kind="base"):
    spans, gap, total, od = pair(kit, wire, kind)
    left = .034 + index * .237
    fig.text(left, .746, title, color=TEAL, fontsize=14, weight="bold")
    fig.text(left, .702, subtitle, color=MUTED, fontsize=9)
    ax = fig.add_axes([left, .188, .221, .466], facecolor=PAPER)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(total/2-6.,total/2+6.)
    ax.set_ylim(-8.2, 8.2)
    ax.axis("off")

    # Axial lengths and relative side alternation are taken directly from the
    # layout. The clear center band depicts the wire(s) at their actual pitch.
    pitch=spans[0][2].get('pair', 0.)
    centers = [-pitch/2, pitch/2] if pitch else [0.]
    for center in centers:
        dark = pitch and center < 0
        ax.add_patch(Rectangle((-2., center - od / 2), total + 4., od,
                               fc='#485866' if dark else WIRE, ec=INK if dark else WIRE_EDGE, lw=.8, zorder=1))

    for number, (lo, hi, hook) in enumerate(spans, 1):
        side = -hook["root"]
        reach = hook["width"] / 2
        nose=.45 if pitch else .36
        near = pitch/2+(1.21875+2.25*nose-hook["height_mm"])/.75-nose
        y0, y1 = (near, reach) if side > 0 else (-reach, -near)
        for x in [lo,hi]:
            ax.plot([x,x],[y1+.08,5.4 if x in (0,total) else 6.8],lw=.65,color=RULE,zorder=0)
            if x in (0,total):
                ax.plot([x,x],[y0-.08,-6.15],lw=.65,color=RULE,zorder=0)
        ax.add_patch(Rectangle((lo, y0), hi - lo, y1 - y0,
                               fc=BLUE, ec=INK, lw=1.1, zorder=3))
        ax.text((lo + hi) / 2, (y0 + y1) / 2, str(number),
                color=PAPER, ha="center", va="center", size=8,
                weight="bold", zorder=4)

    a, b = spans
    dimension(ax, a[0], a[1], 5.55, f"{a[1]-a[0]:.2f} mm" if wire == "W3" and kit == "Tag-300" else f"{a[1]-a[0]:.1f} mm", 6.15)
    dimension(ax, a[1], b[0], 6.85, f"{gap:.1f} mm gap", 7.45, TEAL)
    dimension(ax, b[0], b[1], 5.55, f"{b[1]-b[0]:.2f} mm" if wire == "W3" and kit == "Tag-300" else f"{b[1]-b[0]:.1f} mm", 6.15)
    dimension(ax, 0, total, -6.35, f"{total:.1f} mm end to end", -7.15, TEAL)
    fig.text(left, .149, "TOP VIEW  ·  WIRE AXIS →", color=MUTED,
             fontsize=8, weight="bold")
    return total


def main():
    w3, w3_gap, _, _ = pair("Tag-300", "W3")
    assert [round(hi - lo, 3) for lo, hi, _ in w3] == [2.75, 2.75]
    assert abs(w3_gap - 3.0) < 1e-8
    assert all(abs(h["wall_mm"] - 1.85) < 1e-8 for _, _, h in w3)
    fig = plt.figure(figsize=(16.0, 6.4), dpi=130, facecolor=PAPER)
    fig.text(.034, .917, "Alternating C-clamp lengths", color=INK,
             fontsize=24, weight="bold")
    fig.text(.961, .923, "R09  ·  AXIAL DIMENSIONS FROM LAYOUT",
             color=TEAL, fontsize=10.5, weight="bold", ha="right")
    fig.text(.034, .851, "Measure each hook along the wire. The gap is the clear space between the arms.",
             color=MUTED, fontsize=11)
    fig.add_artist(Line2D([.034, .962], [.813, .813], transform=fig.transFigure,
                          color=RULE, lw=1))
    actual = [card(fig, 0, "10.5 mm", "Tag-300  /  W1–W2 · unchanged", "Tag-300", "W1/W2"),
              card(fig, 1, "8.5 mm", "Tag-300  /  W3 · equal arms", "Tag-300", "W3"),
              card(fig, 2, "6.1 mm", "Anchor-800  /  W3 · unchanged", "Anchor-800", "W3"),
              card(fig, 3, "8.5 mm", "Tag-300  /  W4 deck · unchanged", "Tag-300", "W4", "deck")]
    assert all(abs(x - expected) < 1e-8 for x, expected in zip(actual, [10.5, 8.5, 6.1, 8.5]))
    fig.add_artist(Line2D([.034, .962], [.116, .116], transform=fig.transFigure,
                          color=RULE, lw=1))
    fig.text(.034, .061, "Blue rectangles mark hook positions. All dimensions match R08. The Tag-300 W3 pair has a centered 3.0 mm gap.",
             color=MUTED, fontsize=9.5)
    output = ROOT / "Clamp-lengths.png"
    fig.savefig(output, facecolor=PAPER)
    plt.close(fig)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
