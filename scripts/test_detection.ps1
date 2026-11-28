param([string]$File='',[switch]$Extended)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$OutputEncoding=[Console]::OutputEncoding
. "$PSScriptRoot\java-common.ps1"
& "$PSScriptRoot\build.ps1"
if($LASTEXITCODE -ne 0){throw 'Build failed'}
$arguments=@('-Dfile.encoding=UTF-8',"-Dlab.root=$ProjectRoot",'-jar',(Join-Path $ProjectRoot 'build\SemanticSirenLab.jar'),'--detection-test')
if($File){$arguments+=$File}else{
    $sample=Join-Path $ProjectRoot 'samples\esc50-siren.wav'
    if(Test-Path -LiteralPath $sample){$arguments+=$sample}
}
& (Join-Path $LabJdk 'bin\java.exe') @arguments
if($LASTEXITCODE -ne 0){throw 'Silent warning detector tests failed'}
$smoke=Join-Path $ProjectRoot '.runtime\detection-test-classes'
New-Item -ItemType Directory -Force $smoke|Out-Null
& (Join-Path $LabJdk 'bin\javac.exe') --release 17 -encoding UTF-8 -cp (Join-Path $ProjectRoot 'build\classes') -d $smoke (Join-Path $ProjectRoot 'tests\java\WarningPreferencesTest.java') (Join-Path $ProjectRoot 'tests\java\WarningStateSettingsTest.java')
if($LASTEXITCODE -ne 0){throw 'Warning preferences test compilation failed'}
& (Join-Path $LabJdk 'bin\java.exe') -cp ($smoke+';'+(Join-Path $ProjectRoot 'build\SemanticSirenLab.jar')) lab.WarningPreferencesTest
if($LASTEXITCODE -ne 0){throw 'Warning preferences regression failed'}
& (Join-Path $LabJdk 'bin\java.exe') -cp ($smoke+';'+(Join-Path $ProjectRoot 'build\SemanticSirenLab.jar')) lab.WarningStateSettingsTest
if($LASTEXITCODE -ne 0){throw 'Warning settings state regression failed'}
& (Join-Path $LabJdk 'bin\javac.exe') --release 17 -encoding UTF-8 -cp (Join-Path $ProjectRoot 'build\classes') -d $smoke (Join-Path $ProjectRoot 'tests\java\DetectionWindowSmoke.java') (Join-Path $ProjectRoot 'tests\java\DetectionWindowBufferTest.java') (Join-Path $ProjectRoot 'tests\java\DetectionEofTest.java') (Join-Path $ProjectRoot 'tests\java\DetectionShortFileTest.java')
if($LASTEXITCODE -ne 0){throw 'Detection UI smoke compilation failed'}
$classpath=$smoke+';'+(Join-Path $ProjectRoot 'build\SemanticSirenLab.jar')+';'+(Join-Path $ProjectRoot 'build\lib\flatlaf-3.8.jar')
& (Join-Path $LabJdk 'bin\java.exe') '-Dsun.java2d.d3d=false' -cp $classpath lab.DetectionWindowSmoke $ProjectRoot
if($LASTEXITCODE -ne 0){throw 'Silent detector UI regression failed'}
& (Join-Path $LabJdk 'bin\java.exe') -cp $classpath lab.DetectionWindowBufferTest
if($LASTEXITCODE -ne 0){throw 'Exact detector window regression failed'}
if($Extended){
    & (Join-Path $LabJdk 'bin\java.exe') '-Dsun.java2d.d3d=false' -cp $classpath lab.DetectionEofTest $ProjectRoot
    if($LASTEXITCODE -ne 0){throw 'Actual EOF/EDT music restoration regression failed'}
    & (Join-Path $LabJdk 'bin\java.exe') -cp $classpath lab.DetectionShortFileTest $ProjectRoot
    if($LASTEXITCODE -ne 0){throw 'Actual short-file context regression failed'}
}
