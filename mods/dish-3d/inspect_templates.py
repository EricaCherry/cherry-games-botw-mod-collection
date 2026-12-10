import struct, oead

ROMFS = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\extracted\romfs'

# 1. Inspect Item_Roast_01.sbfres using exact switch.rs offsets
raw = oead.yaz0.decompress(open(f'{ROMFS}\\Model\\Item_Roast_01.sbfres', 'rb').read())
u16 = lambda o: struct.unpack_from('<H', raw, o)[0]
u32 = lambda o: struct.unpack_from('<I', raw, o)[0]
u64 = lambda o: struct.unpack_from('<Q', raw, o)[0]
f32 = lambda o: struct.unpack_from('<f', raw, o)[0]
rstr = lambda o: raw[o+2:o+2+u16(o)].decode('utf-8', 'replace') if o else ''

print('FRES name:', rstr(u64(0x20)), 'models:', u16(0xbc), 'ext:', u16(0xc8), 'ver:', raw[8:12].hex())
buf_info = u64(0x90)
gpu_base = u64(buf_info + 8)
gpu_size = u32(buf_info + 4)
print(f'buf_info={buf_info:#x} flags={u32(buf_info):#x} gpu_base={gpu_base:#x} gpu_size={gpu_size:#x}')

m = u64(0x28)
print('FMDL:', raw[m:m+4], rstr(u64(m+0x10)), 'vtx_cnt:', u16(m+0x68), 'shp_cnt:', u16(m+0x6a), 'mat_cnt:', u16(m+0x6c), 'tot_v:', u32(m+0x70))

v = u64(m+0x28)
attr_arr = u64(v+0x10)
sizes_arr = u64(v+0x38)
strides_arr = u64(v+0x40)
vtx_off = u32(v+0x50)
attr_cnt = raw[v+0x54]
buf_cnt = raw[v+0x55]
v_cnt = u32(v+0x58)
skin_cnt = raw[v+0x5c]
print(f'FVTX: vtx_off={vtx_off:#x} attr_cnt={attr_cnt} buf_cnt={buf_cnt} v_cnt={v_cnt} skin_cnt={skin_cnt}')
for i in range(attr_cnt):
    p = attr_arr + 0x10 * i
    print(f'  attr[{i}]: name={rstr(u64(p))} fmt={u32(p+8):#x} off={u16(p+0xc)} buf={u16(p+0xe)}')
for i in range(buf_cnt):
    print(f'  buf[{i}]: size={u32(sizes_arr+0x10*i)} stride={u32(strides_arr+0x10*i)}')

s = u64(m+0x30)
meshes = u64(s+0x20)
bb = u64(s+0x40)
rd = u64(s+0x48)
print(f'FSHP: name={rstr(u64(s+0x10))} flags={u32(s+0x58):#x} idx={u16(s+0x5c)} mat={u16(s+0x5e)} bone={u16(s+0x60)} vb={u16(s+0x62)} skin_bones={u16(s+0x64)} vskin={raw[s+0x66]} mesh_cnt={raw[s+0x67]}')
print('  bbox:', [round(f32(bb+4*k), 4) for k in range(6)], 'rad:', round(f32(rd), 4))
for k in range(raw[s+0x67]):
    p = meshes + 0x38 * k
    sub = u64(p)
    sz = u64(p+0x18)
    print(f'  mesh[{k}]: idx_off={u32(p+0x20):#x} prim={u32(p+0x24)} fmt={u32(p+0x28)} cnt={u32(p+0x2c)} first_v={u32(p+0x30)} sub_cnt={u16(p+0x34)} byte_sz={u32(sz)} sub0=({u32(sub)},{u32(sub+4)})')

mt = u64(m+0x40)
print(f'FMAT: name={rstr(u64(mt+0x10))} flags={u32(mt+0xa0):#x} ri={u16(mt+0xa6)} ns={raw[mt+0xa8]} nt={raw[mt+0xa9]} np={u16(mt+0xaa)}')
tn = u64(mt+0x38)
for i in range(raw[mt+0xa9]):
    print(f'  tex[{i}]: {rstr(u64(tn+8*i))}')

# 2. Inspect ActorInfo.product.sbyml for Item_Cook_A_01 vs Item_Roast_01
ai_raw = oead.yaz0.decompress(open(f'{ROMFS}\\Actor\\ActorInfo.product.sbyml', 'rb').read())
ai = oead.byml.from_binary(ai_raw)
for name in ['Item_Cook_A_01', 'Item_Roast_01']:
    for a in ai['Actors']:
        if a['name'] == name:
            print(f'\nActorInfo[{name}]:')
            for k, v in a.items():
                print(f'  {k}: {v}')
            break

# 3. Inspect Item_Roast_01.sbactorpack and Item_Cook_A_01.sbactorpack file lists
for name in ['Item_Roast_01', 'Item_Cook_A_01']:
    sarc_raw = oead.yaz0.decompress(open(f'{ROMFS}\\Actor\\Pack\\{name}.sbactorpack', 'rb').read())
    sarc = oead.Sarc(sarc_raw)
    print(f'\nPack {name}:')
    for f in sarc.get_files():
        print(f'  {f.name} ({len(f.data)} bytes)')
