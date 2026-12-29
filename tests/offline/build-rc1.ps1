# Run at project root, select a new directory to keep prior signed packages intact.
param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$rc=$Output
if(Test-Path -LiteralPath $rc){throw 'Choose a fresh output directory'}
$jar='out/dt235/rc1/APKEditor-1.4.9.jar'
if((Get-FileHash $jar).Hash -ne 'a9cd40df818845456be6d696de6110c89edf4b0a0580cb83438ed6b25a366e67'){throw 'APKEditor checksum'}
$sdk='../mc2-android/.tools/sdk'
$bt="$sdk/build-tools/37.0.0"
$final="$rc/Dead-Trigger-2.3.5-Janfors-RC1-arm64.apk"
function Confirm-Step {if($LASTEXITCODE){throw "failure $LASTEXITCODE"}}
New-Item -Type Directory $rc|Out-Null
java -jar $jar m -i out/dt235/signed44 -o "$rc/merged.apk"
Confirm-Step
$android="$sdk/platforms/android-37.0/android.jar"
New-Item -Type Directory -Force "$rc/classes","$rc/dex"|Out-Null
javac --release 17 -cp $android -d "$rc/classes" tests/offline/IntroActivity.java
Confirm-Step
& "$bt/d8.bat" --min-api 26 --lib $android --output "$rc/dex" "$rc/classes/org/retrodroid/dt1/IntroActivity.class"
Confirm-Step
python tests/offline/standalone.py $rc ../mc2-android/art/concepts/Rei/ident-v3/Janfors/Janfors-presents-dark.mp4
Confirm-Step
& "$bt/zipalign.exe" -f -P 16 4 "$rc/unsigned.apk" "$rc/aligned.apk"
Confirm-Step
 & ./tests/sign-dt1.ps1 -Signer "$bt/apksigner.bat" -Source "$rc/aligned.apk" -Destination $final
Confirm-Step
& "$bt/apksigner.bat" verify $final 2>$null
Confirm-Step
& "$bt/zipalign.exe" -c -P 16 4 $final
Confirm-Step
 & "$bt/aapt.exe" dump badging $final 2>$null |Select-String "^application:|^launchable|^package:"
