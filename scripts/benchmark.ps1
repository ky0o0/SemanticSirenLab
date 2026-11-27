param([switch]$Long, [switch]$Include60)
. "$PSScriptRoot\java-common.ps1"
& "$PSScriptRoot\build.ps1"
if(!(Test-Path (Join-Path $ProjectRoot 'samples\esc50-siren.wav')) -and !(Test-Path (Join-Path $ProjectRoot 'experiments\japan-baseline-t2\original_channels\input.wav'))){
    & "$PSScriptRoot\download-samples.ps1"
}
$id=Get-Date -Format 'yyyyMMdd-HHmmss'
$out=Join-Path $ProjectRoot ('experiments\performance-suite\'+$id)
New-Item -ItemType Directory -Force $out | Out-Null
$snapshot=Join-Path $out 'tested-app.jar'
Copy-Item -LiteralPath (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') -Destination $snapshot
$minutes=@(1)
if($Long){$minutes=@(1,5,15,30)}
if($Include60){$minutes+=60}
& (Join-Path $ProjectRoot '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'stability_suite.py') --java (Join-Path $LabJdk 'bin\java.exe') --jar $snapshot --out $out --minutes $minutes
if($LASTEXITCODE -ne 0){throw 'Benchmark suite failed; see saved logs'}
