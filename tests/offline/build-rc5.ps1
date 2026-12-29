param([Parameter(Mandatory)][string]$ClassicApk)
Push-Location "$PSScriptRoot/../.."
try {
$env:PYTHONPATH="$pwd/out/dt235/py36;$pwd/tests"
$ErrorActionPreference="Stop"
$sdk='../mc2-android/.tools/sdk'
$bt="$sdk/build-tools/37.0.0"
$rc='out/dt235/rc5'
$final="$rc/Dead-Trigger-2.3.5-Janfors-RC5-arm64.apk"
New-Item -ItemType Directory -Force -Path $rc | Out-Null
$env:TEMP=(Resolve-Path $rc).Path
$env:TMP=$env:TEMP
function Confirm-Step{if($LASTEXITCODE){throw 'failed'}}
python tests/offline/round_build.py $ClassicApk
Confirm-Step
& "$bt/zipalign.exe" -f -P 16 4 "$rc/unsigned.apk" "$rc/aligned.apk"
Confirm-Step
 & ./tests/sign-dt1.ps1 -Signer "$bt/apksigner.bat" -Source "$rc/aligned.apk" -Destination $final
Confirm-Step
& "$bt/apksigner.bat" verify $final 2>$null
Confirm-Step
& "$bt/zipalign.exe" -c -P 16 4 $final
Confirm-Step
'OK'
} finally { Pop-Location }






