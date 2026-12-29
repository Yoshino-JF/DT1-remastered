param([string]$Sdk='../mc2-android/.tools/sdk', [string]$Build='out/dt235/callback40')
$ErrorActionPreference='Stop'
$jar="$Sdk/platforms/android-37.0/android.jar"
Set-Content "$Build/Log.java" 'package android.util; public final class Log { public static int i(String tag, String text) {return 0;} }' -Encoding ascii
javac -cp "$Build/classes;$jar" -d "$Build/check" "$Build/Log.java" "$PSScriptRoot/CallbackCheck.java"
if ($LASTEXITCODE) { throw 'compile callback check' }
java -cp "$Build/check;$Build/classes;$jar" CallbackCheck
if ($LASTEXITCODE) { throw 'callback check failed' }
