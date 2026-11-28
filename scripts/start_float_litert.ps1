$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
if(!(Test-Path -LiteralPath (Join-Path $ProjectRoot '.venv-litert/Scripts/python.exe')) -or !(Test-Path -LiteralPath (Join-Path $ProjectRoot '.runtime/models/yamnet-h5-float.json'))){throw 'Run SetupFloatLite.cmd for the optional research runtime first. StartDetection.cmd keeps the original default.'}
& "$PSScriptRoot/build.ps1"
& (Join-Path $LabJdk 'bin/java.exe') '-Dfile.encoding=UTF-8' '-Dsun.java2d.d3d=false' '-Dlab.detectorBackend=litert-float' "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build/SemanticSirenLab.jar') --detect
if($LASTEXITCODE -ne 0){throw 'Optional research detector exited with an error'}
