param([ValidateSet('tensorflow','litert-float')][string]$Backend='tensorflow',[string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'backend-fault'
try{
    & "$PSScriptRoot/setup_jre17.ps1"
    $jar=Join-Path $ProjectRoot 'build/SemanticSirenLab.jar'
    if(!(Test-Path -LiteralPath $jar)){& "$PSScriptRoot/build.ps1"}
    $newest=Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Sort-Object LastWriteTime -Descending|Select-Object -First 1
    if($newest.LastWriteTime -gt (Get-Item -LiteralPath $jar).LastWriteTime){throw 'Current Java source is newer than the JAR. Build separately before running this fault test'}
    $output=Join-Path $ProjectRoot ('.runtime/backend-fault-check-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds());$classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -cp $jar -d $classes (Join-Path $ProjectRoot 'tests/java/DetectorBackendFailureTest.java')
    if($LASTEXITCODE -ne 0){throw 'Backend fault test compilation failed'}
    $runtime=Get-ChildItem -LiteralPath (Join-Path $ProjectRoot '.runtime/jre17') -Directory|Where-Object {Test-Path -LiteralPath (Join-Path $_.FullName 'bin/java.exe')}|Select-Object -First 1
    Update-LabTestLease $lease
    $cp=$jar+';'+$classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')
    & (Join-Path $runtime.FullName 'bin/java.exe') '-Xmx512m' '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' "-Dlab.detectorBackend=$Backend" -cp $cp lab.DetectorBackendFailureTest $ProjectRoot (Join-Path $output 'result.json')
    if($LASTEXITCODE -ne 0){throw 'Real classifier-process recovery failed; evidence remains local'}
    Write-Host 'PASS controlled own-classifier process loss; no microphone or physical output.'
    Write-Host ('Local evidence: '+$output)
}finally{Exit-LabTestLease $lease}
