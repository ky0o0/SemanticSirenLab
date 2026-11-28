param([int]$ParentId,[string]$Journal)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$private=[IO.Path]::GetFullPath((Join-Path $root '.runtime'))+[IO.Path]::DirectorySeparatorChar
if(![IO.Path]::GetFullPath($Journal).StartsWith($private,[StringComparison]::OrdinalIgnoreCase)){throw 'Journal must remain in project private runtime'}
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Add-Type -Path (Join-Path $root 'native/AudioSessions.cs') -ReferencedAssemblies 'System.Web.Extensions'
[LabAudioSessions]::Run($ParentId,$Journal)
