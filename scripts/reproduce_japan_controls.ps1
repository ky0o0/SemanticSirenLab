param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
$script:ProjectRoot=Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'japanese-cached-controls'
try{
    $output=Join-Path $ProjectRoot ('.runtime/japanese-control-reproduction-'+[guid]::NewGuid().ToString('N'))
    & $lease.Python -X utf8 (Join-Path $PSScriptRoot 'report_japan_control_r98.py') --numeric-only --output $output
    if($LASTEXITCODE -ne 0){throw 'Saved Japanese numeric reproduction failed; originals preserved'}
    Write-Host ('Reproduced numeric tables and JSON: '+$output)
    Write-Host 'No JDK/compiler, Matplotlib, model weights, raw audio, microphone or playback is required.'
}finally{Exit-LabTestLease $lease}
