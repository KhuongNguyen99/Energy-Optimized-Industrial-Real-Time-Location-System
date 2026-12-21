"""Create simple throwaway STL boxes to exercise the offline viewer."""
from pathlib import Path
import struct

root = Path(__file__).resolve().parent / "scene"
faces = [((0, 1, 2), (0, 2, 3)), ((4, 6, 5), (4, 7, 6)),
         ((0, 4, 5), (0, 5, 1)), ((1, 5, 6), (1, 6, 2)),
         ((2, 6, 7), (2, 7, 3)), ((3, 7, 4), (3, 4, 0))]


def box(path, x0, y0, z0, x1, y1, z1):
    v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
         (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    triangles = [tri for side in faces for tri in side]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('wb') as f:
        f.write(b'mock STL' + bytes(72))
        f.write(struct.pack('<I', len(triangles)))
        for tri in triangles:
            f.write(struct.pack('<12fH', 0, 0, 1, *(c for i in tri for c in v[i]), 0))


for name, width, length, height in [('Tag-300', 60, 86, 26), ('Anchor-800', 75, 102, 31), ('Anchor-2200', 90, 125, 36)]:
    d = root / name
    box(d/'Base.stl',-width/2,-length/2,0,width/2,length/2,8)
    box(d/'Deck.stl',-width*.47,-length*.47,13,width*.47,length*.47,15)
    box(d/'Lid.stl',-width/2,-length/2,20,width/2,length/2,height)
    box(d/'Battery.stl',-16,-20,8,16,20,12)
    box(d/'Switch.stl',-width*.35,-5,8,-width*.25,5,12)
    box(d/'Charger.stl',12,-15,8,26,15,12)
    box(d/'UWB.stl',-22,-19,15,22,19,17)
    box(d/'Antenna.stl',-13,20,15,13,31,17)
    box(d/'Metal.stl',-6,-10,17,6,2,19)
    box(d/'Details.stl',-12,0,17,-3,8,19)
    box(d/'Ports.stl',-5,-length*.4,8,5,-length*.32,12)
    box(d/'Stem.stl',-3,-7,8,3,7,12)
