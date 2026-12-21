from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET

source = Path(__file__).resolve().parents[2] / 'Print' / 'Anchor-2200' / 'Anchor-2200.3mf'
target = Path(__file__).with_name('Anchor-2200-baked.3mf')
ns = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('', ns)
with zipfile.ZipFile(source) as pkg:
    files = {name: pkg.read(name) for name in pkg.namelist()}
root = ET.fromstring(files['3D/3dmodel.model'])
objects = {o.get('id'): o for o in root.findall(f'./{{{ns}}}resources/{{{ns}}}object')}
for item in root.findall(f'./{{{ns}}}build/{{{ns}}}item'):
    values = [float(x) for x in item.get('transform').split()]
    xyz = values[9:12]
    obj = objects[item.get('objectid')]
    for vertex in obj.findall(f'./{{{ns}}}mesh/{{{ns}}}vertices/{{{ns}}}vertex'):
        for axis, shift in zip('xyz', xyz):
            vertex.set(axis, format(float(vertex.get(axis)) + shift, '.9g'))
    item.set('transform', '1 0 0 0 1 0 0 0 1 0 0 0')
files['3D/3dmodel.model'] = ET.tostring(root, encoding='utf-8', xml_declaration=True)
with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as pkg:
    for name, data in files.items():
        pkg.writestr(name, data)
print(target)
