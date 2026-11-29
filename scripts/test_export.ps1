param([string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'file-export'
try{
    & "$PSScriptRoot/setup_jre17.ps1"
    $output=Join-Path $ProjectRoot ('.runtime/export-check-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds())
    $classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    $sources=@('java/src/lab/SafeFileExport.java','java/src/lab/Json.java','tests/java/SafeFileExportTest.java')|ForEach-Object {Join-Path $ProjectRoot $_}
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -d $classes $sources
    if($LASTEXITCODE -ne 0){throw 'File export test compilation failed'}
    Update-LabTestLease $lease
    & (Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe') '-Dfile.encoding=UTF-8' -cp $classes lab.SafeFileExportTest $output
    if($LASTEXITCODE -ne 0){throw 'File export integrity test failed'}
    Write-Host ('Export integrity evidence: '+$output)
}finally{Exit-LabTestLease $lease}
