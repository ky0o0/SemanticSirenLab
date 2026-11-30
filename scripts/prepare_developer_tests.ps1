param([switch]$CheckOnly,[string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
$script:ProjectRoot=Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot/test-lease.ps1"
. "$PSScriptRoot/developer-test-tools.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'developer-test-tools'
try{
    $folder=Join-Path $ProjectRoot ('.runtime/developer-test-tools-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds());New-Item -ItemType Directory -Force $folder|Out-Null
    $probe={Get-LabDeveloperToolState $ProjectRoot}
    $install={param($Name)
        Update-LabTestLease $lease
        Invoke-LabToolSetupProcess $ProjectRoot $Name $lease $folder
    }
    $result=Invoke-LabDeveloperPreparation $ProjectRoot $probe $install -CheckOnly:$CheckOnly
    [IO.File]::WriteAllText((Join-Path $folder 'tools.json'),($result|ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false))
    Write-Host ('Developer tools ready: '+$result.Ready+'; installed '+$result.Installed.Count+'; preserved '+$result.PreservedIncomplete.Count)
    Write-Host ('Private tool report: '+$folder)
    if(!$result.Ready){throw 'Developer tools missing. Run PrepareDeveloperTests.cmd without -CheckOnly after DetectionSetup/FirstSetup. No tools installed during check-only.'}
}finally{Exit-LabTestLease $lease}
