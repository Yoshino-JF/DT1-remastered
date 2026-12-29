import os
from pathlib import Path
import struct
import unittest
from zipfile import ZipFile

from offline_funds import funds_image, funds_text
from offline_manifest import stage

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'input/DT1-2.3.5-arm64/splits'
NDK = ROOT.parent/'mc2-android/.tools/sdk/ndk/29.0.14206865'


class LocalFundsTests(unittest.TestCase):
    def test_requires_local_only(self):
        with self.assertRaisesRegex(ValueError, 'stripped billing'):
            stage(None, None, local_funds_ndk=NDK)

    @unittest.skipUnless((SOURCE/'UnityDataAssetPack.apk').exists(), 'requires pinned inputs')
    def test_local_strings_preserve_alignment_and_other_errors(self):
        with ZipFile(SOURCE/'UnityDataAssetPack.apk') as pack:
            changed = []
            for name in pack.namelist():
                if not name.startswith('assets/bin/Data/'):
                    continue
                data = pack.read(name)
                new = funds_text(name, data)
                self.assertEqual(len(new), len(data))
                self.assertEqual(data.count(b'SERVICE NOT AVAILABLE'), new.count(b'SERVICE NOT AVAILABLE'))
                if data != new:
                    changed.append(new)
            self.assertEqual(len(changed), 2)
            self.assertEqual(sum(x.count(b'PURCHASE SUCCESSFUL') for x in changed), 1)
            self.assertEqual(sum(x.count(b'10-100 Gold') for x in changed), 2)

    @unittest.skipUnless(os.name == 'nt' and NDK.exists() and SOURCE.exists(), 'requires NDK and local sample')
    def test_shop_handlers(self):
        with ZipFile(SOURCE/'config.arm64_v8a.apk') as pack:
            raw = pack.read('lib/arm64-v8a/libil2cpp.so')
        result = funds_image(raw, NDK)
        self.assertEqual(len(result), len(raw))
        def branch(pc):
            w = struct.unpack_from('<I', result, pc-0x4000)[0]
            return pc + 4*((w & 0x1ffffff) - (w & 0x2000000))
        self.assertEqual(branch(0x1539754), 0x15396e0)
        self.assertEqual(struct.unpack_from('<16i', result, 0x15397a0-0x4000),
                         (0,100,300,600,1300,1700,-15000,-50000,-90000,-200000,0,0,0,0,3800,-450000))
        shared = slice(0x153e88c-0x4000, 0x153e8c8-0x4000)
        self.assertEqual(result[shared], raw[shared])
        self.assertEqual(branch(0x1539758+64),0x153e8c8)
        for pcs in (range(0x15396e0,0x1539754,4),
                    [*range(0x153e7e0,0x153e88c,4), *range(0x1539758,0x153979c,4)]):
            calls = [branch(pc) for pc in pcs
                     if struct.unpack_from('<I', result, pc-0x4000)[0] >> 26 == 37]
            self.assertEqual(calls.count(0x159612c), 1)
            self.assertEqual(calls.count(0x1597580), 1)
            self.assertNotIn(0x153ea40, calls)
            self.assertNotIn(0x155f178, calls)
        with self.assertRaises(ValueError):
            funds_image(result, NDK)
