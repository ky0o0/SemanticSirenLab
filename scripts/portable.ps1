param([string]$OutputDirectory,[string]$AppVersion='0.5.0',[switch]$UseBuiltJar,[string]$ExpectedJarSha256='')
. "$PSScriptRoot\java-common.ps1"
if(!$OutputDirectory){$OutputDirectory=Join-Path (Split-Path $ProjectRoot -Parent) 'SemanticSirenLab-portable'}
$destination=[IO.Path]::GetFullPath($OutputDirectory)
if(Test-Path -LiteralPath (Join-Path $destination 'SemanticSirenLab')){throw 'Existing portable application preserved. Choose a new destination.'}
if($UseBuiltJar){
    . "$PSScriptRoot\hash.ps1"
    $built=Join-Path $ProjectRoot 'build\SemanticSirenLab.jar'
    if($ExpectedJarSha256 -notmatch '^[a-fA-F0-9]{64}$' -or !(Test-Path -LiteralPath $built)){throw 'Reuse requires an existing JAR and its explicit SHA256'}
    if((Get-LabFileHash -LiteralPath $built).Hash -ne $ExpectedJarSha256){throw 'Existing JAR differs from expected tested bytes'}
    $newest=Get-ChildItem (Join-Path $ProjectRoot 'java\src\lab') -Filter '*.java'|Sort-Object LastWriteTime -Descending|Select-Object -First 1
    if($newest.LastWriteTime -gt (Get-Item -LiteralPath $built).LastWriteTime){throw 'Java source is newer than the tested JAR; rebuild separately'}
}else{& "$PSScriptRoot\build.ps1"}
# Deep historical source snapshots exceed legacy Windows MAX_PATH when staging
# below the already-long workspace. A unique short project-specific temp folder
# avoids changing Windows long-path settings or removing historical material.
$stage=Join-Path ([IO.Path]::GetTempPath()) ('ssl-pack-'+[guid]::NewGuid().ToString('N').Substring(0,10))
New-Item -ItemType Directory -Force $stage | Out-Null
$zip=Join-Path $stage 'source.zip'
& (Join-Path $ProjectRoot '.venv\Scripts\python.exe') -X utf8 (Join-Path $PSScriptRoot 'package.py') --output $zip
if($LASTEXITCODE -ne 0){throw 'Portable source preparation failed'}
# The Windows PowerShell archive module can fail cleaning dotfiles after a
# partial expansion. Use the existing project Python ZIP reader for our own
# freshly generated, CRC-verified source archive; do not install another tool.
& (Join-Path $ProjectRoot '.venv\Scripts\python.exe') -m zipfile -e $zip (Join-Path $stage 'input')
if($LASTEXITCODE -ne 0){throw 'Portable source extraction failed; prior output and staging preserved'}
$input=Join-Path $stage 'input\SemanticSirenLab'
Copy-Item -LiteralPath (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') -Destination $input
New-Item -ItemType Directory -Force (Join-Path $input 'lib')|Out-Null
Copy-Item -LiteralPath (Join-Path $ProjectRoot 'build\lib\flatlaf-3.8.jar') -Destination (Join-Path $input 'lib')
$jpackage=Join-Path $LabJdk 'bin\jpackage.exe'
if(!(Test-Path -LiteralPath $jpackage)){throw 'Temurin25 with jpackage is required. Run setup_jdk.ps1'}
& $jpackage --type app-image --input $input --dest $destination --name SemanticSirenLab --main-jar SemanticSirenLab.jar --main-class lab.Main --app-version $AppVersion --vendor SemanticSirenLab --add-modules java.desktop,java.management,jdk.management,java.logging --jlink-options '--strip-debug --no-header-files --no-man-pages' --java-options '-Dlab.root=$APPDIR' --java-options '-Dsun.java2d.d3d=false' --java-options '-Xmx512m'
if($LASTEXITCODE -ne 0){throw 'Portable app-image creation failed'}
$app=Join-Path $destination 'SemanticSirenLab'
[IO.File]::WriteAllText((Join-Path $app 'FirstSetup.cmd'),"@echo off`r`ncall `"%~dp0app\DetectionPortableSetup.cmd`"`r`n",[Text.Encoding]::ASCII)
[IO.File]::WriteAllText((Join-Path $app 'FirstExtractionSetup.cmd'),"@echo off`r`ncall `"%~dp0app\PortableSetup.cmd`"`r`n",[Text.Encoding]::ASCII)
[IO.File]::WriteAllText((Join-Path $app 'SetupFloatLite.cmd'),('@echo off'+"`r`n"+'powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0app\scripts\setup_float_litert.ps1" -SkipJavaBuild'+"`r`n"+'if errorlevel 1 pause'+"`r`n"),[Text.Encoding]::ASCII)
[IO.File]::WriteAllText((Join-Path $app 'StartFloatLite.cmd'),('@echo off'+"`r`n"+'"%~dp0runtime\bin\java.exe" -Xmx512m -Dfile.encoding=UTF-8 -Dsun.java2d.d3d=false -Dlab.detectorBackend=litert-float "-Dlab.root=%~dp0app" -jar "%~dp0app\SemanticSirenLab.jar" --detect'+"`r`n"+'if errorlevel 1 pause'+"`r`n"),[Text.Encoding]::ASCII)
foreach($entry in @(@('ModelTest.cmd','--self-test'),@('Check.cmd','--diagnostics'),@('DetectionTest.cmd','--detection-test'),@('StartExtraction.cmd','--extract'))){
    $body='@echo off'+"`r`n"+'"%~dp0runtime\bin\java.exe" "-Dlab.root=%~dp0app" -jar "%~dp0app\SemanticSirenLab.jar" '+$entry[1]+"`r`n"+'if errorlevel 1 pause'+"`r`n"
    [IO.File]::WriteAllText((Join-Path $app $entry[0]),$body,[Text.Encoding]::ASCII)
}
Write-Host ('Portable native launcher: '+(Join-Path $app 'SemanticSirenLab.exe'))
Write-Host 'FirstSetup.cmd installs the detector. FirstExtractionSetup.cmd restores the preserved extraction environment. No venv or model is bundled.'
Write-Host 'Optional CPU float path: SetupFloatLite.cmd then StartFloatLite.cmd. It uses the bundled Java runtime and does not rebuild the tested JAR.'
