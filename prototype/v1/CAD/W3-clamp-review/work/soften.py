from pathlib import Path
p=Path('draft.py');s=p.read_text()
i=s.index('    p=[(-t,h)');j=s.index('    roots=[b.box',i)
s=s[:i]+'''    # The tapered sides continue down to the floor. Loft the flared ends
    # between tangent profiles, so the plinth has no thin projecting steps.
    z0=b.FLOOR-.12; z1=z0+1.32
    def loop(q,z):
        r=1.33-(q-h)*(t-1.33)/(h+1.05)
        pts=[(-t,q),(r,q),(t,-1.05),(t,-q),(-r,-q),(-t,1.05)]
        section=cq.Workplane('XY',origin=(0,0,z)).polyline(pts).close().val()
        face=cq.Face.makeFromWires(section)
        return face.fillet2D(.88,[v for v in face.Vertices() if abs(v.Center().x)<2 or abs(v.Center().y)<1.15]).outerWire()
    shoulder=loop(h,z1)
    sk=cq.Solid.makeLoft([loop(h+.95,z0),shoulder],ruled=True)
    s=cq.Solid.extrudeLinear(shoulder,[],V(0,0,D-b.BASE_SEAT-z1))
    s=b.one(s.fuse(sk).clean()).translate((X,-mid,0))
''' + s[j:]
s=s.replace("    b.mesh(rest,out/'rest.stl')","""    # End-on view clips away the out-of-plane bends to show the local wire.
    export_mesh(b.one(wires['W3'].intersect(b.box(X-2,a-.40,D-2,X+2,e+.25,D+2))),out/'section.stl')
    b.mesh(rest,out/'rest.stl')""")
p.write_text(s)

