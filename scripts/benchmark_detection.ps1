param([int]$Seconds=60,[string]$File='')
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
. "$PSScriptRoot\java-common.ps1"
if(!$File){$File=Join-Path $ProjectRoot 'samples\esc50-siren.wav'}
if(!(Test-Path -LiteralPath $File)){throw 'Supply a local recorded WAV with -File; no audio devices will be opened'}
& "$PSScriptRoot\build.ps1"
& (Join-Path $LabJdk 'bin\java.exe') '-Dfile.encoding=UTF-8' "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --detection-stability $File $Seconds
if($LASTEXITCODE -ne 0){throw 'Detection stability check failed; measured data retained'}
