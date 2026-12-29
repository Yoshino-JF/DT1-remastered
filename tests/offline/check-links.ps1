param([string]$Sdk='../mc2-android/.tools/sdk', [string]$Build='out/dt235/signed40',
      [string]$Original='input/DT1-2.3.5-arm64/splits')
$ErrorActionPreference='Stop'
$libs="$Sdk/cmdline-tools/latest/lib/external"
$cp = $(foreach ($pattern in 'smali-dexlib2-3.0.9.jar','guava-*-jre.jar','failureaccess-*.jar') {
    (Get-ChildItem -LiteralPath $libs -Recurse -Filter $pattern | Select-Object -First 1).FullName
}) -join ';'
$base='Dead_Trigger-2.3.5.apk'
java -Xmx2g -cp $cp "$PSScriptRoot/LinkAudit.java" "$Original/$base" "$Build/$base"
if ($LASTEXITCODE) { throw 'DEX link regression' }
