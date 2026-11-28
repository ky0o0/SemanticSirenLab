param([switch]$SkipUi)
# Process-local UTF-8 keeps Chinese status text readable in redirected logs.
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$OutputEncoding=[Console]::OutputEncoding
$javaUtf8='-Dfile.encoding=UTF-8'
& "$PSScriptRoot\validate_powershell.ps1"
& (Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe') -X utf8 (Join-Path $PSScriptRoot 'check_dependencies.py')
if($LASTEXITCODE -ne 0){throw 'Pinned core dependency check failed'}
. "$PSScriptRoot\java-common.ps1"
& "$PSScriptRoot\build.ps1"
& (Join-Path $LabJdk 'bin\java.exe') $javaUtf8 "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --self-test
if ($LASTEXITCODE -ne 0) { throw 'Java/backend tests failed' }
& (Join-Path $LabJdk 'bin\java.exe') $javaUtf8 "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --lifecycle-test
if ($LASTEXITCODE -ne 0) { throw 'Lifecycle tests failed' }
if(Test-Path (Join-Path $ProjectRoot '.venv-yamnet\Scripts\python.exe')){
    & (Join-Path $ProjectRoot '.venv-yamnet\Scripts\python.exe') -X utf8 (Join-Path $PSScriptRoot 'check_dependencies.py') --aux
    if($LASTEXITCODE -ne 0){throw 'Pinned optional dependency check failed'}
    & (Join-Path $LabJdk 'bin\java.exe') $javaUtf8 "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --module-test
    if($LASTEXITCODE -ne 0){throw 'Optional real-model module regressions failed'}
}else{Write-Host 'SKIP optional YAMNet module tests: environment absent'}
# Real recorded-file regression, when licensed local samples are available.
# AI OFF and default mute are checked; this is not an automatic siren classifier.
foreach($sample in @('esc50-siren.wav','esc50-rain.wav')){
    $recording=Join-Path $ProjectRoot ('samples\'+$sample)
    if(Test-Path -LiteralPath $recording){
        & (Join-Path $LabJdk 'bin\java.exe') $javaUtf8 "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --file-test $recording
        if($LASTEXITCODE -ne 0){throw ('Recorded-file pipeline failed: '+$sample)}
    }else{Write-Host ('SKIP recorded-file pipeline (local-only licensed audio unavailable): '+$sample)}
}
if(!$SkipUi){
    & (Join-Path $LabJdk 'bin\java.exe') $javaUtf8 "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --layout-test
    if($LASTEXITCODE -ne 0){throw 'Responsive layout test failed'}
    $process=Start-Process -FilePath (Join-Path $LabJdk 'bin\java.exe') -ArgumentList @($javaUtf8,('"-Dlab.root='+$ProjectRoot+'"'),'-jar',('"'+$ProjectRoot+'\build\SemanticSirenLab.jar"'),'--ui-lifecycle-test') -WindowStyle Hidden -PassThru
    if(!$process.WaitForExit(12000)){Stop-Process -Id $process.Id;throw 'UI startup/close process did not exit'}
    if($process.ExitCode -ne 0){throw 'UI startup/close failed'}
    Write-Host 'UI startup / normal close / process exit: PASS'
    foreach($scale in @('1.5','2.0')){
        & (Join-Path $LabJdk 'bin\java.exe') $javaUtf8 ('-Dsun.java2d.uiScale='+$scale) '-Dsun.java2d.d3d=false' "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --layout-test
        if($LASTEXITCODE -ne 0){throw ('Simulated Java UI scale failed: '+$scale)}
    }
    if((Test-Path (Join-Path $ProjectRoot '.venv-yamnet\Scripts\python.exe')) -and (Test-Path (Join-Path $ProjectRoot 'samples\esc50-siren.wav')) -and (Test-Path (Join-Path $ProjectRoot 'samples\esc50-rain.wav'))){
        & (Join-Path $LabJdk 'bin\java.exe') $javaUtf8 '-Dsun.java2d.d3d=false' "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --ui-file-flow-test
        if($LASTEXITCODE -ne 0){throw 'Actual UI file execution regression failed'}
    }
}
& (Join-Path $ProjectRoot '.venv\Scripts\python.exe') -m unittest discover -s (Join-Path $ProjectRoot 'tests') -v
if ($LASTEXITCODE -ne 0) { throw 'Python tests failed' }
