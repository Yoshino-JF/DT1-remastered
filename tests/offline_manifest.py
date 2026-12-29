"""Local DT1 2.3.5 experiment. Optional offline menu variant, no preference writes."""
from hashlib import sha256
from pathlib import Path
import struct
import argparse
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

BASE = 'Dead_Trigger-2.3.5.apk'
PINS = {
    BASE: 'B81BBA5C465E47685CFD69779F37100E905980EA5D8941F47AC81807F18B12C9',
    'config.arm64_v8a.apk': 'E8A72FE94E43C24820C2CA16B59232987AB8A39A7FE509C67784AFD3DD9655D4',
    'config.xxhdpi.apk': '42A590AD81D6B28B00885914070F70983687F78663485F8618963C9B67F4648A',
    'UnityDataAssetPack.apk': '1460937FEBE00BCCFCC2473628AF85CE9FD8D7CD7337C05D89B13D73B12F0E13',
}
DROP = {
    'uses-permission': {
        'android.permission.' + suffix for suffix in (
            'INTERNET', 'ACCESS_NETWORK_STATE', 'ACCESS_WIFI_STATE', 'POST_NOTIFICATIONS',
            'ACCESS_ADSERVICES_TOPICS', 'ACCESS_ADSERVICES_ATTRIBUTION',
            'ACCESS_ADSERVICES_AD_ID', 'FOREGROUND_SERVICE_DATA_SYNC',
        )
    } | {
        'com.google.android.gms.permission.AD_ID',
        'com.google.android.c2dm.permission.RECEIVE',
        'com.madfingergames.deadtrigger.permission.C2D_MESSAGE',
        'com.google.android.finsky.permission.BIND_GET_INSTALL_REFERRER_SERVICE',
        'com.google.android.providers.gsf.permission.READ_GSERVICES',
        'com.applovin.array.apphub.permission.BIND_APPHUB_SERVICE',
        'com.android.vending.BILLING',
    },
    'provider': {
        'com.facebook.internal.FacebookInitProvider',
        'com.google.android.gms.games.provider.PlayGamesInitProvider',
        'com.applovin.sdk.AppLovinInitProvider',
        'com.google.android.gms.ads.MobileAdsInitProvider',
        'com.google.firebase.provider.FirebaseInitProvider',
        'com.facebook.ads.AudienceNetworkContentProvider',
        'io.bidmachine.BidMachineInitProvider',
        'com.vungle.ads.VungleProvider',
        'sg.bigo.ads.controller.provider.BigoAdsProvider',
    },
    'receiver': {
        'com.google.firebase.iid.FirebaseInstanceIdReceiver',
        'com.google.android.gms.measurement.AppMeasurementReceiver',
    },
    'service': {
        'com.google.firebase.messaging.FirebaseMessagingService',
        'com.google.firebase.messaging.cpp.ListenerService',
        'com.google.firebase.messaging.cpp.RegistrationIntentService',
        'com.google.firebase.messaging.MessageForwardingService',
        'com.google.android.gms.measurement.AppMeasurementService',
        'com.google.android.gms.measurement.AppMeasurementJobService',
        'com.google.firebase.sessions.SessionLifecycleService',
    },
}


DISABLE = (
    'firebase_messaging_auto_init_enabled',
    'firebase_analytics_collection_enabled',
    'firebase_crashlytics_collection_enabled',
    'firebase_data_collection_default_enabled',
    'google_analytics_adid_collection_enabled',
    'com.facebook.sdk.AutoInitEnabled',
    'com.facebook.sdk.AutoLogAppEventsEnabled',
    'com.facebook.sdk.AdvertiserIDCollectionEnabled',
)


