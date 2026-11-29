param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'detection-edges'
try{
    & "$PSScriptRoot/setup_jre17.ps1"
    $output=Join-Path $ProjectRoot ('.runtime/detection-edges-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds());$classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    $tests=@('ProcessTaskDeliveryTest','DetectionMissingSetupTest')
    if(Test-Path -LiteralPath (Join-Path $ProjectRoot 'samples/esc50-siren.wav')){$tests+='DetectionImportCancelTest'}else{Write-Host 'SKIP actual file cancel/restart: licensed local ESC fixture unavailable; no microphone substitute'}
    $sources+=$tests|ForEach-Object {Join-Path $ProjectRoot ('tests/java/'+$_+'.java')}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Detection edge test compilation failed'}
    $java=Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe';$cp=$classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')
    foreach($test in $tests){Update-LabTestLease $lease;& $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp ('lab.'+$test) $ProjectRoot (Join-Path $output ($test+'.json'));if($LASTEXITCODE -ne 0){throw ('Detection edge test failed: '+$test)}}
    Write-Host ('Actual Java17 edge evidence: '+$output)
}finally{Exit-LabTestLease $lease}
