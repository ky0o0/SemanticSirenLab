param([switch]$SkipModel)
$ErrorActionPreference='Stop'
. "$PSScriptRoot\java-common.ps1"
. "$PSScriptRoot\hash.ps1"
& "$PSScriptRoot\setup_jre17.ps1"
& "$PSScriptRoot\build.ps1"
$runtime=Get-ChildItem -LiteralPath (Join-Path $ProjectRoot '.runtime/jre17') -Directory|Where-Object {Test-Path -LiteralPath (Join-Path $_.FullName 'bin/java.exe')}|Select-Object -First 1
$java17=Join-Path $runtime.FullName 'bin/java.exe'
$testClasses=Join-Path $ProjectRoot '.runtime/java17-test-classes'
New-Item -ItemType Directory -Force $testClasses|Out-Null
$tests=@('WarningPreferencesTest','WarningStateSettingsTest','WarningPreferencesGuiTest','DetectionWindowBufferTest','DetectionWindowSmoke')|ForEach-Object {Join-Path $ProjectRoot "tests/java/$_.java"}
& (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -cp (Join-Path $ProjectRoot 'build/SemanticSirenLab.jar') -d $testClasses $tests
if($LASTEXITCODE -ne 0){throw 'Java17 test compilation failed'}
$cp=$testClasses+';'+(Join-Path $ProjectRoot 'build/SemanticSirenLab.jar')+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')
$testResults=@()
foreach($test in @('WarningPreferencesTest','WarningStateSettingsTest','WarningPreferencesGuiTest','DetectionWindowBufferTest','DetectionWindowSmoke')){
    & $java17 '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' -cp $cp "lab.$test" $ProjectRoot
    if($LASTEXITCODE -ne 0){throw "Java17 failed: $test"}
    $testResults += [ordered]@{test=$test;exit_code=0}
}
if(!$SkipModel){
    $modelTestStart=[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
    $sample=Join-Path $ProjectRoot 'samples/esc50-siren.wav'
    if(!(Test-Path -LiteralPath $sample)){throw 'Restore the licensed test recording or use -SkipModel; do not substitute microphone input'}
    & $java17 '-Xmx512m' '-Dfile.encoding=UTF-8' "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build/SemanticSirenLab.jar') --detection-test $sample
    if($LASTEXITCODE -ne 0){throw 'Actual Java17 / Python model pipe regression failed'}
    $testResults += [ordered]@{test='actual official YAMNet / Java17 pipe / recorded input';exit_code=0}
    $modelRuns=@(Get-ChildItem -LiteralPath (Join-Path $ProjectRoot 'experiments') -Directory -Filter 'detection-self-test-*'|Where-Object {$_.Name -match '^detection-self-test-(\d+)$' -and [long]$Matches[1] -ge $modelTestStart})
    if($modelRuns.Count -ne 1){throw 'Cannot uniquely identify actual model self-test output'}
    $modelSummary=Get-Content -LiteralPath (Join-Path $modelRuns[0].FullName 'summary.json') -Raw|ConvertFrom-Json
    $modelPolicy=Get-Content -LiteralPath (Join-Path $modelRuns[0].FullName 'research-policy.json') -Raw|ConvertFrom-Json
    if(!$modelSummary.passed -or !$modelPolicy.public_export_allowed -or $modelSummary.input_sha256 -ne (Get-LabFileHash -LiteralPath $sample -Algorithm SHA256).Hash.ToLowerInvariant()){throw 'Model self-test export provenance mismatch'}
}
$proofDir=Join-Path $ProjectRoot 'research/verification/detection-v052'
New-Item -ItemType Directory -Force $proofDir|Out-Null
if(!$SkipModel){Copy-Item -LiteralPath (Join-Path $modelRuns[0].FullName 'summary.json') -Destination (Join-Path $proofDir ($modelRuns[0].Name+'.json'))}
$proof=[ordered]@{passed=$true;scope='Actual isolated Temurin Java17 runtime; no physical audio';time_utc=[DateTime]::UtcNow.ToString('o');runtime_version=$runtime.Name;jar_sha256=(Get-LabFileHash -LiteralPath (Join-Path $ProjectRoot 'build/SemanticSirenLab.jar') -Algorithm SHA256).Hash.ToLowerInvariant();model_test_included=(!$SkipModel);tests=$testResults;physical_microphone_opened=$false;physical_output_opened=$false}
$proofFile=Join-Path $proofDir ('java17-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()+'.json')
[IO.File]::WriteAllText($proofFile,($proof|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
Write-Host 'PASS actual Java17 runtime, silent controls, exact windows, settings; model scope controlled by -SkipModel'
