"""Build application-local Android components against compile-only DT1 SDK signatures."""
from pathlib import Path
import subprocess
import struct
import sys
from zipfile import ZipFile

SIGNATURES = {
    'com.google.firebase.components.ComponentRegistrar':
        'interface ComponentRegistrar { java.util.List<Component<?>> getComponents(); }',
    'com.google.firebase.components.Component':
        'class Component<T> { public static native <T> Component<T> of(Class<T> type, T instance); }',
    'com.google.android.gms.tasks.Task': 'abstract class Task {}',
    'com.google.android.gms.tasks.Tasks':
        'class Tasks { public static native Task forException(Exception e); public static native Task forResult(Object value); }',
    'com.google.firebase.crashlytics.CustomKeysAndValues': 'class CustomKeysAndValues {}',
    'com.google.firebase.installations.FirebaseInstallationsApi': '''interface FirebaseInstallationsApi {
        com.google.android.gms.tasks.Task getId();
        com.google.android.gms.tasks.Task getToken(boolean refresh);
        com.google.android.gms.tasks.Task delete();
        com.google.firebase.installations.internal.FidListenerHandle registerFidListener(
            com.google.firebase.installations.internal.FidListener listener);
    }''',
    'com.google.firebase.installations.internal.FidListener': 'interface FidListener {}',
    'com.google.firebase.installations.internal.FidListenerHandle':
        'interface FidListenerHandle { void unregister(); }',
}


def check_types(base, signatures):
    expected = {'L'+name.replace('.', '/')+';': decl.startswith('interface ')
                for name, decl in signatures.items()}
    with ZipFile(base) as apk:
        for name in apk.namelist():
            if not (name.startswith('classes') and name.endswith('.dex')):
                continue
            data = apk.read(name)
            def word(offset):
                return struct.unpack_from('<I', data, offset)[0]
            strings, types, entries = word(60), word(68), word(100)
            for i in range(word(96)):
                entry = entries + i*32
                pos = word(strings + 4*word(types + 4*word(entry)))
                while data[pos] & 128:
                    pos += 1
                descriptor = data[pos+1:data.index(b'\0', pos+1)].decode('ascii', errors='replace')
                if descriptor in expected and expected.pop(descriptor) != bool(word(entry+4) & 0x200):
                    raise ValueError('class/interface mismatch: '+descriptor)
    if expected:
        raise ValueError('missing types: '+str(sorted(expected)))


