import os, struct, oead

romfs = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\extracted\romfs'

# 1. Inspect Item_Roast_01.Tex.sbfres BNTX textures
raw_tex = oead.yaz0.decompress(open(os.path.join(romfs, 'Model', 'Item_Roast_01.Tex.sbfres'), 'rb').read())
bntx_off = raw_tex.find(b'BNTX')
print(f'=== Item_Roast_01.Tex.sbfres (raw={len(raw_tex)}, bntx@{bntx_off:#x}) ===')
b = raw_tex[bntx_off:]
count = struct.unpack_from('<I', b, 0x24)[0]
info_ptrs_off = struct.unpack_from('<Q', b, 0x28)[0]
for i in range(count):
    brti = struct.unpack_from('<Q', b, info_ptrs_off + i * 8)[0]
    fmt = struct.unpack_from('<I', b, brti + 0x1c)[0]
    w, h = struct.unpack_from('<II', b, brti + 0x24)
    mips = struct.unpack_from('<I', b, brti + 0x18)[0]
    bh = 1 << struct.unpack_from('<I', b, brti + 0x34)[0]
    name_ptr = struct.unpack_from('<Q', b, brti + 0x60)[0]
    nlen = struct.unpack_from('<H', b, name_ptr)[0]
    tname = b[name_ptr+2:name_ptr+2+nlen].decode('ascii', 'replace')
    mip_arr_off = struct.unpack_from('<Q', b, brti + 0x70)[0]
    data_off = struct.unpack_from('<Q', b, mip_arr_off)[0]
    print(f'  [{i}] {tname:32s} {w:4d}x{h:<4d} fmt={fmt:#06x} mips={mips} bh={bh} data@{data_off:#x}')

# 2. Inspect Item_Roast_01.sbfres FMDL/FVTX/FSHP structure
raw_mdl = oead.yaz0.decompress(open(os.path.join(romfs, 'Model', 'Item_Roast_01.sbfres'), 'rb').read())
print(f'\n=== Item_Roast_01.sbfres (raw={len(raw_mdl)}) ===')
for magic in [b'FRES', b'FMDL', b'FSKL', b'FVTX', b'FSHP', b'FMAT', b'STR ', b'RLT ']:
    pos = []
    idx = 0
    while True:
        idx = raw_mdl.find(magic, idx)
        if idx < 0: break
        pos.append(hex(idx))
        idx += 4
    if pos:
        print(f'  {magic.decode():5s}: {pos}')

# Print BFRES header memory pool info
# Switch BFRES v9: +0x00 'FRES    ', +0x08 version(u32), +0x20 file_name_ptr, +0x28.. section arrays, +0x90 mem_pool_info_ptr? Let's check RLT & FVTX!
fvtx = raw_mdl.find(b'FVTX')
attr_arr, attr_dict, mem_pool, _, _, buf_size_ptr, buf_stride_ptr = struct.unpack_from('<7Q', raw_mdl, fvtx + 0x10)
vtx_base_off, attr_cnt, buf_cnt, sec_idx, vtx_cnt, skin_cnt = struct.unpack_from('<IBBHIH', raw_mdl, fvtx + 0x48)
bsizes = [struct.unpack_from('<I', raw_mdl, buf_size_ptr + i*0x10)[0] for i in range(buf_cnt)]
bstrides = [struct.unpack_from('<I', raw_mdl, buf_stride_ptr + i*0x10)[0] for i in range(buf_cnt)]
print(f'  FVTX@{fvtx:#x}: vtx_cnt={vtx_cnt}, attr_cnt={attr_cnt}, buf_cnt={buf_cnt}, skin_cnt={skin_cnt}, base_off={vtx_base_off:#x}')
print(f'  buf_sizes:   {bsizes}')
print(f'  buf_strides: {bstrides}')
for i in range(attr_cnt):
    ao = attr_arr + i * 0x10
    nptr = struct.unpack_from('<Q', raw_mdl, ao)[0]
    fmt, offset, bidx = struct.unpack_from('<IHB', raw_mdl, ao + 8)
    nlen = struct.unpack_from('<H', raw_mdl, nptr)[0]
    aname = raw_mdl[nptr+2:nptr+2+nlen].decode('ascii', 'replace')
    print(f'    attr[{i}]: {aname:8s} fmt={fmt:#06x} off={offset:2d} buf={bidx}')

fshp = raw_mdl.find(b'FSHP')
mesh_arr = struct.unpack_from('<Q', raw_mdl, fshp + 0x20)[0]
bound_arr = struct.unpack_from('<Q', raw_mdl, fshp + 0x40)[0]
cx, cy, cz, ex, ey, ez = struct.unpack_from('<6f', raw_mdl, bound_arr)
print(f'  FSHP@{fshp:#x}: mesh_arr={mesh_arr:#x} bbox center=({cx:.3f}, {cy:.3f}, {cz:.3f}) extent=({ex:.3f}, {ey:.3f}, {ez:.3f})')

# Also check FMAT texture sampler names in Item_Roast_01.sbfres
fmat = raw_mdl.find(b'FMAT')
print(f'  FMAT@{fmat:#x}:')
# Search strings in STR section
str_off = raw_mdl.find(b'_STR')
if str_off < 0: str_off = raw_mdl.find(b'STR ')
print('  STR section offset:', hex(str_off))
# Find all readable ASCII names around Item_Roast
import re
for m in re.finditer(rb'[A-Za-z0-9_]{6,40}', raw_mdl[str_off:] if str_off > 0 else raw_mdl):
    s = m.group(0).decode('ascii')
    if any(k in s for k in ['Roast', 'Item_', 'Mt_', 'Alb', 'Nrm', 'Spm', 'uking', 'Root']):
        print('   str:', s)
