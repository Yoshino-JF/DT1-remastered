"""Only replace the reviewed DEX entries. Reject stale or missing outputs."""
from pathlib import Path
import sys, zipfile, re
from audit_offline import dex_types

def repack(source, output, work):
    base = 'Dead_Trigger-2.3.5.apk'
    output.mkdir()
    drops = set((work/'plan.txt').read_text().splitlines())
    expected = {p.name.removesuffix('.local') for p in (work/'dex').glob('*.dex.local')}
    if expected != {'classes%d.dex'%i for i in (2,3,5,6)}:
        raise ValueError(expected)
    before,after = set(),set()
    for apk in source.glob('*.apk'):
        with zipfile.ZipFile(apk) as z, zipfile.ZipFile(output/apk.name,'x') as w:
            for item in z.infolist():
                name=item.filename
                if re.fullmatch(r'META-INF/[^/]+\.(SF|MF|RSA|DSA|EC)',name,re.I): continue
                data=z.read(item)
                if apk.name==base and name.endswith('.dex'):
                    before.update(dex_types(data))
                    if name in expected:
                        if data!=(work/'dex'/name).read_bytes(): raise ValueError(name)
                        data=(work/'dex'/(name+'.local')).read_bytes()
                    after.update(dex_types(data))
                w.writestr(item,data)
    if before-after != drops-{'Lcom/madfingergames/billing/BillingManager;'} or \
            after-before != {'Lorg/retrodroid/offline/AtomicBackport;'}:
        raise ValueError('unexpected class delta')
    print('classes',len(before),'->',len(after))

if __name__=='__main__':
    repack(*map(Path,sys.argv[1:]))