def compile_local(sdk, dest, base=None, services=False):
    stubs, classes, dex = [dest/k for k in ('stubs', 'classes', 'dex')]
    for folder in (stubs, classes, dex):
        folder.mkdir(parents=True, exist_ok=False)
    platform = sdk/'platforms/android-37.0/android.jar'
    signatures = dict(SIGNATURES)
    if services:
        signatures.update({
            'com.google.firebase.FirebaseApp': 'class FirebaseApp {}',
            'com.google.firebase.messaging.RemoteMessage': 'class RemoteMessage {}',
            'com.google.firebase.remoteconfig.FirebaseRemoteConfigSettings':
                'class FirebaseRemoteConfigSettings { public static class Builder {public native FirebaseRemoteConfigSettings build();} }',
            'com.google.firebase.remoteconfig.FirebaseRemoteConfigInfo': 'interface FirebaseRemoteConfigInfo {}',
            'com.google.firebase.remoteconfig.ConfigUpdateListenerRegistration': 'interface ConfigUpdateListenerRegistration {void remove();}',
            'com.google.firebase.remoteconfig.ConfigUpdateListener': 'interface ConfigUpdateListener {}',
            'com.google.firebase.remoteconfig.FirebaseRemoteConfigValue':
                'interface FirebaseRemoteConfigValue {long asLong(); double asDouble(); String asString(); boolean asBoolean(); int getSource(); byte[] asByteArray();}',
            'com.tapjoy.TJLogLevel':'class TJLogLevel {}',
            'com.tapjoy.TJGetCurrencyBalanceListener':'interface TJGetCurrencyBalanceListener {void onGetCurrencyBalanceResponseFailure(String message);}',
            'com.tapjoy.TJConnectListener':'abstract class TJConnectListener {public abstract void onConnectFailure(int code,String message);}',
            'com.tapjoy.TJPrivacyPolicy':'class TJPrivacyPolicy {public static native TJPrivacyPolicy getInstance();}',
            'com.google.android.ump.ConsentRequestParameters':'class ConsentRequestParameters {}',
            'com.google.android.ump.ConsentForm':'interface ConsentForm {interface OnConsentFormDismissedListener {void onConsentFormDismissed(FormError error);}}',
            'com.google.android.ump.FormError':'class FormError {public FormError(int code,String error){}}',
            'com.google.android.ump.ConsentInformation':'''interface ConsentInformation {
                enum PrivacyOptionsRequirementStatus { UNKNOWN }
                interface OnConsentInfoUpdateSuccessListener {}
                interface OnConsentInfoUpdateFailureListener {void onConsentInfoUpdateFailure(FormError error);}
            }''',
        })
    if services and base:
        check_types(base, signatures)
    for path, declaration in signatures.items():
        package, name = path.rsplit('.', 1)
        (stubs/(name+'.java')).write_text('package '+package+'; public '+declaration, encoding='ascii')
    def run(*args):
        subprocess.run(list(map(str, args)), check=True)
    run('javac', '--release', '17', '-d', stubs, *stubs.glob('*.java'))
    run('javac', '--release', '17', '-classpath', str(stubs)+';'+str(platform),
        '-d', classes, Path(__file__).with_name('LocalServices.java'),
        *([Path(__file__).with_name('LocalValue.java')] if services else []))
    # Never ship a compile-only signature.
    run(sdk/'build-tools/37.0.0/d8.bat', '--min-api', '29', '--lib', platform,
        '--classpath', stubs, '--output', dex, *(classes/'org/retrodroid/offline').glob('*.class'))
    if not base:
        return
    libs = sdk/'cmdline-tools/latest/lib/external'
    cp = ';'.join(str(next(libs.rglob(pattern))) for pattern in
                  ('smali-dexlib2-3.0.9.jar', 'guava-*-jre.jar', 'failureaccess-*.jar'))
    groups = {5: ['FirebaseCrashlytics','CrashlyticsCore','DataCollectionArbiter','FirebaseCrashlyticsNdk']}
    if services:
        groups[5] += ['FirebaseMessaging','FirebaseRemoteConfig','UserMessagingPlatform','FirebaseAnalytics']
        groups[6] = ['Tapjoy']
    for idx, names in groups.items():
        report = dest/f'report{idx}'
        report.mkdir()
        # The existing SDK owns UMP listener interfaces. Avoid Java 11+ nestmate
        # dependencies on the compile-only declarations of those interfaces.
        run('javac', '--release', '8', '-classpath', str(stubs)+';'+str(platform)+';'+str(classes),
            '-d', classes, *(Path(__file__).with_name(n+'.java') for n in names))
        run(sdk/'build-tools/37.0.0/d8.bat', '--min-api', '29', '--lib', platform,
            '--classpath', stubs, '--output', report,
            *(next(classes.rglob(n+'.class')) for n in names))
        with ZipFile(base) as source:
            (report/'original.dex').write_bytes(source.read(f'classes{idx}.dex'))
        run('java', '-cp', cp, Path(__file__).with_name('LocalReporting.java'),
            report/'original.dex', report/'classes.dex', dex/f'classes{idx}.dex',
            str(idx) if services else 'baseline')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('sdk', type=Path)
    parser.add_argument('dest', type=Path)
    parser.add_argument('base', nargs='?', type=Path)
    parser.add_argument('--services', action='store_true')
    compile_local(**vars(parser.parse_args()))
