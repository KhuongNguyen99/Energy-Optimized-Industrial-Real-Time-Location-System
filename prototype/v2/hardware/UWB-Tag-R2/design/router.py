"""Conservative 0.05 mm grid two-signal-layer router; run after pads.json exists.

Only F/B signal copper is emitted. GND/V3 receive surface stubs and through vias
to separately poured inner planes. This is a route planner, not a DRC substitute.
Usage: python router.py [pads.json] [routes.json]
"""
from __future__ import annotations
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys


def compile_engine(base: Path) -> Path:
    source, exe = base / 'router.cpp', base / 'router.exe'
    if exe.exists() and exe.stat().st_mtime >= source.stat().st_mtime:
        return exe
    roots = [Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'Microsoft Visual Studio']
    batches = [p for root in roots for p in root.glob('*/Community/VC/Auxiliary/Build/vcvars64.bat')]
    if not batches:
        raise RuntimeError('Visual Studio C++ x64 build tools are required to build router.exe')
    batch = sorted(batches, reverse=True)[0]
    command = f'call "{batch}" >nul && cl /nologo /O2 /EHsc /std:c++17 /Fe:"{exe}" /Fo:"{base / "router.obj"}" "{source}"'
    result = subprocess.run(command, shell=True, cwd=base, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    (base / 'router.obj').unlink(missing_ok=True)
    return exe


def route(pads: list[dict], base: Path) -> dict:
    if not isinstance(pads, list):
        raise ValueError('pads.json must be a list')
    names = sorted({str(p['net']) for p in pads if p.get('net') not in (None, '', '-')})
    ids = {name: i + 1 for i, name in enumerate(names)}
    shape_file = base / 'shape.json'
    shape = json.loads(shape_file.read_text(encoding='utf-8-sig')) if shape_file.exists() else {}
    width, height, radius = (float(shape.get(k, v)) for k, v in [('W', 23.2), ('H', 24.0), ('R', 1.35)])
    if not all(math.isfinite(v) for v in (width, height, radius)) or not (2 < width <= 100 and 2 < height <= 100 and 0 <= radius <= min(width, height)/2):
        raise ValueError('Invalid W/H/R in shape.json')
    lower = float(shape.get('Rbottom', radius))
    assert 0 <= lower <= min(width,height)/2
    lines = [f'{len(pads)} {len(names)} {width} {height} {radius} {lower}']
    for p in pads:
        vals = [float(p[k]) for k in ('x', 'y', 'w', 'h')]
        if not (all(math.isfinite(v) for v in vals) and 0 <= vals[0] <= width and 0 <= vals[1] <= height and vals[2] > 0 and vals[3] > 0):
            raise ValueError(f'Invalid pad envelope: {p}')
        side = p.get('side', 'F')
        if side not in ('F', 'B'):
            raise ValueError(f'Invalid pad side: {p}')
        lines.append(f'{ids.get(str(p.get("net")), -1)} ' + ' '.join(map(str, vals)) + f' {int(bool(p.get("th")))} {int(side == "B")}')
    for name in names:
        plane = name in ('GND', 'V3')
        power = plane or name in ('VBAT', 'VSW', 'QI5', 'VNFC')
        sensitive = name in ('VNFC','AC0','AC1')
        lines.append(f'{int(plane)} {int(power)} {int(sensitive)}')
    proc = subprocess.run([str(compile_engine(base))], input='\n'.join(lines) + '\n',
                          text=True, capture_output=True, timeout=600)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr, end='')
    if proc.returncode:
        raise RuntimeError(proc.stderr or proc.stdout or 'Router engine failed')
    raw = json.loads(proc.stdout)
    tracks = [[names[t[0]-1], 'F' if t[1] == 0 else 'B', *t[2:]] for t in raw['tracks']]
    vias = [[names[v[0]-1], *v[1:]] for v in raw['vias']]
    failed = []
    for f in raw['failed']:
        idx, reason = f
        p = pads[idx]
        failed.append({'net': p.get('net'), 'ref': p.get('ref'), 'pin': p.get('pin'),
                       'reason': {1: 'No clear route to connected net tree',
                                  2: 'No clear plane via/stub',
                                  3: 'Pad centre obstructed or outside routing region'}.get(reason, 'Unrouted')})
    return {'tracks': tracks, 'vias': vias, 'failed': failed}


def main() -> int:
    base = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input', nargs='?', type=Path, default=base/'pads.json')
    ap.add_argument('output', nargs='?', type=Path, default=base/'trial.json')
    args = ap.parse_args()
    if not args.input.exists():
        compile_engine(base)
        print(f'Router compiled; waiting for {args.input}', file=sys.stderr)
        return 2
    result = route(json.loads(args.input.read_text(encoding='utf-8-sig')), base)
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f'{len(result["tracks"])} track segments; {len(result["vias"])} vias; {len(result["failed"])} failed pads -> {args.output}')
    return 0 if not result['failed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())


