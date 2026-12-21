from pathlib import Path
import sys

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'source'))
import plate

parts = {}
meshes = {}
for name in plate.PARTS:
    vertices, faces = plate.read_binary_stl(root / 'Print' / 'Anchor-2200' / f'{name}.stl')
    parts[name] = plate.validate_mesh(vertices, faces, name)
    meshes[name] = vertices, faces
placements, layout = plate.arrange(parts, 180., 5.)
target = Path(__file__).with_name('Anchor-2200-from-writer.3mf')
plate.write_3mf(target, meshes, placements)
result = plate.verify_3mf(target, meshes, placements, 180., 5.)
print(layout)
print(result)
print(target)
