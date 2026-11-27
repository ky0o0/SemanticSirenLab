param([string]$Message='Save verified SemanticSirenLab development stage')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$repository='ky0o0/SemanticSirenLab'
$auth=Join-Path $root '.runtime\github'
$gh=Join-Path $root '.runtime\tools\gh\bin\gh.exe'
if(!(Test-Path $gh)-or !(Test-Path (Join-Path $auth 'token.dpapi'))){throw 'Project GitHub login is unavailable; local commits remain safe.'}
# Audit exact committed bytes before any network push, independent of working-tree edits.
$python=Join-Path $root '.venv\Scripts\python.exe'
if(!(Test-Path $python)){throw 'Project Python is needed for the committed-tree privacy audit'}
& $python -X utf8 (Join-Path $PSScriptRoot 'release_check.py') --ref HEAD --output (Join-Path $auth 'release-audit.json')|Out-Null
if($LASTEXITCODE -ne 0){throw 'Committed-tree privacy audit failed; local commit retained, nothing pushed'}
$oldToken=$env:GH_TOKEN;$oldPath=$env:PATH;$oldPrompt=$env:GIT_TERMINAL_PROMPT
try{
    $encrypted=(Get-Content -LiteralPath (Join-Path $auth 'token.dpapi') -Raw).Trim()
    $secret=ConvertTo-SecureString $encrypted
    $env:GH_TOKEN=([Net.NetworkCredential]::new('',$secret)).Password
    $env:PATH=(Split-Path $gh -Parent)+';'+$env:PATH
    $env:GIT_TERMINAL_PROMPT='0'
    $login=& $gh api user --jq .login
    $private=& $gh api "repos/$repository" --jq .private
    if($LASTEXITCODE -ne 0 -or $login -ne 'ky0o0' -or $private -ne 'true'){throw 'GitHub identity/privacy check failed'}
    $origin=git -C $root remote get-url origin
    if($origin -ne "https://github.com/$repository.git"){throw 'Refusing to touch an unexpected remote'}
    $source=git -C $root rev-parse HEAD
    $tree=git -C $root rev-parse 'HEAD^{tree}'
    # Main preserves every original local commit. A separate linear snapshot branch
    # prevents old, previously tracked audio from entering the new remote history.
    git -C $root show-ref --verify --quiet refs/heads/github-backup
    $previous=if($LASTEXITCODE -eq 0){git -C $root rev-parse refs/heads/github-backup}else{''}
    $remoteLine=git -C $root -c credential.helper= -c 'credential.helper=!gh auth git-credential' ls-remote origin refs/heads/main
    if($LASTEXITCODE -ne 0){throw 'Unable to inspect remote main'}
    $remote=if($remoteLine){($remoteLine -split '\s+')[0]}else{''}
    if($remote -and $remote -ne $previous){throw 'Remote history differs from this backup lineage. No force push performed.'}
    $same=$false
    if($previous){$oldTree=git -C $root rev-parse ($previous+'^{tree}');$same=$oldTree -eq $tree}
    if($same){$snapshot=$previous}else{
        $body=Join-Path $auth 'commit-message.txt'
        [IO.File]::WriteAllText($body,$Message+"`n`nLocal source commit: $source`nOriginal local history retained. Remote lineage contains sanitized snapshots only.`n",[Text.UTF8Encoding]::new($false))
        $arguments=@('-C',$root,'-c','user.name=Codex','-c','user.email=codex@local.invalid','commit-tree',$tree)
        if($previous){$arguments+=@('-p',$previous)}
        $arguments+=@('-F',$body)
        $snapshot=& git @arguments
        if($LASTEXITCODE -ne 0){throw 'Backup commit creation failed'}
        $expected=if($previous){$previous}else{'0000000000000000000000000000000000000000'}
        git -C $root update-ref refs/heads/github-backup $snapshot $expected
        if($LASTEXITCODE -ne 0){throw 'Backup ref changed concurrently; stopped'}
    }
    git -C $root -c credential.helper= -c 'credential.helper=!gh auth git-credential' push origin refs/heads/github-backup:refs/heads/main
    if($LASTEXITCODE -ne 0){throw 'Normal fast-forward push failed; no force push attempted'}
    $actualLine=git -C $root -c credential.helper= -c 'credential.helper=!gh auth git-credential' ls-remote origin refs/heads/main
    if($LASTEXITCODE -ne 0 -or ($actualLine -split '\s+')[0] -ne $snapshot){throw 'Remote SHA verification failed'}
    $status=[ordered]@{repository="https://github.com/$repository";private=$true;sync='verified';remote_branch='main';remote_commit=$snapshot;local_source_commit=$source;updated_utc=(Get-Date).ToUniversalTime().ToString('o');original_local_history_preserved=$true;force_push_used=$false}
    $status|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $root 'BACKUP_STATUS.json') -Encoding utf8
    $status|ConvertTo-Json -Compress
}finally{
    $env:GH_TOKEN=$oldToken;$env:PATH=$oldPath;$env:GIT_TERMINAL_PROMPT=$oldPrompt;$secret=$null
}
