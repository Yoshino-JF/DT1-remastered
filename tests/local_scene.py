"""Pinned 2.3.5 scene layout. Keep widget identities for the original menu bindings."""
import struct
import UnityPy

PREFIX = 'assets/bin/Data/level0.split'
HIDDEN = {
    470: {491:'Save_Button',678:'Friends_Button',647:'Login_Button',680:'Archievements_Button'},
    688: {433:'SelectFriend_Button',480:'Best_Button'},
    468: {484:'03_friend_value',474:'04_friend_name'},
    464: {463:'03_friend_value',479:'04_friend_name'},
    742: {792:'Login_Button',593:'Friends_Button',808:'Backup_Button',538:'Archievements_Button'},
}
LABELS = {
    'NEW HOPE':'新希望','SHOP':'商店','EQUIP':'装备','FREE GOLD':'免费金币',
    'OK':'确定','SPIN':'抽奖','BUY':'购买','PLAY GAME':'开始游戏','NAME':'名称',
    'WEAPON':'武器','ITEM':'道具','CASINO':'赌场','Arena 1':'竞技场 1',
    'WATCH VIDEO FOR A FREE SPIN':'免费抽奖','(Contest, Arena Buy)':'（挑战、竞技场购买）',
}
# Transform coordinates use a 1920-wide reference layout.
HIDE_X = -8192.0
VISIBLE = {681:(470,'Stats_Button',960),454:(468,'02_player_value',465),
           483:(464,'02_player_value',465)}

def scene(z):
    count = sum(n.startswith(PREFIX) for n in z.namelist())
    if not count: raise ValueError('missing startup scene')
    return UnityPy.load(b''.join(z.read(PREFIX+str(i)) for i in range(count)))

def apply(env, verify=False):
    objects = env.file.objects
    def place(i, parent, name, x):
        item = objects[i].read()
        t = objects[item.m_Component[0].component.path_id].read()
        actual = objects[t.m_Father.path_id].read().m_GameObject.path_id
        if actual!=parent or item.m_Name!=name: raise ValueError((i,name,actual))
        if verify:
            if t.m_LocalPosition.x != x: raise ValueError(('position',i))
        else:
            # Keep the objects registered for script lookups. Move the entire subtree
            # (including the hit region) out of the viewport, without a singular scale.
            t.m_LocalPosition.x = x
            t.save()
    for p,group in HIDDEN.items():
        for i,name in group.items(): place(i,p,name,HIDE_X)
    for i,args in VISIBLE.items(): place(i,*args)
    changed = set()
    for obj in objects.values():
        if obj.type.name!='MonoBehaviour': continue
        d = obj.get_raw_data()
        if len(d)<44 or struct.unpack_from('<iq',d,16)!=(1,693): continue
        key,n = struct.unpack_from('<ii',d,32)
        if key or n<=0: continue
        value = d[40:40+n].decode('utf8')
        if verify:
            if value in LABELS: raise ValueError(('English label',obj.path_id))
            if value in LABELS.values(): changed.add(obj.path_id)
        elif value in LABELS:
            v = LABELS[value].encode('utf8')
            obj.set_raw_data(d[:36]+struct.pack('<I',len(v))+v+b'\0'*(-len(v)%4)+d[40+((n+3)&~3):])
            changed.add(obj.path_id)
    if not {7423,8232,10647,9755,9782,7073}<=changed: raise ValueError('incomplete labels')
    return len(changed)

