param([string]$OutputDirectory='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot\java-common.ps1"
. "$PSScriptRoot\hash.ps1"
if(!$OutputDirectory){$OutputDirectory=Join-Path $ProjectRoot 'experiments\window-phase-v051'}
$output=[IO.Path]::GetFullPath($OutputDirectory)
if(!$output.StartsWith((Join-Path $ProjectRoot 'experiments')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Output must be inside this project experiments directory'}
$snapshot=Join-Path $ProjectRoot 'research\source-snapshots\v05-detection-stage1'
$frozen=Join-Path $snapshot 'java\src\lab\WarningBackend.java'
$manifest=Get-Content -LiteralPath (Join-Path $snapshot 'manifest.json') -Raw|ConvertFrom-Json
if((Get-LabFileHash -LiteralPath $frozen).Hash.ToLowerInvariant() -ne $manifest.files.'java/src/lab/WarningBackend.java'){throw 'Preserved baseline source does not match its measured hash'}
$summary=Join-Path $output 'summary.json'
if(Test-Path -LiteralPath $summary){
    $existing=Get-Content -LiteralPath $summary -Raw|ConvertFrom-Json
    $backend=(Get-LabFileHash -LiteralPath (Join-Path $ProjectRoot 'java\src\lab\WarningBackend.java')).Hash.ToLowerInvariant()
    $buffer=(Get-LabFileHash -LiteralPath (Join-Path $ProjectRoot 'java\src\lab\WarningWindowBuffer.java')).Hash.ToLowerInvariant()
    if($existing.passed -and $existing.current_backend_source_sha256 -eq $backend -and $existing.window_buffer_sha256 -eq $buffer){Write-Host 'Existing valid phase/oracle study retained; no model reload or repeat.';return}
    throw 'Existing study is incomplete or from different code. Preserve it and choose a new -OutputDirectory.'
}
if((Test-Path -LiteralPath $output) -and (Get-ChildItem -LiteralPath $output | Select-Object -First 1)){throw 'Earlier partial output preserved; choose a new directory'}
foreach($file in @('samples\esc50-siren.wav','samples\dataset\1-17124-A-43.wav','samples\japanese-ambulance-preview.mp3','samples\quality-v04\horn_short_534926.mp3')){if(!(Test-Path -LiteralPath (Join-Path $ProjectRoot $file))){throw 'Research needs registered licensed local recordings; ordinary App operation does not. See dataset manifests.'}}
& "$PSScriptRoot\build.ps1"
$helper=Join-Path $ProjectRoot '.runtime\window-tests';$baseline=Join-Path $ProjectRoot '.runtime\window-tests-stage1'
New-Item -ItemType Directory -Force $helper,$baseline,$output|Out-Null
$classes=Join-Path $ProjectRoot 'build\classes';$test=Join-Path $ProjectRoot 'tests\java\DetectionWindowParity.java'
& (Join-Path $LabJdk 'bin\javac.exe') --release 17 -encoding UTF-8 -cp $classes -d $helper $test
if($LASTEXITCODE -ne 0){throw 'Current parity harness compilation failed'}
& (Join-Path $LabJdk 'bin\javac.exe') --release 17 -encoding UTF-8 -cp $classes -d $baseline $frozen $test
if($LASTEXITCODE -ne 0){throw 'Preserved baseline compilation failed'}
foreach($version in @('stage1','current')){
    $first=if($version -eq 'stage1'){$baseline}else{$helper}
    $cp=$first+';'+(Join-Path $ProjectRoot 'build\SemanticSirenLab.jar')
    foreach($case in @(@('siren','samples\esc50-siren.wav'),@('horn','samples\dataset\1-17124-A-43.wav'))){
        & (Join-Path $LabJdk 'bin\java.exe') -cp $cp lab.DetectionWindowParity $ProjectRoot (Join-Path $ProjectRoot $case[1]) (Join-Path $output ($version+'-'+$case[0]+'.csv'))
        if($LASTEXITCODE -ne 0){throw 'Real Java/model window parity failed'}
    }
}
& (Join-Path $ProjectRoot '.venv-yamnet\Scripts\python.exe') -X utf8 (Join-Path $PSScriptRoot 'audit_detection_windows.py') --input-dir $output
if($LASTEXITCODE -ne 0){throw 'Official model oracle/phase survey failed; partial results retained'}
