$ErrorActionPreference = 'Stop'
$script:ProjectRoot = Split-Path $PSScriptRoot -Parent
function Find-LabJdk {
    $candidates = @()
    if ($env:LAB_JAVA_HOME) { $candidates += $env:LAB_JAVA_HOME }
    $privateJdk=Join-Path $ProjectRoot '.runtime\jdk25'
    if(Test-Path -LiteralPath $privateJdk){$candidates += Get-ChildItem -LiteralPath $privateJdk -Directory|Select-Object -ExpandProperty FullName}
    if ($env:JAVA_HOME) { $candidates += $env:JAVA_HOME }
    $compiler = Get-Command javac -ErrorAction SilentlyContinue
    if ($compiler) { $candidates += (Split-Path (Split-Path $compiler.Source -Parent) -Parent) }
    $roots = @("$env:ProgramFiles\Java", "$env:ProgramFiles\Eclipse Adoptium", "$env:USERPROFILE\.jdks")
    foreach ($folder in $roots) {
        if (Test-Path $folder) { $candidates += Get-ChildItem -LiteralPath $folder -Directory | Select-Object -ExpandProperty FullName }
    }
    $wpi = Join-Path $env:PUBLIC 'wpilib'
    if (Test-Path $wpi) {
        $candidates += Get-ChildItem -LiteralPath $wpi -Directory | ForEach-Object { Join-Path $_.FullName 'jdk' }
    }
    foreach ($candidate in $candidates | Select-Object -Unique) {
        $javac=Join-Path $candidate 'bin\javac.exe'
        if (Test-Path $javac) {
            try {
                $compilerVersion=(& $javac -version 2>&1|Out-String).Trim()
                if($LASTEXITCODE -eq 0 -and $compilerVersion -match '^javac\s+(\d+)' -and [int]$Matches[1] -ge 17){return $candidate}
            }catch{}
        }
    }
    throw 'No JDK found. Set LAB_JAVA_HOME in this PowerShell session to your JDK 17 or newer directory.'
}
$script:LabJdk = Find-LabJdk