# Valid only for PINS. These are externally registered Android entry points,
# not an assertion that the corresponding SDK bytecode has been removed.
LOCAL_COMPONENTS = {
    'activity': {'com.madfingergames.unityplayer.MFUnityPlayerActivity',
                 'com.google.android.play.core.common.PlayCoreDialogWrapperActivity',
                 'com.unity3d.player.VideoPlayer'},
    'receiver': {'androidx.profileinstaller.ProfileInstallReceiver'},
    'service': {'com.google.firebase.components.ComponentDiscoveryService',
                # Unity initializes Play Asset Delivery even for installed local splits.
                'com.google.android.play.core.assetpacks.AssetPackExtractionService',
                'com.google.android.play.core.assetpacks.ExtractionForegroundService',
                'androidx.room.MultiInstanceInvalidationService'},
    'provider': {'androidx.startup.InitializationProvider'},
}


REGISTRAR = 'com.google.firebase.components:com.google.firebase.installations.FirebaseInstallationsRegistrar'
LOCAL_REGISTRAR = 'com.google.firebase.components:org.retrodroid.offline.LocalServices'


def offline_manifest(raw, local_only=False, adapter=False, no_crash_reporting=False, services=False,
                     local_startup=False):
    if local_startup and not (local_only and adapter and no_crash_reporting and services):
        raise ValueError('local startup requires offline adapters')
    # Pinned base uses a UTF-16 string pool. Keep all indexes and remove
    # complete matched XML subtrees only, including nested provider metadata.
    def u32(pos):
        return struct.unpack_from('<I', raw, pos)[0]

    def string(idx):
        if idx >= u32(16):
            raise ValueError('bad string pool index')
        start = 8 + u32(28) + u32(36 + 4 * idx)
        length = struct.unpack_from('<H', raw, start)[0]
        if length >= 32768:
            raise ValueError('unsupported long name')
        return raw[start+2:start+2+length*2].decode('utf-16le')

    if (u32(0), u32(4), u32(8), u32(24)) != (0x80003, len(raw), 0x1c0001, 0):
        raise ValueError('unexpected binary XML header')
    # Append string indexes only. Never renumber the platform resource map.
    count = u32(16)
    names = {string(i): i for i in range(count)}
    start = 8 + u32(28)
    pos = 8 + u32(12)
    if u32(20) or u32(32) or start != 36 + count*4:
        raise ValueError('unsupported pool layout')
    offsets = bytearray()
    strings = bytearray(raw[start:pos])
    flags = dict.fromkeys(DISABLE, False)
    if local_only:
        flags['firebase_analytics_collection_deactivated'] = True
    for key in tuple(flags) + ((LOCAL_REGISTRAR,) if adapter else ()):
        if key in names:
            raise ValueError('review existing option ' + key)
        names[key] = count
        count += 1
        offsets.extend(struct.pack('<I', len(strings)))
        strings.extend(struct.pack('<H', len(key)) + key.encode('utf-16le') + bytes(2))
    strings.extend(bytes(-len(strings) % 4))
    out = bytearray(raw[:start]) + offsets + strings
    struct.pack_into('<II', out, 12, len(out)-8, count)
    struct.pack_into('<I', out, 28, u32(28)+len(offsets))
    none = 0xffffffff
    ns = names['http://schemas.android.com/apk/res/android']
    meta = names['meta-data']
    def option(key):
        return (struct.pack('<HHIIIII6H', 0x102,16,76,1,none,none,meta,20,20,2,0,0,0)
                + struct.pack('<IIIHBBI', ns,names['name'],names[key],8,0,3,names[key])
                + struct.pack('<IIIHBBI', ns,names['value'],none,8,0,0x12,none if flags[key] else 0)
                + struct.pack('<HHIIIII', 0x103,16,24,1,none,none,meta))
    skip = 0
    removed = {k: set() for k in DROP}
    kept = {k: set() for k in LOCAL_COMPONENTS}
    trimmed = {}
    replacements = 0
    while pos < len(raw):
        updated = None
        kind, header, size = struct.unpack_from('<HHI', raw, pos)
        if size < header or header < 8 or pos+size > len(raw):
            raise ValueError('invalid XML chunk')
        if kind == 0x102:
            tag = string(u32(pos+20))
            if skip:
                skip += 1
            elif local_only and tag == 'queries':
                skip = 1
            elif tag in DROP or (local_only and tag in ('activity', 'meta-data')):
                offset, stride, count = struct.unpack_from('<HHH', raw, pos+24)
                for i in range(count):
                    attr = pos + 16 + offset + i*stride
                    if string(u32(attr+4)) != 'name':
                        continue
                    name = string(u32(attr+16))
                    if adapter and tag == 'meta-data' and name == REGISTRAR:
                        updated = bytearray(raw[pos:pos+size])
                        # Replace rawValue and typedValue.data, preserving TYPE_STRING.
                        for field in (8, 16):
                            struct.pack_into('<I', updated, attr-pos+field, names[LOCAL_REGISTRAR])
                        replacements += 1
                    elif name in DROP.get(tag, ()):
                        removed[tag].add(name)
                        skip = 1
                    elif local_only:
                        if tag in LOCAL_COMPONENTS:
                            if name in LOCAL_COMPONENTS[tag]:
                                kept[tag].add(name)
                            else:
                                skip = 1
                        elif local_startup and tag == 'meta-data' and (
                                name.startswith('com.google.firebase.components:') or
                                name in ('com.unity3d.services.core.configuration.AdsSdkInitializer',
                                         'custom_notification_android_activity')):
                            skip = 1
                        elif services and tag == 'meta-data' and name.startswith((
                                'com.google.firebase.components:com.google.firebase.messaging.',
                                'com.google.firebase.components:com.google.firebase.remoteconfig.')):
                            skip = 1
                        elif tag == 'meta-data' and no_crash_reporting and name.startswith(
                                'com.google.firebase.components:com.google.firebase.crashlytics.'):
                            skip = 1
                        elif tag == 'meta-data' and (
                                name in ('androidx.work.WorkManagerInitializer',
                                         'com.unity.androidnotifications.exact_scheduling')
                                or name.startswith(('com.google.android.gms.ads.',
                                                    'com.google.android.gms.games.',
                                                    'com.google.android.play.billingclient.',
                                                    'com.google.unity.ads.', 'com.bytedance.',
                                                    'com.tapjoy.',
                                                    'com.google.firebase.components:com.google.firebase.analytics.'))):
                            skip = 1
                        elif tag == 'uses-permission' and name in (
                                'android.permission.SCHEDULE_EXACT_ALARM',
                                'android.permission.BROADCAST_STICKY'):
                            skip = 1
                        if skip:
                            trimmed[tag] = trimmed.get(tag, 0) + 1
                    break
        if not skip:
            out.extend(updated if updated is not None else raw[pos:pos+size])
            if kind == 0x102 and tag == 'application':
                for key in flags:
                    out.extend(option(key))
        elif kind == 0x103:
            skip -= 1
        pos += size
    if replacements != int(adapter):
        raise ValueError('unexpected installations registration count')
    if skip or removed != DROP:
        raise ValueError({k: DROP[k]-removed[k] for k in DROP})
    if local_only:
        if kept != LOCAL_COMPONENTS:
            raise ValueError('missing local components')
        print('Additional manifest removals', trimmed)
    struct.pack_into('<I', out, 4, len(out))
    return bytes(out)


