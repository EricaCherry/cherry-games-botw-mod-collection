import urllib.request, struct, sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
sys.path.insert(0, r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\SavageWindRecomp\tools')
from nso import Nso

# 1. Check all uses of mGrabbedItems in uiPauseMenuDataMgr.cpp
url = 'https://raw.githubusercontent.com/zeldaret/botw/master/src/Game/UI/uiPauseMenuDataMgr.cpp'
lines = urllib.request.urlopen(url, timeout=10).read().decode('utf-8', 'replace').splitlines()
print('=== All mGrabbedItems occurrences in uiPauseMenuDataMgr.cpp ===')
for i, l in enumerate(lines, 1):
    if 'mGrabbedItems' in l:
        # find enclosing function
        fn = ''
        for j in range(i-1, max(0, i-60), -1):
            if 'PauseMenuDataMgr::' in lines[j]:
                fn = lines[j].strip()
                break
        print(f'  L{i:4d} ({fn[:55]}): {l.strip()}')

# Also print lines around L2055..2090 (likely ungrab / cancel!)
print('\n=== L2055..2095 ===')
for i in range(2054, 2095):
    print(f'{i+1:4d}: {lines[i]}')

# 2. Find grabbedItemStuff in v1.9.0 main (in PauseMenuDataMgr 0x7000d90000..0x7000da8000):
# Look for cmp w*, #7 followed by checking mValue > 1 (cmp w*, #1) and floating point 0.8 / -0.8 (0x3f4ccccd / 0xbf4ccccd)
nso = Nso(r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\extracted\exefs\main')
base = 0x7000000000
img = bytes(nso.image)
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)

# Find 0.8f (0x3f4ccccd) or 0x7000d9a87c / 0x7000d9a63c (which we saw openMaterialPopup call!)
print('\n=== Disasm 0x7000d9a600..0x7000d9a900 ===')
for addr in [0x7000d9a63c, 0x7000d9a87c]:
    print(f'--- Function @ {addr:#x} ---')
    off = addr - base
    for ins in md.disasm(img[off:off+0x70], addr):
        print(f'  {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}')
        if ins.mnemonic == 'ret': break

# Search for 0x3f4c / 0xcccd (mov w*, #0xcccd; movk w*, #0x3f4c, lsl #16) in PauseMenuDataMgr 0x7000d90000..0x7000da8000!
print('\n=== Searching for 0.8f (0x3f4ccccd) in PauseMenuDataMgr ===')
for off in range(0xd90000, 0xda8000, 4):
    w = struct.unpack_from('<I', img, off)[0]
    # mov wN, #0xcccd -> 0x529999a0 (mask 0xffffffe0)
    if (w & 0xffffffe0) == 0x529999a0:
        pc = base + off
        print(f'  0.8f hit at {pc:#x}:')
        for ins in md.disasm(img[off-0x60:off+0x30], pc - 0x60):
            print(f'    {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}')
