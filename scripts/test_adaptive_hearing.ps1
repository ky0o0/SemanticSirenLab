param([Parameter(Mandatory=$true)][string]$ResultDirectory,[string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'adaptive-hearing'
try {
    $output=Join-Path $ProjectRoot ('.runtime/adaptive-check-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    foreach($name in @('AdaptiveRenderFixture','WarningOverlayTest','AdaptiveSourceTest')){$sources+=Join-Path $ProjectRoot ('tests/java/'+$name+'.java')}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Adaptive checks compilation failed'}
    Update-LabTestLease $lease
    $java=Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe'
    if(!(Test-Path -LiteralPath $java)){throw 'Run scripts/setup_jre17.ps1 first for Java17 verification'}
    $cp=$classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')
    & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp lab.WarningOverlayTest $ProjectRoot $ResultDirectory (Join-Path $output 'overlays.json')
    if($LASTEXITCODE -ne 0){throw 'Warning status/overlay checks failed'}
    & $java -cp $cp lab.AdaptiveSourceTest $output
    if($LASTEXITCODE -ne 0){throw 'Cached source identity checks failed'}
    & (Join-Path $ProjectRoot '.venv-yamnet/Scripts/python.exe') -X utf8 (Join-Path $ProjectRoot 'tests/test_adaptive_hearing.py') --output (Join-Path $output 'controller.json')
    if($LASTEXITCODE -ne 0){throw 'Adaptive controller checks failed'}
    Write-Host ('Adaptive checks saved: '+$output)
} finally { Exit-LabTestLease $lease }
