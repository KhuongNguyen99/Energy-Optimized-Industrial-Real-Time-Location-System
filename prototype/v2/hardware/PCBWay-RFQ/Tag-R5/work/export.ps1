# Rebuild the R5 engineering-quotation files from the current R5 CAD.
# Read-only with respect to UWB-Tag-R5. Writes only Tag-R5 and TagR5_10_*.
$ErrorActionPreference = 'Stop'
$python = Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0\bin\python.exe'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not (Test-Path -LiteralPath $python)) { throw "KiCad Python missing: $python" }
foreach ($script in @('prepare.py', 'make_bom.py', 'package.py')) {
    & $python (Join-Path $here $script)
    if ($LASTEXITCODE -ne 0) { throw "$script failed with exit code $LASTEXITCODE; quotation files are not current" }
}
