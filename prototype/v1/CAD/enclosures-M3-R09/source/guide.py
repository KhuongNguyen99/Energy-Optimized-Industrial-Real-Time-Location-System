"""Print a wire routing bench guide from the R09-M3 assembly layout JSON files.

Usage: python source/guide.py


Plans use the same front-view coordinates as the CAD: +x right, +v toward the
cable end, z measured from the back. One drawing millimetre is one real mm at
100% print size. Wire lengths and cut dimensions are read, never calculated
from the two-dimensional projection.
"""
from __future__ import annotations


import argparse
import hashlib
import json
import math
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("Tag-300", "Anchor-800", "Anchor-2200")
MM = 72 / 25.4
PAGE_W, PAGE_H = 612, 792
INK = "#183348"
MUTED = "#526879"
TEAL = "#006F70"
EDGE = "#CFDBDE"
PAPER = "#F3F7F8"
COLORS = {"W1": "#B8573B", "W2": "#2679A0", "W3": "#8E6830", "W4": "#7857A5", "W5": "#288064"}

for name, file in (("Body", "segoeui.ttf"), ("Bold", "segoeuib.ttf")):
    path = Path("C:/Windows/Fonts") / file
    if path.exists():
        pdfmetrics.registerFont(TTFont(name, str(path)))
BODY = "Body" if "Body" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
BOLD = "Bold" if "Bold" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"


def hx(s):
    return HexColor(s)


def write(c, x, top, s, size=9, bold=False, color=INK, align="left"):
    c.setFont(BOLD if bold else BODY, size)
    c.setFillColor(hx(color))
    fn = {"left": c.drawString, "right": c.drawRightString, "center": c.drawCentredString}[align]
    fn(x, PAGE_H - top, str(s))


def box(c, x, top, width, height, fill, radius=0, stroke=None):
    c.setFillColor(hx(fill))
    if stroke:
        c.setStrokeColor(hx(stroke))
    c.roundRect(x, PAGE_H - top - height, width, height, radius,
                fill=1, stroke=int(bool(stroke)))


def line(c, x1, y1, x2, y2, color=EDGE, width=.65):
    c.setStrokeColor(hx(color))
    c.setLineWidth(width)
    c.line(x1, PAGE_H - y1, x2, PAGE_H - y2)


def para(c, x, y, width, value, size=8.35, leading=10.8, color=MUTED):
    words = str(value).split()
    rows, row = [], ""
    for word in words:
        trial = (row + " " + word).strip()
        if row and pdfmetrics.stringWidth(trial, BODY, size) > width:
            rows.append(row)
            row = word
        else:
            row = trial
    if row:
        rows.append(row)
    for i, row in enumerate(rows):
        write(c, x, y + i * leading, row, size, color=color)
    return y + len(rows) * leading


def load_layouts(root=ROOT):
    result = []
    for name in NAMES:
        path = root / "source" / "scene" / name / "layout.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("name") == name, (path, "name mismatch")
        assert data.get("revision") == "R09-M3", (path, "R09-M3 layout required")
        assert len(data["wires"]) == 5, (path, "expected W1-W5")
        assert {w["id"] for w in data["wires"]} == set(COLORS), path
        for w in data["wires"]:
            assert w.get("spans") and all(len(s["samples"]) >= 2 for s in w["spans"]), (path, w["id"])
            assert all(len(p)==3 for s in w["spans"] for p in s["samples"]), (path,w["id"])
            assert w["length_mm"] > 0, (path, w["id"])
            if w["id"] in ("W1", "W2"):
                assert w["cut_mm"] is None, (path, "factory leads must not have cut packs")
                if name=="Anchor-2200":
                    assert len(w["spans"])==2, (path,w["id"],"two exposed spans required")
                    assert w["spans"][0]["cut_mm"] is None and w["spans"][1]["cut_mm"] is not None, (path,w["id"])
            else:
                assert w["cut_mm"] is not None, (path, w["id"], "missing cut length")
        hooks = data.get("retainers", [])
        for kind, wire, count in (("base", "W1/W2", 2), ("base", "W3", 2),
                                   ("deck", "W4", 4), ("deck", "W5", 2)):
            group = [r for r in hooks if r.get("kind") == kind and r.get("wire") == wire]
            assert len(group) >= count, (path, kind, wire, "missing hooks")
            assert all(r.get("root") in (-1, 1) for r in group), (path, kind, wire, "opening side")
            assert set(r["root"] for r in group) == {-1, 1}, (path, kind, wire, "opposing hooks")
        assert all(r.get("kind") in ("base", "deck") for r in hooks), (path, "unknown retainer")
        result.append(data)
    return result


