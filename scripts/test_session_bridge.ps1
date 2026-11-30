param([switch]$ProductionDeadlines,[string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'session-bridge'
try{
    $output=Join-Path $ProjectRoot ('.runtime/session-bridge-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    foreach($name in @('SessionVolumeFaultTest','SessionStallBaselineTest','SessionJvmExitFixture')){$sources+=Join-Path $ProjectRoot ('tests/java/'+$name+'.java')}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Bridge test compilation failed'}
    Update-LabTestLease $lease
    $java=Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe'
    if(!(Test-Path -LiteralPath $java)){throw 'Run scripts/setup_jre17.ps1 first'}
    & $java '-Dfile.encoding=UTF-8' -cp $classes lab.SessionVolumeFaultTest $ProjectRoot (Join-Path $output 'faults')
    if($LASTEXITCODE -ne 0){throw 'Virtual bridge fault tests failed'}
    if($ProductionDeadlines){
        Update-LabTestLease $lease
        & $java '-Dfile.encoding=UTF-8' -cp $classes lab.SessionStallBaselineTest (Join-Path $output 'production-policy-virtual-helper') 21000 false
        if($LASTEXITCODE -ne 0){throw 'Production-policy bounded exit test failed'}
    }
    Write-Host ('Virtual bridge evidence: '+$output)
}finally{Exit-LabTestLease $lease}
