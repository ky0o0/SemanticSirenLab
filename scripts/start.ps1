. "$PSScriptRoot\java-common.ps1"
$jar = Join-Path $ProjectRoot 'build\SemanticSirenLab.jar'
$newestSource = Get-ChildItem (Join-Path $ProjectRoot 'java\src\lab') -Filter '*.java' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (!(Test-Path $jar) -or $newestSource.LastWriteTime -gt (Get-Item $jar).LastWriteTime) { & "$PSScriptRoot\build.ps1" }
& (Join-Path $LabJdk 'bin\java.exe') '-Dsun.java2d.d3d=false' "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') @args
if ($LASTEXITCODE -ne 0) { throw 'Application exited with an error' }
