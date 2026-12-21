from pathlib import Path
import json
from pypdf import PdfReader

root = Path(__file__).resolve().parents[2]
pdf = PdfReader(root / "Wire-guide.pdf")
names = ("Tag-300", "Anchor-800", "Anchor-2200")
assert len(pdf.pages) == len(names)
for page, name in zip(pdf.pages, names):
    data = json.loads((root / "source" / "scene" / name / "layout.json").read_text())
    text = page.extract_text()
    assert name.split("-")[-1] in text
    for wire in data["wires"]:
        spans = wire["spans"]
        route = (f'{spans[0]["length_mm"]:.3f}+{spans[1]["length_mm"]:.3f}'
                 if len(spans) == 2 else f'{wire["length_mm"]:.3f}')
        cut = (f'{spans[1]["cut_mm"]:.1f}*' if len(spans) == 2 else
               "FACTORY" if wire["cut_mm"] is None else f'{wire["cut_mm"]:.1f}')
        assert route in text, (name,wire["id"],route)
        assert cut in text, (name,wire["id"],cut)
    assert "25 mm" in text and "26 AWG" in text
print("Verified 3 pages; every route and cut value matches the layout")
