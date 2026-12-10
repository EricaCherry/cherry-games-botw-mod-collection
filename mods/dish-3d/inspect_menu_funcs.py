import struct, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
sys.path.insert(0, r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\SavageWindRecomp\tools')
from nso import Nso

nso = Nso(r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\extracted\exefs\main')
base = 0x7000000000
img = bytes(nso.image)
text_off, text_size = nso.text
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)

# Find function prologues before 0x7000e59c80, 0x7000e5a098, 0x7000e5a340, 0x7000e5a730
def find_func_start(addr):
    off = addr - base
    while off > text_off:
        w = struct.unpack_from('<I', img, off)[0]
        if w == 0xd65f03c0: # ret
            return base + off + 4
        off -= 4
    return 0

def find_bl_or_vtable(target):
    refs = []
    for off in range(text_off, text_off + text_size, 4):
        w = struct.unpack_from('<I', img, off)[0]
        if (w & 0xfc000000) == 0x94000000:
            imm = w & 0x03ffffff
            if imm & (1 << 25): imm -= (1 << 26)
            if base + off + imm * 4 == target:
                refs.append(('BL', base + off))
    # Also search rodata/data for 64-bit pointer to target - base (file reloc) or vtable
    raw_pat = struct.pack('<Q', target - base)
    idx = img.find(raw_pat)
    while idx >= 0:
        refs.append(('PTR', base + idx))
        idx = img.find(raw_pat, idx + 8)
    return refs

for lbl, addr in [('EatHoldCancel', 0x7000e59c80), ('Func2_a098', 0x7000e5a098), ('EatRecipeCancel', 0x7000e5a340), ('Func4_a730', 0x7000e5a730)]:
    fs = find_func_start(addr)
    refs = find_bl_or_vtable(fs)
    print(f'{lbl:18s}: start={fs:#x}, refs={[(t, hex(a)) for t,a in refs[:6]]}')

# Also inspect where PauseMenu opens SystemWindow_00 for Food vs Material (search for 0xe59... or 0x5c/0x5e or ScreenSystemWindow)
# Disassemble the prologue of EatHoldCancel and EatRecipeCancel and check their jump/call table in PauseMenu!
print('\n=== Disasm EatHoldCancel prologue -> 0x7000e59ca0 ===')
fs1 = find_func_start(0x7000e59c80)
for ins in md.disasm(img[fs1-base:0xe59ca0], fs1):
    print(f'  {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}')

print('\n=== Disasm EatRecipeCancel prologue -> 0x7000e5a360 ===')
fs3 = find_func_start(0x7000e5a340)
for ins in md.disasm(img[fs3-base:0xe5a360], fs3):
    print(f'  {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}')
