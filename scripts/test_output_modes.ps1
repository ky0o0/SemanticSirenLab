param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'output-modes'
try{
    & "$PSScriptRoot/setup_jre17.ps1"
    $output=Join-Path $ProjectRoot ('.runtime/output-modes-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    foreach($name in @('OutputModeTest.java','SimulationTest.java')){$sources+=Join-Path $ProjectRoot ('tests/java/'+$name)}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Output mode test compilation failed'}
    Update-LabTestLease $lease
    & (Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe') '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp ($classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')) lab.OutputModeTest $ProjectRoot $output
    if($LASTEXITCODE -ne 0){throw 'Output mode checks failed'}
    Write-Host ('Targeted output evidence: '+$output)
}finally{Exit-LabTestLease $lease}
