param([string]$OutputJar='')
. "$PSScriptRoot\java-common.ps1"
if(!$OutputJar){$OutputJar=Join-Path $ProjectRoot 'build\SemanticSirenLab.jar'}
$OutputJar=[IO.Path]::GetFullPath($OutputJar)
$buildFolder=[IO.Path]::GetFullPath((Join-Path $ProjectRoot 'build'))+[IO.Path]::DirectorySeparatorChar
if(!$OutputJar.StartsWith($buildFolder,[StringComparison]::OrdinalIgnoreCase)-or [IO.Path]::GetExtension($OutputJar) -ne '.jar'){throw 'Build output must be a JAR inside this project build directory'}
& "$PSScriptRoot\fetch_ui.ps1"
$classes = Join-Path $ProjectRoot 'build\classes'
if(Test-Path -LiteralPath $classes){
    $resolvedClasses=(Resolve-Path -LiteralPath $classes).Path
    $expectedClasses=[IO.Path]::GetFullPath((Join-Path $ProjectRoot 'build\classes'))
    if($resolvedClasses -ne $expectedClasses -or ((Get-Item -LiteralPath $classes).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Refusing to clean an unexpected generated classes directory'}
    Remove-Item -LiteralPath $resolvedClasses -Recurse -Force
}
New-Item -ItemType Directory -Force $classes | Out-Null
$sources = Get-ChildItem (Join-Path $ProjectRoot 'java\src\lab') -Filter '*.java' | Select-Object -ExpandProperty FullName
& (Join-Path $LabJdk 'bin\javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
if ($LASTEXITCODE -ne 0) { throw 'Java compile failed' }
$manifest=Join-Path $ProjectRoot 'build/application-manifest.mf'
[IO.File]::WriteAllText($manifest,"Class-Path: lib/flatlaf-3.8.jar`r`n",[Text.UTF8Encoding]::new($false))
& (Join-Path $LabJdk 'bin\jar.exe') --create --file $OutputJar --main-class lab.Main --manifest $manifest -C $classes .
if ($LASTEXITCODE -ne 0) { throw 'JAR packaging failed' }
Write-Host 'Built with --release 17:' $OutputJar
