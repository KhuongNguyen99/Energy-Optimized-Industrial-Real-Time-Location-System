$ErrorActionPreference='Stop'
$files=@('inputs/Approved-W3.step','inputs/Alternating-hooks-test.step','checks/terminal_coordinates.json','source/viewer-test/test_viewer.py','Electrical/Wires.csv','checks/plugin/README.md','checks/plugin/windows-worker-requirements.txt','Electrical/UWB-Wiring.pdf','Electrical/bq25185-250mA.pdf')
$files += Get-ChildItem -LiteralPath 'source' -File | Where-Object Extension -ne '.json' | ForEach-Object { 'source/'+$_.Name }
$files += Get-ChildItem -LiteralPath 'Electrical/KiCad' -Recurse -File -Filter '*.kicad_sch' | ForEach-Object { [System.IO.Path]::GetRelativePath((Get-Location).Path,$_.FullName).Replace('\','/') }
$results=@('checks/W3-approval.json','README.md','Filament-plan.png','Preview.html','Parts.csv','Wire-guide.pdf','Wire-lengths.csv','Hook-sections.png','Hook-detail.png','Base-sections.png','Roof-detail.png','Clamp-lengths.png','checks/R08-compatible.json','Hook-deck.png','Hook-W3.png','checks/coupon-layout.json','source/plate-check.json','source/fit-check.json','checks/hook-check.json','checks/wire-check.json','checks/slice-check.json','checks/connectivity.json','checks/plugin/verified/report.json')
foreach($f in 'CAD','Print','source/scene'){
  $results += Get-ChildItem -LiteralPath $f -File -Recurse | ForEach-Object { [System.IO.Path]::GetRelativePath((Get-Location).Path,$_.FullName).Replace('\','/') }
}
$opts=@('record','.','uwb-cases-r09','--source','R09 M3 | Black bases, white lids, red tag decks, blue anchor decks | Four single-color 3MF plates, three case plates | 0.4 mm nozzle | OD 1.40 mm | CadQuery 2.6.1, Physical Engineering assembly_fit on Windows, PrusaSlicer 2.9.6, KiCad, ReportLab and Three.js. See README.md.')
foreach ($f in $files){ $opts+=@('--input',$f) }
foreach ($f in $results){ $opts+=@('--output',$f) }
& $pepy -B "$env:PE_PLUGIN/scripts/exchange.py" @opts
if ($LASTEXITCODE -ne 0) { throw 'Record failed' }
& $pepy -B "$env:PE_PLUGIN/scripts/exchange.py" check .