def without_app_id(table):
    # Only change the lookup name in the pinned resource table. The ID is
    # still present by index. Never log or extract configuration values.
    key = b'google_app_id'
    if table.count(key) != 1 or b'\x0d\x0d' + key + b'\x00' not in table:
        raise ValueError('unexpected Android resource key')
    return table.replace(key, b'unused_app_id')


def local_menu(image):
    # Pinned 2.3.5 arm64 split only. Four menu calls return a display
    # predicate in w0. Leave the original branch and all acceptance code alone.
    result = bytearray(image)
    for pc, expected in (
        (0x162510c, 'a116fe9720030036'),  # LateUpdate
        (0x1626568, '8a11fe9720010036'),  # ShowDialogForFirstMission
        (0x1626e64, '4b0ffe9760000037'),  # TutorialProgress
        (0x162777c, '050dfe97c0000037'),  # ProgressDialogsClosed
    ):
        offset = pc - 0x4000
        if image[offset:offset+8] != bytes.fromhex(expected):
            raise ValueError('unexpected menu call site')
        result[offset:offset+4] = bytes.fromhex('00008052')  # mov w0, #0
    return bytes(result)


def detach_terms(image):
    """DT2.Runtime 2.3.5 only. Keep serialized Unity references valid.

    Stop void-only entry points before they read/write preferences, enqueue
    analytics, or open external pages. Never synthesize an acceptance result.
    """
    result = bytearray(local_menu(image))
    for pc, expected in (
        (0x15aa86c, 'fe0f1ef8f44f01a9'),  # ShowTermsOfService
        (0x15aaa34, 'fe0f1ef8f44f01a9'),  # ShowPrivacyPolicy
        (0x15aac80, 'fe57bea9f44f01a9'),  # StoreAcceptedTermOfUse
        (0x15aacd4, 'ff0301d1fe0b00f9'),  # AcceptTermsOfUse
        (0x15aae10, 'fe0f1ef8f44f01a9'),  # TryReportPendingTermsOfUseAccepted
        (0x15aaec4, 'ff0301d1fe0b00f9'),  # ReportTermsOfUseAccepted
        (0x1625508, 'fe0f1df8f65701a9'),  # controller popup
        (0x1635af4, '003040f9400000b4'),  # view popup
    ):
        offset = pc - 0x4000
        if image[offset:offset+8] != bytes.fromhex(expected):
            raise ValueError('unexpected terms callback')
        result[offset:offset+4] = bytes.fromhex('c0035fd6')  # ret
    return bytes(result)


