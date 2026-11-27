param([switch]$Tune)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$python=Join-Path $root '.venv\Scripts\python.exe'
if(!(Test-Path -LiteralPath $python)){throw 'Run Setup.cmd first'}
$manifest=Join-Path $root 'samples\dataset\manifest.json'
$missing=!(Test-Path -LiteralPath $manifest)
if(!$missing){
    $clips=(Get-Content -LiteralPath $manifest -Raw -Encoding utf8|ConvertFrom-Json).clips
    foreach($clip in $clips){if(!(Test-Path -LiteralPath (Join-Path $root $clip.file))){$missing=$true;break}}
}
if($missing){& "$PSScriptRoot\dataset.ps1"}
$out=Join-Path $root ('experiments\research-runs\'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $out -ErrorAction Stop|Out-Null
Write-Host 'Muted research only; no microphone, playback or training. Output:' $out
& $python -X utf8 -u (Join-Path $root 'backend\study.py') --output (Join-Path $out 'study') 2>&1|Tee-Object -FilePath (Join-Path $out 'study.log')
if($LASTEXITCODE -ne 0){throw 'Research study failed; partial output retained. Retry into a new directory.'}
if($Tune){
    & $python -X utf8 -u (Join-Path $root 'backend\tune.py') --steps 400 --out (Join-Path $out 'tuning') 2>&1|Tee-Object -FilePath (Join-Path $out 'tuning.log')
    if($LASTEXITCODE -ne 0){throw 'Tuning failed; partial output retained.'}
}
Write-Host 'Completed. Open Results in the app to view the new measured records.'
