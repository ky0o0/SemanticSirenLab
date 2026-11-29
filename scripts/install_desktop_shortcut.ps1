# Creates one user-requested shortcut; no admin, registry, audio or unrelated files.
$ErrorActionPreference='Stop'
$project=[IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$target=Join-Path $project 'StartDetection.cmd'
if(!(Test-Path -LiteralPath $target -PathType Leaf)){throw 'Existing project StartDetection.cmd is required'}
$desktop=[Environment]::GetFolderPath([Environment+SpecialFolder]::DesktopDirectory)
if(!$desktop -or !(Test-Path -LiteralPath $desktop -PathType Container)){throw 'Windows Desktop directory is unavailable'}
$shortcutPath=Join-Path $desktop 'SemanticSirenLab.lnk'
$runtime=Join-Path $project '.runtime';New-Item -ItemType Directory -Force $runtime|Out-Null
$staging=Join-Path $runtime ('shortcut-'+[guid]::NewGuid().ToString('N'));New-Item -ItemType Directory $staging|Out-Null
# WScript.Save fails on this machine's Chinese redirected Desktop path. Build
# in the project, copy with Unicode-aware .NET IO, and verify the actual bytes.
$shell=New-Object -ComObject WScript.Shell
$shortcut=$shell.CreateShortcut((Join-Path $staging 'new.lnk'))
$backup=$null
if(Test-Path -LiteralPath $shortcutPath){
    $old=Join-Path $staging 'previous.lnk';[IO.File]::Copy($shortcutPath,$old,$false)
    $previous=$shell.CreateShortcut($old)
    if($previous.TargetPath -ne $target -or $previous.WorkingDirectory -ne $project -or $previous.Arguments){
        $backup=Join-Path $desktop ('SemanticSirenLab.previous-'+[guid]::NewGuid().ToString('N')+'.lnk')
        [IO.File]::Copy($shortcutPath,$backup,$false)
    }
}
$shortcut.TargetPath=$target
$shortcut.WorkingDirectory=$project
$shortcut.Arguments=''
$shortcut.Description='SemanticSirenLab - current project version (sound output off by default)'
$shortcut.IconLocation=(Join-Path $env:SystemRoot 'System32/shell32.dll')+',138'
$shortcut.WindowStyle=1
$shortcut.Save()
[IO.File]::Copy((Join-Path $staging 'new.lnk'),$shortcutPath,$true)
$readback=Join-Path $staging 'readback.lnk';[IO.File]::Copy($shortcutPath,$readback,$false)
$verified=$shell.CreateShortcut($readback)
if($verified.TargetPath -ne $target -or $verified.WorkingDirectory -ne $project -or $verified.Arguments){throw 'Shortcut readback verification failed'}
$proof=[ordered]@{created_utc=[DateTime]::UtcNow.ToString('o');shortcut=$shortcutPath;target=$verified.TargetPath;working_directory=$verified.WorkingDirectory;backup=$backup;verified=$true;launched=$false}
[IO.File]::WriteAllText((Join-Path $runtime 'desktop-shortcut.json'),($proof|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
Write-Host 'Verified Desktop shortcut: SemanticSirenLab -> existing project StartDetection.cmd'
if($backup){Write-Host 'Preserved the previous shortcut before replacing its target.'}