def local_startup_image(image):
    result = bytearray(detach_terms(image))
    for pc, expected in (
        (0x261bffc, 'ff0302d1fe6704a9'),  # PushNotifications.Initialize
        (0x155d5c8, 'ff4303d1e83300fd'),  # Advertisement.Init (including offerwall)
        (0x2a52094, 'fe0f1df8f65701a9'),  # TapjoyUnityInit.Awake
        (0x2a50f68, 'ff0301d1fe5702a9'),  # TapjoyComponent.Awake
        (0x2a51a70, 'fe0f1ef8f44f01a9'),  # TapjoyComponent.Start
        (0x2a51ccc, 'fe57bea9f44f01a9'),  # TapjoyComponent.OnApplicationPause
        (0x2a51d78, 'fe0f1ef8f44f01a9'),  # TapjoyComponent.OnApplicationQuit
        (0x2657920, 'fe0f1df8f65701a9'),  # SharedTech.Core.AutomaticInit
    ):
        pos = pc - 0x4000
        if image[pos:pos+8] != bytes.fromhex(expected):
            raise ValueError('unexpected optional provider')
        result[pos:pos+4] = bytes.fromhex('c0035fd6')
    # End optional IEnumerator jobs without signalling a successful login.
    for pc, expected in (
        (0x14d4520, 'fe57bea9f44f01a9'),  # InitGameCenter.MoveNext
        (0x14d5020, 'fe0f1ef8f44f01a9'),  # GooglePlayGamesStartupPrompt.MoveNext
        (0x261c298, 'fe0f1ef8f44f01a9'),  # RequestNotificationPermission.MoveNext
        (0x15498c4, 'fe0f1ef8f44f01a9'),  # IAPInitialize_Coroutine.MoveNext
    ):
        pos = pc - 0x4000
        if image[pos:pos+8] != bytes.fromhex(expected):
            raise ValueError('unexpected optional startup job')
        result[pos:pos+8] = bytes.fromhex('00008052c0035fd6')
    pos = 0x16236f8 - 0x4000
    if image[pos:pos+8] != bytes.fromhex('5c75fa9740010036'):
        raise ValueError('unexpected auto sign-in check')
    result[pos:pos+4] = bytes.fromhex('00008052')
    # Plugins waits on a non-generic Task for optional ads. Use the runtime's
    # empty task instead of constructing any providers or returning null.
    call = 0x1562a34
    completed = 0x256dc8c
    pos = call - 0x4000
    if (image[pos-4:pos+8] != bytes.fromhex('e0031faad5bc4394f52600b4') or
            image[completed-0x4000:completed-0x4000+8] != bytes.fromhex('fe0f1ef8f44f01a9')):
        raise ValueError('unexpected optional ads task')
    struct.pack_into('<I', result, pos, 0x94000000 | ((completed-call)//4))
    # Consent provider setup is an independent Task, also called from Game.Start.
    # No inventory, form or consent decision. Leave provider flags at defaults.
    init = 0x2655a2c
    pos = init - 0x4000
    if image[pos:pos+8] != bytes.fromhex('ffc301d1fe5705a9'):
        raise ValueError('unexpected consent provider')
    struct.pack_into('<II', result, pos, 0xaa1f03e0,
                     0x14000000 | (((completed-init-4)//4) & 0x3ffffff))
    return bytes(result)


def strip_ads(base, sdk, reporting, offerwall):
    libs = sdk/'cmdline-tools/latest/lib/external'
    cp = ';'.join(str(next(libs.rglob(pattern))) for pattern in
                  ('smali-dexlib2-3.0.9.jar', 'guava-*-jre.jar', 'failureaccess-*.jar'))
    tools = Path(__file__).parent/'offline'
    with TemporaryDirectory() as tmp, ZipFile(base) as z:
        inputs = []
        for i in range(1, 10):
            f = Path(tmp)/('classes.dex' if i == 1 else f'classes{i}.dex')
            f.write_bytes(reporting if i == 5 else offerwall if i == 6 else z.read(f.name))
            inputs.append(f)
        subprocess.run(['java', '-cp', cp, tools/'StripAds.java',
                        tools/'removed_packages.txt', *inputs], check=True)
        return {f.stem: f.read_bytes() for f in Path(tmp).glob('*.dex.local')}


def stage(source, target, no_firebase_config=False, local_only=False, local_dex=None,
          no_crash_reporting=False, services=False, offline_menu=False, detach_terms_ui=False,
          local_startup=False, strip_ads_sdk=None, local_funds_ndk=None):
    if local_funds_ndk:
        if not strip_ads_sdk or not local_startup:
            raise ValueError('local gifts require offline startup and stripped billing')
        from offline_funds import funds_image, funds_text
    if strip_ads_sdk and not local_startup:
        raise ValueError('stripping SDKs requires local startup')
    if local_startup and not detach_terms_ui:
        raise ValueError('local startup requires full offline variant')
    if detach_terms_ui and not offline_menu:
        raise ValueError('detaching terms requires offline menu')
    if offline_menu and not (local_only and services and no_crash_reporting and local_dex):
        raise ValueError('offline menu requires full local services')
    if services and not no_crash_reporting:
        raise ValueError('services require complete offline build')
    if no_crash_reporting:
        if not local_dex or not local_dex.with_name('classes5.dex').is_file():
            raise ValueError('missing local reporting facade')
        reporting = local_dex.with_name('classes5.dex').read_bytes()
        if services != (b'Config defaults only' in reporting):
            raise ValueError('manifest and service implementations must match')
        if services:
            offerwall = local_dex.with_name('classes6.dex').read_bytes()
            if b'Offerwall offline' not in offerwall:
                raise ValueError('missing local offerwall')
        if b'Crash reporting disabled' not in reporting:
            raise ValueError('unexpected reporting build')
    if local_dex and (not local_only or no_firebase_config):
        raise ValueError('local component requires local-only with config intact')
    for name, digest in PINS.items():
        if sha256((source/name).read_bytes()).hexdigest().upper() != digest:
            raise ValueError('unexpected input ' + name)
    with ZipFile(source/BASE) as z:
        manifest = offline_manifest(z.read('AndroidManifest.xml'), local_only, bool(local_dex),
                                    no_crash_reporting, services, local_startup)
        if local_dex and ('classes10.dex' in z.namelist() or 'classes9.dex' not in z.namelist()):
            raise ValueError('unexpected dex layout')
        if no_firebase_config:
            resources = without_app_id(z.read('resources.arsc'))
    configs = {'assets/google-services.json', 'assets/google-services-desktop.json'}
    if no_firebase_config:
        with ZipFile(source/'UnityDataAssetPack.apk') as z:
            if not configs.issubset(z.namelist()):
                raise ValueError('missing Unity config inputs')
    cleaned = strip_ads(source/BASE, strip_ads_sdk, reporting, offerwall) if strip_ads_sdk else {}
    target.mkdir(parents=True, exist_ok=False)
    for name in PINS:
        with ZipFile(source/name) as src, ZipFile(target/name, 'x') as dst:
            for item in src.infolist():
                path = item.filename
                if strip_ads_sdk and name == BASE and path.startswith('assets/') and not (
                        path.startswith(('assets/bin/', 'assets/dexopt/')) or
                        path in ('assets/builddatas.json', 'assets/dic')):
                    continue
                if strip_ads_sdk and (path in ('assets/mbridge_download_dialog_view.xml',
                                               'lib/arm64-v8a/libtapjoy.so') or
                        path.startswith(('lib/arm64-v8a/libapplovin-', 'lib/arm64-v8a/libapminsight',
                                         'lib/arm64-v8a/libtt_ugen_', 'lib/arm64-v8a/libtobEmbedPag',
                                         'lib/arm64-v8a/libbuffer_pgl.', 'lib/arm64-v8a/libfile_lock_pgl.',
                                         'lib/arm64-v8a/libpglarmor.'))):
                    continue
                if path.startswith('META-INF/') and path.endswith(('.SF', '.RSA', '.DSA', '.EC', '.MF')):
                    continue
                if no_firebase_config and name == 'UnityDataAssetPack.apk' and path in configs:
                    continue
                if offline_menu and name == 'config.arm64_v8a.apk' and path == 'lib/arm64-v8a/libil2cpp.so':
                    transform = detach_terms if detach_terms_ui else local_menu
                    if local_startup:
                        transform = local_startup_image
                    content = transform(src.read(item))
                    if local_funds_ndk:
                        content = funds_image(content, local_funds_ndk)
                elif local_funds_ndk and name == 'UnityDataAssetPack.apk':
                    content = funds_text(path, src.read(item))
                elif name == BASE and path in cleaned:
                    content = cleaned[path]
                elif services and name == BASE and path == 'classes6.dex':
                    content = offerwall
                elif no_crash_reporting and name == BASE and path == 'classes5.dex':
                    content = reporting
                elif no_firebase_config and name == BASE and path == 'resources.arsc':
                    content = resources
                else:
                    content = manifest if name == BASE and path == 'AndroidManifest.xml' else src.read(item)
                item.extra = b''
                dst.writestr(item, content)
            if name == BASE and local_dex:
                dst.write(local_dex, 'classes10.dex')
    print('Removed', {key: len(values) for key, values in DROP.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--no-firebase-config', action='store_true')
    parser.add_argument('--local-dex', type=Path)
    parser.add_argument('--no-crash-reporting', action='store_true')
    parser.add_argument('--services', action='store_true')
    parser.add_argument('--offline-menu', action='store_true')
    parser.add_argument('--detach-terms-ui', action='store_true')
    parser.add_argument('--local-startup', action='store_true')
    parser.add_argument('--local-funds-ndk', type=Path)
    parser.add_argument('--strip-ads-sdk', type=Path, help='Android SDK root for offline dex filtering')
    parser.add_argument('--local-only', action='store_true',
                        help='Restrict registered components for offline testing, not a standalone release')
    stage(**vars(parser.parse_args()))
