param([int]$Seconds=60,[string]$File='',[switch]$BackendOnly)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
. "$PSScriptRoot\java-common.ps1"
if(!$File){$File=Join-Path $ProjectRoot 'samples\esc50-siren.wav'}
if(!(Test-Path -LiteralPath $File)){throw 'Supply a local recorded WAV with -File; no audio devices will be opened'}
& "$PSScriptRoot\build.ps1"
$mode=if($BackendOnly){'--detection-stability'}else{'--detection-pipeline-stability'}
& (Join-Path $LabJdk 'bin\java.exe') '-Dfile.encoding=UTF-8' "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') $mode $File $Seconds
if($LASTEXITCODE -ne 0){throw 'Detection stability check failed; measured data retained'}
