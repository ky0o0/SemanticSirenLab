$ErrorActionPreference='Stop'
. "$PSScriptRoot\java-common.ps1"
& (Join-Path $ProjectRoot '.venv-yamnet\Scripts\python.exe') -X utf8 (Join-Path $PSScriptRoot 'verify_detection.py')
if($LASTEXITCODE -ne 0){throw 'Detection assets/dependencies failed'}
& (Join-Path $LabJdk 'bin\java.exe') '-Dfile.encoding=UTF-8' "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --devices
if($LASTEXITCODE -ne 0){throw 'Audio device inventory failed'}
Write-Host 'Device inventory only; no microphone or playback stream opened. Names remain local.'
