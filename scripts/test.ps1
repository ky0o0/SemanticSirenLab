param([switch]$SkipUi)
. "$PSScriptRoot\java-common.ps1"
& "$PSScriptRoot\build.ps1"
& (Join-Path $LabJdk 'bin\java.exe') "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --self-test
if ($LASTEXITCODE -ne 0) { throw 'Java/backend tests failed' }
& (Join-Path $LabJdk 'bin\java.exe') "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --lifecycle-test
if ($LASTEXITCODE -ne 0) { throw 'Lifecycle tests failed' }
if(!$SkipUi){
    & (Join-Path $LabJdk 'bin\java.exe') "-Dlab.root=$ProjectRoot" -jar (Join-Path $ProjectRoot 'build\SemanticSirenLab.jar') --layout-test
    if($LASTEXITCODE -ne 0){throw 'Responsive layout test failed'}
    $process=Start-Process -FilePath (Join-Path $LabJdk 'bin\java.exe') -ArgumentList @(('"-Dlab.root='+$ProjectRoot+'"'),'-jar',('"'+$ProjectRoot+'\build\SemanticSirenLab.jar"'),'--ui-lifecycle-test') -WindowStyle Hidden -PassThru
    if(!$process.WaitForExit(12000)){Stop-Process -Id $process.Id;throw 'UI startup/close process did not exit'}
    if($process.ExitCode -ne 0){throw 'UI startup/close failed'}
    Write-Host 'UI startup / normal close / process exit: PASS'
}
& (Join-Path $ProjectRoot '.venv\Scripts\python.exe') -m unittest discover -s (Join-Path $ProjectRoot 'tests') -v
if ($LASTEXITCODE -ne 0) { throw 'Python tests failed' }