def source_digest(root):
    digest = hashlib.sha256()
    for name in NAMES:
        digest.update((root / "source" / "scene" / name / "layout.json").read_bytes())
    digest.update((root / "Wire-lengths.csv").read_bytes())
    return digest.hexdigest()


def hook_symbol(c, r, px, py):
    """Open-C plan symbol; widen the base pair along local transverse v."""
    a = math.radians(float(r["angle"]))
    root = int(r["root"])
    cx, cy = px(float(r["x"])), py(float(r["v"]))
    pair = float(r.get("pair") or 0)
    along, across = 1.8 * MM, (1.8 + pair / 2) * MM
    # Local u follows the wire in the x,v plan; local transverse v is left of
    # it as viewed from the base. The gap faces away from the root.
    ux, uy = math.cos(a), math.sin(a)
    tx, ty = -math.sin(a), math.cos(a)
    opening = -root * math.pi / 2
    gap = math.radians(75)
    points = [(cx + along * math.cos(t) * ux + across * math.sin(t) * tx,
               cy + along * math.cos(t) * uy + across * math.sin(t) * ty)
              for t in (opening + gap / 2 + (2 * math.pi - gap) * i / 28
                        for i in range(29))]
    c.saveState()
    c.setStrokeColor(hx("#415C69"))
    c.setLineWidth(1.35)
    c.setLineCap(1)
    p = c.beginPath()
    p.moveTo(points[0][0], PAGE_H - points[0][1])
    for xx, yy in points[1:]:
        p.lineTo(xx, PAGE_H - yy)
    c.drawPath(p)
    # Small end pads make the side opening readable at full print size.
    c.setFillColor(hx("#415C69"))
    for xx, yy in (points[0], points[-1]):
        c.circle(xx, PAGE_H - yy, .65, fill=1, stroke=0)
    c.restoreState()


def portions(points, threshold, upper):
    """Clip a sampled 3D polyline against the deck height."""
    out, active = [], []
    for a, b in zip(points, points[1:]):
        a, b = list(map(float,a)), list(map(float,b))
        az, bz = a[2] >= threshold, b[2] >= threshold
        keep_a, keep_b = (az, bz) if upper else (not az, not bz)
        cross = None
        if az != bz:
            t = (threshold - a[2]) / (b[2] - a[2])
            cross = [a[i] + t * (b[i]-a[i]) for i in range(3)]
        if keep_a and not active:
            active = [a]
        if keep_a and keep_b:
            active.append(b)
        elif keep_a and not keep_b:
            active.append(cross)
            out.append(active)
            active = []
        elif not keep_a and keep_b:
            active = [cross, b]
    if len(active) > 1:
        out.append(active)
    return [part for part in out if len(part) > 1]


