. "$PSScriptRoot\hash.ps1"
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$manifest=Get-Content -LiteralPath (Join-Path $root 'vendor/ui-manifest.json') -Raw | ConvertFrom-Json
$folder=Join-Path $root '.runtime/ui'
New-Item -ItemType Directory -Force $folder | Out-Null
$jar=Join-Path $folder ('flatlaf-'+$manifest.version+'.jar')
if(!(Test-Path -LiteralPath $jar)){
    $partial=$jar+'.partial'
    Invoke-WebRequest -UseBasicParsing -Uri $manifest.url -OutFile $partial
    if((Get-LabFileHash -LiteralPath $partial -Algorithm SHA256).Hash -ne $manifest.sha256){throw 'FlatLaf download hash mismatch'}
    Move-Item -LiteralPath $partial -Destination $jar
}
if((Get-LabFileHash -LiteralPath $jar -Algorithm SHA256).Hash -ne $manifest.sha256){throw 'FlatLaf hash mismatch; existing file preserved'}
New-Item -ItemType Directory -Force (Join-Path $root 'build/lib') | Out-Null
Copy-Item -LiteralPath $jar -Destination (Join-Path $root ('build/lib/flatlaf-'+$manifest.version+'.jar'))
