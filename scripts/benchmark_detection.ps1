param([ValidateRange(1,3600)][int]$Seconds=60,[string]$File='',[switch]$BackendOnly,[ValidateSet('tensorflow','litert-float')][string]$Backend='tensorflow',[switch]$Java17,[switch]$UseBuiltJar,[string]$ExpectedJarSha256='')
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
. "$PSScriptRoot\java-common.ps1"
if(!$File){$File=Join-Path $ProjectRoot 'samples\esc50-siren.wav'}
if(!(Test-Path -LiteralPath $File)){throw 'Supply a local recorded WAV with -File; no audio devices will be opened'}
$jar=Join-Path $ProjectRoot 'build\SemanticSirenLab.jar'
if($UseBuiltJar){
    if($ExpectedJarSha256 -notmatch '^[0-9a-f]{64}$' -or !(Test-Path -LiteralPath $jar) -or (Get-FileHash -LiteralPath $jar -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedJarSha256){throw 'UseBuiltJar requires the exact existing JAR SHA; nothing was rebuilt'}
}else{& "$PSScriptRoot\build.ps1"}
$java=Join-Path $LabJdk 'bin\java.exe'
if($Java17){
    $private=Join-Path $ProjectRoot '.runtime\jre17'
    $runtimes=@(Get-ChildItem -LiteralPath $private -Directory -ErrorAction SilentlyContinue|Where-Object{Test-Path -LiteralPath (Join-Path $_.FullName 'bin\java.exe')})
    if($runtimes.Count -ne 1){throw 'Expected one verified project JRE17; run scripts/setup_jre17.ps1 first'}
    $java=Join-Path $runtimes[0].FullName 'bin\java.exe'
    $version=(& $java -version 2>&1|Out-String)
    if($LASTEXITCODE -ne 0 -or $version -notmatch 'version "17\.'){throw 'Selected runtime is not Java17'}
}
$mode=if($BackendOnly){'--detection-stability'}else{'--detection-pipeline-stability'}
& $java '-Xmx512m' '-Dfile.encoding=UTF-8' "-Dlab.root=$ProjectRoot" "-Dlab.detectorBackend=$Backend" -jar $jar $mode $File $Seconds
if($LASTEXITCODE -ne 0){throw 'Detection stability check failed; measured data retained'}
