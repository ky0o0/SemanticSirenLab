param([string]$Root,[string]$Output)
$ErrorActionPreference='Stop'
. (Join-Path $Root 'scripts/developer-test-tools.ps1')
$checks=New-Object 'Collections.Generic.List[string]'
function Assert([bool]$Value,[string]$Name){if(!$Value){throw $Name};$checks.Add($Name)}
function Fixture([string]$Name){$p=Join-Path $Output $Name;New-Item -ItemType Directory -Force (Join-Path $p '.runtime')|Out-Null;return $p}
foreach($case in @(@('reuse',1,1,0),@('both',0,0,2),@('compiler',0,1,1),@('runtime',1,0,1),@('jdk17-covers-both',1,1,0))){
    $location=Fixture $case[0];$caseState=@{jdk=[bool]$case[1];java=[bool]$case[2]};$calls=New-Object 'Collections.Generic.List[string]'
    $probe={[pscustomobject]@{Jdk=if($caseState.jdk){'compiler'}else{$null};Java17=if($caseState.java){'java17'}else{$null};Ready=($caseState.jdk -and $caseState.java)}}
    $install={param($Name)$calls.Add($Name);if($Name -eq 'jdk25'){$caseState.jdk=$true}else{$caseState.java=$true}}
    $result=Invoke-LabDeveloperPreparation $location $probe $install
    Assert ($result.Ready -and $calls.Count -eq $case[3]) ('preparation '+$case[0])
}
$location=Fixture 'check';New-Item -ItemType Directory -Force (Join-Path $location '.runtime/jdk25')|Out-Null
$probe={[pscustomobject]@{Jdk=$null;Java17=$null;Ready=$false}};$calls=New-Object 'Collections.Generic.List[string]';$install={param($Name)$calls.Add($Name)}
$result=Invoke-LabDeveloperPreparation $location $probe $install -CheckOnly
Assert (!$result.Ready -and $calls.Count -eq 0 -and (Test-Path -LiteralPath (Join-Path $location '.runtime/jdk25'))) 'check-only neither installs nor preserves/moves incomplete directory'
$failed=$false;try{Invoke-LabDeveloperPreparation (Fixture 'failed') $probe $install|Out-Null}catch{$failed=$true}
Assert ($failed -and $calls.Count -eq 1) 'failed installation is bounded; no automatic infinite retry'
$location=Fixture 'partial';New-Item -ItemType Directory -Force (Join-Path $location '.runtime/jre17')|Out-Null
[IO.File]::WriteAllText((Join-Path $location '.runtime/jre17/old.txt'),'retain original')
$caseState=@{jdk=$true;java=$false};$probe={[pscustomobject]@{Jdk='compiler';Java17=if($caseState.java){'java17'}else{$null};Ready=$caseState.java}};$install={param($Name)$caseState.java=$true}
$result=Invoke-LabDeveloperPreparation $location $probe $install
Assert ($result.Ready -and $result.PreservedIncomplete.Count -eq 1 -and [IO.File]::ReadAllText((Join-Path $result.PreservedIncomplete[0] 'old.txt')) -eq 'retain original') 'incomplete private runtime preserved, not deleted'
foreach($valid in @($true,$false)){
    $location=Fixture ('cache-'+$valid);New-Item -ItemType Directory -Force (Join-Path $location 'vendor'),(Join-Path $location 'scripts')|Out-Null
    Copy-Item -LiteralPath (Join-Path $Root 'scripts/hash.ps1') -Destination (Join-Path $location 'scripts/hash.ps1')
    $archive=Join-Path $location '.runtime/jdk25.zip';[IO.File]::WriteAllText($archive,'known fixture bytes')
    . (Join-Path $Root 'scripts/hash.ps1');$digest=(Get-LabFileHash -LiteralPath $archive).Hash
    $expected=if($valid){$digest}else{'0'*64};[IO.File]::WriteAllText((Join-Path $location 'vendor/jdk25-manifest.json'),('{"sha256":"'+$expected+'"}'))
    $caseState=@{jdk=$false};$probe={[pscustomobject]@{Jdk=if($caseState.jdk){'compiler'}else{$null};Java17='java17';Ready=$caseState.jdk}};$install={param($Name)$caseState.jdk=$true}
    $result=Invoke-LabDeveloperPreparation $location $probe $install
    Assert ($result.Ready -and ($result.PreservedIncomplete.Count -eq [int](!$valid)) -and ((Test-Path -LiteralPath $archive) -eq $valid)) ('archive cache kept iff hash valid: '+$valid)
}
$rejected=$false;try{Preserve-LabIncompleteTool $Root '../outside'|Out-Null}catch{$rejected=$true};Assert $rejected 'unexpected tool path rejected before move'
foreach($item in @(@('openjdk version "17.0.21"',0,17),@('openjdk version "25.0.5"',0,25),@('java version "1.8.0_392"',0,8),@('not a Java version',0,0),@('openjdk version "17.0.21"',1,0),@("Picked up options`nopenjdk version `"17.0.21`"",0,17))){Assert ((ConvertFrom-LabJavaMajor $item[0] $item[1]) -eq $item[2]) ('parse Java version: '+$item[2]+'/'+$item[1])}
$originalMajor=(Get-Item Function:Get-LabJavaMajor).ScriptBlock
try{
    $location=Fixture 'selection';$private17=Join-Path $location '.runtime/jre17/private17';$private25=Join-Path $location '.runtime/jre17/private25'
    New-Item -ItemType Directory -Force $private17,$private25|Out-Null
    function Get-LabJavaMajor([string]$Executable){if($Executable -like '*private17*' -or $Executable -like '*sdk17*'){return 17};return 25}
    Assert ((Find-LabTestJava17 $location 'sdk25' -IncludeUserJava:$false) -like '*private17*') 'strict17 prefers private17 and rejects private25'
    Assert ((Find-LabTestJava17 (Fixture 'selection2') 'sdk17' -IncludeUserJava:$false) -like '*sdk17*') 'existing JDK17 also supplies strict17 runtime'
    Assert (!(Find-LabTestJava17 (Fixture 'selection3') 'sdk25' -IncludeUserJava:$false)) 'JDK25 runtime does not masquerade as Java17 verification'
    $oldJavaHome=$env:JAVA_HOME
    try{$env:JAVA_HOME=Join-Path $Output 'env-sdk17';Assert ((Find-LabTestJava17 (Fixture 'selection4') 'sdk25') -like '*env-sdk17*') 'known user JAVA_HOME17 reused without new private runtime'}finally{$env:JAVA_HOME=$oldJavaHome}
}finally{Set-Item Function:Get-LabJavaMajor $originalMajor}
$actual=Get-LabDeveloperToolState $Root
Assert ((Get-LabJavaMajor $actual.Java17) -eq 17) 'actual Java17 stderr version recognized under ErrorAction Stop'
Assert ((Get-LabJavaMajor (Join-Path $Output 'does-not-exist.exe')) -eq 0) 'missing executable is a clean failed probe'
foreach($name in @('jdk25','jre17')){Assert (Test-Path -LiteralPath (Join-Path $Root ('scripts/'+(Get-LabToolSetupName $name)))) ('installer maps to actual existing script: '+$name)}
foreach($mode in @('success','failure','timeout')){
    $location=Fixture ('process-'+$mode);New-Item -ItemType Directory -Force (Join-Path $location 'scripts')|Out-Null
    $body=switch($mode){'success'{"Write-Output 'virtual setup success'; exit 0"};'failure'{"Write-Error 'virtual setup failure'; exit 7"};'timeout'{"Start-Sleep -Seconds 30"}}
    [IO.File]::WriteAllText((Join-Path $location 'scripts/setup_jdk.ps1'),$body)
    $mockLease=[pscustomobject]@{Python=(Join-Path $Root '.venv-yamnet/Scripts/python.exe')};$failed=$false
    $timeout=if($mode -eq 'timeout'){1}else{5}
    try{Invoke-LabToolSetupProcess $location 'jdk25' $mockLease $location -TimeoutSeconds $timeout}catch{$failed=$true;Write-Host ($mode+': '+$_.Exception.Message)}
    Assert (($failed -eq ($mode -ne 'success')) -and (Test-Path -LiteralPath (Join-Path $location 'jdk25.stdout'))) ('owned hidden child setup process: '+$mode)
}
$report=[ordered]@{passed=$true;checks=@($checks);mock_installer_branches=$true;actual_current_Java17_probe=$true;network_downloads=0;global_configuration_changed=$false;physical_audio_opened=$false;microphone_opened=$false}
[IO.File]::WriteAllText((Join-Path $Output 'unit-tests.json'),($report|ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false))
Write-Host ($checks.Count.ToString()+' developer-tool selection/cache/repair/parse checks passed; no network or real installs')
