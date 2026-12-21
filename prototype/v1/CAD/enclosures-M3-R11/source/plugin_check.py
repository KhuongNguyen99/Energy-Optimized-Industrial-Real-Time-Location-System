"""Run the installed Physical Engineering geometry worker on Windows exports.

This deliberately does not claim to run the plugin's supported, pinned Text-to-CAD
runtime. No installed plugin code, runtime checks, or platform values are modified.
Use a dedicated Python environment with build123d 0.10.0, cadquery-ocp
7.8.1.1.post1 and ocp-gordon 0.1.17; the report records every installed version.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
KITS = ("Tag-300", "Anchor-800", "Anchor-2200")
WIRE_NAMES = ("W1", "W2", "W3", "W4", "W5")
DEFAULT_PLUGIN = (Path.home() / ".codex/plugins/cache/community-plugins/"
                  "physical-engineering/0.5.0-preview.3")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, data):
    Path(path).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def checked_export(bd, shape, path):
    if not bd.export_step(shape, path):
        raise RuntimeError(f"STEP export failed: {path}")


def measure(worker, fixed, moving, minimum, folder):
    folder.mkdir(parents=True)
    source_hashes = {"fixed": sha(fixed), "moving": sha(moving)}
    report = worker.inspect(fixed, moving, {"min_mm": minimum}, folder)
    report["inputs"] = {key: {"file": str(path), "sha256": source_hashes[key]}
                        for key, path in (("fixed", fixed), ("moving", moving))}
    if any(sha(path) != source_hashes[key]
           for key, path in (("fixed", fixed), ("moving", moving))):
        raise RuntimeError("Fit input changed during measurement")
    write(folder / "fit.json", report)
    return report


def known_cases(bd, worker, output):
    """Qualify the exercised API with a gap, a limit failure and a solid overlap."""
    folder = output / "known-cases"
    folder.mkdir()
    fixed = folder / "ten-mm-cube.step"
    separated = folder / "two-mm-gap.step"
    overlap = folder / "one-mm-overlap.step"
    checked_export(bd, bd.Box(10, 10, 10), fixed)
    checked_export(bd, bd.Pos(12, 0, 0) * bd.Box(10, 10, 10), separated)
    checked_export(bd, bd.Pos(9, 0, 0) * bd.Box(10, 10, 10), overlap)
    cases = []
    for name, moving, minimum, status, gap, volume in (
            ("gap-pass", separated, 2.0, "pass", 2.0, 0.0),
            ("gap-fail", separated, 2.1, "fail", 2.0, 0.0),
            ("overlap-fail", overlap, 0.0, "fail", 0.0, 100.0)):
        actual = measure(worker, fixed, moving, minimum, folder / name)["summary"]
        passed = (actual["status"] == status and
                  abs(actual["measured_mm"] - gap) < 1e-6 and
                  abs(actual["pairwise_overlap_mm3"] - volume) < 1e-6)
        cases.append(dict(id=name, qualification="pass" if passed else "fail",
                          expected=dict(status=status, measured_mm=gap,
                                        pairwise_overlap_mm3=volume), actual=actual))
    write(folder / "qualification.json", cases)
    if any(c["qualification"] != "pass" for c in cases):
        raise RuntimeError("Plugin worker failed the Windows runtime known cases")
    return cases


def run(args):
    plugin = args.plugin.resolve()
    scripts = plugin / "scripts"
    cad = args.cad_dir.resolve()
    output = args.out.resolve()
    # Evidence is intentionally append-only per run; never reuse stale fit files.
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError("Choose a new or empty --out directory")
    if not any(output.is_relative_to(folder) for folder in
               (ROOT / "checks/plugin", ROOT / "work/R11_plugin_test")):
        raise ValueError("--out must remain inside this revision's checks/plugin or work/R11_plugin_test directory")
    if not math.isfinite(args.min_mm) or args.min_mm < 0:
        raise ValueError("Minimum clearance must be finite and nonnegative")
    sources = [cad / (name + suffix + ".step")
               for name in KITS for suffix in ("", "-Wired")]
    sources.append(cad / "26AWG-fit.step")
    for path in sources:
        if not path.is_file():
            raise FileNotFoundError(path)
    plugin_files = [scripts / name for name in
                    ("assembly_fit.py", "engineering.py", "cad_backend.py", "requirements.txt")]
    plugin_hashes = {str(p): sha(p) for p in plugin_files}
    output.mkdir(parents=True, exist_ok=True)
    snapshots = output / "inputs"
    snapshots.mkdir()
    source_records = []
    for source in sources:
        before = sha(source)
        copy = snapshots / source.name
        shutil.copyfile(source, copy)
        if sha(copy) != before or sha(source) != before:
            raise RuntimeError("STEP source changed while copying")
        source_records.append(dict(path=str(source), snapshot=str(copy), sha256=before))
    packages = {dist.metadata["Name"]: dist.version
                for dist in importlib.metadata.distributions()}
    environment = dict(python=sys.version, executable=sys.executable,
                       platform=platform.platform(), packages=dict(sorted(packages.items())))
    write(output / "environment.json", environment)

    # Preserve the genuine standard CLI result. Its pinned-runtime check is not
    # patched, replaced, suppressed, or treated as a successful native run.
    command = [sys.executable, "-B", str(scripts / "engineering.py"),
               "inspect-step", str(snapshots / sources[0].name), "--runtime", sys.prefix]
    cli = subprocess.run(command, capture_output=True, text=True, timeout=60,
                         env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, check=False)
    write(output / "standard-cli.json", dict(command=command, returncode=cli.returncode,
                                             stdout=cli.stdout, stderr=cli.stderr))

    sys.path.insert(0, str(scripts))
    import assembly_fit as worker
    import build123d as bd
    if Path(worker.__file__).resolve() != (scripts / "assembly_fit.py").resolve():
        raise RuntimeError("Incorrect plugin geometry worker was imported")
    qualification = known_cases(bd, worker, output)
    inventories = {}
    (output / "inventories").mkdir()
    for source in sources:
        report = worker.inventory(snapshots / source.name)
        inventories[source.name] = report
        write(output / "inventories" / (source.stem + ".json"), report)
        print(f"Inventory {source.name}: {report['status']}, {report['solid_count']} solids", flush=True)

    fits, selected, solid_counts = {}, {}, {}
    if all(r["status"] == "pass" for r in inventories.values()):
        for kit in KITS:
            source = snapshots / (kit + "-Wired.step")
            model = bd.import_step(source)
            leaves = list(worker.occurrences(model, bd.Location(), model.label or kit))
            wires, paths, counts = [], [], {}
            for wanted in WIRE_NAMES:
                matches = [(name, part) for name, part in leaves
                           if re.fullmatch(re.escape(wanted) + r"\[\d+\]", name.split("/")[-1])]
                if len(matches) != 1:
                    raise ValueError(f"Expected one named {wanted} occurrence in {source.name}")
                name, part = matches[0]
                solids = worker.checked_solids(name, part)
                expected = 2 if kit == "Anchor-2200" and wanted in ("W1", "W2") else 1
                if len(solids) != expected:
                    raise ValueError(f"Expected {expected} solids for {wanted} in {source.name}; found {len(solids)}")
                counts[wanted] = len(solids)
                part.label = wanted
                wires.append(part)
                paths.append(name)
            selected[kit] = paths
            solid_counts[kit] = counts
            moving = snapshots / (kit + "-W1-W5.step")
            checked_export(bd, bd.Compound(children=wires, label=kit + "-W1-W5"), moving)
            fixed = snapshots / (kit + ".step")
            fixed_inventory = inventories[fixed.name]
            labels = [p["name"].split("/")[-1] for p in fixed_inventory["occurrences"]]
            if sorted(labels) != ["Base[1]", "Deck[1]", "Keeper[1]", "Lid[1]"]:
                raise ValueError(f"Unexpected printable component set in {fixed.name}: {labels}")
            fits[kit] = measure(worker, fixed, moving, args.min_mm, output / "fits" / kit)
            expected_pairs = fixed_inventory["solid_count"] * sum(counts.values())
            if len(fits[kit]["pairs"]) != expected_pairs:
                raise RuntimeError(f"Incomplete solid-pair coverage for {kit}")
            print(f"Fit {kit}: {fits[kit]['summary']}", flush=True)

    for record in source_records:
        if sha(record["path"]) != record["sha256"] or sha(record["snapshot"]) != record["sha256"]:
            raise RuntimeError("STEP inputs changed during the run; discard this run and repeat")
    if any(sha(p) != value for p, value in plugin_hashes.items()):
        raise RuntimeError("Installed plugin changed during the run; discard this run and repeat")
    passed = (all(r["status"] == "pass" for r in inventories.values()) and len(fits) == 3 and
              all(r["summary"]["status"] == "pass" for r in fits.values()))
    report = dict(
        status="pass" if passed else "fail", generated_utc=datetime.now(timezone.utc).isoformat(),
        execution="Direct, unmodified installed Physical Engineering assembly_fit.py functions on Windows",
        supported_native_runtime=False, standard_cli_returncode=cli.returncode,
        plugin=str(plugin), plugin_source_sha256=plugin_hashes,
        wrapper_sha256=sha(__file__), source_cad_directory=str(cad), inputs=source_records,
        coordinate_frame="STEP installed positions preserved; millimetres; identity fit transform",
        criterion=dict(minimum_clearance_mm=args.min_mm,
                       basis="Nominal CAD regression threshold; not a print process qualification",
                       pair="Base/Keeper/Deck/Lid against nominal 1.40 mm OD W1, W2, W3, W4 and W5"),
        selected_occurrences=selected, selected_wire_solid_counts=solid_counts,
        measured_solid_pair_counts={name: len(value["pairs"]) for name, value in fits.items()},
        qualification=qualification,
        inventories={name: {key: value[key] for key in ("status", "solid_count", "occurrence_count", "issues")}
                     for name, value in inventories.items()},
        fits={name: value["summary"] for name, value in fits.items()},
        limitations=[
            "Plugin's supported macOS arm64/Python 3.14 pinned Text-to-CAD runtime was not run; its standard CLI rejection is retained.",
            "Windows build123d/OCP versions differ from plugin pins. Known analytic cases qualify only the geometry APIs exercised here.",
            "Inventories validate exported solids, not component completeness, manufacturing drawings or the physical device.",
            "Clearance is the shortest 3D nominal CAD gap, not a directional gap, FDM tolerance stack, insertion study or flexible wire simulation.",
            "W1-W5 nominal 1.40 mm insulation OD is a design assumption; measure the actual AWG26 wire and print a fit coupon.",
            "Fits cover W1-W5 against printed parts only; wire-to-wire and other component clearances, fasteners, electrical connections and thermal/structural performance need separate evidence.",
        ])
    write(output / "report.json", report)
    lines = ["# Physical Engineering geometry worker check", "", f"Result: **{report['status']}**.", "",
             report["execution"] + ".", "", "The standard pinned runtime was not used. See `standard-cli.json` for its actual result and `environment.json` for this runtime.", "",
             "| Assembly | Minimum allowed (mm) | Measured (mm) | Intersections | Result |",
             "| --- | ---: | ---: | ---: | --- |"]
    for kit, result in report["fits"].items():
        lines.append(f"| {kit} | {result['minimum_mm']:.3f} | {result['measured_mm']:.6f} | {result['overlap_count']} | {result['status']} |")
    lines.extend(["", "All five named wires W1-W5 are measured against Base, Keeper, Deck and Lid. Both W1/W2 solids in Anchor-2200 are included; the report records per-wire solid counts and total measured pairs.", "",
                  "All input STEP bytes and plugin source files were hashed before and after measurement. Per-pair distances, closest points, source hashes and placed STEP previews are in `fits/`.", "",
                  "The three analytic qualification cases passed: 2 mm gap at a 2 mm limit; expected failure at a 2.1 mm limit; expected failure with 100 mm³ solid overlap.", ""])
    lines.extend("- " + item for item in report["limitations"])
    (output / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0 if passed else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, default=DEFAULT_PLUGIN)
    parser.add_argument("--cad-dir", type=Path, default=ROOT / "CAD")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--min-mm", type=float, default=0.10)
    args = parser.parse_args()
    try:
        raise SystemExit(run(args))
    except Exception as error:
        print(f"Plugin inspection incomplete: {type(error).__name__}: {error}", file=sys.stderr)
        raise SystemExit(1) from error
