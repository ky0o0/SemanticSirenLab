$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$good=$true
try { . "$PSScriptRoot\java-common.ps1"; & (Join-Path $LabJdk 'bin\java.exe') -version; Write-Host ('JDK: '+$LabJdk) }
catch { Write-Host ('JDK CHECK FAILED: '+$_); $good=$false }
$python=Join-Path $root '.venv\Scripts\python.exe'
if(Test-Path $python){
    & $python -X utf8 (Join-Path $root 'backend\diagnose.py')
    if($LASTEXITCODE -ne 0){$good=$false}
    & $python (Join-Path $PSScriptRoot 'verify_assets.py')
    if($LASTEXITCODE -ne 0){$good=$false}
}else{Write-Host 'Python venv absent. Run Setup.cmd';$good=$false}
if($good){
    & "$PSScriptRoot\start.ps1" --devices
    if($LASTEXITCODE -ne 0){$good=$false}
}
if(!$good){exit 1}
Write-Host 'Read-only checks complete. Device enumeration does not open microphone or playback.'
