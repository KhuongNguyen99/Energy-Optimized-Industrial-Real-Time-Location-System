# Physical Engineering checks on Windows

`source/plugin_check.py` executes the installed plugin's **unmodified**
`scripts/assembly_fit.py` inventory and solid-distance functions. It records the
installed worker and helper hashes, each STEP source and copied input hash, the
actual Python package versions, nearest points, all measured pairs, overlap
volumes and placed STEP previews.

This is a Windows adaptation of the plugin's geometry worker, **not** the
plugin's supported pinned macOS arm64/Python 3.14 Text-to-CAD runtime. The standard
CLI is attempted without alteration; its genuine refusal is retained in
`standard-cli.json`. No platform spoofing, changed plugin files or altered
runtime validation is involved. An existing CAD Python environment is not
modified.

The worker's exercised geometry operations are qualified before each run with
three analytic cases: a 2 mm gap that passes a 2 mm limit, the same gap that
fails a 2.1 mm limit, and a 100 mm³ overlap that fails even a zero-gap limit.

## Rerun

From the R04 folder in PowerShell, using the already prepared isolated runtime:

```powershell
& '.\checks\plugin\work\runtime\Scripts\python.exe' -B '.\source\plugin_check.py' --out '.\checks\plugin\R04-rerun'
```

The output directory must be new or empty. If CAD is regenerated, choose a new
output name. The command exits 0 for passing inventories and fits, 2 for a
measured failure, or 1 for an incomplete run. Existing output is never replaced.

To recreate the isolated environment (Python 3.11 is needed):

```powershell
uv venv --python 3.11 '.\checks\plugin\work\runtime-new'
uv pip sync --python '.\checks\plugin\work\runtime-new\Scripts\python.exe' '.\checks\plugin\windows-worker-requirements.txt'
& '.\checks\plugin\work\runtime-new\Scripts\python.exe' -B '.\source\plugin_check.py' --out '.\checks\plugin\R04-rerun-new'
```

The essential compatibility pins are build123d 0.10.0, cadquery-ocp
7.8.1.1.post1 and ocp-gordon 0.1.17. The requirements file freezes the actual
tested environment. These are distinct from the installed plugin's pinned
native-runtime requirements.

## Scope and acceptance

- Inventory all six enclosure STEP exports and the fit-coupon STEP.
- Extract the named W4 and W5 occurrences from each assembled wired STEP without
  changing placement. Use the three print solids from the corresponding plain
  STEP as the fixed geometry.
- Measure all solid pairs at the identity transform with a default minimum gap
  of 0.10 mm. This is the nominal CAD regression threshold used by the project;
  it is not an FDM process qualification or a tolerance allowance.
- Preserve the complete source files before import and recheck original/copy
  hashes after measurement. Reject changes during a run.

These checks do not establish actual insulation diameter, print accuracy,
insertion accessibility, retention force, electrical operation, or geometry
coverage beyond the supplied exports. AWG26 conductors are represented by a
nominal 1.40 mm insulation OD. Other wires and component clearances require the
project's separate checks.

The final results are in [verified](verified/README.md). The local worker environment and preliminary trials under work/ are excluded from the archive.
