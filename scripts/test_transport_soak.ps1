param([int]$Seconds=300,[string]$LeaseOwner='',[string]$LeaseToken='')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/java-common.ps1"
. "$PSScriptRoot/test-lease.ps1"
if($Seconds -lt 60 -or $Seconds -gt 600){throw 'Soak duration must be 60..600 seconds'}
$lease=Enter-LabTestLease $LeaseOwner $LeaseToken 'transport-soak'
$child=$null
try{
    & "$PSScriptRoot/setup_jre17.ps1"
    $output=Join-Path $ProjectRoot ('.runtime/transport-soak-'+[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds());$classes=Join-Path $output 'classes';New-Item -ItemType Directory -Force $classes|Out-Null
    & (Join-Path $LabJdk 'bin/javac.exe') --release 17 -encoding UTF-8 -cp (Join-Path $ProjectRoot 'build/SemanticSirenLab.jar') -d $classes (Join-Path $ProjectRoot 'tests/java/SimulationTest.java') (Join-Path $ProjectRoot 'tests/java/PcmTransportSoak.java')
    if($LASTEXITCODE -ne 0){throw 'Transport soak compilation failed'}
    $java=Join-Path $ProjectRoot '.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe';$cp=$classes+';'+(Join-Path $ProjectRoot 'build/SemanticSirenLab.jar')
    $child=Start-Process -FilePath $java -ArgumentList @('-Xmx128m','-Dfile.encoding=UTF-8','-cp',('"'+$cp+'"'),'lab.PcmTransportSoak',('"'+$output+'"'),$Seconds) -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $output 'stdout.txt') -RedirectStandardError (Join-Path $output 'stderr.txt')
    $clock=[Diagnostics.Stopwatch]::StartNew();$lastRenew=0.;$lastWall=0.;$lastCpu=0.;$records=[Collections.Generic.List[object]]::new()
    while(!$child.WaitForExit(1000)){
        $child.Refresh();$wall=$clock.Elapsed.TotalSeconds;$cpu=$child.TotalProcessorTime.TotalSeconds
        $records.Add([pscustomobject]@{elapsed_seconds=$wall;cpu_one_core_percent=100*($cpu-$lastCpu)/($wall-$lastWall);rss_bytes=$child.WorkingSet64})
        $lastWall=$wall;$lastCpu=$cpu
        if($wall-$lastRenew -ge 60){Update-LabTestLease $lease;$lastRenew=$wall}
        if($wall -gt $Seconds+45){throw 'Bounded transport soak timed out'}
    }
    $child.WaitForExit();$records|Export-Csv -LiteralPath (Join-Path $output 'resources.csv') -NoTypeInformation -Encoding utf8
    Get-Content -LiteralPath (Join-Path $output 'stdout.txt')
    if($child.ExitCode -ne 0){Get-Content -LiteralPath (Join-Path $output 'stderr.txt');throw 'Silent transport soak failed; partial files retained'}
    Write-Host ('Evidence: '+$output)
}finally{if($child -and !$child.HasExited){$child.Kill();$child.WaitForExit(5000)|Out-Null};Exit-LabTestLease $lease}
