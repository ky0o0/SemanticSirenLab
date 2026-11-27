. "$PSScriptRoot\hash.ps1"
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$manifest=Get-Content -LiteralPath (Join-Path $root 'vendor\jdk25-manifest.json') -Raw|ConvertFrom-Json
$destination=Join-Path $root '.runtime\jdk25'
if(!(Test-Path -LiteralPath $destination)){
    $archive=Join-Path $root '.runtime\jdk25.zip'
    if(!(Test-Path -LiteralPath $archive)){Invoke-WebRequest -UseBasicParsing $manifest.url -OutFile $archive}
    if((Get-LabFileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $manifest.sha256){throw 'JDK25 archive SHA256 mismatch'}
    Expand-Archive -LiteralPath $archive -DestinationPath $destination
}
$jdk=Get-ChildItem -LiteralPath $destination -Directory|Select-Object -First 1
if(!$jdk -or !(Test-Path -LiteralPath (Join-Path $jdk.FullName 'bin\javac.exe'))){throw 'Private JDK25 layout invalid'}
& (Join-Path $jdk.FullName 'bin\javac.exe') -version
if($LASTEXITCODE -ne 0){throw 'Private JDK25 does not run'}
Write-Host 'Private JDK25 ready; compilation uses --release 17. Existing JDK/FRC/global environment unchanged.'
