param([string]$ResultDirectory='',[string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'synchronized-charts'
try{
    if(!$ResultDirectory){$pointer=Join-Path $ProjectRoot '.runtime/simulations/last-hearing.txt';if(!(Test-Path -LiteralPath $pointer)){throw 'Generate a five-mode file result first; no microphone substitute'};$id=(Get-Content -LiteralPath $pointer -Raw).Trim();if($id -notmatch '^[a-f0-9-]{36}$'){throw 'Invalid saved result id'};$ResultDirectory=Join-Path $ProjectRoot ('.runtime/simulations/'+$id)}
    & "$PSScriptRoot/setup_jre17.ps1"
    $output=Join-Path $ProjectRoot ('.runtime/dual-charts-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds());$classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName);$sources+=Join-Path $ProjectRoot 'tests/java/SynchronizedChartsTest.java'
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Synchronized chart test compilation failed'}
    Update-LabTestLease $lease
    & (Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe') '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp ($classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')) lab.SynchronizedChartsTest $ProjectRoot $ResultDirectory (Join-Path $output 'summary.json')
    if($LASTEXITCODE -ne 0){throw 'Synchronized chart checks failed'}
    Write-Host ('Chart evidence: '+$output)
}finally{Exit-LabTestLease $lease}
