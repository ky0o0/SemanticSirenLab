# .NET streaming SHA256 avoids PowerShell 5.1 nested auto-import function scope issues.
function Get-LabFileHash {
    param([Parameter(Mandatory=$true)][string]$LiteralPath,[ValidateSet('SHA256')][string]$Algorithm='SHA256')
    $stream=[IO.File]::OpenRead($LiteralPath)
    $hasher=[Security.Cryptography.SHA256]::Create()
    try { $digest=$hasher.ComputeHash($stream);[pscustomobject]@{Hash=([BitConverter]::ToString($digest).Replace('-',''));Algorithm='SHA256'} }
    finally { $stream.Dispose();$hasher.Dispose() }
}
