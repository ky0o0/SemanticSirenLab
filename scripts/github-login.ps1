. "$PSScriptRoot\hash.ps1"
# Optional, interactive device authorization for this project only. Never called by Setup.
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
if([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT){throw 'Windows current-user DPAPI is required'}
$auth=Join-Path $root '.runtime\github';New-Item -ItemType Directory -Force $auth|Out-Null
$tool=Join-Path $root '.runtime\tools\gh'
$cli=Join-Path $tool 'bin\gh.exe'
if(!(Test-Path $cli)){
    $zip=Join-Path $root '.runtime\tools\gh.zip';New-Item -ItemType Directory -Force (Split-Path $zip -Parent)|Out-Null
    Invoke-WebRequest -UseBasicParsing 'https://github.com/cli/cli/releases/download/v2.106.0/gh_2.106.0_windows_amd64.zip' -OutFile $zip
    if((Get-LabFileHash -LiteralPath $zip).Hash -ne 'D406F442CA0BAA3D3E9C695E9CDED1AA48E67DAD3294B8947E5AB84F980B4844'){throw 'GitHub CLI hash mismatch'}
    Expand-Archive -LiteralPath $zip -DestinationPath $tool -Force
}
if(Test-Path (Join-Path $auth 'token.dpapi')){
    try{
        $saved=ConvertTo-SecureString ((Get-Content (Join-Path $auth 'token.dpapi') -Raw).Trim())
        $savedToken=([Net.NetworkCredential]::new('',$saved)).Password
        $profile=Invoke-RestMethod 'https://api.github.com/user' -Headers @{Authorization=('Bearer '+$savedToken);'User-Agent'='SemanticSirenLab-backup'}
        if($profile.login -eq 'ky0o0'){Write-Host 'Existing project GitHub authorization is valid for ky0o0.';return}
    }catch{Write-Host 'Existing authorization is not usable; a new device login is required.'}
    finally{$savedToken=$null;$saved=$null}
}
$device=Invoke-RestMethod -Method Post 'https://github.com/login/device/code' -Headers @{Accept='application/json'} -Body @{client_id='178c6fc778ccc68e1d6a';scope='repo'}
Write-Host 'Open the official GitHub page:' $device.verification_uri
Write-Host 'One-time device code:' $device.user_code
Write-Host 'Verify account ky0o0 and review repo scope. OAuth repo scope is broader than one repository; this project only operates ky0o0/SemanticSirenLab.'
Write-Host 'Do not paste a password or token into this terminal/chat. No gist or organization-read scope was requested.'
$expires=(Get-Date).AddSeconds($device.expires_in);$interval=[Math]::Max(5,$device.interval)
while((Get-Date)-lt$expires){
    Start-Sleep -Seconds $interval
    $response=Invoke-RestMethod -Method Post 'https://github.com/login/oauth/access_token' -Headers @{Accept='application/json'} -Body @{client_id='178c6fc778ccc68e1d6a';device_code=$device.device_code;grant_type='urn:ietf:params:oauth:grant-type:device_code'}
    if($response.access_token){
        $profile=Invoke-RestMethod 'https://api.github.com/user' -Headers @{Authorization=('Bearer '+$response.access_token);'User-Agent'='SemanticSirenLab-backup'}
        if($profile.login -ne 'ky0o0'){throw 'Unexpected account; no repository was modified'}
        $secure=ConvertTo-SecureString $response.access_token -AsPlainText -Force
        ConvertFrom-SecureString $secure|Set-Content (Join-Path $auth 'token.dpapi') -Encoding ascii
        @{login=$profile.login;scope=$response.scope;credential_storage='Windows current-user DPAPI'}|ConvertTo-Json|Set-Content (Join-Path $auth 'status.json') -Encoding utf8
        $response=$null;$secure=$null;Write-Host 'Project authorization saved securely. You may now run scripts/backup.ps1.';return
    }
    if($response.error -eq 'slow_down'){$interval+=5}
    elseif($response.error -ne 'authorization_pending'){throw ('Device authorization stopped: '+$response.error)}
}
throw 'Device code expired. No repeated login was started automatically.'
