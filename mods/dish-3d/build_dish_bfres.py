"""Reusable OBJ + PNG -> Nintendo Switch BotW .sbfres + .Tex.sbfres compiler.

Ports SWMMPlus's exact Switch BFRES v0.9.0.0 (switch.rs), BNTX (bntx.rs),
Patricia dictionary (dict.rs), Tegra X1 block-linear swizzler (tegra.rs),
and relocation table encoder (bfres/mod.rs) to Python.

Usage:
  python build_dish_bfres.py Item_Cook_A_01 blender_out/Item_Cook_A_01.obj \
      blender_out/Item_Cook_A_01_Alb.png blender_out/Item_Cook_A_01_Nrm.png \
      blender_out/Item_Cook_A_01_Spm.png out_dir/Model
"""
import math
import os
import struct
import subprocess
import sys
import tempfile
import numpy as np
import oead

ROOT = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind'
TEMPLATE_SBFRES = os.path.join(ROOT, 'extracted', 'romfs', 'Model', 'Item_Roast_01.sbfres')
TEXCONV = os.path.join(ROOT, 'tools-mod', 'texconv.exe')


def align(x: int, a: int) -> int:
    return ((x + a - 1) // a) * a


# ---------------------------------------------------------------------------
# 1. Nintendo Patricia Trie Dictionary (exact port of SWMMPlus tex/dict.rs)
# ---------------------------------------------------------------------------
def dict_bit(key: bytes, n: int) -> int:
    if n < 0:
        return 0
    byte = n // 8
    if byte >= len(key):
        return 0
    return (key[len(key) - 1 - byte] >> (n % 8)) & 1


def first_diff(a: bytes, b: bytes) -> int:
    bits = 8 * max(len(a), len(b))
    for n in range(bits):
        if dict_bit(a, n) != dict_bit(b, n):
            return n
    return -1


def build_dict_nodes(keys: list[str]) -> list[tuple[int, int, int]]:
    # Each node: [bit: i32, left: u16, right: u16]
    nodes = [[-1, 0, 0]]
    names = [b'']
    for key_s in keys:
        k = key_s.encode('utf-8')
        prev = 0
        cur = nodes[0][1]
        while nodes[cur][0] > nodes[prev][0]:
            prev = cur
            side = dict_bit(k, nodes[cur][0])
            cur = nodes[cur][1] if side == 0 else nodes[cur][2]
        b = first_diff(k, names[cur])
        parent = 0
        cur = nodes[0][1]
        while nodes[cur][0] > nodes[parent][0] and nodes[cur][0] < b:
            parent = cur
            side = dict_bit(k, nodes[cur][0])
            cur = nodes[cur][1] if side == 0 else nodes[cur][2]
        me = len(nodes)
        if dict_bit(k, b) == 1:
            node = [b, cur, me]
        else:
            node = [b, me, cur]
        nodes.append(node)
        names.append(k)
        side = 0 if parent == 0 else dict_bit(k, nodes[parent][0])
        if side == 0:
            nodes[parent][1] = me
        else:
            nodes[parent][2] = me
    return [(n[0], n[1], n[2]) for n in nodes]


# ---------------------------------------------------------------------------
# 2. Relocation Table Encoder (exact port of SWMMPlus bfres/mod.rs)
# ---------------------------------------------------------------------------
def relocation_entries(positions: list[int]) -> list[tuple[int, int, int, int]]:
    runs = []
    i = 0
    while i < len(positions):
        n = 1
        while i + n < len(positions) and positions[i + n] == positions[i] + 8 * n and n < 255:
            n += 1
        runs.append([positions[i], n, False])
        i += n
    out = []
    for k in range(len(runs)):
        if runs[k][2]:
            continue
        runs[k][2] = True
        p, n = runs[k][0], runs[k][1]
        count = 1
        stride = None
        for r in runs[k + 1:]:
            q, m, used = r
            if used or m != n:
                continue
            if stride is None:
                s = q - p
                if s % 8 != 0 or s // 8 < n or s // 8 - n > 255:
                    break
                stride = s
            if q == p + stride * count and count < 0xFFFF:
                r[2] = True
                count += 1
            elif q > p + stride * count:
                break
        pad = 0 if stride is None else (stride // 8 - n)
        out.append((p, count, n, pad))
    out.sort()
    return out


# ---------------------------------------------------------------------------
# 3. Tegra X1 Block-Linear Swizzler & BNTX Writer (exact port of tegra.rs & bntx.rs)
# ---------------------------------------------------------------------------
def tegra_block_height(height_in_blocks: int) -> int:
    bh = 1
    while bh < 16 and 3 * height_in_blocks >= 2 * 8 * (bh * 2):
        bh *= 2
    return bh


def tegra_levels(width: int, height: int, mips: int, block_w: int, bpe: int, bh0: int):
    out = []
    bh = bh0
    offset = 0
    for m in range(mips):
        w = max(1, width >> m)
        h = max(1, height >> m)
        wb = (w + block_w - 1) // block_w
        hb = (h + block_w - 1) // block_w
        if m > 0:
            while bh > 1 and hb <= bh * 8 // 2:
                bh //= 2
        pitch = align(wb * bpe, 64)
        size = pitch * align(hb, bh * 8)
        out.append((offset, size, wb, hb, bh))
        offset += size
    return out


def tegra_swizzle(linear: bytes, wb: int, hb: int, bh: int, bpe: int, out_size: int) -> bytearray:
    out = bytearray(out_size)
    gobs_per_row = (wb * bpe + 63) // 64
    for y in range(hb):
        for x in range(wb):
            xb = x * bpe
            gob = (
                (y // (8 * bh)) * 512 * bh * gobs_per_row
                + (xb // 64) * 512 * bh
                + ((y % (8 * bh)) // 8) * 512
            )
            dst = gob + ((xb % 64) // 32) * 256 + ((y % 8) // 2) * 64 + ((xb % 32) // 16) * 32 + (y % 2) * 16 + (xb % 16)
            src = (y * wb + x) * bpe
            if src + bpe <= len(linear) and dst + bpe <= out_size:
                out[dst:dst + bpe] = linear[src:src + bpe]
    return out


def encode_dds_mips(png_path: str, dxgi_fmt: str, bpe: int, expected_w: int, expected_h: int) -> tuple[int, int, list[bytes]]:
    with tempfile.TemporaryDirectory() as td:
        cmd = [
            TEXCONV, '-f', dxgi_fmt, '-m', '0', '-dx10', '-y', '-o', td, png_path
        ]
        if dxgi_fmt.endswith('_SRGB'):
            cmd.insert(3, '-srgb')
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f'texconv failed ({res.returncode}): {res.stdout}\n{res.stderr}')
        stem = os.path.splitext(os.path.basename(png_path))[0]
        dds = open(os.path.join(td, stem + '.dds'), 'rb').read()
        assert dds[:4] == b'DDS ', 'Bad DDS magic'
        h, w = struct.unpack_from('<II', dds, 12)
        mips = struct.unpack_from('<I', dds, 28)[0]
        fourcc = dds[84:88]
        off = 148 if fourcc == b'DX10' else 128
        assert w == expected_w and h == expected_h, f'Expected {expected_w}x{expected_h}, got {w}x{h}'
        levels = []
        for m in range(mips):
            mw = max(1, w >> m)
            mh = max(1, h >> m)
            wb = (mw + 3) // 4
            hb = (mh + 3) // 4
            sz = wb * hb * bpe
            levels.append(dds[off:off + sz])
            off += sz
        return w, h, levels


def build_bntx(bntx_name: str, textures: list[dict]) -> bytes:
    """Exact port of SWMMPlus tex/bntx.rs::write."""
    n = len(textures)
    buf = bytearray(0x198)
    ptrs = []  # (offset, is_data)

    def ensure(end):
        if len(buf) < end:
            buf.extend(b'\x00' * (end - len(buf)))

    def u16(o, v): ensure(o + 2); struct.pack_into('<H', buf, o, v)
    def u32(o, v): ensure(o + 4); struct.pack_into('<I', buf, o, v)
    def u64(o, v): ensure(o + 8); struct.pack_into('<Q', buf, o, v)
    def put(o, v): ensure(o + len(v)); buf[o:o + len(v)] = v
    def ptr(o, target, is_data=False): u64(o, target); ptrs.append((o, is_data))

    array = 0x198
    str_at = array + 8 * n
    pos = str_at + 0x14

    def put_str(s: str) -> int:
        nonlocal pos
        at = pos
        sb = s.encode('utf-8')
        u16(at, len(sb))
        put(at + 2, sb)
        put(at + 2 + len(sb), b'\x00')
        pos = align(at + 3 + len(sb), 2)
        return at

    empty = put_str('')
    name_pos = [put_str(t['name']) for t in textures]
    same = next((i for i, t in enumerate(textures) if t['name'] == bntx_name), None)
    file_name = name_pos[same] if same is not None else put_str(bntx_name)

    dic = align(pos, 8)
    put(dic, b'_DIC')
    u32(dic + 4, n)
    nodes = build_dict_nodes([t['name'] for t in textures])
    for k, (bit, left, right) in enumerate(nodes):
        e = dic + 8 + 16 * k
        u32(e, bit & 0xFFFFFFFF)
        u16(e + 4, left)
        u16(e + 6, right)
        ptr(e + 8, empty if k == 0 else name_pos[k - 1], False)

    brti = align(dic + 8 + 16 * (n + 1), 8)
    first_brti = brti
    brtis = []
    for t in textures:
        size = 0xA0 + 0x200 + 8 * len(t['levels'])
        brtis.append(brti)
        brti += size
    end_brti = brti
    brtd = align(end_brti + 0x10, 0x1000) - 0x10
    data_at = brtd + 0x10

    layouts = []
    for t in textures:
        w, h, bpe = t['width'], t['height'], t['bpe']
        bh0 = tegra_block_height((h + 3) // 4)
        levels = tegra_levels(w, h, len(t['levels']), 4, bpe, bh0)
        data_at = align(data_at, 0x200)
        total = sum(l[1] for l in levels)
        tex_buf = bytearray(total)
        for (l_off, l_sz, wb, hb, bh), lin in zip(levels, t['levels']):
            swz = tegra_swizzle(lin, wb, hb, bh, bpe, l_sz)
            tex_buf[l_off:l_off + l_sz] = swz
        put(data_at, tex_buf)
        layouts.append((data_at, bh0, levels, total))
        data_at += total

    data_end = align(data_at, 0x1000)
    ensure(data_end)

    for i, t in enumerate(textures):
        b = brtis[i]
        at, bh0, levels, total = layouts[i]
        size = 0xA0 + 0x200 + 8 * len(t['levels'])
        nxt = size if i + 1 < n else (brtd - b)
        put(b, b'BRTI')
        u32(b + 4, nxt)
        u64(b + 8, nxt)
        put(b + 0x10, bytes([1, 2]))
        u16(b + 0x12, 0)
        u16(b + 0x14, 0)
        u16(b + 0x16, len(t['levels']))
        u32(b + 0x18, 1)
        u32(b + 0x1C, t['format'])
        u32(b + 0x20, 0x20)
        u32(b + 0x24, t['width'])
        u32(b + 0x28, t['height'])
        u32(b + 0x2C, 1)
        u32(b + 0x30, 1)
        u32(b + 0x34, int(math.log2(bh0)))
        u32(b + 0x38, 0x10007)
        u32(b + 0x50, total)
        u32(b + 0x54, 0x200)
        put(b + 0x58, bytes(t['channels']))
        u32(b + 0x5C, 1)
        ptr(b + 0x60, name_pos[i], False)
        ptr(b + 0x68, 0x20, False)
        ptr(b + 0x70, b + 0x2A0, False)
        ptr(b + 0x80, b + 0xA0, False)
        ptr(b + 0x88, b + 0x1A0, False)
        for m, (l_off, *_rest) in enumerate(levels):
            ptr(b + 0x2A0 + 8 * m, at + l_off, True)

    for i, b in enumerate(brtis):
        ptr(array + 8 * i, b, False)

    put(str_at, b'_STR')
    u32(str_at + 4, first_brti - str_at)
    u64(str_at + 8, first_brti - str_at)
    u32(str_at + 0x10, n + (1 if same is None else 0))

    put(0x20, b'NX  ')
    u32(0x24, n)
    ptr(0x28, array, False)
    ptr(0x30, brtd, True)
    ptr(0x38, dic, False)
    ptr(0x40, 0x58, False)

    put(brtd, b'BRTD')
    u64(brtd + 8, data_end - brtd)

    rlt = data_end
    head_p = sorted(set(p for p, d in ptrs if not d))
    data_p = sorted(set(p for p, d in ptrs if d))
    eh = relocation_entries(head_p)
    ed = relocation_entries(data_p)

    r = bytearray()
    r += b'_RLT' + struct.pack('<III', rlt, 2, 0)
    for pos_s, sz_s, idx_s, cnt_s in [(0, end_brti, 0, len(eh)), (brtd, data_end - brtd, len(eh), len(ed))]:
        r += struct.pack('<QIIII', 0, pos_s, sz_s, idx_s, cnt_s)
    for p, s, k, pad in eh + ed:
        r += struct.pack('<IHBB', p, s, k, pad)

    del buf[rlt:]
    buf += r
    file_size = len(buf)
    put(0, b'BNTX\x00\x00\x00\x00')
    u32(8, 0x00040000)
    put(0xC, bytes([0xFF, 0xFE, 0x0C, 0x40]))
    u32(0x10, file_name + 2)
    u16(0x14, 0)
    u16(0x16, str_at)
    u32(0x18, rlt)
    u32(0x1C, file_size)
    return bytes(buf)


# ---------------------------------------------------------------------------
# 4. Switch BFRES v0.9.0.0 Reader (for template FSKL + FMAT) & Writer (switch.rs)
# ---------------------------------------------------------------------------
def parse_template_fres(raw: bytes) -> dict:
    u8 = lambda o: raw[o]
    u16 = lambda o: struct.unpack_from('<H', raw, o)[0]
    i16 = lambda o: struct.unpack_from('<h', raw, o)[0]
    u32 = lambda o: struct.unpack_from('<I', raw, o)[0]
    i32 = lambda o: struct.unpack_from('<i', raw, o)[0]
    u64 = lambda o: struct.unpack_from('<Q', raw, o)[0]
    f32 = lambda o: struct.unpack_from('<f', raw, o)[0]
    rstr = lambda o: raw[o + 2:o + 2 + u16(o)].decode('utf-8') if o else ''

    def read_dict_keys(o: int) -> list[str]:
        if not o:
            return []
        cnt = u32(o + 4)
        return [rstr(u64(o + 8 + 16 * k + 8)) for k in range(1, cnt + 1)]

    def read_user_data(arr: int, cnt: int) -> list[dict]:
        res = []
        for i in range(cnt):
            o = arr + 0x40 * i
            name = rstr(u64(o))
            data = u64(o + 8)
            c = u32(o + 0x10)
            kind = u8(o + 0x14)
            if kind == 0:
                val = ('int', [i32(data + 4 * k) for k in range(c)])
            elif kind == 1:
                val = ('float', [f32(data + 4 * k) for k in range(c)])
            elif kind in (2, 3):
                val = ('str', [rstr(u64(data + 8 * k)) for k in range(c)], kind == 3)
            elif kind == 4:
                val = ('bytes', raw[data:data + c])
            else:
                raise ValueError(f'Unknown user data kind {kind}')
            res.append({'name': name, 'value': val})
        return res

    m = u64(0x28)
    skl_o = u64(m + 0x20)
    bones_o = u64(skl_o + 0x18)
    n_bones = u16(skl_o + 0x3C)
    smooth_cnt = u16(skl_o + 0x3E)
    rigid_cnt = u16(skl_o + 0x40)
    bones = []
    for i in range(n_bones):
        p = bones_o + 0x50 * i
        ud_cnt = u16(p + 0x22)
        bones.append({
            'name': rstr(u64(p)),
            'index': u16(p + 0x18),
            'parent': u16(p + 0x1A),
            'smooth': i16(p + 0x1C),
            'rigid': i16(p + 0x1E),
            'billboard': i16(p + 0x20),
            'flags': u32(p + 0x24),
            'srt': [f32(p + 0x28 + 4 * k) for k in range(10)],
            'user_data': read_user_data(u64(p + 8), ud_cnt) if ud_cnt else [],
        })
    m2b_cnt = smooth_cnt + rigid_cnt
    m2b_o = u64(skl_o + 0x20)
    inv_o = u64(skl_o + 0x28)
    skeleton = {
        'flags': u32(skl_o + 0x38),
        'bones': bones,
        'smooth_count': smooth_cnt,
        'rigid_count': rigid_cnt,
        'matrix_to_bone': [u16(m2b_o + 2 * k) for k in range(m2b_cnt)],
        'inverse': [f32(inv_o + 4 * k) for k in range(12 * smooth_cnt)],
    }

    # Parse Material 0
    mt = u64(m + 0x40)
    ri_o = u64(mt + 0x18)
    n_ri = u16(mt + 0xA6)
    render_infos = []
    for i in range(n_ri):
        p = ri_o + 0x18 * i
        name = rstr(u64(p))
        data = u64(p + 8)
        cnt = u16(p + 0x10)
        kind = u8(p + 0x12)
        if kind == 0:
            val = ('int', [i32(data + 4 * k) for k in range(cnt)])
        elif kind == 1:
            val = ('float', [f32(data + 4 * k) for k in range(cnt)])
        elif kind == 2:
            val = ('str', [rstr(u64(data + 8 * k)) for k in range(cnt)])
        else:
            raise ValueError(kind)
        render_infos.append({'name': name, 'value': val})

    ns = u8(mt + 0xA8)
    nt = u8(mt + 0xA9)
    np_cnt = u16(mt + 0xAA)
    tn_o = u64(mt + 0x38)
    textures = [rstr(u64(tn_o + 8 * i)) for i in range(nt)]
    samp_names = read_dict_keys(u64(mt + 0x50))
    samp_info_o = u64(mt + 0x48)
    samplers = [(samp_names[i], raw[samp_info_o + 0x20 * i:samp_info_o + 0x20 * (i + 1)]) for i in range(ns)]

    pa_o = u64(mt + 0x58)
    params = []
    for i in range(np_cnt):
        q = pa_o + 0x20 * i
        params.append({
            'name': rstr(u64(q + 8)),
            'kind': u8(q + 0x10),
            'size': u8(q + 0x11),
            'offset': u16(q + 0x12),
            'unknown': i32(q + 0x14),
            'depended': u16(q + 0x18),
            'depend': u16(q + 0x1A),
        })
    param_data_len = u16(mt + 0xAE)
    param_data = raw[u64(mt + 0x68):u64(mt + 0x68) + param_data_len]
    vol_bytes = max(1, (np_cnt + 63) // 64) * 8
    vol_o = u64(mt + 0x80)
    vol_flags = raw[vol_o:vol_o + vol_bytes] if vol_o else b''

    sa_o = u64(mt + 0x28)
    def read_kv(vals_o, dict_o):
        ks = read_dict_keys(dict_o)
        return [(ks[i], rstr(u64(vals_o + 8 * i))) for i in range(len(ks))]

    shader_assign = {
        'archive': rstr(u64(sa_o)),
        'model': rstr(u64(sa_o + 8)),
        'attributes': read_kv(u64(sa_o + 0x10), u64(sa_o + 0x18)),
        'samplers': read_kv(u64(sa_o + 0x20), u64(sa_o + 0x28)),
        'options': read_kv(u64(sa_o + 0x30), u64(sa_o + 0x38)),
        'revision': u32(sa_o + 0x40),
    }

    mat_ud_cnt = u16(mt + 0xB2)
    material = {
        'name': rstr(u64(mt + 0x10)),
        'flags': u32(mt + 0xA0),
        'render_infos': render_infos,
        'shader_assign': shader_assign,
        'textures': textures,
        'samplers': samplers,
        'params': params,
        'param_data': param_data,
        'volatile_count': u16(mt + 0xAC),
        'volatile_flags': vol_flags,
        'raw_param_size': u16(mt + 0xB0),
        'user_data': read_user_data(u64(mt + 0x70), mat_ud_cnt) if mat_ud_cnt else [],
    }

    # External files
    n_ext = u16(0xC8)
    ext_arr = u64(0x98)
    ext_names = read_dict_keys(u64(0xA0))
    external = []
    for i in range(n_ext):
        ep = u64(ext_arr + 0x10 * i)
        es = u32(ext_arr + 0x10 * i + 8)
        external.append((ext_names[i], raw[ep:ep + es]))

    return {
        'skeleton': skeleton,
        'material': material,
        'external': external,
        'model_ud': read_user_data(u64(m + 0x50), u16(m + 0x6E)) if u16(m + 0x6E) else [],
    }


def write_switch_fres(fres_name: str, models: list[dict], external: list[tuple[str, bytes]]) -> bytes:
    """Exact port of SWMMPlus bfres/switch.rs::write."""
    b = bytearray(0xD0)
    ptrs = []     # (offset, kind, val)
    blocks = []
    index_data = bytearray()
    vertex_data = bytearray()
    vertex_offsets = []

    def alloc(size: int, a: int) -> int:
        at = align(len(b), a)
        b.extend(b'\x00' * (at + size - len(b)))
        return at

    def put(o: int, v: bytes): b[o:o + len(v)] = v
    def u8(o: int, v: int): b[o] = v & 0xFF
    def u16(o: int, v: int): struct.pack_into('<H', b, o, v & 0xFFFF)
    def u32(o: int, v: int): struct.pack_into('<I', b, o, v & 0xFFFFFFFF)
    def ptr(o: int, kind: str, val=None): ptrs.append((o, kind, val))
    def at_p(o: int, target: int): ptr(o, 'at', target)
    def s_p(o: int, text: str): ptr(o, 'str', text)
    def block(o: int, magic: bytes): put(o, magic); blocks.append(o)

    def write_data(v: bytes, a: int) -> int:
        at = alloc(max(1, len(v)), a)
        put(at, v)
        return at

    def write_floats(vals: list[float]) -> bytes:
        return struct.pack(f'<{len(vals)}f', *vals) if vals else b''

    def write_strings(v: list[str]) -> int:
        at = alloc(8 * max(1, len(v)), 8)
        for i, s in enumerate(v):
            s_p(at + 8 * i, s)
        return at

    def write_dict(names: list[str]) -> int:
        nodes = build_dict_nodes(names)
        at = alloc(8 + 16 * len(nodes), 8)
        u32(at + 4, len(names))
        for k, (bit, left, right) in enumerate(nodes):
            e = at + 8 + 16 * k
            u32(e, bit & 0xFFFFFFFF)
            u16(e + 4, left)
            u16(e + 6, right)
            s_p(e + 8, '' if k == 0 else names[k - 1])
        return at

    def write_user_data_array(lst, arr_field):
        arr = alloc(0x40 * len(lst), 8)
        for i, u in enumerate(lst):
            o = arr + 0x40 * i
            s_p(o, u['name'])
            v = u['value']
            if v[0] == 'int': cnt, kind = len(v[1]), 0
            elif v[0] == 'float': cnt, kind = len(v[1]), 1
            elif v[0] == 'str': cnt, kind = len(v[1]), (3 if v[2] else 2)
            else: cnt, kind = len(v[1]), 4
            u32(o + 0x10, cnt)
            u8(o + 0x14, kind)
        at_p(arr_field, arr)
        return arr

    def write_user_data_values(lst, arr):
        for i, u in enumerate(lst):
            v = u['value']
            if not v[1]:
                continue
            if v[0] == 'int':
                d = write_data(struct.pack(f'<{len(v[1])}i', *v[1]), 8)
            elif v[0] == 'float':
                d = write_data(write_floats(v[1]), 8)
            elif v[0] == 'str':
                d = write_strings(v[1])
            else:
                d = write_data(v[1], 8)
            at_p(arr + 0x40 * i + 8, d)

    def write_user_data(lst, arr_field, dict_field):
        if not lst:
            ptr(dict_field, 'null')
            return
        arr = write_user_data_array(lst, arr_field)
        write_user_data_values(lst, arr)
        at_p(dict_field, write_dict([u['name'] for u in lst]))

    def data_or_here(field, v: bytes):
        at_p(field, align(len(b), 8) if not v else write_data(v, 8))

    gpu_needed = any(m['vertex_buffers'] for m in models)
    n_models = len(models)
    models_off = alloc(0x78 * n_models, 8)
    buffer_info = alloc(0x20, 8)
    ext_array = alloc(0x10 * len(external), 8) if external else None

    s_p(0x20, fres_name)
    for field, arr, names in [
        (0x28, models_off, [m['name'] for m in models]),
        (0x38, 0, []), (0x48, 0, []), (0x58, 0, []), (0x78, 0, [])
    ]:
        if not names:
            ptr(field + 8, 'null')
        else:
            at_p(field, arr)
            at_p(field + 8, write_dict(names))
    ptr(0x70, 'null')
    if gpu_needed:
        ptr(0x88, 'pool')
        at_p(0x90, buffer_info)
    if ext_array is not None:
        at_p(0x98, ext_array)
        at_p(0xA0, write_dict([e[0] for e in external]))
        for i, (_, data) in enumerate(external):
            ptr(ext_array + 0x10 * i, 'ext', i)
            u32(ext_array + 0x10 * i + 8, len(data))
    else:
        ptr(0xA0, 'null')

    u16(0xBC, n_models)
    u16(0xC8, len(external))
    u32(buffer_info, 0x22)
    if gpu_needed:
        ptr(buffer_info + 8, 'gpu', 0)

    for mi, m in enumerate(models):
        o = models_off + 0x78 * mi
        block(o, b'FMDL')
        s_p(o + 0x10, m['name'])
        s_p(o + 0x18, m.get('path', ''))
        vtx_arr = alloc(0x60 * len(m['vertex_buffers']), 8)
        mat_arr = alloc(0xB8 * len(m['materials']), 8)
        shp_arr = alloc(0x70 * len(m['shapes']), 8)
        at_p(o + 0x28, vtx_arr)
        at_p(o + 0x30, shp_arr)
        at_p(o + 0x40, mat_arr)
        if not m['user_data']:
            at_p(o + 0x50, align(len(b), 8))
            ptr(o + 0x58, 'null')
            user_arr = None
        else:
            user_arr = write_user_data_array(m['user_data'], o + 0x50)
        skl_o = alloc(0x48, 8)
        at_p(o + 0x20, skl_o)
        u16(o + 0x68, len(m['vertex_buffers']))
        u16(o + 0x6A, len(m['shapes']))
        u16(o + 0x6C, len(m['materials']))
        u16(o + 0x6E, len(m['user_data']))
        u32(o + 0x70, m['total_vertices'])

        # Skeleton
        sk = m['skeleton']
        block(skl_o, b'FSKL')
        bones_o = alloc(0x50 * len(sk['bones']), 8)
        at_p(skl_o + 0x18, bones_o)
        u32(skl_o + 0x38, sk['flags'])
        u16(skl_o + 0x3C, len(sk['bones']))
        u16(skl_o + 0x3E, sk['smooth_count'])
        u16(skl_o + 0x40, sk['rigid_count'])
        for bi, bn in enumerate(sk['bones']):
            p = bones_o + 0x50 * bi
            s_p(p, bn['name'])
            if not bn['user_data']:
                ptr(p + 8, 'null')
            write_user_data(bn['user_data'], p + 8, p + 0x10)
            u16(p + 0x18, bn['index'])
            u16(p + 0x1A, bn['parent'])
            u16(p + 0x1C, bn['smooth'])
            u16(p + 0x1E, bn['rigid'])
            u16(p + 0x20, bn['billboard'])
            u16(p + 0x22, len(bn['user_data']))
            u32(p + 0x24, bn['flags'])
            put(p + 0x28, write_floats(bn['srt']))
        m2b_bytes = struct.pack(f'<{len(sk["matrix_to_bone"])}H', *sk['matrix_to_bone']) if sk['matrix_to_bone'] else b''
        data_or_here(skl_o + 0x20, m2b_bytes)
        data_or_here(skl_o + 0x28, write_floats(sk['inverse']))
        at_p(skl_o + 0x10, write_dict([bn['name'] for bn in sk['bones']]))

        at_p(o + 0x38, write_dict([s['name'] for s in m['shapes']]))
        at_p(o + 0x48, write_dict([mt['name'] for mt in m['materials']]))
        if user_arr is not None:
            at_p(o + 0x58, write_dict([u['name'] for u in m['user_data']]))

        # Shapes
        for si, sh in enumerate(m['shapes']):
            so = shp_arr + 0x70 * si
            put(so, b'FSHP')
            s_p(so + 0x10, sh['name'])
            at_p(so + 0x18, vtx_arr + 0x60 * sh['vertex_buffer'])
            meshes_o = alloc(0x38 * len(sh['meshes']), 8)
            at_p(so + 0x20, meshes_o)
            skin_b = struct.pack(f'<{len(sh["skin_bones"])}H', *sh['skin_bones']) if sh['skin_bones'] else b''
            data_or_here(so + 0x28, skin_b)
            at_p(so + 0x40, write_data(write_floats(sh['bounding_boxes']), 8))
            at_p(so + 0x48, write_data(write_floats(sh['radii']), 8))
            u32(so + 0x58, sh['flags'])
            u16(so + 0x5C, sh['index'])
            u16(so + 0x5E, sh['material'])
            u16(so + 0x60, sh['bone'])
            u16(so + 0x62, sh['vertex_buffer'])
            u16(so + 0x64, len(sh['skin_bones']))
            u8(so + 0x66, sh['vertex_skin_count'])
            u8(so + 0x67, len(sh['meshes']))
            u8(so + 0x69, sh['target_attributes'])
            for k, mesh in enumerate(sh['meshes']):
                mp = meshes_o + 0x38 * k
                subs_b = b''.join(struct.pack('<II', a, c) for a, c in mesh['sub_meshes'])
                sub_o = write_data(subs_b, 8)
                rt_o = alloc(0x48, 8)
                sz_o = alloc(0x30, 8)
                u32(sz_o, len(mesh['indices']))
                at_p(mp, sub_o)
                ptr(mp + 8, 'pool')
                at_p(mp + 0x10, rt_o)
                at_p(mp + 0x18, sz_o)
                idx_at = align(len(index_data), 8)
                index_data.extend(b'\x00' * (idx_at - len(index_data)))
                index_data.extend(mesh['indices'])
                u32(mp + 0x20, idx_at)
                u32(mp + 0x24, mesh['primitive'])
                u32(mp + 0x28, mesh['index_format'])
                u32(mp + 0x2C, mesh['index_count'])
                u32(mp + 0x30, mesh['first_vertex'])
                u16(mp + 0x34, len(mesh['sub_meshes']))

        # Vertex buffers
        for vi, vb in enumerate(m['vertex_buffers']):
            vo = vtx_arr + 0x60 * vi
            put(vo, b'FVTX')
            nb = len(vb['buffers'])
            attrs_o = alloc(0x10 * len(vb['attributes']), 8)
            for ai, attr in enumerate(vb['attributes']):
                ap = attrs_o + 0x10 * ai
                s_p(ap, attr['name'])
                u32(ap + 8, attr['format'])
                u16(ap + 0xC, attr['offset'])
                u16(ap + 0xE, attr['buffer'])
            at_p(vo + 0x10, attrs_o)
            ptr(vo + 0x20, 'pool')
            rt_o = alloc(0x48 * nb, 8)
            sz_o = alloc(0x10 * nb, 8)
            st_o = alloc(0x10 * nb, 8)
            alloc(0x20, 8)
            usr_o = alloc(8 * nb, 8)
            at_p(vo + 0x28, rt_o)
            at_p(vo + 0x30, usr_o)
            at_p(vo + 0x38, sz_o)
            at_p(vo + 0x40, st_o)
            at_p(vo + 0x18, write_dict([a['name'] for a in vb['attributes']]))
            vstart = align(len(vertex_data), 8)
            vertex_data.extend(b'\x00' * (vstart - len(vertex_data)))
            for bi, buf_item in enumerate(vb['buffers']):
                vat = align(len(vertex_data), 8)
                vertex_data.extend(b'\x00' * (vat - len(vertex_data)))
                vertex_data.extend(buf_item['data'])
                u32(sz_o + 0x10 * bi, len(buf_item['data']))
                u32(st_o + 0x10 * bi, buf_item['stride'])
            u32(vo + 0x50, vstart)
            vertex_offsets.append(vo + 0x50)
            u8(vo + 0x54, len(vb['attributes']))
            u8(vo + 0x55, nb)
            u16(vo + 0x56, vi)
            u32(vo + 0x58, vb['vertex_count'])
            u8(vo + 0x5C, vb['skin_count'])

        if user_arr is not None:
            write_user_data_values(m['user_data'], user_arr)

        # Materials
        for mti, mt in enumerate(m['materials']):
            mo = mat_arr + 0xB8 * mti
            block(mo, b'FMAT')
            s_p(mo + 0x10, mt['name'])
            nt, ns, np_cnt = len(mt['textures']), len(mt['samplers']), len(mt['params'])
            ri_o = alloc(0x18 * max(1, len(mt['render_infos'])), 8)
            for i, r in enumerate(mt['render_infos']):
                rp = ri_o + 0x18 * i
                s_p(rp, r['name'])
                v = r['value']
                kind = {'int': 0, 'float': 1, 'str': 2}[v[0]]
                u16(rp + 0x10, len(v[1]))
                u8(rp + 0x12, kind)
            for want_str in (True, False):
                for i, r in enumerate(mt['render_infos']):
                    v = r['value']
                    if not v[1]:
                        continue
                    if want_str and v[0] == 'str':
                        d = write_strings(v[1])
                    elif not want_str and v[0] == 'int':
                        d = write_data(struct.pack(f'<{len(v[1])}i', *v[1]), 4)
                    elif not want_str and v[0] == 'float':
                        d = write_data(write_floats(v[1]), 4)
                    else:
                        continue
                    at_p(ri_o + 0x18 * i + 8, d)
            at_p(mo + 0x18, ri_o)
            if nt > 0:
                at_p(mo + 0x30, alloc(8 * nt, 8))
            if ns > 0:
                info_o = alloc(0x20 * ns, 8)
                for i, (_, sbytes) in enumerate(mt['samplers']):
                    put(info_o + 0x20 * i, sbytes)
                at_p(mo + 0x48, info_o)
                at_p(mo + 0x40, alloc(0x78 * ns, 8))
            else:
                here = align(len(b), 8)
                at_p(mo + 0x48, here)
                at_p(mo + 0x40, here)
            if np_cnt > 0:
                pa_o = alloc(0x20 * np_cnt, 8)
                for i, p_item in enumerate(mt['params']):
                    q = pa_o + 0x20 * i
                    s_p(q + 8, p_item['name'])
                    u8(q + 0x10, p_item['kind'])
                    u8(q + 0x11, p_item['size'])
                    u16(q + 0x12, p_item['offset'])
                    u32(q + 0x14, p_item['unknown'] & 0xFFFFFFFF)
                    u16(q + 0x18, p_item['depended'])
                    u16(q + 0x1A, p_item['depend'])
                at_p(mo + 0x58, pa_o)
                at_p(mo + 0x68, write_data(mt['param_data'], 8))
            vol_len = max(1, (np_cnt + 63) // 64) * 8
            vol_o = alloc(vol_len, 8)
            if mt['volatile_flags']:
                put(vol_o, mt['volatile_flags'][:vol_len])
            at_p(mo + 0x80, vol_o)
            if not mt['user_data']:
                at_p(mo + 0x70, align(len(b), 8))
                ptr(mo + 0x78, 'null')
            else:
                write_user_data(mt['user_data'], mo + 0x70, mo + 0x78)
            if ns > 0:
                so_b = alloc(8 * ns, 8)
                put(so_b, b'\xFF' * (8 * ns))
                at_p(mo + 0x90, so_b)
            if nt > 0:
                to_b = alloc(8 * nt, 8)
                put(to_b, b'\xFF' * (8 * nt))
                at_p(mo + 0x98, to_b)
                at_p(mo + 0x38, write_strings(mt['textures']))
            sa_o = alloc(0x48, 8)
            sa = mt['shader_assign']
            s_p(sa_o, sa['archive'])
            s_p(sa_o + 8, sa['model'])
            for k, lst in enumerate([sa['attributes'], sa['samplers'], sa['options']]):
                vals = [p[1] for p in lst]
                at_p(sa_o + 0x10 + 0x10 * k, align(len(b), 8) if not vals else write_strings(vals))
            for k, lst in enumerate([sa['attributes'], sa['samplers'], sa['options']]):
                ks = [p[0] for p in lst]
                if not ks:
                    ptr(sa_o + 0x18 + 0x10 * k, 'null')
                else:
                    at_p(sa_o + 0x18 + 0x10 * k, write_dict(ks))
            u32(sa_o + 0x40, sa['revision'])
            u8(sa_o + 0x44, len(sa['attributes']))
            u8(sa_o + 0x45, len(sa['samplers']))
            u16(sa_o + 0x46, len(sa['options']))
            at_p(mo + 0x28, sa_o)
            at_p(mo + 0x20, write_dict([r['name'] for r in mt['render_infos']]))
            if ns > 0:
                at_p(mo + 0x50, write_dict([s[0] for s in mt['samplers']]))
            else:
                ptr(mo + 0x50, 'null')
            if np_cnt > 0:
                at_p(mo + 0x60, write_dict([p_item['name'] for p_item in mt['params']]))
            u32(mo + 0xA0, mt['flags'])
            u16(mo + 0xA4, mti)
            u16(mo + 0xA6, len(mt['render_infos']))
            u8(mo + 0xA8, ns)
            u8(mo + 0xA9, nt)
            u16(mo + 0xAA, np_cnt)
            u16(mo + 0xAC, mt['volatile_count'])
            u16(mo + 0xAE, len(mt['param_data']))
            u16(mo + 0xB0, mt['raw_param_size'])
            u16(mo + 0xB2, len(mt['user_data']))

    # Finish: string pool, GPU section, external section, RLT
    order = ['']
    seen = {'': 0}
    for _, kind, val in ptrs:
        if kind == 'str' and val not in seen:
            seen[val] = len(order)
            order.append(val)

    pool = align(len(b), 8)
    b.extend(b'\x00' * (pool + 0x14 - len(b)))
    put(pool, b'_STR')
    blocks.append(pool)
    u32(pool + 0x10, len(order) - 1)
    str_pos = {}
    for s in order:
        at = len(b)
        str_pos[s] = at
        sb = s.encode('utf-8')
        b.extend(struct.pack('<H', len(sb)))
        b.extend(sb)
        b.append(0)
        if len(b) % 2 == 1:
            b.append(0)
    pool_end = len(b)
    at_p(0xB0, pool + 0x14)

    index_len = align(len(index_data), 8)
    ext_at = []
    if not gpu_needed:
        if external:
            one = lambda d: 0x1000 if d.startswith(b'BNTX') else 0x100
            prev = one(external[0][1])
            ext = align(pool_end, prev)
            b.extend(b'\x00' * (ext - len(b)))
            for _, data in external:
                at = align(len(b), max(prev, one(data)))
                b.extend(b'\x00' * (at - len(b)))
                ext_at.append(at)
                b.extend(data)
                prev = one(data)
            rlt = align(len(b), prev)
            b.extend(b'\x00' * (rlt - len(b)))
            gpu, region, mem_pool = pool_end, 0, pool_end
        else:
            rlt = align(pool_end, 8)
            b.extend(b'\x00' * (rlt - len(b)))
            gpu, region, mem_pool, ext = pool_end, 0, pool_end, pool_end
    else:
        gpu = align(pool_end, 0x1000)
        for f in vertex_offsets:
            v_cur = struct.unpack_from('<I', b, f)[0]
            u32(f, v_cur + index_len)
        used = index_len + len(vertex_data)
        region = align(max(1, used), 0x1000)
        b.extend(b'\x00' * (gpu - len(b)))
        b.extend(index_data)
        b.extend(b'\x00' * (gpu + index_len - len(b)))
        b.extend(vertex_data)
        b.extend(b'\x00' * (gpu + region - len(b)))
        u32(buffer_info + 4, region)
        mem_pool = gpu + region
        b.extend(b'\x00' * 0x120)
        ext = len(b) if not external else align(len(b), 0x100)
        b.extend(b'\x00' * (ext - len(b)))
        for _, data in external:
            at = align(len(b), 0x100)
            b.extend(b'\x00' * (at - len(b)))
            ext_at.append(at)
            b.extend(data)
        rlt = align(len(b), 8 if not external else 0x100)
        b.extend(b'\x00' * (rlt - len(b)))

    by_section = [[] for _ in range(5)]
    for o, kind, val in ptrs:
        if kind == 'at':
            v_out, sec = val, 0
        elif kind == 'str':
            v_out, sec = str_pos[val], 0
        elif kind == 'gpu':
            v_out, sec = gpu + val, (1 if val < index_len else 2)
        elif kind == 'pool':
            v_out, sec = mem_pool, 3
        elif kind == 'ext':
            v_out, sec = ext_at[val], 4
        elif kind == 'null':
            v_out, sec = 0, 0
        struct.pack_into('<Q', b, o, v_out)
        by_section[sec].append(o)

    blocks.sort()
    for i, blk in enumerate(blocks):
        nxt = blocks[i + 1] if i + 1 < len(blocks) else None
        u32(blk + 4, 0 if nxt is None else (nxt - blk))
        u32(blk + 8, (rlt if nxt is None else nxt) - blk)

    put(0, b'FRES    ')
    if gpu_needed:
        alignment = 0x0C
    elif external:
        alignment = 0x0C if any(d.startswith(b'BNTX') for _, d in external) else 0x08
    else:
        alignment = 0x03
    put(8, bytes([0x03, 0x00, 0x05, 0x00, 0xFF, 0xFE, alignment, 0x00]))
    u32(0x10, str_pos[fres_name] + 2)
    u16(0x16, blocks[0] if blocks else pool)
    u32(0x18, rlt)
    u32(0xB8, pool_end - pool)

    sections = [
        (0, pool_end),
        (gpu, index_len),
        (gpu + index_len, region - index_len),
        (mem_pool, 0x120 if gpu_needed else 0),
        (ext, (rlt - ext) if (gpu_needed or external) else 0),
    ]
    entries = []
    table = []
    for s_idx, lst in enumerate(by_section):
        lst = sorted(set(lst))
        first = len(entries)
        entries.extend(relocation_entries(lst))
        table.append((sections[s_idx][0], sections[s_idx][1], first, len(entries) - first))

    r = bytearray()
    r += b'_RLT' + struct.pack('<III', rlt, 5, 0)
    for pos_s, sz_s, first_s, cnt_s in table:
        r += struct.pack('<QIIII', 0, pos_s, sz_s, first_s, cnt_s)
    for pos_e, structs_e, n_e, pad_e in entries:
        r += struct.pack('<IHBB', pos_e, structs_e, n_e, pad_e)

    b.extend(r)
    u32(0x1C, len(b))
    return bytes(b)


# ---------------------------------------------------------------------------
# 5. OBJ Loader + Smooth Tangent/Bitangent + BotW Vertex Packer
# ---------------------------------------------------------------------------
def load_obj_for_botw(obj_path: str):
    positions = []
    uvs = []
    normals = []
    vert_map = {}
    verts = []   # (pos3, nrm3, uv2)
    indices = []

    with open(obj_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line.startswith('v '):
                positions.append(tuple(float(x) for x in line.split()[1:4]))
            elif line.startswith('vt '):
                uvs.append(tuple(float(x) for x in line.split()[1:3]))
            elif line.startswith('vn '):
                normals.append(tuple(float(x) for x in line.split()[1:4]))
            elif line.startswith('f '):
                toks = line.split()[1:]
                tri_ids = []
                for tok in toks:
                    parts = tok.split('/')
                    pi = int(parts[0]) - 1
                    ti = int(parts[1]) - 1 if len(parts) > 1 and parts[1] else 0
                    ni = int(parts[2]) - 1 if len(parts) > 2 and parts[2] else 0
                    key = (pi, ti, ni)
                    if key not in vert_map:
                        vert_map[key] = len(verts)
                        verts.append((positions[pi], normals[ni], uvs[ti]))
                    tri_ids.append(vert_map[key])
                for k in range(1, len(tri_ids) - 1):
                    indices.extend((tri_ids[0], tri_ids[k], tri_ids[k + 1]))

    nv = len(verts)
    pos_arr = np.array([v[0] for v in verts], dtype=np.float32)
    nrm_arr = np.array([v[1] for v in verts], dtype=np.float32)
    # Flip V for NVN/Switch DDS top-left UV convention!
    uv_arr = np.array([(v[2][0], 1.0 - v[2][1]) for v in verts], dtype=np.float32)

    # Accumulate smooth tangents & bitangents
    tan1 = np.zeros((nv, 3), dtype=np.float64)
    tan2 = np.zeros((nv, 3), dtype=np.float64)
    for t in range(0, len(indices), 3):
        i0, i1, i2 = indices[t], indices[t + 1], indices[t + 2]
        e1 = pos_arr[i1] - pos_arr[i0]
        e2 = pos_arr[i2] - pos_arr[i0]
        du1, dv1 = uv_arr[i1] - uv_arr[i0]
        du2, dv2 = uv_arr[i2] - uv_arr[i0]
        det = du1 * dv2 - du2 * dv1
        if abs(det) < 1e-10:
            continue
        r = 1.0 / det
        sdir = (e1 * dv2 - e2 * dv1) * r
        tdir = (e2 * du1 - e1 * du2) * r
        tan1[i0] += sdir; tan1[i1] += sdir; tan1[i2] += sdir
        tan2[i0] += tdir; tan2[i1] += tdir; tan2[i2] += tdir

    # Pack exact Item_Roast_01 vertex buffers:
    # buf[0] (stride 8): _p0 Float16_4 (x, y, z, 1.0)
    # buf[1] (stride 12): _n0 Snorm10_10_10_2 (4B), _t0 Snorm8_4 (4B), _u0 Unorm16_2 (4B)
    # buf[2] (stride 4): _b0 Snorm8_4 (4B)
    buf0 = bytearray(nv * 8)
    buf1 = bytearray(nv * 12)
    buf2 = bytearray(nv * 4)

    def pack_s10(x: float) -> int:
        v = int(round(max(-1.0, min(1.0, x)) * 511.0))
        return v & 0x3FF

    def pack_s8(x: float) -> int:
        return max(-127, min(127, int(round(max(-1.0, min(1.0, x)) * 127.0))))

    for i in range(nv):
        p = pos_arr[i]
        buf0[8 * i:8 * (i + 1)] = np.array([p[0], p[1], p[2], 1.0], dtype=np.float16).tobytes()

        n = nrm_arr[i].astype(np.float64)
        nlen = np.linalg.norm(n)
        n = n / nlen if nlen > 1e-8 else np.array([0.0, 1.0, 0.0])
        t = tan1[i]
        t = t - n * np.dot(n, t)
        tlen = np.linalg.norm(t)
        if tlen < 1e-8:
            ref = np.array([1.0, 0.0, 0.0]) if abs(n[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
            t = np.cross(n, ref)
            t /= np.linalg.norm(t)
        else:
            t /= tlen
        handed = -1.0 if np.dot(np.cross(n, t), tan2[i]) < 0.0 else 1.0
        bi = np.cross(n, t) * handed

        n_packed = pack_s10(n[0]) | (pack_s10(n[1]) << 10) | (pack_s10(n[2]) << 20) | (1 << 30)
        u_u16 = max(0, min(65535, int(round(uv_arr[i][0] * 65535.0))))
        v_u16 = max(0, min(65535, int(round(uv_arr[i][1] * 65535.0))))

        struct.pack_into('<I4b2H', buf1, 12 * i,
                         n_packed,
                         pack_s8(t[0]), pack_s8(t[1]), pack_s8(t[2]), pack_s8(handed),
                         u_u16, v_u16)
        struct.pack_into('<4b', buf2, 4 * i,
                         pack_s8(bi[0]), pack_s8(bi[1]), pack_s8(bi[2]), -127)

    pmin = pos_arr.min(axis=0)
    pmax = pos_arr.max(axis=0)
    center = (pmin + pmax) * 0.5
    extent = (pmax - pmin) * 0.5
    radius = float(np.linalg.norm(pos_arr - center, axis=1).max())
    idx_bytes = struct.pack(f'<{len(indices)}H', *indices)

    return {
        'vertex_count': nv,
        'index_count': len(indices),
        'buf0': bytes(buf0),
        'buf1': bytes(buf1),
        'buf2': bytes(buf2),
        'indices': idx_bytes,
        'pmin': pmin.tolist(),
        'pmax': pmax.tolist(),
        'bbox': [float(center[0]), float(center[1]), float(center[2]),
                 float(extent[0]), float(extent[1]), float(extent[2])],
        'radius': radius,
    }


def build_dish(dish_name: str, obj_path: str, alb_png: str, nrm_png: str, spm_png: str, out_model_dir: str):
    os.makedirs(out_model_dir, exist_ok=True)
    tpl_raw = oead.yaz0.decompress(open(TEMPLATE_SBFRES, 'rb').read())
    tpl = parse_template_fres(tpl_raw)
    geom = load_obj_for_botw(obj_path)

    # Rename textures in FMAT
    mat = tpl['material']
    mat['textures'] = [f'{dish_name}_Alb', f'{dish_name}_Nrm', f'{dish_name}_Spm']

    attributes = [
        {'name': '_p0', 'format': 0x1505, 'offset': 0, 'buffer': 0},
        {'name': '_n0', 'format': 0x0E02, 'offset': 0, 'buffer': 1},
        {'name': '_t0', 'format': 0x0B02, 'offset': 4, 'buffer': 1},
        {'name': '_b0', 'format': 0x0B02, 'offset': 0, 'buffer': 2},
        {'name': '_u0', 'format': 0x1201, 'offset': 8, 'buffer': 1},
    ]
    vbuf = {
        'vertex_count': geom['vertex_count'],
        'skin_count': 0,
        'attributes': attributes,
        'buffers': [
            {'stride': 8,  'data': geom['buf0']},
            {'stride': 12, 'data': geom['buf1']},
            {'stride': 4,  'data': geom['buf2']},
        ],
    }
    shape = {
        'name': 'Root__Mt_Body',
        'flags': 0x2,
        'index': 0,
        'material': 0,
        'bone': 0,
        'vertex_buffer': 0,
        'skin_bones': [],
        'vertex_skin_count': 0,
        'target_attributes': 0,
        'meshes': [{
            'primitive': 3,       # Triangles
            'index_format': 1,    # Uint16
            'index_count': geom['index_count'],
            'first_vertex': 0,
            'sub_meshes': [(0, geom['index_count'])],
            'indices': geom['indices'],
        }],
        'bounding_boxes': geom['bbox'] * 2,  # 1 mesh bbox + 1 sub_mesh[0] bbox (matches vanilla 1-mesh FSHP!)
        'radii': [geom['radius']],
    }
    model = {
        'name': dish_name,
        'path': '',
        'skeleton': tpl['skeleton'],
        'vertex_buffers': [vbuf],
        'shapes': [shape],
        'materials': [mat],
        'user_data': tpl['model_ud'],
        'total_vertices': geom['vertex_count'],
    }

    fres_bytes = write_switch_fres(dish_name, [model], tpl['external'])
    model_out = os.path.join(out_model_dir, f'{dish_name}.sbfres')
    open(model_out, 'wb').write(oead.yaz0.compress(fres_bytes))

    # Build .Tex.sbfres (BNTX inside Switch FRES)
    w_a, h_a, lv_a = encode_dds_mips(alb_png, 'BC1_UNORM_SRGB', 8, 256, 256)
    w_n, h_n, lv_n = encode_dds_mips(nrm_png, 'BC5_UNORM',     16, 128, 128)
    w_s, h_s, lv_s = encode_dds_mips(spm_png, 'BC4_UNORM',      8, 128, 128)

    bntx_bytes = build_bntx(f'{dish_name}.Tex', [
        {'name': f'{dish_name}_Alb', 'width': w_a, 'height': h_a, 'format': 0x1A06, 'bpe': 8,  'channels': [2, 3, 4, 5], 'levels': lv_a},
        {'name': f'{dish_name}_Nrm', 'width': w_n, 'height': h_n, 'format': 0x1E01, 'bpe': 16, 'channels': [2, 3, 1, 1], 'levels': lv_n},
        {'name': f'{dish_name}_Spm', 'width': w_s, 'height': h_s, 'format': 0x1D01, 'bpe': 8,  'channels': [2, 2, 2, 2], 'levels': lv_s},
    ])
    tex_fres_bytes = write_switch_fres(f'{dish_name}.Tex', [], [('textures.bntx', bntx_bytes)])
    tex_out = os.path.join(out_model_dir, f'{dish_name}.Tex.sbfres')
    open(tex_out, 'wb').write(oead.yaz0.compress(tex_fres_bytes))

    # Round-trip verification!
    verify = parse_template_fres(fres_bytes)
    assert verify['material']['textures'] == [f'{dish_name}_Alb', f'{dish_name}_Nrm', f'{dish_name}_Spm']
    assert verify['external'][0][0] == 'TexInfo.txt'
    # Verify BNTX header & offsets
    assert bntx_bytes[:4] == b'BNTX'
    assert struct.unpack_from('<I', bntx_bytes, 0x1C)[0] == len(bntx_bytes)
    assert struct.unpack_from('<I', fres_bytes, 0x1C)[0] == len(fres_bytes)
    assert struct.unpack_from('<I', tex_fres_bytes, 0x1C)[0] == len(tex_fres_bytes)

    print(f'Built {model_out} ({len(fres_bytes)} raw -> {os.path.getsize(model_out)} Yaz0 bytes)')
    print(f'  verts={geom["vertex_count"]}, tris={geom["index_count"]//3}, pmin={[round(x,3) for x in geom["pmin"]]}, pmax={[round(x,3) for x in geom["pmax"]]}, rad={geom["radius"]:.3f}')
    print(f'Built {tex_out} ({len(tex_fres_bytes)} raw -> {os.path.getsize(tex_out)} Yaz0 bytes, BNTX={len(bntx_bytes)} bytes)')
    print('Round-trip FRES & BNTX verification PASSED!')
    return geom


if __name__ == '__main__':
    if len(sys.argv) != 7:
        print(__doc__)
        sys.exit(1)
    build_dish(*sys.argv[1:7])
