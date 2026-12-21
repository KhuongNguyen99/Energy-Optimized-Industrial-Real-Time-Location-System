# v1 firmware and bench tools

[Prototype overview](../README.md) · [Assigned boards and update guide](tdoa/README.md) · [BLE receiver guide](tdoa/pc/README.md)

The tag sends an uplink blink. A1 supplies timing. A1, A3 and A4 report over BLE to the PC. T1 and T2 are assigned. A2 is unassigned. Verify serial numbers with the board table before any installation.

| Location | Purpose |
|---|---|
| [tdoa](tdoa/) | Active bench sources and build scripts |
| [tdoa/images](tdoa/images/) | Complete role-specific HEX images with S140 |
| [tdoa/pc](tdoa/pc/) | Bench receiver, geometry and position filter |
| [DWM3001C-starter-firmware](DWM3001C-starter-firmware/) | Upstream Git checkout and driver library shared with the build |
| [tests](tests/) and [tdoa/tests](tdoa/tests/) | Offline deployment checks and radio protocol fixtures |
| [backups](backups/) and [tdoa/build](tdoa/build/) | Earlier sources, test programs, build maps and images. Device readbacks and session logs stay on the bench PC. |

## Prepare a new copy

Both prototypes use the [upstream driver](https://github.com/Uberi/DWM3001C-starter-firmware) at the revision recorded in the Git submodule. Use a Git clone for the following steps. From the repository root, run these commands in PowerShell with Python 3.11 installed.

```powershell
git submodule update --init --recursive
py -3.11 -m venv tools/venv
& ./tools/venv/Scripts/python.exe -m pip install -r prototype/v1/firmware/requirements.txt
```

The Python environment is local to each PC. Building the embedded images also requires the ARM tools and Nordic SDK used in [build.sh](tdoa/build.sh). Device programming requires J-Link and the correct board assignments. The offline checks below do not program devices.

## Check without programming

Run the following from this firmware folder in PowerShell. The last command uses WSL and a C compiler.

```powershell
$python = '..\..\..\tools\venv\Scripts\python.exe'
& $python -B -m unittest discover -s tests -v
& $python -B -m unittest discover -s tdoa/pc -v
& $python -B tdoa/tests/check_uplink.py
```

For live reception, run **Start anchors.cmd** from the tdoa folder. Enter surveyed coordinates and tag height in [geometry.yaml](tdoa/pc/geometry.yaml) to enable positioning. The **Update** launchers can program devices when run without arguments. Read the assignment table and backup instructions first.
