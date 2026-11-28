$ErrorActionPreference='Stop'
$files=Get-ChildItem -LiteralPath $PSScriptRoot -Filter '*.ps1'
foreach($file in $files){
    $tokens=$null;$parseErrors=$null
    $ast=[Management.Automation.Language.Parser]::ParseFile($file.FullName,[ref]$tokens,[ref]$parseErrors)
    if($parseErrors.Count){throw ('PowerShell parse error: '+$file.Name+' '+$parseErrors[0].Message)}
    if($file.Name -in @('setup.ps1','portable.ps1','update.ps1','test.ps1','benchmark.ps1','backup.ps1') -and !$ast.ParamBlock){throw ('Script param must precede executable statements: '+$file.Name)}
}
. "$PSScriptRoot\hash.ps1"
$root=Split-Path $PSScriptRoot -Parent
$fixture=Join-Path $root '.runtime/development/hash-abc.txt'
New-Item -ItemType Directory -Force (Split-Path $fixture -Parent)|Out-Null
[IO.File]::WriteAllText($fixture,'abc',[Text.UTF8Encoding]::new($false))
if((Get-LabFileHash -LiteralPath $fixture).Hash -ne 'BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD'){throw 'Native streaming SHA256 regression'}
Write-Host ('PowerShell parser/parameter ordering/SHA256: PASS ('+$files.Count+' scripts)')
