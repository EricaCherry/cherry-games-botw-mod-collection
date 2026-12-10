import sys, struct
sys.path.insert(0, r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\SavageWindRecomp\tools')
from nso import Nso
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

nso = Nso(r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\extracted\exefs\main')
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
BASE = 0x7000000000
img = nso.image

def dis(va, count=10):
    off = va - BASE
    for insn in md.disasm(bytes(img[off:off+4*count]), va):
        raw = struct.unpack_from('<I', img, insn.address - BASE)[0]
        print(f'  {insn.address:#012x}: {raw:08x}  {insn.mnemonic} {insn.op_str}')

# 1. Check CookResult in ActorFactory (search rodata for b'\x00CookResult\x00' and pointers in data/rodata)
ro_off, ro_sz = nso.rodata
ro = bytes(img[ro_off:ro_off+ro_sz])
pos = 0
cook_offs = []
while True:
    i = ro.find(b'\x00CookResult\x00', pos)
    if i == -1: break
    off = ro_off + i + 1
    cook_offs.append(off)
    print(f'rodata CookResult @ {BASE+off:#x}: {ro[max(0,i-10):i+24]!r}')
    pos = i + 1

for off in cook_offs:
    pat = struct.pack('<Q', off)
    p = ro_off
    while True:
        idx = img.find(pat, p)
        if idx == -1: break
        nxt = struct.unpack_from('<Q', img, idx + 8)[0]
        prv = struct.unpack_from('<Q', img, idx - 8)[0]
        print(f'  ref @ {BASE+idx:#x}: prev={prv:#x}, next={nxt:#x}')
        if nso.text[0] <= nxt < nso.text[0] + nso.text[1]:
            print('    CreateFn (next):')
            dis(BASE + nxt, 16)
        p = idx + 8

# Also find Item's ActorFactory entry nearby!
item_off = ro_off + ro.find(b'\x00Item\x00') + 1
print(f'\nSearching Item ({BASE+item_off:#x}) in ActorFactory table:')
pat = struct.pack('<Q', item_off)
p = ro_off
while True:
    idx = img.find(pat, p)
    if idx == -1: break
    nxt = struct.unpack_from('<Q', img, idx + 8)[0]
    if nso.text[0] <= nxt < nso.text[0] + nso.text[1]:
        print(f'  Item factory @ {BASE+idx:#x} -> CreateFn {BASE+nxt:#x}:')
        dis(BASE + nxt, 16)
    p = idx + 8

# 2. Check our 4 Hold Cooked Dishes sites + openMaterialPopup + getItemCount!
print('\n=== Site 1: hold_dish_popup around 0x7000e57c9c ===')
dis(0x7000e57c8c, 12)
print('\n=== Site 2 & 3: hold_dish_grab around 0x7000d9f174 ===')
dis(0x7000d9f160, 16)
print('\n=== Site 4: hold_dish_ungrab around 0x7000d9a8ec ===')
dis(0x7000d9a8dc, 16)
print('\n=== openMaterialPopup around 0x7000e59be8 ===')
dis(0x7000e59be8, 16)
print('\n=== getItemCount 0x7000d939cc ===')
dis(0x7000d939cc, 32)
