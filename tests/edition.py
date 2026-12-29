"""Build a lab variant from the exact offline 35 splits. Requires UnityPy and fonttools."""
from pathlib import Path
from io import BytesIO
import sys, re, zipfile, hashlib, struct
import UnityPy
import local_scene
from fontTools import subset
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.ttLib import TTFont

PINS = {
    'config.arm64_v8a.apk':'37d7d81b6606e70304afa352545c5cc169d6a544447938e5c0a50f259568d480',
    'config.xxhdpi.apk':'c5d764e0080bd8eaf4a051fee5023fa8960a212a3ca5b884afcdeb3bff1e86ee',
    'Dead_Trigger-2.3.5.apk':'bfd03539c4bedc1adceb5f711181b4819fb2dcbdf5a3e235a0eb7a5c2c29d3bf',
    'UnityDataAssetPack.apk':'6493cc2a82f310425137f69274d28b16c7ff1dc2f46ee458f42f5fba4a3ccd4a'
}
PREFIX = 'assets/bin/Data/sharedassets0.assets.split'
CHUNK = 1048576
TABLES = ('5fd3979c24c27cd4fae626319ef1d06e','b0fde0ea4fa000f4b8412b84156cbd3a')

def strings():
    result = {}
    for line in Path(__file__).with_name('zh_cn.txt').read_text('utf8').splitlines():
        if not line: continue
        start, group = line.split(' ',1)
        for i, value in enumerate(group.split('|'), int(start)):
            key = f'{i:08}'
            if not value or key in result: raise ValueError(key)
            result[key] = value
    return result

