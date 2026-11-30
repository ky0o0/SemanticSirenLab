param([string]$EnvironmentWav='',[string]$MusicWav='',[string]$ResultDirectory='',[string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
. "$PSScriptRoot/developer-test-tools.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'saved-results'
try{
    if([bool]$EnvironmentWav -ne [bool]$MusicWav){throw 'Provide both prepared stereo 44100Hz WAV files, or neither for integrity-only tests'}
    $output=Join-Path $ProjectRoot ('.runtime/saved-results-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    $sources+=Join-Path $ProjectRoot 'tests/java/HearingIdentityTest.java'
    if($ResultDirectory){foreach($name in @('HearingReuseWindowTest','AuditionStatusTest','SynchronizedChartsTest')){$sources+=Join-Path $ProjectRoot ('tests/java/'+$name+'.java')}}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Saved result test compilation failed'}
    Update-LabTestLease $lease
    $java=Find-LabTestJava17 $ProjectRoot $LabJdk
    if(!$java){throw 'Java17 test runtime missing. Run PrepareDeveloperTests.cmd first'}
    $testArgs=@('-Dfile.encoding=UTF-8','-cp',$classes,'lab.HearingIdentityTest',$ProjectRoot,(Join-Path $output 'fixtures'))
    if($EnvironmentWav){$testArgs+=@((Resolve-Path -LiteralPath $EnvironmentWav).Path,(Resolve-Path -LiteralPath $MusicWav).Path)}
    & $java @testArgs
    if($LASTEXITCODE -ne 0){throw 'Saved result identity checks failed'}
    if($ResultDirectory){
        Update-LabTestLease $lease
        $cp=$classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')
        foreach($name in @('HearingReuseWindowTest','AuditionStatusTest','SynchronizedChartsTest')){
            & $java '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp ('lab.'+$name) $ProjectRoot (Resolve-Path -LiteralPath $ResultDirectory).Path (Join-Path $output ($name+'.json'))
            if($LASTEXITCODE -ne 0){throw ($name+' failed')}
        }
    }
    Write-Host ('Saved result evidence: '+$output)
}finally{Exit-LabTestLease $lease}
