# Project-local detector only: no PyTorch / 39.pt download or system changes.
param([switch]$SkipJavaBuild)
$ErrorActionPreference='Stop'
. "$PSScriptRoot\hash.ps1"
$root=Split-Path $PSScriptRoot -Parent
$runtime=Join-Path $root '.runtime'
$base=Join-Path $runtime 'python310\tools\python.exe'
New-Item -ItemType Directory -Force $runtime|Out-Null
if(!(Test-Path -LiteralPath $base)){
    $archive=Join-Path $runtime 'python-3.10.11.zip'
    if(!(Test-Path -LiteralPath $archive)){Invoke-WebRequest -UseBasicParsing 'https://api.nuget.org/v3-flatcontainer/python/3.10.11/python.3.10.11.nupkg' -OutFile $archive}
    if((Get-LabFileHash -LiteralPath $archive).Hash -ne '7C6F99B160A36A7E09492DFCFF2B0A3A60BB5229CA44CDCC3ECB32871A6144D0'){throw 'Pinned Python SHA256 mismatch'}
    Expand-Archive -LiteralPath $archive -DestinationPath (Join-Path $runtime 'python310') -Force
}
& "$PSScriptRoot\setup_yamnet.ps1"
if(!$SkipJavaBuild){
    try{. "$PSScriptRoot\java-common.ps1"}catch{& "$PSScriptRoot\setup_jdk.ps1"}
    & "$PSScriptRoot\build.ps1"
}
Write-Host 'Detector ready. StartDetection.cmd enables low-volume output but never autoplays; Mute remains optional. TestDetection.cmd verifies real inference without opening audio devices.'
