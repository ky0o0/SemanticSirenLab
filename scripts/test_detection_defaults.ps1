param([string]$SavedResult='',[string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'detection-defaults'
try{
    if(!$SavedResult){$pointer=Join-Path $ProjectRoot '.runtime/simulations/last-hearing.txt';if(!(Test-Path -LiteralPath $pointer)){throw 'Generate a real five-mode file result first'};$id=(Get-Content -LiteralPath $pointer -Raw).Trim();if($id -notmatch '^[a-f0-9-]{36}$'){throw 'Invalid result id'};$SavedResult=Join-Path $ProjectRoot ('.runtime/simulations/'+$id)}
    & "$PSScriptRoot/setup_jre17.ps1"
    $output=Join-Path $ProjectRoot ('.runtime/defaults-check-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    foreach($name in @('DefaultParameterFlowTest.java','WarningPreferencesTest.java','WarningPreferencesGuiTest.java')){$sources+=Join-Path $ProjectRoot ('tests/java/'+$name)}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Default parameter test compilation failed'}
    Update-LabTestLease $lease
    $java=Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe';$cp=$classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')
    & $java '-Dfile.encoding=UTF-8' -cp $cp lab.WarningPreferencesTest | Set-Content -LiteralPath (Join-Path $output 'preferences.json')
    if($LASTEXITCODE -ne 0){throw 'Preference migration checks failed'}
    & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp lab.WarningPreferencesGuiTest $ProjectRoot
    if($LASTEXITCODE -ne 0){throw 'Preference GUI persistence checks failed'}
    & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp lab.DefaultParameterFlowTest $ProjectRoot $SavedResult (Join-Path $output 'flow.json')
    if($LASTEXITCODE -ne 0){throw 'Default/control/history checks failed'}
    Write-Host ('Targeted parameter evidence: '+$output)
}finally{Exit-LabTestLease $lease}
