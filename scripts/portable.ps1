param([string]$OutputDirectory)
. "$PSScriptRoot\java-common.ps1"
if(!$OutputDirectory){$OutputDirectory=Join-Path (Split-Path $ProjectRoot -Parent) 'SemanticSirenLab-portable'}
$destination=[IO.Path]::GetFullPath($OutputDirectory)
if(Test-Path -LiteralPath (Join-Path $destination 'SemanticSirenLab')){throw 'Existing portable application preserved. Choose a new destination.'}
& "$PSScriptRoot\build.ps1"
$stage=Join-Path $ProjectRoot ('build\portable-stage-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Force $stage | Out-Null
$zip=Join-Path $stage 'source.zip'
& (Join-Path $ProjectRoot '.venv\Scripts\python.exe') -X utf8 (Join-Path $PSScriptRoot 'package.py') --output $zip
if($LASTEXITCODE -ne 0){throw 'Portable source preparation failed'}
Expand-Archive -LiteralPath $zip -DestinationPath (Join-Path $stage 'input')
$input=Join-Path $stage 'input\SemanticSirenLab'
Copy-Item -LiteralPath (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') -Destination $input
New-Item -ItemType Directory -Force (Join-Path $input 'lib')|Out-Null
Copy-Item -LiteralPath (Join-Path $ProjectRoot 'build\lib\flatlaf-3.8.jar') -Destination (Join-Path $input 'lib')
$jpackage=Join-Path $LabJdk 'bin\jpackage.exe'
if(!(Test-Path -LiteralPath $jpackage)){throw 'Temurin25 with jpackage is required. Run setup_jdk.ps1'}
& $jpackage --type app-image --input $input --dest $destination --name SemanticSirenLab --main-jar SemanticSirenLab.jar --main-class lab.Main --app-version 0.3.0 --vendor SemanticSirenLab --add-modules java.desktop,java.management,jdk.management,java.logging --java-options '-Dlab.root=$APPDIR' --java-options '-Dsun.java2d.d3d=false' --java-options '-Xmx512m'
if($LASTEXITCODE -ne 0){throw 'Portable app-image creation failed'}
$app=Join-Path $destination 'SemanticSirenLab'
[IO.File]::WriteAllText((Join-Path $app 'FirstSetup.cmd'),"@echo off`r`ncall `"%~dp0app\PortableSetup.cmd`"`r`n",[Text.Encoding]::ASCII)
Write-Host ('Portable native launcher: '+(Join-Path $app 'SemanticSirenLab.exe'))
Write-Host 'FirstSetup.cmd downloads pinned CPU Python/model assets on the destination computer. No venv or model is bundled.'
