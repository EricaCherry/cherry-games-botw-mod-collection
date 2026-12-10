import os, struct, sys, oead
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

sys.path.insert(0, r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\SavageWindRecomp\tools')
from nso import Nso

romfs = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\extracted\romfs'
pack = oead.Sarc(open(os.path.join(romfs, 'Pack', 'Bootup_USen.pack'), 'rb').read())
msg_sarc = oead.Sarc(oead.yaz0.decompress(pack.get_file('Message/Msg_USen.product.ssarc').data))

for f in msg_sarc.get_files():
    if not f.name.endswith('.msbt'): continue
    msbt = bytes(f.data)
    if b'H\x00o\x00l\x00d\x00\x00\x00' in msbt and b'E\x00a\x00t\x00\x00\x00' in msbt:
        print('FOUND command MSBT:', f.name)
        pos, labels, texts = 0x20, {}, []
        while pos < len(msbt):
            magic = msbt[pos:pos+4]
            size = struct.unpack_from('<I', msbt, pos + 4)[0]
            body = msbt[pos + 16 : pos + 16 + size]
            if magic == b'LBL1':
                cnt = struct.unpack_from('<I', body, 0)[0]
                for i in range(cnt):
                    num, off = struct.unpack_from('<II', body, 4 + i * 8)
                    cur = off
                    for _ in range(num):
                        slen = body[cur]; cur += 1
                        lbl = body[cur:cur+slen].decode('ascii'); cur += slen
                        idx = struct.unpack_from('<I', body, cur)[0]; cur += 4
                        labels[idx] = lbl
            elif magic == b'TXT2':
                cnt = struct.unpack_from('<I', body, 0)[0]
                offs = [struct.unpack_from('<I', body, 4 + i * 4)[0] for i in range(cnt)]
                for i in range(cnt):
                    end = offs[i+1] if i + 1 < cnt else len(body)
                    s = body[offs[i]:end].decode('utf-16-le', 'ignore').split('\x00')[0]
                    texts.append(s)
            pos += 16 + ((size + 15) & ~15)
        for i, t in enumerate(texts):
            if len(t) < 35:
                lbl = labels.get(i, '?')
                print(f'  [{i:2d}] {lbl:24s} = {t!r}')

# Now locate PauseMenuDataMgr::getNextGrabbedItemIndex / canGrabAnotherItem / isNothingBeingGrabbed
# In uiPauseMenuDataMgr.cpp, mGrabbedItems is a 5-element array of GrabbedItemInfo (each 0x28 bytes? or 0x20 bytes)
# Look for PauseMenuDataMgr functions returning 0..5 or checking item->getType() == 7 (Material) / 8 (Food)
nso = Nso(r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\extracted\exefs\main')
base = 0x7000000000
img = bytes(nso.image)
text_off, text_size = nso.text
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)

def find_xrefs(target):
    tp, to = target & ~0xfff, target & 0xfff
    refs = []
    for off in range(text_off, text_off + text_size - 4, 4):
        w = struct.unpack_from('<I', img, off)[0]
        if (w & 0x9f000000) == 0x90000000:
            rd = w & 0x1f
            imm = (((w >> 5) & 0x7ffff) << 2) | ((w >> 29) & 0x3)
            if imm & (1 << 20): imm -= (1 << 21)
            pc = base + off
            if (pc & ~0xfff) + (imm << 12) == tp:
                for d in range(1, 7):
                    w2 = struct.unpack_from('<I', img, off + d*4)[0]
                    if (w2 & 0xffc00000) == 0x91000000 and ((w2 >> 5) & 0x1f) == rd and ((w2 >> 10) & 0xfff) == to:
                        refs.append(pc)
                        break
    return refs

# Check PauseMenu_00 layout strings in main!
for s in [b'0000\x00', b'PauseMenu_00\x00', b'StaticMsg/PauseMenu\x00', b'Pa_SubMenu_00\x00', b'PauseMenuSub_00\x00', b'MenuSub\x00']:
    idx = img.find(s)
    if idx >= 0 and s != b'0000\x00':
        print(f'\nString {s!r} @ {base+idx:#x} xrefs: {[hex(r) for r in find_xrefs(base+idx)[:8]]}')
