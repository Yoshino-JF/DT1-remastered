# Run from the project root with the four signed43 inputs. Output is unsigned.
param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$env:PYTHONPATH="$pwd/out/dt235/py36;$pwd/tests"
$b='out/dt235/signed43'
$sdk='../mc2-android/.tools/sdk'
if(Test-Path -LiteralPath $Output){ throw 'Use a fresh workspace' }
$o=(New-Item -ItemType Directory -Path $Output).FullName
$libs="$sdk/cmdline-tools/latest/lib/external";
$cp = $(foreach ($pattern in 'smali-dexlib2-3.0.9.jar','guava-*-jre.jar','failureaccess-*.jar') {(Get-ChildItem -LiteralPath $libs -Recurse -Filter $pattern|Select-Object -First 1).FullName}) -join ';';
$base="Dead_Trigger-2.3.5.apk";
$stock="input/DT1-2.3.5-arm64/splits/$base";
$p='tests/offline';$d="$o/dex";$bt="$sdk/build-tools/37.0.0";New-Item -Force -Type Directory $d,"$o/adapter","$o/classes"|Out-Null;function Check-Result {if($LASTEXITCODE){throw 'stage failed'}};
java -Xmx2g -cp $cp tests/offline/LinkAudit.java $stock "$b/$base" --plan "$o/plan.txt";if($LASTEXITCODE){throw 'plan'}
javac --release 17 -cp $cp -d "$o/classes" "$p/LinkAudit.java" "$p/CleanDex.java"
Check-Result
javac --release 8 -d "$o/classes" "$p/readonly/UnityCallback.java" "$p/readonly/BillingCheck.java" "$p/BillingManager.java"
Check-Result
java -cp "$o/classes" com.madfingergames.billing.BillingCheck
Check-Result
& "$bt/d8.bat" --min-api 24 --output "$o/adapter" --lib "$sdk/platforms/android-37.0/android.jar" "$o/classes/com/madfingergames/billing/BillingManager.class"
Check-Result
python -c "import zipfile,sys;z=zipfile.ZipFile(sys.argv[1]);[z.extract(n,sys.argv[2]) for n in z.namelist() if n.endswith('.dex')]" "$b/$base" "$d"
Check-Result
$files=(Get-ChildItem "$d/*.dex").FullName; java -Xmx3g -cp "$cp;$o/classes" CleanDex "$o/plan.txt" $stock "$o/adapter/classes.dex" @files
Check-Result

python tests/offline/clean_splits.py $b "$o/unsigned44" $o
Check-Result
