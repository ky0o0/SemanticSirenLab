param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
$script:ProjectRoot=Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'developer-checks'
try{
    & "$PSScriptRoot/prepare_developer_tests.ps1" -LeaseOwner $lease.Owner -LeaseToken $lease.Token
    $toolsOutput=Join-Path $ProjectRoot ('.runtime/developer-checks-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    & (Join-Path $ProjectRoot 'tests/powershell/developer_tools_test.ps1') -Root $ProjectRoot -Output $toolsOutput
    & "$PSScriptRoot/test_saved_results.ps1" -LeaseOwner $lease.Owner -LeaseToken $lease.Token
    & "$PSScriptRoot/test_session_bridge.ps1" -LeaseOwner $lease.Owner -LeaseToken $lease.Token
    Write-Host 'Developer checks passed. No new AI inference, microphone, physical audio or real music-session changes.'
}finally{Exit-LabTestLease $lease}
