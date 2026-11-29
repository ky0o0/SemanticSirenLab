# Test runners share the same project development lease; never read another owner's token.
function Enter-LabTestLease([string]$Owner,[string]$Token,[string]$Scope){
    if([bool]$Owner -ne [bool]$Token){throw 'Provide both lease owner and token, or neither for an independent test lease'}
    $python=@('.venv-yamnet/Scripts/python.exe','.venv/Scripts/python.exe')|ForEach-Object {Join-Path $ProjectRoot $_}|Where-Object {Test-Path -LiteralPath $_}|Select-Object -First 1
    if(!$python){throw 'Run DetectionSetup.cmd first; project Python/psutil is needed for test coordination'}
    $guard=Join-Path $ProjectRoot 'scripts/development_guard.py';$acquired=!$Token
    if($acquired){$Owner=$Scope+'-'+[guid]::NewGuid().ToString('N');$reply=& $python -X utf8 $guard acquire --owner $Owner|ConvertFrom-Json}
    else{$reply=& $python -X utf8 $guard assert --owner $Owner --token $Token|ConvertFrom-Json}
    if($LASTEXITCODE -ne 0 -or !$reply.ok){throw ('Test lease unavailable; close this project App or wait for existing work. Reason: '+$reply.reason)}
    if($acquired){$Token=$reply.token}elseif($reply.owner -ne $Owner){throw 'Provided test lease owner does not match'}
    return [pscustomobject]@{Python=$python;Guard=$guard;Owner=$Owner;Token=$Token;Acquired=$acquired}
}
function Update-LabTestLease($Lease){
    $reply=& $Lease.Python -X utf8 $Lease.Guard renew --owner $Lease.Owner --token $Lease.Token|ConvertFrom-Json
    if($LASTEXITCODE -ne 0 -or !$reply.ok){throw 'Test development lease expired; stop without concurrent work'}
}
function Exit-LabTestLease($Lease){
    if($Lease -and $Lease.Acquired){& $Lease.Python -X utf8 $Lease.Guard release --owner $Lease.Owner --token $Lease.Token|Out-Null}
}
