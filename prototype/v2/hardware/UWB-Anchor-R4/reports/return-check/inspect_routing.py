"""Supplemental read-only M2.29-32 clearances and power trace-path audit."""
import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys


def export(path, output):
    import pcbnew as p
    b = p.LoadBoard(path)
    def xy(point):
        return [point.x / 1e6, point.y / 1e6]
    def polys(poly):
        poly = p.SHAPE_POLY_SET(poly)
        poly.Unfracture()
        def ring(r):
            return [xy(r.CPoint(i)) for i in range(r.PointCount())]
        return [{"shell": ring(poly.COutline(i)), "holes": [ring(poly.CHole(i,j)) for j in range(poly.HoleCount(i))]}
                for i in range(poly.OutlineCount())]
    items = []
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            for layer in [p.F_Cu, p.B_Cu]:
                if not pad.GetLayerSet().Contains(layer):
                    continue
                poly = p.SHAPE_POLY_SET()
                pad.TransformShapeToPolygon(poly, layer, 0, 1000, p.ERROR_OUTSIDE)
                items.append({"kind": "pad", "name": fp.GetReference() + "." + pad.GetNumber(),
                              "net": pad.GetNetname(), "layer": b.GetLayerName(layer),
                              "xy": xy(pad.GetPosition()), "polygons": polys(poly)})
    tracks = []
    for track in b.GetTracks():
        via = isinstance(track, p.PCB_VIA)
        for layer in [p.F_Cu, p.B_Cu]:
            if not track.GetLayerSet().Contains(layer):
                continue
            poly = p.SHAPE_POLY_SET()
            track.TransformShapeToPolygon(poly, layer, 0, 1000, p.ERROR_OUTSIDE)
            item = {"kind": "via" if via else "track", "name": track.m_Uuid.AsString(),
                    "net": track.GetNetname(), "layer": b.GetLayerName(layer), "polygons": polys(poly)}
            items.append(item)
        if not via:
            tracks.append({"net": track.GetNetname(), "layer": b.GetLayerName(track.GetLayer()),
                           "start": xy(track.GetStart()), "end": xy(track.GetEnd()),
                           "length_mm": track.GetLength() / 1e6, "width_mm": track.GetWidth() / 1e6})
    for zone in b.Zones():
        if not zone.GetNetname():
            continue
        for layer in [p.F_Cu, p.B_Cu]:
            if zone.GetLayerSet().Contains(layer):
                items.append({"kind": "zone", "name": "filled-zone", "net": zone.GetNetname(),
                              "layer": b.GetLayerName(layer), "polygons": polys(zone.GetFilledPolysList(layer))})
    output.write_text(json.dumps({"board": str(Path(path).resolve()),
                                 "board_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                                 "items": items, "tracks": tracks}), encoding="utf-8")


def inspect(raw, output):
    from shapely import make_valid
    from shapely.geometry import Polygon, Point
    from shapely.ops import unary_union, nearest_points
    import networkx as nx
    for item in raw["items"]:
        item["geom"] = unary_union([make_valid(Polygon(p["shell"], p["holes"])) for p in item.pop("polygons")])
    clearances = []
    for pad in [p for p in raw["items"] if p["kind"] == "pad" and p["name"] in ["M2.29", "M2.30", "M2.31", "M2.32"]]:
        for category in ["track", "any-copper"]:
            others = [i for i in raw["items"] if i["net"] != pad["net"] and i["layer"] == pad["layer"]
                      and (category == "any-copper" or i["kind"] in ["track", "via"])]
            closest = min(others, key=lambda i: i["geom"].distance(pad["geom"]))
            points = nearest_points(pad["geom"], closest["geom"])
            clearances.append({"pad": pad["name"], "layer": pad["layer"], "category": category,
                               "nearest_net": closest["net"], "nearest_item": closest["name"],
                               "nearest_kind": closest["kind"], "clearance_mm": pad["geom"].distance(closest["geom"]),
                               "nearest_xy_pair_mm": [[pt.x, pt.y] for pt in points]})
    power = []
    for net in ["/+3V3", "/+5V"]:
        tracks = [t for t in raw["tracks"] if t["net"] == net]
        graph = nx.Graph()
        key = lambda xy, layer: (round(xy[0], 5), round(xy[1], 5), layer)
        for track in tracks:
            start, end = key(track["start"], track["layer"]), key(track["end"], track["layer"])
            resistance = 1.724e-8 * (track["length_mm"] / 1000) / (track["width_mm"] / 1000 * 35e-6)
            graph.add_edge(start, end, length_mm=track["length_mm"], width_mm=track["width_mm"], ohms_35um=resistance)
        terminals = {}
        for item in [i for i in raw["items"] if i["net"] == net and i["kind"] in ["pad", "via"]]:
            touches = [n for n in graph if n[2] == item["layer"] and Point(n[0], n[1]).distance(item["geom"]) < 0.002]
            terminals.setdefault(item["name"], []).extend(touches)
        for points in terminals.values():
            for a in points:
                for b in points:
                    if a != b:
                        graph.add_edge(a, b, length_mm=0, width_mm=None, ohms_35um=0)
        named = {name: nodes[0] for name, nodes in terminals.items() if nodes and not name.count('-')}
        paths = []
        # Supply header to every load terminal: no claim that this identifies the electrical source.
        source = next((n for n in sorted(named) if n.startswith("M1.")), None)
        if source:
            for target in sorted(named):
                if target == source or not nx.has_path(graph, named[source], named[target]):
                    continue
                nodes = nx.shortest_path(graph, named[source], named[target], weight="ohms_35um")
                edges = [graph[a][b] for a, b in zip(nodes, nodes[1:])]
                paths.append({"from": source, "to": target, "length_mm": sum(e["length_mm"] for e in edges),
                              "min_width_mm": min((e["width_mm"] for e in edges if e["width_mm"]), default=None),
                              "ohms_35um_copper_20C": sum(e["ohms_35um"] for e in edges), "nodes": nodes})
        power.append({"net": net, "total_track_length_mm": sum(t["length_mm"] for t in tracks),
                      "trace_widths_mm": sorted(set(t["width_mm"] for t in tracks)), "header_paths": paths})
    result = {"board": raw["board"], "board_sha256": raw["board_sha256"],
              "clearances": clearances, "power": power,
              "notes": "Conservative 1 um outer copper approximation. Resistance is trace-only at 35 um copper and 20 C; ignores vias, plated holes, pads, contacts, plane paths, branch loading and temperature. Track graph joins exact endpoints and shared pad/via copper only."}
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"clearances": clearances, "power": [{**p, "header_paths": [{k:v for k,v in r.items() if k != 'nodes'} for r in p['header_paths']]} for p in power]}, indent=2))


if __name__ == "__main__":
    board = sys.argv[1]
    folder = Path(__file__).resolve().parent
    exported = folder / "routing_geometry.json"
    if len(sys.argv) > 2 and sys.argv[2] == "--export":
        export(board, exported)
    else:
        before = hashlib.sha256(Path(board).read_bytes()).hexdigest()
        kpython = Path(os.environ["LOCALAPPDATA"]) / "Programs/KiCad/10.0/bin/python.exe"
        subprocess.run([str(kpython), __file__, board, "--export"], check=True)
        inspect(json.loads(exported.read_text(encoding="utf-8")), folder / "routing_details.json")
        if before != hashlib.sha256(Path(board).read_bytes()).hexdigest():
            raise RuntimeError("Board changed during audit; rerun on a stable saved board")
