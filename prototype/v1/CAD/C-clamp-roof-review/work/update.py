from pathlib import Path
p=Path("roof.py")
s=p.read_text(encoding='utf-8-sig').replace("test=solid.translate((5.5,5.025,4))", """# Full bed contact and the same layer phase at the wire datum as the actual enclosure.
            plinth=box(-9.25,-8.0,-5.12,8.75,8.0,-3.92,1.50)
            test=one(solid.fuse(plinth).clean()).translate((9.25,8.,5.12))""")
p.write_text(s)
p=Path("print_check.py");s=p.read_text(encoding='utf-8-sig').replace("L,sgn,4.,3.03","L,sgn,5.12,3.03")
s=s[:s.index('    print(warnings')]+"""    if warnings:print(p.stdout[-750:])
    """+s[s.index("assert not warnings"):]
p.write_text(s)

