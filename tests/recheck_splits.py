"""Read-only packaging regression checks. Run with split dir, stock dir and NDK llvm bin."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, re, subprocess, sys, zipfile
from audit_offline import dex_types, PINS

def inventory(root, tmp, llvm):
    types, deps, fingerprints = Counter(), {}, {}
    assert {p.name for p in root.glob('*.apk')} == set(PINS)
    for apk in sorted(root.glob('*.apk')):
        with zipfile.ZipFile(apk) as z:
            assert len(z.namelist()) == len(set(z.namelist())), apk
            for n in z.namelist():
                data = z.read(n)
                if re.fullmatch(r'classes\d*\.dex', n):
                    types.update(dex_types(data))
                elif n.endswith('.so') or n.endswith('global-metadata.dat'):
                    assert n not in fingerprints
                    fingerprints[n] = hashlib.sha256(data).hexdigest()
                    if n.endswith('.so'):
                        f = tmp / Path(n).name
                        assert f.name not in deps
                        f.write_bytes(data)
                        out = subprocess.check_output([llvm/'llvm-readelf.exe','-hd',f],text=True)
                        assert 'AArch64' in out and 'ELF64' in out
                        deps[f.name] = sorted(re.findall(r'NEEDED.*?\[(.+?)\]',out))
    return types,deps,fingerprints

if __name__ == '__main__':
    current, stock, llvm = map(Path,sys.argv[1:])
    with TemporaryDirectory() as d:
        old, base, before = inventory(stock,Path(d),llvm)
        now, deps, after = inventory(current,Path(d),llvm)
        repeated = {k:v for k,v in now.items() if v>1}
        print('DEX repeats',len(repeated),'new', [k for k,v in repeated.items() if old[k]<v])
        print('repeated types',sorted(repeated))
        assert all(old[k]>=v for k,v in repeated.items())
        removed = {'lib'+n+'.so' for n in (
            'tobEmbedPagEncrypt apminsighta tapjoy buffer_pgl pglarmor apminsightb '
            'applovin-native-crash-reporter file_lock_pgl tt_ugen_layout').split()}
        assert base.keys()-deps.keys()==removed
        assert before.keys()-after.keys()=={'lib/arm64-v8a/'+n for n in removed}
        assert all(base[k]==v and not removed.intersection(v) for k,v in deps.items())
        changed = [k for k in after if after[k]!=before[k]]
        print('native libs',len(deps),'changed',changed)
        print('external',sorted({v for values in deps.values() for v in values}-deps.keys()))
        assert changed == ['lib/arm64-v8a/libil2cpp.so']
        exe = Path(d)/'libil2cpp.so'
        for start in [0x1586b7c,0x1586ce0,0x14f0720]:
            output = subprocess.check_output([llvm/'llvm-objdump.exe','-d',f'--start-address={start}',f'--stop-address={start+12}',exe],text=True)
            print(output.strip().splitlines()[-3:])
