param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
. "$PSScriptRoot/developer-test-tools.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'virtual-capture'
try {
    $java=Find-LabTestJava17 $ProjectRoot $LabJdk
    if(!$java){throw 'Java17 test runtime missing; run PrepareDeveloperTests.cmd'}
    $out=Join-Path $ProjectRoot ('.runtime/virtual-capture-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $out 'classes'
    New-Item -ItemType Directory -Path $classes|Out-Null
    $sources=@(Get-ChildItem (Join-Path $ProjectRoot 'java/src/lab') -Filter '*.java'|Select-Object -ExpandProperty FullName)
    foreach($name in @('CaptureEngineStudyD111','CaptureMarkerWorkerD111','VirtualCaptureProviderD111','CaptureRecoveryProbeD111B')){
        $sources+=Join-Path $ProjectRoot ('tests/java/'+$name+'.java')
    }
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'Virtual capture fixture compilation failed'}
    # SPI exists ONLY in this temporary test classpath, never the App or system.
    $service=Join-Path $classes 'META-INF/services/javax.sound.sampled.spi.MixerProvider'
    New-Item -ItemType Directory -Path (Split-Path $service)|Out-Null
    [IO.File]::WriteAllText($service,"lab.VirtualCaptureProviderD111`n",[Text.UTF8Encoding]::new($false))
    $cp=$classes+';'+(Join-Path $ProjectRoot 'build/lib/flatlaf-3.8.jar')
    $isolated=Join-Path $out 'isolated-root'
    Update-LabTestLease $lease
    # Generated PCM and protocol marker worker: no AI, physical microphone or output.
    & $java '-Dfile.encoding=UTF-8' '-Djava.awt.headless=true' -cp $cp lab.CaptureEngineStudyD111 $isolated (Join-Path $out 'capture')
    if($LASTEXITCODE -ne 0){throw 'Virtual capture regression failed; evidence retained'}
    Update-LabTestLease $lease
    & $java '-Dfile.encoding=UTF-8' '-Djava.awt.headless=true' -cp $cp lab.CaptureRecoveryProbeD111B $isolated (Join-Path $out 'recovery') postfix
    if($LASTEXITCODE -ne 0){throw 'Gate-span recovery failed; evidence retained'}
    Write-Host ('Virtual capture evidence: '+$out)
} finally {Exit-LabTestLease $lease}
