param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
. "$PSScriptRoot/developer-test-tools.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'persistent-model'
try{
    $java=Find-LabTestJava17 $ProjectRoot $LabJdk
    if(!$java){throw 'Java17 test runtime missing; run PrepareDeveloperTests.cmd'}
    $out=Join-Path $ProjectRoot ('.runtime/persistent-model-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $out 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    foreach($name in @('FakeModelWorker','FakeModelLauncher','DetectorServiceTest')){$sources+=Join-Path $ProjectRoot ('tests/java/'+$name+'.java')}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Persistent model test compilation failed'}
    Update-LabTestLease $lease
    & $java '-Dfile.encoding=UTF-8' -cp ($classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')) lab.DetectorServiceTest $ProjectRoot (Join-Path $out 'evidence')
    if($LASTEXITCODE -ne 0){throw 'Persistent model tests failed'}
    Write-Host ('Protocol-only evidence: '+$out)
}finally{Exit-LabTestLease $lease}
