import struct, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
sys.path.insert(0, r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\SavageWindRecomp\tools')
from nso import Nso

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

# Find xrefs to '0025', '0032', '0034', '0040', 'SystemWindow_00'
for s in [b'SystemWindow_00\x00', b'0025\x00', b'0032\x00', b'0034\x00', b'0040\x00']:
    idx = 0
    while True:
        idx = img.find(s, idx)
        if idx < 0: break
        # Ensure it's a null-terminated exact string (preceding byte is 0)
        if idx > 0 and img[idx-1] == 0:
            refs = find_xrefs(base + idx)
            if refs:
                print(f'Xrefs to {s!r} @ {base+idx:#x}: {[hex(r) for r in refs]}')
        idx += 1
