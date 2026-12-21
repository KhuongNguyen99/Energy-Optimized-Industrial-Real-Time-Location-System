"""Read-only geometric audit of F.Cu SPI routes over an actual filled return plane.

Run with normal Python + shapely; --kicad-python points to KiCad's bundled Python.
The board must have been filled and saved beforehand. No board is modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys


def export_board(args):
    import pcbnew as pcb
    board = pcb.LoadBoard(str(args.board.resolve()))
    layer = next((i for i in range(pcb.PCB_LAYER_ID_COUNT)
                  if board.GetLayerName(i) == args.layer), None)
    if layer is None:
        raise ValueError(f"Unknown layer {args.layer}")
    mm = lambda x: float(x) / 1e6
    xy = lambda p: [mm(p.x), mm(p.y)]

    def polygons(source):
        p = pcb.SHAPE_POLY_SET(source)
        p.Unfracture()
        def contour(c):
            return [xy(c.CPoint(k)) for k in range(c.PointCount())]
        return [{"shell": contour(p.COutline(i)),
                 "holes": [contour(p.CHole(i, j)) for j in range(p.HoleCount(i))]}
                for i in range(p.OutlineCount())]

    def copper(item, on_layer):
        p = pcb.SHAPE_POLY_SET()
        item.TransformShapeToPolygon(p, on_layer, 0, 1000, pcb.ERROR_INSIDE)
        return polygons(p)

    result = {"board": str(args.board.resolve()), "layer": args.layer,
              "copper_layers": board.GetCopperLayerCount(), "zones": [],
              "ground_copper": [], "drills": [], "routes": [], "terminals": []}
    is_ground = lambda n: re.search(args.ground_regex, n, re.I) is not None
    is_signal = lambda n: re.search(args.net_regex, n, re.I) is not None
    for z in board.Zones():
        if is_ground(z.GetNetname()) and z.GetLayerSet().Contains(layer):
            result["zones"].append({"net": z.GetNetname(), "filled": z.IsFilled(),
                                    "polygons": polygons(z.GetFilledPolysList(layer))})
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetDrillSizeX() > 0 or pad.GetDrillSizeY() > 0:
                p = pcb.SHAPE_POLY_SET()
                pad.TransformHoleToPolygon(p, 0, 1000, pcb.ERROR_OUTSIDE)
                result["drills"] += polygons(p)
            if is_ground(pad.GetNetname()) and pad.GetLayerSet().Contains(layer):
                result["ground_copper"] += copper(pad, layer)
            if is_signal(pad.GetNetname()) and pad.GetLayerSet().Contains(pcb.F_Cu):
                result["terminals"].append({"net": pad.GetNetname(),
                                            "name": f"{fp.GetReference()}.{pad.GetNumber()}",
                                            "on_return_layer": pad.GetLayerSet().Contains(layer),
                                            "polygons": copper(pad, pcb.F_Cu)})
    for track in board.GetTracks():
        if isinstance(track, pcb.PCB_VIA):
            if track.GetLayerSet().Contains(layer):
                # Native hole geometry is exported as a circle; expanded by 1 um
                # in the analysis so approximation cannot overclaim coverage.
                result["drills"].append({"circle": xy(track.GetPosition()),
                                         "radius": mm(track.GetDrillValue()) / 2})
            if is_ground(track.GetNetname()) and track.GetLayerSet().Contains(layer):
                result["ground_copper"] += copper(track, layer)
            if is_signal(track.GetNetname()) and track.GetLayerSet().Contains(pcb.F_Cu):
                result["terminals"].append({"net": track.GetNetname(), "name": "signal via",
                                            "on_return_layer": track.GetLayerSet().Contains(layer),
                                            "polygons": copper(track, pcb.F_Cu)})
            continue
        if is_ground(track.GetNetname()) and track.GetLayer() == layer:
            result["ground_copper"] += copper(track, layer)
        if track.GetLayer() != pcb.F_Cu or not is_signal(track.GetNetname()):
            continue
        points = [xy(track.GetStart()), xy(track.GetEnd())]
        if isinstance(track, pcb.PCB_ARC):
            center = xy(track.GetCenter())
            radius = mm(track.GetRadius())
            start = track.GetArcAngleStart().AsRadians()
            sweep = track.GetAngle().AsRadians()
            count = max(8, math.ceil(abs(sweep) * radius / 0.01))
            points = [[center[0] + radius * math.cos(start + sweep * k / count),
                       center[1] + radius * math.sin(start + sweep * k / count)]
                      for k in range(count + 1)]
        result["routes"].append({"net": track.GetNetname(), "points": points,
                                  "width": mm(track.GetWidth()),
                                  "uuid": track.m_Uuid.AsString()})
    outline = pcb.SHAPE_POLY_SET()
    if board.GetBoardPolygonOutlines(outline, False):
        result["board_outline"] = polygons(outline)
    args.export.write_text(json.dumps(result), encoding="utf-8")


def analyze(args, raw):
    from shapely import make_valid
    from shapely.geometry import GeometryCollection, LineString, Point, Polygon
    from shapely.ops import unary_union

    def shape(items):
        output = []
        for p in items:
            if "circle" in p:
                geom = Point(p["circle"]).buffer(p["radius"] + 0.001, quad_segs=64)
            else:
                geom = Polygon(p["shell"], p["holes"])
            if not geom.is_valid:
                geom = make_valid(geom)
            output.append(geom)
        return unary_union(output)

    def pieces(geom, kind):
        if geom.is_empty:
            return []
        if geom.geom_type in kind:
            return [geom]
        return [child for g in getattr(geom, "geoms", []) for child in pieces(g, kind)]

    if not raw["zones"] or not all(z["filled"] and z["polygons"] for z in raw["zones"]):
        raise ValueError(f"No complete saved GND zone fill found on {args.layer}; fill and save the board first")
    ground = shape([p for z in raw["zones"] for p in z["polygons"]] + raw["ground_copper"])
    ground = ground.difference(shape(raw["drills"]))
    if raw.get("board_outline"):
        ground = ground.intersection(shape(raw["board_outline"]))
    components = sorted(pieces(ground, {"Polygon"}), key=lambda g: g.area, reverse=True)
    if not components or not raw["routes"]:
        raise ValueError("Missing return copper or matching F.Cu routes")
    main_ground = components[0]
    terminals = {}
    for t in raw["terminals"]:
        terminals.setdefault(t["net"], []).extend(t["polygons"])
    terminals = {net: shape(items) for net, items in terminals.items()}
    terminal_details = [(t["net"], t["name"], t["on_return_layer"], shape(t["polygons"]))
                        for t in raw["terminals"]]
    route_groups = {}
    for route in raw["routes"]:
        route_groups.setdefault(route["net"], []).append(route)

    def audit_net(net, routes, plane):
        terminal = terminals.get(net, GeometryCollection())
        lines = unary_union([LineString(r["points"]) for r in routes])
        outside_terminals = lines.difference(terminal)
        raw_missing = lines.difference(plane)
        missing = outside_terminals.difference(plane)
        full_width = unary_union([LineString(r["points"]).buffer(r["width"] / 2,
                                   cap_style=2, join_style=2) for r in routes]).difference(terminal)
        margin_area = unary_union([LineString(r["points"]).buffer(r["width"] / 2 + args.margin,
                                   cap_style=2, join_style=2) for r in routes]).difference(terminal)
        gaps = []
        gap_pieces = pieces(missing, {"LineString"})
        # Group connected pieces so a route corner within a terminal antipad
        # is classified as the same gap, rather than an unrelated interior gap.
        groups = []
        for line in gap_pieces:
            touching = [i for i, group in enumerate(groups) if group.distance(line) <= args.tolerance]
            merged = unary_union([line] + [groups[i] for i in touching])
            groups = [g for i, g in enumerate(groups) if i not in touching] + [merged]
        interior_gap_length = 0.0
        terminal_gap_length = 0.0
        for group in groups:
            adjacent = [(name, on_layer) for tnet, name, on_layer, geom in terminal_details
                        if tnet == net and group.distance(geom) <= args.tolerance]
            classification = ("terminal-clearance-adjacent" if any(p[1] for p in adjacent)
                              else "signal-terminal-adjacent-void" if adjacent
                              else "interior-route-gap")
            if adjacent:
                terminal_gap_length += group.length
            else:
                interior_gap_length += group.length
            for line in pieces(group, {"LineString"}):
                if line.length < args.tolerance:
                    continue
                midpoint = line.interpolate(0.5, normalized=True)
                gaps.append({"length_mm": round(line.length, 6),
                             "classification": classification,
                             "adjacent_terminals": [name for name, _ in adjacent],
                             "start_mm": [round(v, 6) for v in line.coords[0]],
                             "end_mm": [round(v, 6) for v in line.coords[-1]],
                             "midpoint_mm": [round(midpoint.x, 6), round(midpoint.y, 6)],
                             "bbox_mm": [round(v, 6) for v in line.bounds]})
        width_missing = full_width.difference(plane)
        margin_missing = margin_area.difference(plane)
        width_gaps = []
        interior_width_area = 0.0
        for patch in pieces(width_missing, {"Polygon"}):
            adjacent = [name for tnet, name, _, geom in terminal_details
                        if tnet == net and patch.distance(geom) <= args.tolerance]
            if not adjacent:
                interior_width_area += patch.area
            if patch.area < 1e-5:
                continue
            width_gaps.append({"area_mm2": patch.area,
                               "classification": "terminal-adjacent" if adjacent else "interior-width-void",
                               "adjacent_terminals": adjacent,
                               "bbox_mm": list(patch.bounds),
                               "centroid_mm": [patch.centroid.x, patch.centroid.y]})
        return {"net": net, "segments": len(routes), "total_length_mm": lines.length,
                "terminal_excluded_length_mm": lines.length - outside_terminals.length,
                "evaluated_length_mm": outside_terminals.length,
                "raw_unsupported_length_mm": raw_missing.length,
                "unsupported_length_mm": missing.length,
                "terminal_adjacent_gap_length_mm": terminal_gap_length,
                "interior_gap_length_mm": interior_gap_length,
                "centerline_supported_percent": 100 * (1 - missing.length / outside_terminals.length)
                    if outside_terminals.length else None,
                "trace_width_supported_percent": 100 * (1 - width_missing.area / full_width.area)
                    if full_width.area else None,
                "margin_supported_percent": 100 * (1 - margin_missing.area / margin_area.area)
                    if margin_area.area else None,
                "centerline_continuous": missing.length <= args.tolerance,
                "trace_width_unsupported_area_mm2": width_missing.area,
                "interior_trace_width_unsupported_area_mm2": interior_width_area,
                "trace_width_voids": width_gaps,
                "margin_unsupported_area_mm2": margin_missing.area,
                "gaps": sorted(gaps, key=lambda g: g["length_mm"], reverse=True)}

    nets = [audit_net(net, routes, main_ground) for net, routes in sorted(route_groups.items())]
    for result in nets:
        combined = audit_net(result["net"], route_groups[result["net"]], ground)
        result["unsupported_over_all_ground_components_mm"] = combined["unsupported_length_mm"]
    report = {"board": raw["board"], "board_sha256": hashlib.sha256(args.board.read_bytes()).hexdigest(),
              "layer": args.layer, "top_layer": "F.Cu", "copper_layer_count": raw["copper_layers"],
              "margin_mm": args.margin, "tolerance_mm": args.tolerance,
              "ground_area_mm2": ground.area, "main_ground_area_mm2": main_ground.area,
              "ground_component_count": len(components),
              "ground_component_areas_mm2": [g.area for g in components],
              "all_centerlines_continuous": all(n["centerline_continuous"] for n in nets),
              "all_interior_centerlines_continuous": all(n["interior_gap_length_mm"] <= args.tolerance for n in nets),
              "all_interior_trace_width_supported": all(n["interior_trace_width_unsupported_area_mm2"] <= args.tolerance ** 2 for n in nets),
              "width_void_detail_area_threshold_mm2": 1e-5, "nets": nets}

    if args.self_test:
        # Cut a bounded 0.40 mm slot normal to a verified supported signal span.
        # It changes only a temporary geometry, never the PCB or exported source.
        candidates = []
        for net, routes in route_groups.items():
            terminal = terminals.get(net, GeometryCollection())
            for route in routes:
                supported = LineString(route["points"]).difference(terminal).intersection(main_ground)
                for piece in pieces(supported, {"LineString"}):
                    if piece.length > 1:
                        candidates.append((piece.length, net, piece))
        if not candidates:
            raise ValueError("No supported span >1 mm available for deliberate fault")
        _, net, line = max(candidates, key=lambda c: c[0])
        mid = line.interpolate(0.5, normalized=True)
        a = line.interpolate(line.length / 2 - 0.01)
        b = line.interpolate(line.length / 2 + 0.01)
        dx, dy = b.x - a.x, b.y - a.y
        norm = math.hypot(dx, dy)
        nx, ny = -dy / norm, dx / norm
        slot = LineString([(mid.x - nx, mid.y - ny), (mid.x + nx, mid.y + ny)]).buffer(0.2, cap_style=2)
        before = next(n for n in nets if n["net"] == net)
        after = audit_net(net, route_groups[net], main_ground.difference(slot))
        increase = after["unsupported_length_mm"] - before["unsupported_length_mm"]
        interior_increase = after["interior_gap_length_mm"] - before["interior_gap_length_mm"]
        passed = increase >= 0.35 and interior_increase >= 0.35 and not after["centerline_continuous"]
        report["deliberate_fault"] = {"detected": passed, "net": net,
            "slot_width_mm": 0.4, "slot_length_mm": 2.0,
            "slot_center_mm": [mid.x, mid.y], "slot_polygon_mm": list(slot.exterior.coords),
            "before_unsupported_mm": before["unsupported_length_mm"],
            "after_unsupported_mm": after["unsupported_length_mm"], "increase_mm": increase,
            "interior_gap_increase_mm": interior_increase}
        if not passed:
            raise AssertionError("Deliberate slot was not detected")

    output_json = args.output / "return_plane_results.json"
    output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md = ["# Filled return-plane geometry audit", "",
          f"Board: `{raw['board']}`", f"SHA-256: `{report['board_sha256']}`", "",
          f"F.Cu SPI routes over {args.layer}; saved filled polygons, GND pads/tracks/vias, physical drills and board outline.",
          f"{len(components)} connected ground copper component(s); largest {main_ground.area:.3f} mm² of {ground.area:.3f} mm² total.",
          "Coverage below is against the largest connected return-plane component. Other islands never count as continuous return.", "",
          "| Net | Route mm | Terminal excluded mm | Unsupported raw mm | Unsupported after terminals mm | Centerline % | Full trace width % | Width + margin % |",
          "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for n in nets:
        fmt = lambda value: "N/A" if value is None else f"{value:.4f}"
        md.append("| " + " | ".join([n["net"], fmt(n["total_length_mm"]), fmt(n["terminal_excluded_length_mm"]),
            fmt(n["raw_unsupported_length_mm"]), fmt(n["unsupported_length_mm"]), fmt(n["centerline_supported_percent"]),
            fmt(n["trace_width_supported_percent"]), fmt(n["margin_supported_percent"])]) + " |")
    md += ["", f"Margin is {args.margin:g} mm per side beyond physical trace width. Gap tolerance is {args.tolerance:g} mm.",
           "Terminal exclusion is restricted to that net's actual F.Cu pad/via copper projection, with no additional keepout radius. Raw gaps remain reported.",
           "An unsupported component touching a same-net terminal is labeled terminal-adjacent; this is a location classification, not an exemption or proof that a gap is harmless. Interior gaps touch no same-net terminal.",
           "Pad outlines are approximated inside copper by up to 0.001 mm; physical hole approximations are conservative. Arc centerlines use at most 0.01 mm chords.", ""]
    for n in nets:
        md += [f"## {n['net']}", "",
               f"Centerline continuous outside terminals: **{'YES' if n['centerline_continuous'] else 'NO'}**. Terminal-adjacent gaps: {n['terminal_adjacent_gap_length_mm']:.6f} mm; interior route gaps: {n['interior_gap_length_mm']:.6f} mm.",
               f"Interior unsupported area under the physical trace width: **{n['interior_trace_width_unsupported_area_mm2']:.8f} mm²**."]
        if n["gaps"]:
            md += ["", "| Gap mm | From XY mm | To XY mm | Classification | Adjacent terminal |", "|---:|---|---|---|---|"]
            for gap in n["gaps"]:
                md.append(f"| {gap['length_mm']:.6f} | {gap['start_mm']} | {gap['end_mm']} | {gap['classification']} | {', '.join(gap['adjacent_terminals'])} |")
        interior_width = [w for w in n["trace_width_voids"] if w["classification"] == "interior-width-void"]
        if interior_width:
            md += ["", "Interior voids beneath the physical trace width (even where the centerline stays covered):", "",
                   "| Area mm² | Bounding box min-X, min-Y, max-X, max-Y mm |", "|---:|---|"]
            for patch in interior_width:
                md.append(f"| {patch['area_mm2']:.8f} | {[round(v, 6) for v in patch['bbox_mm']]} |")
        md.append("")
    if report.get("deliberate_fault"):
        d = report["deliberate_fault"]
        md += ["## Deliberate fault", "", f"Detected: **{d['detected']}**. A temporary 0.40 × 2.00 mm slot at XY {d['slot_center_mm']} under {d['net']} increased unsupported line length from {d['before_unsupported_mm']:.6f} to {d['after_unsupported_mm']:.6f} mm. PCB unchanged.", ""]
    md += ["## Scope", "", "This is a geometric continuity and coverage check of saved fills, not a field solver or impedance/EMC certification. Coverage does not quantify return-current concentration, path inductance, crosstalk, reference transitions, connector return pins, or waveform quality. The checker cannot establish that saved fill is up to date; refill and save immediately before auditing. Narrow gaps below tolerance are still included in numeric totals."]
    (args.output / "return_plane_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    # Standalone SVG preserves the actual contours and displays unsupported spans.
    bounds = ground.union(unary_union([LineString(r["points"]) for r in raw["routes"]])).bounds
    x0, y0, x1, y1 = bounds
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0-1} {y0-1} {x1-x0+2} {y1-y0+2}">',
           '<rect x="-1000" y="-1000" width="2000" height="2000" fill="#fff"/>',
           ground.svg(fill_color="#dce8f3", opacity=1, scale_factor=0.05)]
    for net, routes in sorted(route_groups.items()):
        for r in routes:
            line = LineString(r["points"])
            svg.append(line.svg(stroke_color="#18824b", opacity=0.9, scale_factor=0.025))
            missing = line.difference(terminals.get(net, GeometryCollection())).difference(main_ground)
            if not missing.is_empty:
                svg.append(missing.svg(stroke_color="#e02424", opacity=1, scale_factor=0.10))
    svg.append('</svg>')
    (args.output / "return_plane_map.svg").write_text("\n".join(svg), encoding="utf-8")
    print(json.dumps({"report": str(output_json), "all_centerlines_continuous": report["all_centerlines_continuous"],
                      "nets": [{k: n[k] for k in ["net", "unsupported_length_mm", "centerline_supported_percent", "trace_width_supported_percent"]} for n in nets],
                      "deliberate_fault": report.get("deliberate_fault")}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    parser.add_argument("--layer", default="B.Cu")
    parser.add_argument("--net-regex", default=r"(^|/)(CS|MOSI|MISO|SCK|IRQ)(_HOST)?$")
    parser.add_argument("--ground-regex", default=r"(^|/)GND$")
    parser.add_argument("--margin", type=float, default=0.25)
    parser.add_argument("--tolerance", type=float, default=0.002)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "latest")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--kicad-python", default=str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/KiCad/10.0/bin/python.exe"))
    parser.add_argument("--export", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.export:
        export_board(args)
        return
    args.output.mkdir(parents=True, exist_ok=True)
    source = args.output / "exported_geometry.json"
    before = hashlib.sha256(args.board.read_bytes()).hexdigest()
    subprocess.run([args.kicad_python, str(Path(__file__).resolve()), str(args.board.resolve()),
                    "--layer", args.layer, "--net-regex", args.net_regex, "--ground-regex", args.ground_regex,
                    "--export", str(source.resolve())], check=True)
    analyze(args, json.loads(source.read_text(encoding="utf-8")))
    after = hashlib.sha256(args.board.read_bytes()).hexdigest()
    if before != after:
        raise RuntimeError("Board changed during audit; rerun on a stable saved board")


if __name__ == "__main__":
    main()
