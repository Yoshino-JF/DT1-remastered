import struct
import unittest
from pathlib import Path
from zipfile import ZipFile

from offline_manifest import BASE, LOCAL_COMPONENTS, LOCAL_REGISTRAR, REGISTRAR, offline_manifest


def declarations(raw):
    """Inspect actual element attributes, not leftover names in the pool."""
    def u(i):
        return struct.unpack_from('<I', raw, i)[0]

    def string(i):
        pos = 8 + u(28) + u(36 + i * 4)
        size = struct.unpack_from('<H', raw, pos)[0]
        return raw[pos+2:pos+2+2*size].decode('utf-16le')

    pos = 8 + u(12)
    while pos < len(raw):
        kind, _, length = struct.unpack_from('<HHI', raw, pos)
        if length < 8:
            raise ValueError('bad length')
        if kind == 258:
            start, stride, count = struct.unpack_from('<HHH', raw, pos+24)
            name = None
            for j in range(count):
                field = pos + 16 + start + j * stride
                if string(u(field+4)) == 'name' and raw[field+15] == 3:
                    name = string(u(field+16))
                    if name == LOCAL_REGISTRAR and u(field+8) != u(field+16):
                        raise ValueError('raw and typed metadata names differ')
            yield string(u(pos+20)), name
        pos += length
    if pos != u(4):
        raise ValueError('size mismatch')


FILE = Path(__file__).resolve().parents[1]/'input'/'DT1-2.3.5-arm64'/'splits'/BASE


@unittest.skipUnless(FILE.is_file(), 'local DT1 2.3.5 split required')
class OfflineManifestTests(unittest.TestCase):
    def test_local_startup(self):
        from offline_manifest import local_startup_image
        with ZipFile(FILE.with_name('config.arm64_v8a.apk')) as z:
            raw = z.read('lib/arm64-v8a/libil2cpp.so')
        data = local_startup_image(raw)
        self.assertEqual(len(raw), len(data))
        for pc in (0x14d4520, 0x14d5020, 0x261c298, 0x15498c4):
            self.assertEqual(struct.unpack_from('<II', data, pc-0x4000), (0x52800000, 0xd65f03c0))
        call = 0x1562a34
        word = struct.unpack_from('<I', data, call-0x4000)[0]
        self.assertEqual(word >> 26, 0b100101)
        self.assertEqual(call + 4*(word & 0x3ffffff), 0x256dc8c)
        wrong = bytearray(raw)
        wrong[call-0x4000] ^= 1
        with self.assertRaisesRegex(ValueError, 'optional ads task'):
            local_startup_image(wrong)

    def test_strip_needs_offline_build(self):
        from offline_manifest import stage
        with self.assertRaisesRegex(ValueError, 'local startup'):
            stage(None, None, strip_ads_sdk=Path('.'))

    def test_detached_callbacks_fail_closed(self):
        from offline_manifest import detach_terms, local_menu
        with ZipFile(FILE.with_name('config.arm64_v8a.apk')) as archive:
            raw = archive.read('lib/arm64-v8a/libil2cpp.so')
        expected = bytearray(local_menu(raw))
        for pc in (0x15aa86c, 0x15aaa34, 0x15aac80, 0x15aacd4,
                   0x15aae10, 0x15aaec4, 0x1625508, 0x1635af4):
            struct.pack_into('<I', expected, pc - 0x4000, 0xd65f03c0)
        self.assertTrue(detach_terms(raw) == expected)
        corrupt = bytearray(raw)
        corrupt[0x15aae10 - 0x4000] ^= 1
        with self.assertRaisesRegex(ValueError, 'unexpected terms callback'):
            detach_terms(corrupt)

    def test_detach_requires_offline_menu(self):
        from offline_manifest import stage
        with self.assertRaisesRegex(ValueError, 'requires offline menu'):
            stage(None, None, detach_terms_ui=True)

    def test_menu_only_changes_display_calls(self):
        from offline_manifest import local_menu
        with ZipFile(FILE.with_name('config.arm64_v8a.apk')) as archive:
            raw = archive.read('lib/arm64-v8a/libil2cpp.so')
        changed = local_menu(raw)
        restored = bytearray(changed)
        for pc in (0x162510c, 0x1626568, 0x1626e64, 0x162777c):
            pos = pc - 0x4000
            call = struct.unpack_from('<I', raw, pos)[0]
            self.assertEqual(call >> 26, 0b100101)
            self.assertEqual(pc + ((call & 0x3ffffff) - (1 << 26))*4, 0x15aab90)
            self.assertEqual(changed[pos:pos+4], bytes.fromhex('00008052'))
            restored[pos:pos+4] = raw[pos:pos+4]
        self.assertTrue(restored == raw)
        with self.assertRaises(ValueError):
            local_menu(changed)

    def test_menu_requires_local_services(self):
        from offline_manifest import stage
        with self.assertRaisesRegex(ValueError, 'full local services'):
            stage(None, None, offline_menu=True)

    @classmethod
    def setUpClass(cls):
        with ZipFile(FILE) as apk:
            cls.raw = apk.read('AndroidManifest.xml')

    def test_local_components(self):
        entries = list(declarations(offline_manifest(self.raw, True, True, True)))
        for tag, expected in LOCAL_COMPONENTS.items():
            self.assertCountEqual([name for t, name in entries if t == tag], expected)
        self.assertNotIn(('uses-permission', 'android.permission.INTERNET'), entries)
        self.assertNotIn(('queries', None), entries)
        self.assertEqual(entries.count(('meta-data', LOCAL_REGISTRAR)), 1)
        self.assertNotIn(('meta-data', REGISTRAR), entries)
        self.assertFalse(any('firebase.crashlytics.' in (n or '') for _, n in entries))

    def test_baseline_has_no_local_adapter(self):
        entries = list(declarations(offline_manifest(self.raw)))
        self.assertIn(('meta-data', REGISTRAR), entries)
        self.assertNotIn(('meta-data', LOCAL_REGISTRAR), entries)

    def test_only_local_registrar(self):
        entries = list(declarations(offline_manifest(self.raw, True, True, True, True, True)))
        names = {n for t,n in entries if t == 'meta-data' and n}
        self.assertEqual({n for n in names if n.startswith('com.google.firebase.components:')}, {LOCAL_REGISTRAR})
        self.assertFalse(any('AdsSdkInitializer' in n or 'notification' in n for n in names))

    def test_local_services_exclude_auto_registration(self):
        entries = list(declarations(offline_manifest(self.raw, True, True, True, services=True)))
        self.assertIn(('meta-data', LOCAL_REGISTRAR), entries)
        for tag, name in entries:
            if tag == 'meta-data' and name:
                self.assertNotIn('components:com.google.firebase.messaging.', name)
                self.assertNotIn('components:com.google.firebase.remoteconfig.', name)
        self.assertNotIn(('uses-permission', 'android.permission.POST_NOTIFICATIONS'), entries)
        self.assertNotIn(('uses-permission', 'android.permission.INTERNET'), entries)