def plan(c, d, x, y, width, height, upper):
    box(c, x, y, width, height, "#FFFFFF", 6, EDGE)
    write(c, x+13, y+21, "02  /  DECK TOP" if upper else "01  /  LOWER BAY", 11, True, TEAL)
    write(c, x+width-12, y+21, "board side" if upper else "base side", 8.4, color=MUTED, align="right")
    left, top = float(d.get("left", -9.7)), float(d.get("top", -12))
    right, end = float(d["right"]), float(d["end"])
    extent_w, extent_h = (right-left)*MM, (end-top)*MM
    origin_x = x + (width-extent_w)/2
    origin_y = y + 33 + (height-43-extent_h)/2
    px = lambda u: origin_x+(u-left)*MM
    py = lambda v: origin_y+(v-top)*MM
    box(c, origin_x, origin_y, extent_w, extent_h, PAPER, 4.5*MM, EDGE)
    box(c, px(left+1.8), py(top+1.8), extent_w-3.6*MM, extent_h-3.6*MM, "#FFFFFF", 2.6*MM)
    if not upper:
        bx, bv, bw, bl, *_ = d["cell"]
        box(c, px(bx), py(bv), bw*MM, bl*MM, "#F9E8A4", 2.1*MM, "#DBBF6A")
        write(c, px(bx+bw/2), py(bv+bl/2)+3, "CELL", 8, True, "#735B24", "center")
        qx,qv,qw,ql = d["charger"]
        box(c, px(qx), py(qv), qw*MM, ql*MM, "#DCEAF0", 2*MM, "#8CAFB9")
        write(c, px(qx+qw/2), py(qv+ql/2)+3, "CHG", 8, True, "#285E73", "center")
        box(c, px(right-5.55), py(15.1), 3.5*MM, 8.8*MM, "#8595A0", 1)
        write(c, px(48.7), py(13.5), "SW1", 6.5, True, MUTED, "center")
    else:
        # Board footprint is a light location cue, not a fabricated wire path.
        box(c, px(0), py(0), 43.13*MM, 54*MM, "#EDF3F2", 2.5*MM, "#C5D6D3")
        write(c, px(21), py(10), "DWM3001CDK", 8, True, MUTED, "center")
    if d["name"]=="Anchor-2200" and not upper:
        # The two wire pairs stop at opposite faces of this mating connector.
        # Its visible body is drawn, while the wire spans are never joined.
        box(c,px(39.02),py(28),8*MM,12*MM,"#E9E1D5",1.5*MM,"#A69783")
        write(c,px(43.02),py(34)+2,"PLUG",5.2,True,"#594B3B","center")
    if not upper and d["name"]=="Tag-300":
        box(c,px(28.62),py(34.296),6.01*MM,3.594*MM,"#E9E1D5",.45*MM,"#A69783")
    if not upper and d["name"]=="Anchor-800":
        for vv in (37.83,46.72):
            box(c,px(21.98),py(vv),3.59*MM,6*MM,"#E9E1D5",.45*MM,"#A69783")
    for sx, sv in d.get("screws", []):
        c.setFillColor(hx("#748793"))
        c.circle(px(sx), PAGE_H-py(sv), 2.3*MM, fill=1, stroke=0)
        c.setFillColor(hx("#FFFFFF"))
        c.circle(px(sx), PAGE_H-py(sv), .95*MM, fill=1, stroke=0)
    seen = []
    labels = []
    threshold = float(d["split"])+1.5
    order = ["W3","W1","W2","W4","W5"] if d["name"]=="Anchor-800" else list(COLORS)
    for w in sorted(d["wires"],key=lambda item: order.index(item["id"])):
        # Each span is a separate physical conductor. In Anchor-2200 a mated
        # inline connector separates the factory lead from the new pigtail.
        pieces = [piece for s in w["spans"] for piece in portions(s["samples"],threshold,upper)]
        if not pieces:
            continue
        seen.append(w["id"])
        for piece in pieces:
            c.saveState()
            c.setStrokeColor(hx("#FFFFFF"));c.setLineCap(1);c.setLineJoin(1)
            c.setLineWidth((float(d.get("wire_od_mm",1.6))+1.1)*MM)
            path = c.beginPath();path.moveTo(px(piece[0][0]),PAGE_H-py(piece[0][1]))
            for p in piece[1:]:path.lineTo(px(p[0]),PAGE_H-py(p[1]))
            c.drawPath(path)
            c.setStrokeColor(hx(COLORS[w["id"]]));c.setLineWidth(max(2.2,float(d.get("wire_od_mm",1.6))*MM*.75))
            c.drawPath(path)
            c.restoreState()
        # Collect flags so they are drawn above every wire, including crossings.
        piece = max(pieces, key=lambda p:sum(math.dist(a[:2],b[:2]) for a,b in zip(p,p[1:])))
        labels.append((w["id"],piece))
    # Draw all molded open-C retainers above their conductors. The widened
    # lower-bay pair is one hook for W1/W2, not two separate symbols.
    for r in d.get("retainers", []):
        if (r.get("kind") == "deck") != upper:
            continue
        hook_symbol(c, r, px, py)
    if d["name"]=="Anchor-2200" and not upper:
        # W4 is positioned above the paired lead keeper.
        for color,thickness in (("#FFFFFF",2.15),(COLORS["W4"],1.05)):
            line(c,px(39.56),py(19.5),px(44.45),py(19.5),color,thickness*MM)
    # Leader end picks are snapped to actual centerline samples.
    leaders={
        "Tag-300":dict(W1=(33,0,29,8),W2=(19,14,25,10),W3=(45,39,40.6,37),
                       W4=(38,11,42,19.5),W5=(14,52,24.64,46.43)),
        "Anchor-800":dict(W1=(8,34,3,39.83),W2=(3,48,3.5,41.83),
                         W3=(29,24,29,32.45),W4=(36,11,42,19.5),W5=(16,59,19,50.72)),
        "Anchor-2200":dict(W2=(19,7,36,7.6),W1=(19,15,38,10.14),W4=(19,23,41.5,19.5),
                          W3=(19,37,37.93,35),W5=(22,49,49.48,44.6))}[d["name"]]
    if upper:
        end={"Tag-300":(22,45.8),"Anchor-800":(16.6,49.4),"Anchor-2200":(28,43.6)}[d["name"]]
        leaders=dict(W4=(23,27,23,19.5),W5=(27,36,*end))
        write(c,px(8),py(52),"J1",7,True,INK)
        write(c,px(11),py(41.7),"-",8.7,True,INK,"center")
        write(c,px(11),py(49.7),"+",7.7,True,INK,"center")
    for key,piece in labels:
        u,v,au,av=leaders[key]
        lx,ly=px(u),py(v)
        anchor=min(piece,key=lambda p:math.hypot(p[1]-av,p[0]-au))
        ax,ay=px(anchor[0]),py(anchor[1])
        line(c,lx,ly,ax,ay,COLORS[key],.7)
        c.setFillColor(hx(COLORS[key]))
        c.circle(ax,PAGE_H-ay,1.6,stroke=0,fill=1)
        box(c,lx-11,ly-7,22,13,"#FFFFFF",3,"#D4DFE1")
        write(c,lx,ly+2.1,key,7.8,True,COLORS[key],"center")
    


