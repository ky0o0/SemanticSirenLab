#requires -Version 7.0
# One-shot offline job. The caller may detach after the initial PID/START entry.
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $project
$folder = Join-Path $project '.runtime/us8k-e131-r2/logs'
[IO.Directory]::CreateDirectory($folder) | Out-Null
$runLog = Join-Path $folder ("resume-{0}-{1}.log" -f (Get-Date -Format 'yyyyMMdd-HHmmss'), $PID)
$deadline = [DateTimeOffset]::Parse('2026-12-03T06:00:00+09:00')
$main = Join-Path $project '.venv/Scripts/python.exe'
$model = Join-Path $project '.venv-yamnet/Scripts/python.exe'
$driver = 'scripts/run_embedding_transfer_e131_r2.py'
$token = $null
$code = 1

function Write-RunLog([string]$message) {
    [IO.File]::AppendAllText($runLog, ("{0:o} {1}{2}" -f [DateTimeOffset]::Now, $message, [Environment]::NewLine))
}

function Confirm-Time {
    if ([DateTimeOffset]::Now -ge $deadline) { throw 'Deadline reached; retain completed checkpoints.' }
}

function Invoke-Guard([string[]]$arguments) {
    $output = & $main -B scripts/development_guard.py @arguments
    $status = $output | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or !$status.ok) { throw "Development guard: $($status.reason)" }
    return $status
}

function Invoke-Stage([string]$python, [string[]]$arguments) {
    Confirm-Time
    Invoke-Guard @('assert', '--token', $token) | Out-Null
    Write-RunLog ("STAGE " + ($arguments -join ' '))
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = $python
    $info.WorkingDirectory = $project
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    foreach ($arg in (@('-B','-u') + $arguments)) { $info.ArgumentList.Add($arg) }
    $process = [Diagnostics.Process]::Start($info)
    try {
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        while (!$process.HasExited) {
            Confirm-Time
            $ms = [Math]::Max(1, [Math]::Min(30000, ($deadline - [DateTimeOffset]::Now).TotalMilliseconds))
            if (!$process.WaitForExit([int]$ms)) {
                Confirm-Time
                Invoke-Guard @('renew','--token',$token) | Out-Null
            }
        }
        $out = $stdout.GetAwaiter().GetResult().Trim()
        $err = $stderr.GetAwaiter().GetResult().Trim()
        if ($out) { Write-RunLog $out }
        if ($err) { Write-RunLog $err }
        if ($process.ExitCode -ne 0) { throw "Stage exited $($process.ExitCode)" }
    } finally {
        if (!$process.HasExited) { $process.Kill($true); $process.WaitForExit() }
        $process.Dispose()
    }
}

try {
    Write-RunLog "START pid=$PID deadline=$($deadline.ToString('o'))"
    Confirm-Time
    $token = (Invoke-Guard @('acquire','--owner',"e131-r2-background-$PID")).token
    foreach ($role in @('train','validation')) { Invoke-Stage $model @($driver,'extract','--role',$role) }
    Invoke-Stage $main @($driver,'verify')
    foreach ($head in @('embedding','posterior')) { Invoke-Stage $main @($driver,'fit','--head',$head) }
    Invoke-Stage $main @('scripts/audit_selection_e131_r2.py')
    $code = 0
} catch {
    Write-RunLog ("STOP " + $_.Exception.Message)
} finally {
    if ($token) {
        try { Invoke-Guard @('release','--token',$token) | Out-Null }
        catch { $code = 1; Write-RunLog ("Guard release: " + $_.Exception.Message) }
    }
    Write-RunLog "END exit=$code"
}
exit $code
