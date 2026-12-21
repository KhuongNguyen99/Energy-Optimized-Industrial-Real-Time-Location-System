from pathlib import Path
p=Path('source/viewer.py')
s=p.read_text()
s=s.replace('const margin=5,x0=Math.min(...xs)-margin,x1=Math.max(...xs)+margin,y0=Math.min(...ys)-margin,y1=Math.max(...ys)+margin,',
'''const rim=Math.max(5,Math.max(...pair.map(h=>h.width/2))+.30),mx=pair[0].angle===90?rim:5,my=pair[0].angle===0?rim:5,x0=Math.min(...xs)-mx,x1=Math.max(...xs)+mx,y0=Math.min(...ys)-my,y1=Math.max(...ys)+my,''')
p.write_text(s)
p=Path('source/sections.py')
s=p.read_text().replace('4.22','5.36').replace('"1.40 mm upright wall"),','"3.00 mm at the support"),')
p.write_text(s)
p=Path('source/root_detail.py')
s=p.read_text().replace('clip = box(-4.30,','clip = box(-5.38,').replace('ax.set_xlim(-4.30,','ax.set_xlim(-5.38,')
a=s.index('    ax.plot([inner, outside]')
b=s.index('def main()',a)
s=s[:a]+'''    marker="#ff5748"
    ax.plot([inner, outside], [0, 0], color=marker, linewidth=4.2,
            solid_capstyle="butt", zorder=8)
    for x in (inner, outside):
        ax.plot([x, x], [-0.18, 0.18], color=marker, linewidth=2.3, zorder=9)
    ax.text((inner + outside) / 2, -.50, f"{width:.2f} mm",
            ha="center", va="center", color=PAPER, fontsize=13.6,
            fontweight="bold", zorder=10)


'''+s[b:]
s=s.replace('        add_dimension(ax, width)','''        measured = polygon.intersection(LineString([(-.5,0),(5.4,0)])).length
        assert abs(width - measured)<.003, measured
        add_dimension(ax, measured)''').replace('dpi=160','dpi=108')
p.write_text(s)

