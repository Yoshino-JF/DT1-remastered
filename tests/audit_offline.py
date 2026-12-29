"""Audit the packaged split set. Static checks do not measure network traffic."""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import struct

# Only this standalone, local, offline-error adapter may use the UMP namespace.
CALLBACK_SHA256 = '4f5c4dffc3fcced236e582fa166178d70da6afd5a18e04f99c1562b7e109bbb0'
import sys

from offline_manifest import DROP, LOCAL_COMPONENTS, LOCAL_REGISTRAR, PINS
from test_offline_manifest import declarations


def dex_types(data):
    def word(offset):
        return struct.unpack_from('<I', data, offset)[0]
    strings, types, count, start = map(word, (60, 68, 96, 100))
    for i in range(count):
        pos = word(strings + 4*word(types + 4*word(start + i*32)))
        while data[pos] & 128:
            pos += 1
        yield data[pos+1:data.index(b'\0', pos+1)].decode('utf8', errors='replace')


def audit(folder):
    if {p.name for p in folder.glob('*.apk')} != set(PINS):
        raise ValueError('incomplete or extra splits')
    prefixes = tuple('L'+s+'/' for s in (Path(__file__).parent/'offline/removed_packages.txt')
                     .read_text().splitlines() if s)
    classes = set()
    entries = []
    for name in PINS:
        with ZipFile(folder/name) as z:
            entries.extend(declarations(z.read('AndroidManifest.xml')))
            for f in z.namelist():
                if f.startswith('classes') and f.endswith('.dex'):
                    data = z.read(f)
                    types = set(dex_types(data))
                    if f in ('classes11.dex', 'classes12.dex') and hashlib.sha256(data).hexdigest()==CALLBACK_SHA256:
                        if not all(t.startswith('Lcom/google/android/ump/') for t in types):
                            raise ValueError('unexpected callback type')
                        print('Verified isolated offline callback adapter', len(types))
                        continue
                    classes.update(types)
    if 'Lcom/unity3d/player/UnityPlayer;' not in classes:
        raise ValueError('missing player or invalid DEX scan')
    unwanted = [c for c in classes if c.startswith(prefixes)]
    if unwanted:
        raise ValueError(('unexpected package', unwanted[:3]))
    for tag, allowed in LOCAL_COMPONENTS.items():
        actual = {name for t, name in entries if tag == t}
        if actual != allowed:
            raise ValueError((tag, actual ^ allowed))
    permissions = {n for t,n in entries if t.startswith('uses-permission')}
    if permissions & DROP['uses-permission']:
        raise ValueError(permissions & DROP['uses-permission'])
    if {n for t,n in entries if t == 'meta-data' and n and
            n.startswith('com.google.firebase.components:')} != {LOCAL_REGISTRAR}:
        raise ValueError('unexpected Firebase registration')
    print('PASS splits', len(PINS), 'types', len(classes), 'removed package prefixes', len(prefixes))
    print('Remaining permissions', sorted(permissions))
    for prefix in ('com/google/firebase/', 'com/tapjoy/', 'com/google/android/gms/games/',
                   'com/android/billingclient/', 'okhttp3/'):
        print(prefix, sum(c.startswith('L'+prefix) for c in classes))


if __name__ == '__main__':
    audit(Path(sys.argv[1]))
