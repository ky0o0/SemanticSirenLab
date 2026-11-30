param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
. "$PSScriptRoot/developer-test-tools.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'live-workspace'
try{
    $java=Find-LabTestJava17 $ProjectRoot $LabJdk
    if(!$java){throw 'Java17 runtime missing. Run PrepareDeveloperTests.cmd first.'}
    $output=Join-Path $ProjectRoot ('.runtime/live-workspace-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    foreach($name in @('LiveWorkspaceTest','LivePolicyTest','LiveLevelTest','OutputModeTest','SimulationTest')){$sources+=Join-Path $ProjectRoot ('tests/java/'+$name+'.java')}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Live workspace checks compilation failed'}
    $cp=$classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')
    foreach($name in @('LiveWorkspaceTest','OutputModeTest')){
        Update-LabTestLease $lease
        & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp ('lab.'+$name) $ProjectRoot (Join-Path $output $name)
        if($LASTEXITCODE -ne 0){throw ($name+' failed')}
    }
    & $java '-Dfile.encoding=UTF-8' -cp $cp lab.LivePolicyTest $ProjectRoot (Join-Path $output 'policy.json')
    if($LASTEXITCODE -ne 0){throw 'Live policy checks failed'}
    & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp lab.LiveLevelTest $ProjectRoot (Join-Path $output 'levels.json')
    if($LASTEXITCODE -ne 0){throw 'Live input-level checks failed'}
    Write-Host ('Live workspace evidence: '+$output)
}finally{Exit-LabTestLease $lease}