def code(data, fps):
    out = bytearray(data)
    def replace(pc, before, *words):
        pos = pc - 0x4000
        if out[pos:pos+len(before)//2] != bytes.fromhex(before): raise ValueError(hex(pc))
        struct.pack_into('<'+'I'*len(words),out,pos,*words)
    # Application.targetFrameRate, leave Unity simulation timing untouched.
    if fps not in (60,120): raise ValueError(fps)
    replace(0x1586b7c,'80078052e1031faa3bf75394',0x52800000 | fps<<5)
    # Auto-select Ultra High, preserve manual quality selection.
    replace(0x1586ce0,'fe0f1ff817000094',0x52800060,0xd65f03c0)
    # English text slot.
    replace(0x14f0720,'f403002a',0x52800154)
    return out

def chinese_font(text):
    font = TTFont('C:/Windows/Fonts/NotoSansSC-VF.ttf')
    glyphs = set(range(32,127)) | {ord(c) for c in text if ord(c)>127}
    missing = glyphs - font.getBestCmap().keys()
    if missing: raise ValueError(missing)
    sub = subset.Subsetter()
    sub.populate(unicodes=glyphs)
    sub.subset(font)
    font = instantiateVariableFont(font, {'wght':700})
    buf = BytesIO()
    font.save(buf)
    return buf.getvalue()

def extend_atlas(env, text):
    from PIL import Image, ImageFont, ImageDraw
    chars = sorted(set(c for c in text if ord(c)>127))
    fontdata = chinese_font(text)
    for index,(tex_id,size) in enumerate(((60,34),(74,46),(68,46))):
        obj = env.file.objects[151+index]
        raw = bytearray(obj.get_raw_data())
        width,height,count = struct.unpack_from('<iii',raw,48)
        if (width,height)!=(512,512): raise ValueError(width)
        side = 2048
        cell = size + 6

        # Use the free area beside the Latin atlas before allocating a larger texture.
        slots = [(x,y) for y in range(0,side-cell+1,cell)
                 for x in range(0,side-cell+1,cell) if x>=width or y>=height]
        if len(chars)>len(slots): raise ValueError('atlas overflow')
        tex = env.file.objects[tex_id].read()
        canvas = Image.new('RGBA',(side,side),(255,255,255,0))
        canvas.paste(tex.image)
        pen = ImageDraw.Draw(canvas)
        font = ImageFont.truetype(BytesIO(fontdata),size)
        struct.pack_into('<iii',raw,48,side,side,count+len(chars))
        records = bytearray()
        lines = []
        for i,ch in enumerate(chars):
            x,y = slots[i]
            pen.text((x+cell//2,y+cell//2),ch,font=font,anchor='mm',fill='white',
                     stroke_width=0 if index else 2,stroke_fill='black')
            fields = (ord(ch),x,y,cell,cell,-3,15 if index else 4,size+1)
            records.extend(struct.pack('<9i',*fields,0))
            lines.append('char id={} x={} y={} width={} height={} xoffset={} yoffset={} xadvance={} page=0 chnl=15'.format(*fields))
        obj.set_raw_data(raw[:-28]+records+raw[-28:])
        desc = env.file.objects[113+index].read()
        desc.m_Script = desc.m_Script.replace('scaleW=512 scaleH=512','scaleW=2048 scaleH=2048').replace(
            f'chars count={count}',f'chars count={count+len(chars)}').replace(
            'kernings count=', '\r\n'.join(lines)+'\r\nkernings count=')
        desc.save()
        tex.set_image(canvas)
        tex.save()

def build(src,dest,fps):
    tr = strings()
    seen = set()
    def translate(m):
        key,old = m.group(1),m.group(3)
        if key not in tr: return m[0]
        tokens = lambda v: re.findall(r'%[dfs]\d*|\{\d+\}|<ARENA_\d_NAME>',v)
        if tokens(old)!=tokens(tr[key]): raise ValueError((key,old,tr[key]))
        seen.add(key)
        return key+m.group(2)+tr[key]
    for name,digest in PINS.items():
        if hashlib.sha256((src/name).read_bytes()).hexdigest()!=digest: raise ValueError(name)
    dest.mkdir()
    for name in PINS:
        with zipfile.ZipFile(src/name) as z, zipfile.ZipFile(dest/name,'x') as w:
            for info in z.infolist():
                n = info.filename
                if re.match(r'META-INF/[^/]+\.(SF|MF|RSA|DSA|EC)$',n,re.I): continue
                if n.startswith(local_scene.PREFIX):
                    if n!=local_scene.PREFIX+'0': continue
                    env = local_scene.scene(z)
                    print(local_scene.apply(env), 'scene labels')
                    data = env.file.save()
                    for i in range(0,len(data),CHUNK):
                        w.writestr(local_scene.PREFIX+str(i//CHUNK),data[i:i+CHUNK],compress_type=info.compress_type)
                    continue
                if n.startswith(PREFIX):
                    if n!=PREFIX+'0': continue
                    env = UnityPy.load(b''.join(z.read(PREFIX+str(i)) for i in range(21)))
                    extend_atlas(env,''.join(tr.values())+''.join(local_scene.LABELS.values()))
                    data = env.file.save()
                    for i in range(0,len(data),CHUNK):
                        w.writestr(PREFIX+str(i//CHUNK),data[i:i+CHUNK],compress_type=info.compress_type)
                    continue
                data = z.read(info)
                if n=='AndroidManifest.xml' and name.startswith('Dead_'):
                    from audit_offline import CALLBACK_SHA256
                    adapter = (src.parent/'callback40/classes.dex').read_bytes()
                    if hashlib.sha256(adapter).hexdigest()!=CALLBACK_SHA256 or 'classes12.dex' in z.namelist():
                        raise ValueError('unexpected callback adapter')
                    w.writestr('classes12.dex' if fps==120 else 'classes11.dex',adapter)
                if n=='AndroidManifest.xml' and name.startswith('Dead_') and fps==120:
                    old = 'androidx.core.app.CoreComponentFactory'.encode('utf-16le')
                    new = 'org.retrodroid.dt1.DisplayRatesFactory'.encode('utf-16le')
                    if data.count(old)!=1 or len(old)!=len(new) or 'classes11.dex' in z.namelist():
                        raise ValueError('unexpected display factory')
                    data = data.replace(old,new)
                    w.write(src.parent/'display39/classes.dex','classes11.dex')
                if n=='lib/arm64-v8a/libil2cpp.so': data = code(data,fps)
                if n.startswith('assets/bin/Data/') and n[16:] in TABLES:
                    env = UnityPy.load(data)
                    obj = env.objects[0].read()
                    obj.m_Script = re.sub(r'^(\d{8})([ \t]+)([^\r\n]*)',translate,obj.m_Script,flags=re.M)
                    obj.save()
                    data = env.file.save()
                info.extra = b''
                w.writestr(info,data)
    if seen!=tr.keys(): raise ValueError(tr.keys()-seen)
    print(len(seen),'translated')

if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 120)
