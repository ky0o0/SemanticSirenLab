. "$PSScriptRoot\java-common.ps1"
$classes = Join-Path $ProjectRoot 'build\classes'
New-Item -ItemType Directory -Force $classes | Out-Null
$sources = Get-ChildItem (Join-Path $ProjectRoot 'java\src\lab') -Filter '*.java' | Select-Object -ExpandProperty FullName
& (Join-Path $LabJdk 'bin\javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
if ($LASTEXITCODE -ne 0) { throw 'Java compile failed' }
& (Join-Path $LabJdk 'bin\jar.exe') --create --file (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --main-class lab.Main -C $classes .
if ($LASTEXITCODE -ne 0) { throw 'JAR packaging failed' }
Write-Host 'Built with --release 17:' (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar')
