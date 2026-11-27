$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$base=Join-Path $root '.runtime\python310\tools\python.exe'
$python=Join-Path $root '.venv-yamnet\Scripts\python.exe'
if(!(Test-Path -LiteralPath $base)){throw 'Run Setup.cmd first'}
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
import importlib.metadata as m,sys
from pathlib import Path
ok=True
for line in Path(sys.argv[1]).read_text(encoding='utf-8-sig').splitlines():
    if not line.strip() or line.startswith('#'):continue
    name,version=line.strip().split('==',1)
    try:ok=ok and m.version(name)==version
    except m.PackageNotFoundError:ok=False
raise SystemExit(0 if ok else 1)
'@|Set-Content -LiteralPath $check -Encoding utf8
& $python -X utf8 $check $requirements
if($LASTEXITCODE -ne 0){
    # Native extended-length path avoids TensorFlow header extraction MAX_PATH errors;
    # no registry, system path, security or existing PyTorch environment is changed.
    $site=Join-Path $root '.venv-yamnet\Lib\site-packages';$resolved=[IO.Path]::GetFullPath($site)
    if(!$resolved.StartsWith((Join-Path $root '.venv-yamnet')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Auxiliary target outside project'}
    $extended='\\?\'+$resolved
    & $python -X utf8 -m pip install --disable-pip-version-check --cache-dir (Join-Path $root '.runtime\pip-cache') --upgrade --target $extended -r $requirements
    if($LASTEXITCODE -ne 0){throw 'Optional CPU dependency installation failed; core environment unchanged'}
}
& $python -X utf8 -m pip check
if($LASTEXITCODE -ne 0){throw 'Optional dependency consistency failed'}
Write-Host 'YAMNet optional CPU module ready. It classifies sounds; it does not separate bicycle bells.'
