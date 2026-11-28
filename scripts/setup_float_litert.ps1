param([switch]$SkipJavaBuild)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$base=Join-Path $root '.runtime/python310/tools/python.exe'
$tf=Join-Path $root '.venv-yamnet/Scripts/python.exe'
if(!(Test-Path -LiteralPath $base) -or !(Test-Path -LiteralPath $tf)){& "$PSScriptRoot/setup_detection.ps1" -SkipJavaBuild}
$python=Join-Path $root '.venv-litert/Scripts/python.exe'
if(!(Test-Path -LiteralPath $python)){& $base -X utf8 -m venv (Join-Path $root '.venv-litert');if($LASTEXITCODE -ne 0){throw 'Optional CPU venv creation failed'}}
$lock=Join-Path $root 'requirements-litert-lock.txt'
$check=@'
import importlib.metadata,pathlib,sys
missing=[]
for line in pathlib.Path(sys.argv[1]).read_text(encoding='utf-8').splitlines():
 if not line.strip() or line.startswith('#'):continue
 name,expected=line.split()[0].split('==')
 try:actual=importlib.metadata.version(name)
 except importlib.metadata.PackageNotFoundError:actual=None
 if actual!=expected:missing.append(name)
print('Missing/mismatched optional CPU packages: '+','.join(missing) if missing else 'All optional CPU package versions already match')
raise SystemExit(2 if missing else 0)
'@
& $python -X utf8 -c $check $lock
if($LASTEXITCODE -ne 0){& $python -X utf8 -m pip install --index-url https://pypi.org/simple --only-binary=:all: --require-hashes -r $lock;if($LASTEXITCODE -ne 0){throw 'Pinned CPU runtime install failed; original detector preserved'}}
$activated=Join-Path $root '.runtime/models/yamnet-h5-float.json'
$needsModel=!(Test-Path -LiteralPath $activated)
if(!$needsModel){$activeMeta=Get-Content -LiteralPath $activated -Raw|ConvertFrom-Json;$needsModel=$activeMeta.frontend_implementation -ne 'original_official_graph' -or !$activeMeta.cross_runtime_validation_passed}
if($needsModel){
    $prior=Join-Path $root 'experiments/original-graph-control-v053'
    $cross=Join-Path $root 'experiments/original-graph-cross-runtime7-v053/summary.json'
    $reuse=$false
    if((Test-Path -LiteralPath (Join-Path $prior 'provenance.json')) -and (Test-Path -LiteralPath $cross)){
        $meta=Get-Content -LiteralPath (Join-Path $prior 'provenance.json') -Raw|ConvertFrom-Json
        $reuse=Test-Path -LiteralPath (Join-Path $root $meta.original_graph_model_relative_path)
    }
    if($reuse){
        & $python -X utf8 (Join-Path $PSScriptRoot 'activate_float_model.py') --original-graph-control $prior --cross-runtime $cross --replace-local-research-model
    }else{
        $prior=Join-Path $root ('experiments/float-setup-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
        & $tf -X utf8 (Join-Path $PSScriptRoot 'export_float_setup.py') --original-graph --out $prior
        if($LASTEXITCODE -ne 0){throw 'Synthetic numerical setup checks failed; default model unchanged'}
        $crossFolder=$prior+'-cross-runtime'
        & $python -X utf8 (Join-Path $PSScriptRoot 'check_float_cross_runtime.py') --out $crossFolder --provenance (Join-Path $prior 'provenance.json')
        if($LASTEXITCODE -ne 0){throw 'Independent-runtime numerical check failed; no promotion'}
        & $python -X utf8 (Join-Path $PSScriptRoot 'activate_float_model.py') --control $prior --cross-runtime (Join-Path $crossFolder 'summary.json') --replace-local-research-model
    }
    if($LASTEXITCODE -ne 0){throw 'Unverified float model was not activated'}
}
& $python -X utf8 -c 'import sys;sys.path.insert(0,sys.argv[1]);from litert_yamnet import FloatYamnet;m=FloatYamnet();print("Verified optional same-HDF5 float CPU model; no devices opened")' (Join-Path $root 'backend')
if($LASTEXITCODE -ne 0){throw 'Optional CPU model validation failed'}
if(!$SkipJavaBuild){& "$PSScriptRoot/build.ps1"}
Write-Host 'Optional research runtime ready. Default StartDetection remains Keras; StartFloatLite is explicit and starts with output OFF.'
