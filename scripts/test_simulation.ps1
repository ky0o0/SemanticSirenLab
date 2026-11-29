param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'simulation'
try{
    & "$PSScriptRoot/setup_jre17.ps1"
    $output=Join-Path $ProjectRoot ('.runtime/simulation-check-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    $sources+=Join-Path $ProjectRoot 'tests/java/SimulationTest.java'
    $sources+=Join-Path $ProjectRoot 'tests/java/PcmTransportFaultTest.java'
    $sources+=Join-Path $ProjectRoot 'tests/java/ResearchBrowserTest.java'
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Simulation test compilation failed'}
    Update-LabTestLease $lease
    $java=Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe'
    & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp ($classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')) lab.SimulationTest $ProjectRoot $output
    if($LASTEXITCODE -ne 0){throw 'Simulation unit checks failed'}
    & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp ($classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')) lab.PcmTransportFaultTest $ProjectRoot $output
    if($LASTEXITCODE -ne 0){throw 'Injected transport fault checks failed'}
    & $java '-Dfile.encoding=UTF-8' -cp $classes lab.ResearchBrowserTest $ProjectRoot (Join-Path $output 'research-browser.json')
    if($LASTEXITCODE -ne 0){throw 'Published research browser checks failed'}
    Write-Host ('Evidence: '+$output)
}finally{Exit-LabTestLease $lease}