def page(c,d,index):
    name=d["name"]
    kind = "Tag" if name.startswith("Tag") else "Anchor"
    capacity = name.split("-")[-1]
    write(c,30,34,"UWB  /  DWM3001CDK C2",9.4,True,TEAL)
    write(c,582,34,"R09-M3  /  WIRE ROUTING",9.1,True,MUTED,"right")
    write(c,30,68,f"{kind}  /  {capacity} mAh",23,True)
    colors=d['filaments']
    caption="  /  ".join(f"{colors[p]['name']} {p.lower()}" for p in ('Lid','Deck','Base'))
    write(c,30,88,caption+"  /  Make 2",9.5,color=MUTED)
    write(c,316,54,"CLAMP PAIR LENGTH ALONG WIRE  /  mm",8.4,True,TEAL)
    for j,key in enumerate(("W1/W2","W3","W4","W5")):
        hooks=[r for r in d["retainers"] if r["wire"]==key]
        lengths={round(a["length"]+a["gap"]+b["length"],3)
                 for a,b in zip(hooks[::2],hooks[1::2])}
        assert len(lengths)==1 and len(hooks)%2==0
        x=316+68*j
        if j:line(c,x-12,65,x-12,90,EDGE,.8)
        write(c,x,70,key,8.4,True,MUTED)
        write(c,x,88,f"{lengths.pop():.1f}",12.5,True,INK)
    line(c,30,102,582,102,INK,1.0)
    box(c,30,112,552,25,"#EAF3F2",4)
    write(c,41,128,"Viewed from above. Front / antenna at top. Rear / cable end at bottom. +x right, +v down.",8.8,color=INK)
    plan(c,d,30,148,266,283,False)
    plan(c,d,306,148,276,283,True)
    # Legend and print calibration. The case plan itself is also 1:1.
    write(c,30,447,"PATH KEY",8.6,True,MUTED)
    for j,key in enumerate(COLORS):
        xx=97+j*58
        line(c,xx,443,xx+17,443,COLORS[key],3)
        write(c,xx+22,447,key,8.4,True,INK)
    write(c,582,447,"C = side-entry hook    Wide C holds W1/W2 pair",8.2,color=MUTED,align="right")
    line(c,30,458,582,458)
    write(c,30,480,"WIRE SCHEDULE",11.4,True,TEAL)
    write(c,582,480,"mm  /  per unit",8.5,True,MUTED,"right")
    box(c,30,489,552,22,INK,3)
    for xx,label in ((38,"ID"),(77,"CONNECT"),(305,"ROUTE"),(379,"ALLOW."),(455,"CUT"),(521,"QTY")):
        write(c,xx,504,label,8.0,True,"#FFFFFF")
    for j,w in enumerate(d["wires"]):
        y=511+j*27
        box(c,30,y,552,27,"#FFFFFF" if j%2 else PAPER)
        line(c,30,y+27,582,y+27)
        box(c,38,y+6,29,15,COLORS[w["id"]],3)
        write(c,52.5,y+17.1,w["id"],8,True,"#FFFFFF","center")
        connection=f'{w["from"]}  >  {w["to"]}'
        size=8.7
        while pdfmetrics.stringWidth(connection,BODY,size)>219 and size>7.0:size-=.2
        assert pdfmetrics.stringWidth(connection,BODY,size)<=219, connection
        write(c,77,y+16.7,connection,size)
        if len(w["spans"])==2:
            a,b=w["spans"]
            finish=f'{float(a["length_mm"]):.3f}+{float(b["length_mm"]):.3f}'
            cut=f'{float(b["cut_mm"]):.1f}*'
            allow=float(b["end_allowance_mm"])
        else:
            finish=f'{float(w["length_mm"]):.3f}'
            cut="FACTORY" if w["cut_mm"] is None else f'{float(w["cut_mm"]):.1f}'
            allow=float(w["spans"][0].get("end_allowance_mm") or 0)
        write(c,305,y+16.7,finish,8.8,True)
        write(c,379,y+16.7,"-" if w["cut_mm"] is None and len(w["spans"])==1 else f'{allow:.1f} total',8.45)
        write(c,455,y+16.7,cut,8.8,True)
        write(c,521,y+16.7,"2",9.1,True)
    y=658
    write(c,30,y,"ASSEMBLY NOTES",10.8,True,TEAL)
    if name=="Anchor-2200":
        detail="W1/W2 span an inline connector. CUT* applies only to its new pigtail. "
    else:
        detail="W1/W2 are factory leads. Never cut an attached battery lead. "
    end=para(c,30,y+15,552,
             "Route follows the wire centerline. Allowance is per cut span. " + detail +
             "Check your actual hardware before cutting. Use 26 AWG with 1.40 mm jacket OD.",8.15,9.7)
    end=para(c,30,end+1,552,
             "Angle W1/W2 together at 70 degrees across the widened base C hooks. Use 60 degrees for W3, W4 and W5. "
             "Feed W4/W5 up separate slots. Lower between tips, turn and seat. Never force the jacket. Solder J1 last.",8.15,9.7,color=INK)
    end=para(c,30,end+1,552,
             "Use red for W1/W3/W4 and black for W2/W5. With power off, check J1 + / J1 - and switch continuity.",8.15,9.7,color=INK)
    end=para(c,30,end+1,552,
             "Try Print/26AWG-fit.stl first with a 0.4 mm nozzle, 0.15 mm layers and four walls. Check seating and retention.",8.15,9.7,color=INK)
    assert end < 737, (name, end)
    line(c,30,738,582,738)
    # Draw a physical 25 mm check, independent of content size.
    write(c,30,755,"PRINT 100%  /  US LETTER  /  1:1 PLAN  /  M3 x 20 KIT",8.2,True,MUTED)
    scale_x=450
    line(c,scale_x,751,scale_x+25*MM,751,INK,1.2)
    line(c,scale_x,746,scale_x,756,INK,1.2)
    line(c,scale_x+25*MM,746,scale_x+25*MM,756,INK,1.2)
    write(c,scale_x+12.5*MM,766,"25 mm",8,True,INK,"center")
    write(c,582,766,f"{index:02d} / 04",7.7,True,MUTED,"right")
    c.showPage()

def main():
    from gauges import gauges
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT,
                        help="R09 assembly root containing scene layouts and Wire-lengths.csv")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    root = args.root.resolve()
    data=load_layouts(root)
    dest=args.output.resolve() if args.output else root/"Wire-guide.pdf"
    dest.parent.mkdir(parents=True,exist_ok=True)
    c=Canvas(str(dest),pagesize=(PAGE_W,PAGE_H))
    c.setTitle("R09-M3 enclosure | wire routing and cut schedule")
    c.setAuthor("UWB development project")
    c.setKeywords("R09-M3 source-sha256=" + source_digest(root))
    for i,d in enumerate(data,1):page(c,d,i)
    gauges(c,root)
    c.save()
    pdf=PdfReader(dest)
    assert len(pdf.pages)==4
    assert all(list(p.mediabox)==[0,0,612,792] for p in pdf.pages)
    for p, name in zip(pdf.pages,NAMES):
        extracted=p.extract_text()
        assert all(x in extracted for x in (name.split("-")[-1],"W1","W5","25 mm","J1 + / J1 -")),name
    print(dest)


if __name__=="__main__":main()


