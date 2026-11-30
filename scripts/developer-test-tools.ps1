# Developer-test prerequisites only. No model, microphone, playback or global configuration.
function ConvertFrom-LabJavaMajor([string]$Version,[int]$ExitCode){
        if($ExitCode -eq 0 -and $Version -match '(?m)^\s*(?:openjdk|java) version "(\d+)(?:\.(\d+))?'){
            if([int]$Matches[1] -eq 1){return [int]$Matches[2]}
            return [int]$Matches[1]
        }
    return 0
}
function Get-LabJavaMajor([string]$Executable){
    if(!$Executable -or !(Test-Path -LiteralPath $Executable -PathType Leaf)){return 0}
    $child=New-Object Diagnostics.Process;$started=$false
    try{
        $child.StartInfo.FileName=$Executable;$child.StartInfo.Arguments='-version'
        $child.StartInfo.UseShellExecute=$false;$child.StartInfo.CreateNoWindow=$true
        $child.StartInfo.RedirectStandardOutput=$true;$child.StartInfo.RedirectStandardError=$true
        $started=$child.Start()
        if(!$child.WaitForExit(5000)){$child.Kill();return 0}
        # Java reports its valid version on stderr. Windows PowerShell5 native
        # stderr with ErrorAction=Stop must not turn that into a missing runtime.
        $version=$child.StandardOutput.ReadToEnd()+$child.StandardError.ReadToEnd()
        return ConvertFrom-LabJavaMajor $version $child.ExitCode
    }catch{}finally{try{if($started -and !$child.HasExited){$child.Kill()}}catch{};$child.Dispose()}
    return 0
}
function Find-LabTestJava17([string]$Root,[string]$Jdk,[bool]$IncludeUserJava=$true){
    $candidates=@();$folder=Join-Path $Root '.runtime/jre17'
    if(Test-Path -LiteralPath $folder){$candidates+=Get-ChildItem -LiteralPath $folder -Directory|Sort-Object Name -Descending|ForEach-Object {Join-Path $_.FullName 'bin/java.exe'}}
    if($Jdk){$candidates+=Join-Path $Jdk 'bin/java.exe'}
    if($IncludeUserJava){
        foreach($homePath in @($env:LAB_JAVA_HOME,$env:JAVA_HOME)){if($homePath){$candidates+=Join-Path $homePath 'bin/java.exe'}}
        $known=Get-Command java -CommandType Application -ErrorAction SilentlyContinue|Select-Object -First 1
        if($known){$candidates+=$known.Source}
    }
    foreach($candidate in $candidates){if((Get-LabJavaMajor $candidate) -eq 17){return $candidate}}
    return $null
}
function Get-LabDeveloperToolState([string]$Root){
    $jdk=$null
    try{. (Join-Path $Root 'scripts/java-common.ps1');$jdk=$script:LabJdk}catch{}
    $java=Find-LabTestJava17 $Root $jdk
    return [pscustomobject]@{Jdk=$jdk;Java17=$java;Ready=[bool]($jdk -and $java)}
}
function Preserve-LabIncompleteTool([string]$Root,[ValidateSet('jdk25','jre17','jdk25.zip','jre17.zip')][string]$Name){
    $base=[IO.Path]::GetFullPath((Join-Path $Root '.runtime'))
    $target=[IO.Path]::GetFullPath((Join-Path $base $Name))
    if(!(Test-Path -LiteralPath $target)){return $null}
    $resolved=(Resolve-Path -LiteralPath $target).Path
    if($resolved -ne $target -or !$resolved.StartsWith($base+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected generated tool path; nothing moved'}
    foreach($path in @($base,$target)){if((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked tool directory is not automatically moved'}}
    $destination=$target+'.incomplete-'+[guid]::NewGuid().ToString('N')
    if(!$destination.StartsWith($base+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Tool preservation target outside project runtime'}
    Move-Item -LiteralPath $resolved -Destination $destination
    return $destination
}
function Preserve-LabInvalidToolCache([string]$Root,[ValidateSet('jdk25','jre17')][string]$Name){
    $archive=Join-Path $Root ('.runtime/'+$Name+'.zip')
    if(!(Test-Path -LiteralPath $archive)){return $null}
    . (Join-Path $Root 'scripts/hash.ps1')
    $manifest=Get-Content -LiteralPath (Join-Path $Root ('vendor/'+$Name+'-manifest.json')) -Raw|ConvertFrom-Json
    $expected=if($Name -eq 'jdk25'){$manifest.sha256}else{$manifest.package.checksum}
    if((Get-LabFileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $expected){return Preserve-LabIncompleteTool $Root ($Name+'.zip')}
    return $null
}
function Invoke-LabDeveloperPreparation([string]$Root,[scriptblock]$Probe,[scriptblock]$Install,[switch]$CheckOnly){
    $state=& $Probe;$installed=@();$preserved=@()
    if(!$CheckOnly){
        foreach($tool in @('jdk25','jre17')){
            $needed=if($tool -eq 'jdk25'){!$state.Jdk}else{!$state.Java17}
            if(!$needed){continue}
            $old=Preserve-LabIncompleteTool $Root $tool;if($old){$preserved+=$old}
            $bad=Preserve-LabInvalidToolCache $Root $tool;if($bad){$preserved+=$bad}
            & $Install $tool|Out-Host
            $state=& $Probe;$installed+=$tool
            if(($tool -eq 'jdk25' -and !$state.Jdk)-or($tool -eq 'jre17' -and !$state.Java17)){throw ('Project tool setup did not produce a valid '+$tool+'; no automatic retry')}
        }
    }
    return [pscustomobject]@{Ready=[bool]$state.Ready;Jdk=$state.Jdk;Java17=$state.Java17;Installed=@($installed);PreservedIncomplete=@($preserved);CheckOnly=[bool]$CheckOnly;GlobalConfigurationChanged=$false}
}
function Get-LabToolSetupName([ValidateSet('jdk25','jre17')][string]$Name){if($Name -eq 'jdk25'){return 'setup_jdk.ps1'};return 'setup_jre17.ps1'}
function Invoke-LabToolSetupProcess([string]$Root,[ValidateSet('jdk25','jre17')][string]$Name,$Lease,[string]$Logs,[int]$TimeoutSeconds=900){
    $scriptPath=Join-Path $Root ('scripts/'+(Get-LabToolSetupName $Name))
    if(!(Test-Path -LiteralPath $scriptPath)){throw 'Project tool installer missing; nothing started'}
    $child=Start-Process -FilePath powershell.exe -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$scriptPath+'"')) -WorkingDirectory $Root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $Logs ($Name+'.stdout')) -RedirectStandardError (Join-Path $Logs ($Name+'.stderr'))
    $null=$child.Handle # Retain the owned handle so PowerShell5 can retrieve exit code after a fast exit.
    $watch=[Diagnostics.Stopwatch]::StartNew();$nextRenew=120
    try{
        while(!$child.WaitForExit(1000)){
            if($watch.Elapsed.TotalSeconds -gt $TimeoutSeconds){throw 'Project tool setup exceeded its bounded deadline; partial files retained'}
            if($watch.Elapsed.TotalSeconds -ge $nextRenew){Update-LabTestLease $Lease;$nextRenew+=120}
        }
        $child.WaitForExit()
        if($child.ExitCode -ne 0){throw ('Project tool setup failed (exit '+$child.ExitCode+'); see private '+$Name+' logs, earlier files preserved')}
    }finally{
        if(!$child.HasExited){
            & $Lease.Python -c 'import psutil,sys; p=psutil.Process(int(sys.argv[1])); [c.kill() for c in p.children(recursive=True) if c.is_running()]; p.kill()' $child.Id
            $null=$child.WaitForExit(5000)
        }
        $child.Dispose()
    }
}
