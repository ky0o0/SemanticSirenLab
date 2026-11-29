param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
. "$PSScriptRoot/hash.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'cached-research'
try{
    & "$PSScriptRoot/setup_jre17.ps1"
    $jar=Join-Path $ProjectRoot 'build/SemanticSirenLab.jar'
    if(!(Test-Path -LiteralPath $jar)){& "$PSScriptRoot/build.ps1"}
    $output=Join-Path $ProjectRoot ('.runtime/cached-research-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds());$classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $names=@('ShortHopReplayStudy','MatchedSpanReplayStudy','CandidateHornReplayStudy')
    $sources=$names|ForEach-Object {Join-Path $ProjectRoot "tests/java/$_.java"}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -cp $jar -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Cached research replay compilation failed'}
    $runtime=Get-ChildItem -LiteralPath (Join-Path $ProjectRoot '.runtime/jre17') -Directory|Where-Object {Test-Path -LiteralPath (Join-Path $_.FullName 'bin/java.exe')}|Select-Object -First 1
    $java=Join-Path $runtime.FullName 'bin/java.exe';$cp=$jar+';'+$classes
    $jobs=@(
        @('ShortHopReplayStudy','research/data/short-hop-v054/windows.csv','research/data/short-hop-v054/replay.csv'),
        @('MatchedSpanReplayStudy','research/data/short-hop-v054/windows.csv','research/data/short-hop-v054/matched-span.csv'),
        @('CandidateHornReplayStudy','research/data/target-taxonomy-v054/short-hop-candidate-components.csv','research/data/target-taxonomy-v054/candidate-state-replay.csv')
    )
    $checks=@()
    foreach($job in $jobs){
        Update-LabTestLease $lease
        $actual=Join-Path $output ($job[0]+'.csv');$expected=Join-Path $ProjectRoot $job[2]
        & $java '-Dfile.encoding=UTF-8' -cp $cp ('lab.'+$job[0]) (Join-Path $ProjectRoot $job[1]) $actual
        if($LASTEXITCODE -ne 0){throw ('Cached replay failed: '+$job[0])}
        $normal=[IO.File]::ReadAllText($actual).Replace("`r`n","`n")
        if($normal -ne [IO.File]::ReadAllText($expected).Replace("`r`n","`n")){throw ('Cached result differs from published CSV: '+$job[0])}
        $checks+=[ordered]@{test=$job[0];expected=$job[2];rows=([IO.File]::ReadAllLines($actual).Length-1);normalized_csv_equal=$true;actual_sha256=(Get-LabFileHash -LiteralPath $actual).Hash.ToLowerInvariant()}
    }
    $proof=[ordered]@{passed=$true;checks=$checks;java_runtime=$runtime.Name;jar_sha256=(Get-LabFileHash -LiteralPath $jar).Hash.ToLowerInvariant();new_model_calls=0;physical_microphone_opened=$false;physical_output_opened=$false;scope='Published non-sensitive score CSV only; reproduces state calculations, not original inference, labels or acoustic experiments'}
    [IO.File]::WriteAllText((Join-Path $output 'result.json'),($proof|ConvertTo-Json -Depth 6),[Text.UTF8Encoding]::new($false))
    Write-Host 'PASS1098+549+2928 published replay rows exactly, without model/audio/private checkpoints.'
    Write-Host ('Local evidence: '+$output)
}finally{Exit-LabTestLease $lease}
