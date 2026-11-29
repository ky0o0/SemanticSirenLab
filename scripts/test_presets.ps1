param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'presets'
try{
    & "$PSScriptRoot/setup_jre17.ps1"
    $output=Join-Path $ProjectRoot ('.runtime/preset-check-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    $sources+=Join-Path $ProjectRoot 'tests/java/PresetWorkspaceTest.java'
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Preset test compilation failed'}
    Update-LabTestLease $lease
    $java=Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe'
    & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp ($classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')) lab.PresetWorkspaceTest $ProjectRoot (Join-Path $output 'summary.json')
    if($LASTEXITCODE -ne 0){throw 'Preset test failed: restore licensed preset pack and local alexgrohl music first; no microphone substitute'}
    Write-Host ('Silent real-file preset evidence: '+$output)
}finally{Exit-LabTestLease $lease}
