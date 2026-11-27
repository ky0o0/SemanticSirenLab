$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
& "$PSScriptRoot\download-samples.ps1"
& (Join-Path $root '.venv\Scripts\python.exe') -X utf8 (Join-Path $PSScriptRoot 'build_dataset.py')
if($LASTEXITCODE -ne 0){throw 'Dataset acquisition failed'}
Write-Host 'Licensed public recordings downloaded locally. Audio files are excluded from Git backup.'
