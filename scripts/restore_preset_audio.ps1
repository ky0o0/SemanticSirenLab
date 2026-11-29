param([Parameter(Mandatory=$true)][string]$AudioPack,[string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
$ProjectRoot=Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'preset-restore'
try{
    & $lease.Python -X utf8 (Join-Path $PSScriptRoot 'preset_audio_pack.py') restore $AudioPack
    if($LASTEXITCODE -ne 0){throw 'Preset restore failed. Existing changed files were preserved; review the error before trying again.'}
}finally{Exit-LabTestLease $lease}
