"""Local-only DT1 2.3.5 shop UI. No purchase, receipt, login or ad event."""
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import re
import struct


def assemble(ndk, start, random):
    symbols = dict(profile=0x1543d14, values=0x15397a0, save=0x1597580,
                   gold=0x1594100, money=0x15940e8, add_gold=0x159612c,
                   add_money=0x1595620, text_manager=0x14f0258,
                   random_range=0x2aae070, cancel=0x153e7cc,
                   verify_gift=0x1539758, popup=0x153e8c8)
    tools = ndk/'toolchains/llvm/prebuilt/windows-x86_64/bin'
    source = Path(__file__).parent/'offline/local_funds.S'
    with TemporaryDirectory(dir=Path.cwd()) as tmp:
        env = dict(os.environ, TMP=tmp, TEMP=tmp, TMPDIR=tmp)
        obj, out = Path(tmp)/'shop.o', Path(tmp)/'shop.bin'
        run([tools/'clang.exe', '--target=aarch64-linux-android29', '-c', source,
             *(['-DRANDOM_GIFT'] if random else ['-DVERIFY_GIFT'] if start == 0x1539758 else []),
             '-o', obj], check=True, env=env)
        run([tools/'ld.lld.exe', '--oformat=binary', f'-Ttext={start:#x}', obj,
             *(f'--defsym={k}={v:#x}' for k,v in symbols.items()), '-o', out], check=True, env=env)
        return out.read_bytes()


def funds_image(image, ndk):
    result = bytearray(image)
    def write(pc, data):
        offset = pc - 0x4000
        result[offset:offset+len(data)] = data
    def word(pc, value):
        write(pc, struct.pack('<I', value))
    def jump(pc, target):
        word(pc, 0x14000000 | (((target-pc)//4) & 0x3ffffff))
    for start,end,digest in (
        (0x153e7e0,0x153e8c8,'469286791dc110f6874daec93faf6504f8ba543d54a1ca809b07a053acd65d28'),
        (0x15396e0,0x1539800,'8a316fb5f13fb4139fc645cccdc75c76d162ab33e160b77cc1d51cee7eecf445')):
        if sha256(image[start-0x4000:end-0x4000]).hexdigest() != digest:
            raise ValueError('shop layout mismatch')
        random = start == 0x15396e0
        code = assemble(ndk, start, random)
        # The normal purchase confirmation also jumps into the tail at e88c.
        limit = 0x1539754 if random else 0x153e88c
        if not code or len(code)%4 or len(code)>limit-start:
            raise ValueError(f'bad shop block size {len(code)} at {start:x}')
        write(start,code + bytes.fromhex('1f2003d5')*((limit-start-len(code))//4))
    jump(0x1539754,0x15396e0)
    tail = assemble(ndk, 0x1539758, False)
    if not tail or len(tail) > 0x15397a0-0x1539758:
        raise ValueError('invalid offline balance check size')
    write(0x1539758, tail)
    # E_FundID from the pinned catalog, positive Gold, negative Money.
    # Exclude the sentinel, both conversions and both old offerwall entries.
    write(0x15397a0, struct.pack('<16i', 0,100,300,600,1300,1700,
                              -15000,-50000,-90000,-200000,0,0,0,0,3800,-450000))
    # The local buttons are always available, without querying ad inventory.
    word(0x15398b8,0x52800035)
    word(0x15398bc,0x52800020)
    jump(0x15398c0,0x15398fc)
    # Only this popup uses offline text. Preserve generic failure strings.
    word(0x153e8cc,0x52800016 | (0x8a8d<<5))
    word(0x153e8d4,0x72a00016 | (0x2e<<5))
    word(0x153e8d8,0x2a1603e1)
    word(0x153e8f0,0x11000000 | (10<<10) | (22<<5) | 1)
    return bytes(result)


def funds_text(path, data):
    if path == 'assets/bin/Data/5fd3979c24c27cd4fae626319ef1d06e':
        edits = {3050125:'OFFLINE STORE', 3050135:'PURCHASE SUCCESSFUL',
                 3050015:'Add the displayed Gold to this local save. No real payment.',
                 3050025:'Add the displayed Money to this local save. No real payment.'}
    elif path == 'assets/bin/Data/b0fde0ea4fa000f4b8412b84156cbd3a':
        edits = {2000138:'LOCAL SHOP',1011060:r'GIFT B \n10-100 Gold',
                 1011061:r'GIFT A \n10-100 Gold'}
    else:
        return data
    for key, text in edits.items():
        pattern = rb'(?m)^(' + ('%08d'%key).encode() + rb'[ ]*\t)([^\r\n]+)'
        hit = re.search(pattern,data)
        if not hit or len(text)>len(hit[2]):
            raise ValueError(f'unexpected local UI string {key}')
        data = data[:hit.start(2)] + text.encode().ljust(len(hit[2])) + data[hit.end(2):]
    return data
