# 所有运行时只写本项目；无管理员权限、不改 PATH/JAVA_HOME/执行策略。
param([switch]$WithYamnet,[switch]$SkipJavaBuild)
. "$PSScriptRoot\hash.ps1"
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = Split-Path $PSScriptRoot -Parent
$manifest = Get-Content (Join-Path $root 'vendor\manifest.json') -Raw | ConvertFrom-Json
$runtime = Join-Path $root '.runtime'
New-Item -ItemType Directory -Force $runtime | Out-Null
function Check-Hash($Path, $Expected) {
    if ((Get-LabFileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Expected) { throw "SHA256 mismatch: $Path" }
}
function Run-Python($Python, $Arguments) {
    & $Python -X utf8 @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Python command failed: $Arguments" }
}
$basePython = Join-Path $runtime 'python310\tools\python.exe'
if (!(Test-Path $basePython)) {
    $zip = Join-Path $runtime 'python-3.10.11.zip'
    if(!(Test-Path -LiteralPath $zip)){Invoke-WebRequest -UseBasicParsing 'https://api.nuget.org/v3-flatcontainer/python/3.10.11/python.3.10.11.nupkg' -OutFile $zip}
    Check-Hash $zip '7c6f99b160a36a7e09492dfcff2b0a3a60bb5229ca44cdcc3ecb32871a6144d0'
    Expand-Archive -LiteralPath $zip -DestinationPath (Join-Path $runtime 'python310') -Force
}
$venv = Join-Path $root '.venv'
$python = Join-Path $venv 'Scripts\python.exe'
# venv 的绝对基路径不能直接迁移；若复制后路径改变，保留旧目录并新建。
if (Test-Path $python) {
    $base = & $python -c 'import sys; print(sys.base_prefix)'
    if ($LASTEXITCODE -ne 0 -or $base -ne (Split-Path $basePython -Parent)) {
        $resolved = (Resolve-Path $venv).Path
        if (!(($resolved + '\').StartsWith($root + '\',[StringComparison]::OrdinalIgnoreCase))) { throw 'venv is outside project' }
        Move-Item -LiteralPath $resolved -Destination ($resolved + '-old-' + (Get-Date -Format 'yyyyMMddHHmmss'))
    }
}
if (!(Test-Path $python)) { Run-Python $basePython @('-m','venv',$venv) }
$cache = Join-Path $runtime 'pip-cache'
Run-Python $python @('-m','pip','install','--disable-pip-version-check','--cache-dir',$cache,'pip==24.3.1')
Run-Python $python @('-m','pip','install','--disable-pip-version-check','--cache-dir',$cache,'-r',(Join-Path $root 'requirements-inference.txt'))
Run-Python $python @('-m','pip','install','--disable-pip-version-check','--cache-dir',$cache,'-r',(Join-Path $root 'requirements-research.txt'))
Run-Python $python @('-m','pip','install','--disable-pip-version-check','--cache-dir',$cache,'--no-deps','torch==1.13.1+cpu','--index-url','https://download.pytorch.org/whl/cpu')
$official = Join-Path $root 'vendor\SemanticHearing'
if (!(Test-Path (Join-Path $official 'src\training\dcc_tf_binaural.py'))) {
    $archive = Join-Path $runtime 'official-source.zip'
    if (!(Test-Path $archive)) { Invoke-WebRequest -UseBasicParsing $manifest.source_archive_url -OutFile $archive }
    Check-Hash $archive $manifest.source_archive_sha256
    $expanded = Join-Path $runtime 'official-source'
    Expand-Archive -LiteralPath $archive -DestinationPath $expanded -Force
    $source = Join-Path $expanded ('SemanticHearing-' + $manifest.official_commit)
    New-Item -ItemType Directory -Force $official | Out-Null
    Get-ChildItem -LiteralPath $source -Force | Copy-Item -Destination $official -Recurse -Force
}
$checkpoint = Join-Path $official 'experiments\dc_waveformer\39.pt'
if (!(Test-Path $checkpoint)) {
    $partial = $checkpoint + '.download'
    Invoke-WebRequest -UseBasicParsing $manifest.checkpoint_url -OutFile $partial
    Check-Hash $partial $manifest.checkpoint_sha256
    Move-Item -LiteralPath $partial -Destination $checkpoint
}
Check-Hash $checkpoint $manifest.checkpoint_sha256
Run-Python $python @((Join-Path $PSScriptRoot 'verify_assets.py'))
$wheel = Join-Path $runtime 'speechbrain-0.5.14-py3-none-any.whl'
if (!(Test-Path $wheel)) {
    Run-Python $python @('-m','pip','download','--disable-pip-version-check','--cache-dir',$cache,'--no-deps','speechbrain==0.5.14','--dest',$runtime)
}
Run-Python $python @((Join-Path $PSScriptRoot 'bootstrap_sources.py'),$wheel)
Push-Location (Join-Path $root 'backend')
try { Run-Python $python @('-c','from model import Extractor; import numpy as np; m=Extractor(); print(m.step(np.zeros((480,2),np.float32)).shape)') }
finally { Pop-Location }
if(!$SkipJavaBuild){& "$PSScriptRoot\setup_jdk.ps1"; & "$PSScriptRoot\build.ps1"}
if($WithYamnet){& "$PSScriptRoot\setup_yamnet.ps1"}
Write-Host 'Setup complete. Run Start.cmd. Audio output remains off by default.'
