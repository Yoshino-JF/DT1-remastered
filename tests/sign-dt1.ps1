#requires -Version 7
param([Parameter(Mandatory)][string]$Signer,[Parameter(Mandatory)][string]$Source,
      [Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if (!$IsWindows) {throw 'DT1 signing requires Windows user protection'}
$folder=Join-Path $env:LOCALAPPDATA 'RetroDroid/signing/dt1'
$key=Join-Path $folder 'release.p12'
$vault=Join-Path $folder 'unlock.dpapi'
if (Test-Path Env:RD_DT1_SIGN_PASS) {throw 'Signing variable already in use'}
try {
    if (!(Test-Path -LiteralPath $folder)) {
        New-Item -ItemType Directory -Path $folder | Out-Null
        $env:RD_DT1_SIGN_PASS=[Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(36))
        $protected=ConvertTo-SecureString -String $env:RD_DT1_SIGN_PASS -AsPlainText -Force
        $protected | ConvertFrom-SecureString | Set-Content -LiteralPath $vault -NoNewline -Encoding ascii
        keytool -genkeypair -keystore $key -storetype PKCS12 -alias dt1 -storepass:env RD_DT1_SIGN_PASS -keypass:env RD_DT1_SIGN_PASS `
            -dname 'CN=Janfors RetroDroid DT1' -keyalg RSA -keysize 3072 -validity 12000 -noprompt
    } else {
        if (!(Test-Path -LiteralPath $key) -or !(Test-Path -LiteralPath $vault)) {
            throw 'Incomplete DT1 signing set. Restore the original key instead of creating a replacement.'
        }
        $protected=ConvertTo-SecureString -String (Get-Content -LiteralPath $vault -Raw)
        $env:RD_DT1_SIGN_PASS=[System.Net.NetworkCredential]::new('', $protected).Password
    }
    & $Signer sign --ks $key --ks-key-alias dt1 --ks-pass env:RD_DT1_SIGN_PASS --key-pass env:RD_DT1_SIGN_PASS `
        --v1-signing-enabled false --v2-signing-enabled true --v3-signing-enabled true --out $Destination $Source
} finally {
    Remove-Item Env:RD_DT1_SIGN_PASS -ErrorAction SilentlyContinue
    if ($protected) {$protected.Dispose()}
}
