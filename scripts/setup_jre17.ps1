# Isolated runtime for actual Java 17 validation; never changes PATH/JAVA_HOME/FRC.
$ErrorActionPreference='Stop'
. "$PSScriptRoot\hash.ps1"
$root=Split-Path $PSScriptRoot -Parent
$spec=Get-Content -LiteralPath (Join-Path $root 'vendor/jre17-manifest.json') -Raw|ConvertFrom-Json
$folder=Join-Path $root '.runtime/jre17'
$archive=Join-Path $root '.runtime/jre17.zip'
if(!(Test-Path -LiteralPath $folder)){
    if(!(Test-Path -LiteralPath $archive)){
        $partial=$archive+'.partial'
        Invoke-WebRequest -UseBasicParsing $spec.package.link -OutFile $partial
        if((Get-Item -LiteralPath $partial).Length -ne $spec.package.size -or (Get-LabFileHash -LiteralPath $partial -Algorithm SHA256).Hash -ne $spec.package.checksum){throw 'JRE17 download checksum/size mismatch; nothing installed'}
        Move-Item -LiteralPath $partial -Destination $archive
    }
    if((Get-LabFileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $spec.package.checksum){throw 'JRE17 archive SHA256 mismatch'}
    Expand-Archive -LiteralPath $archive -DestinationPath $folder
}
$runtime=Get-ChildItem -LiteralPath $folder -Directory|Where-Object {Test-Path -LiteralPath (Join-Path $_.FullName 'bin/java.exe')}|Select-Object -First 1
if(!$runtime){throw 'Private JRE17 layout invalid'}
& (Join-Path $runtime.FullName 'bin/java.exe') -version
if($LASTEXITCODE -ne 0){throw 'Private JRE17 does not run'}
