$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$base=Join-Path $root '.runtime\python310\tools\python.exe'
$python=Join-Path $root '.venv-yamnet\Scripts\python.exe'
if(!(Test-Path -LiteralPath $base)){throw 'Run Setup.cmd first'}
if(Test-Path -LiteralPath $python){
    $expectedBase=Split-Path $base -Parent
    $actualBase=(& $python -c 'import sys; print(sys.base_prefix)' | Out-String).Trim()
    if($LASTEXITCODE -ne 0 -or $actualBase -ne $expectedBase){
        $auxRoot=[IO.Path]::GetFullPath((Join-Path $root '.venv-yamnet'))
        if(!$auxRoot.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase) -or (((Get-Item -LiteralPath $auxRoot).Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0)){throw 'Unexpected auxiliary environment location'}
        Move-Item -LiteralPath $auxRoot -Destination ($auxRoot+'-old-'+(Get-Date -Format 'yyyyMMddHHmmss'))
    }
}
if(!(Test-Path -LiteralPath $python)){
    & $base -X utf8 -m venv (Join-Path $root '.venv-yamnet')
    if($LASTEXITCODE -ne 0){throw 'Auxiliary venv creation failed'}
}
& $python -X utf8 (Join-Path $PSScriptRoot 'fetch_yamnet.py')
if($LASTEXITCODE -ne 0){throw 'Optional model asset check failed'}
$requirements=Join-Path $root 'requirements-yamnet-lock.txt'
$check=Join-Path $root '.runtime\development\aux-requirements-check.py'
New-Item -ItemType Directory -Force (Split-Path $check -Parent)|Out-Null
@'
import importlib.metadata as m,sys,json
from pathlib import Path
missing=[]
for line in Path(sys.argv[1]).read_text(encoding='utf-8-sig').splitlines():
    if not line.strip() or line.startswith('#'):continue
    name,version=line.strip().split('==',1)
    try:actual=m.version(name)
    except m.PackageNotFoundError:actual=None
    if actual!=version:missing.append(line.strip())
print(json.dumps(missing))
raise SystemExit(1 if missing else 0)
'@|Set-Content -LiteralPath $check -Encoding utf8
& $python -X utf8 (Join-Path $PSScriptRoot 'clean_aux_metadata.py')
if($LASTEXITCODE -ne 0){throw 'Auxiliary metadata validation failed'}
$missingText=(& $python -X utf8 $check $requirements | Out-String)
if($LASTEXITCODE -ne 0){
    $missing=@($missingText|ConvertFrom-Json)
    # Native extended-length path avoids TensorFlow header extraction MAX_PATH errors;
    # no registry, system path, security or existing PyTorch environment is changed.
    $site=Join-Path $root '.venv-yamnet\Lib\site-packages';$resolved=[IO.Path]::GetFullPath($site)
    if(!$resolved.StartsWith((Join-Path $root '.venv-yamnet')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Auxiliary target outside project'}
    $extended='\\?\'+$resolved
    & $python -X utf8 -m pip install --disable-pip-version-check --cache-dir (Join-Path $root '.runtime\pip-cache') --upgrade --no-deps --target $extended @missing
    if($LASTEXITCODE -ne 0){throw 'Optional CPU dependency installation failed; core environment unchanged'}
}
& $python -X utf8 (Join-Path $PSScriptRoot 'clean_aux_metadata.py')
if($LASTEXITCODE -ne 0){throw 'Auxiliary stale-metadata quarantine failed'}
& $python -X utf8 $check $requirements
if($LASTEXITCODE -ne 0){throw 'Pinned optional versions do not match after installation'}
& $python -X utf8 -m pip check
if($LASTEXITCODE -ne 0){throw 'Optional dependency consistency failed'}
Write-Host 'Official YAMNet CPU detector ready (Siren / Car Horn). This is classification, not sound extraction.'
