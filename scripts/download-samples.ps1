. "$PSScriptRoot\hash.ps1"
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = Split-Path $PSScriptRoot -Parent
$samples=Join-Path $root 'samples'
New-Item -ItemType Directory -Force $samples | Out-Null
$files=@(
    @('japanese-ambulance-preview.mp3','https://cdn.freesound.org/previews/168/168621_2843367-hq.mp3','3bb59f8b83a07a1296f36de158296761588d5c707bb46e8d816e9cc5010bad94'),
    @('esc50-siren.wav','https://raw.githubusercontent.com/karolpiczak/ESC-50/master/audio/5-150409-A-42.wav','9e8901e0a7f22c3546c2f1b42bcc3e2ca8077e94f755702ba744feb2f39d55ac'),
    @('esc50-rain.wav','https://raw.githubusercontent.com/karolpiczak/ESC-50/master/audio/1-17367-A-10.wav','d732acd2e0c7c40405968010f49f250740c86998fc416eff2ed5330fc8c89dea')
)
foreach ($item in $files) {
    $path=Join-Path $samples $item[0]
    if (!(Test-Path $path)) { Invoke-WebRequest -UseBasicParsing $item[1] -OutFile $path }
    if ((Get-LabFileHash -LiteralPath $path).Hash -ne $item[2]) { throw "Sample hash mismatch: $path" }
}
Write-Host 'Research samples ready. See samples/SOURCES.md for attribution and limitations.'
