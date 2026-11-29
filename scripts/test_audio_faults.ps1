param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'audio-faults'
try{
& "$PSScriptRoot/setup_jre17.ps1"
$runtime=Get-ChildItem -LiteralPath (Join-Path $ProjectRoot '.runtime/jre17') -Directory|Where-Object {Test-Path -LiteralPath (Join-Path $_.FullName 'bin/java.exe')}|Select-Object -First 1
$java=Join-Path $runtime.FullName 'bin/java.exe'
$output=Join-Path $ProjectRoot ('.runtime/audio-fault-check-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
$classes=Join-Path $output 'classes'
New-Item -ItemType Directory -Force $classes|Out-Null
# Isolated compilation leaves the user's current packaged/tested JAR untouched.
$sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
$sources+=@('WarningAudioFaultTest','WarningOutputRecoveryGuiTest','DetectionCleanupFaultTest')|ForEach-Object {Join-Path $ProjectRoot "tests/java/$_.java"}
& (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
if($LASTEXITCODE -ne 0){throw 'Audio fault test compilation failed'}
$cp=$classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')
foreach($test in @('WarningAudioFaultTest','WarningOutputRecoveryGuiTest','DetectionCleanupFaultTest')){
    Update-LabTestLease $lease
    & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp "lab.$test" $ProjectRoot (Join-Path $output ($test+'.json'))
    if($LASTEXITCODE -ne 0){throw "Software-only fault regression failed: $test"}
}
Write-Host 'PASS software output errors and EDT-independent recovery; physical unplug/listening is still unverified.'
Write-Host ('Local JSON evidence: '+$output)
}finally{Exit-LabTestLease $lease}
