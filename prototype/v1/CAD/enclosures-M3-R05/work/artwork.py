from pathlib import Path
from shutil import copyfile
p=Path('source/sections.py')
s=p.read_text().replace('Rectangle((-3.30, 2.25)','Rectangle((-3.30, 2.20)').replace('ax.text(0, 2.4,','ax.text(0, 2.35,').replace('MOLDED SECTION','PRINTED SECTION').replace('hook span','along wire')
s=s[:s.index('        run = 2.1')]+'''        ax.annotate("", xy=(-s * 1.83, .31), xytext=(-s * 3.82, .31),
                    arrowprops=dict(arrowstyle="-|>", lw=1.8, color=TEAL), zorder=7)
        ax.text(-s * 2.8, .79, "SIDE ENTRY", ha="center", va="center",
                color=TEAL, size=8.5, weight="bold")
'''+s[s.index('        ax.text(0, -1.45'):]
s=s.replace('Wider, supported roots','1.40 mm upright wall').replace('Groove and side opening preserved','1.85 mm wide at the foot').replace('Press through the open side','Turn into the groove at 60° in plan').replace('W1 red  /  W2 black','Angle both wires 70° in plan').replace('Opposing side openings','1.40 mm upright wall')
p.write_text(s)
for name,n in [('Hook-detail','W12'),('Hook-W3','W3'),('Hook-deck','W4')]:
    copyfile(f'work/viewer/hooks{n}-with-wire.png',name+'.png')

