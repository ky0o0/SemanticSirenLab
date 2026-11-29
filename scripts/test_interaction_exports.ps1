param([Parameter(Mandatory=$true)][string]$ResultDirectory,[Parameter(Mandatory=$true)][string]$ScoresCsv,[string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'interaction-exports'
try{
    $output=Join-Path $ProjectRoot ('.runtime/interaction-exports-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    foreach($name in @('AuditionStatusTest','SynchronizedChartsTest','PcmTransportFaultTest','SimulationTest','ResearchExportTest','PairedExportTest')){$sources+=Join-Path $ProjectRoot ('tests/java/'+$name+'.java')}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Interaction/export test compilation failed'}
    Update-LabTestLease $lease
    $java=Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe'
    if(!(Test-Path -LiteralPath $java)){throw 'Run scripts/setup_jre17.ps1 first'}
    $cp=$classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')
    & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp lab.AuditionStatusTest $ProjectRoot $ResultDirectory (Join-Path $output 'audition.json')
    if($LASTEXITCODE -ne 0){throw 'Audition state checks failed'}
    & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp lab.SynchronizedChartsTest $ProjectRoot $ResultDirectory (Join-Path $output 'charts.json')
    if($LASTEXITCODE -ne 0){throw 'Shared chart checks failed'}
    & $java '-Dfile.encoding=UTF-8' -cp $cp lab.PcmTransportFaultTest $ProjectRoot (Join-Path $output 'transport')
    if($LASTEXITCODE -ne 0){throw 'Transport fault checks failed'}
    & $java '-Dfile.encoding=UTF-8' -cp $cp lab.ResearchExportTest $ProjectRoot (Join-Path $output 'research-csv')
    if($LASTEXITCODE -ne 0){throw 'Research CSV regression failed'}
    & $java '-Dfile.encoding=UTF-8' -cp $cp lab.PairedExportTest $ProjectRoot (Join-Path $output 'paired') $ScoresCsv
    if($LASTEXITCODE -ne 0){throw 'Paired record export checks failed'}
    Write-Host ('Interaction/export evidence: '+$output)
}finally{Exit-LabTestLease $lease}
