param([switch]$CheckOnly)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$git=Get-Command git -ErrorAction Stop
$oldPrompt=$env:GIT_TERMINAL_PROMPT;$oldInteractive=$env:GCM_INTERACTIVE
$token=$null
try {
    $env:GIT_TERMINAL_PROMPT='0';$env:GCM_INTERACTIVE='Never'
    $top=(& git -C $root rev-parse --show-toplevel 2>$null)
    if($LASTEXITCODE -ne 0 -or [IO.Path]::GetFullPath($top) -ne [IO.Path]::GetFullPath($root)){throw 'This source folder is not its own Git checkout. Extract a new migration ZIP beside it; do not overwrite environments or recordings.'}
    $remote=(& git -C $root remote get-url origin).Trim()
    if($remote -notin @('https://github.com/ky0o0/SemanticSirenLab.git','https://github.com/ky0o0/SemanticSirenLab','git@github.com:ky0o0/SemanticSirenLab.git')){throw 'Unexpected repository. Update refused.'}
    $branch=(& git -C $root branch --show-current).Trim()
    if($branch -ne 'main'){throw 'Only a clean main branch is updated automatically.'}
    $dirty=(& git -C $root status --porcelain | Out-String).Trim()
    if($dirty){throw 'Local source changes exist. Save them first; updater does not overwrite, stash or reset.'}
    if($CheckOnly){Write-Host 'Local update preflight passed. No fetch/merge/install performed.';return}
    $python=Join-Path $root '.venv\Scripts\python.exe'
    $result=(& $python -X utf8 (Join-Path $PSScriptRoot 'development_guard.py') acquire --owner ('update-'+[Guid]::NewGuid().ToString()) | Out-String)
    if($LASTEXITCODE -ne 0){throw 'Project is running or another development lease is active. Close the app and wait for experiments.'}
    $token=($result|ConvertFrom-Json).token
    & git -C $root fetch --no-tags origin main
    if($LASTEXITCODE -ne 0){throw 'Fetch failed. Authenticate GitHub yourself; no password/token is copied from another computer.'}
    & git -C $root merge-base --is-ancestor HEAD origin/main
    if($LASTEXITCODE -ne 0){throw 'Histories diverge or local commits are ahead. Automatic fast-forward refused. Developer source/backup lineages must be handled separately.'}
    & git -C $root merge --ff-only origin/main
    if($LASTEXITCODE -ne 0){throw 'Fast-forward failed; no force/reset was used.'}
    $aux=Test-Path (Join-Path $root '.venv-yamnet\Scripts\python.exe')
    & "$PSScriptRoot\setup.ps1" -WithYamnet:$aux
    Write-Host 'Fast-forward update and dependency checks finished. Audio output stays off.'
}finally{
    if($token){& $python -X utf8 (Join-Path $PSScriptRoot 'development_guard.py') release --token $token | Out-Null}
    $env:GIT_TERMINAL_PROMPT=$oldPrompt;$env:GCM_INTERACTIVE=$oldInteractive
}
