# -*- coding: utf-8 -*-
"""
Shrine of Transition Mod Builder (Switch Atmosphere / SWMM+)
Replaces every English text reference to "Shrine of Resurrection" with
"Shrine of Transition" in Pack/Bootup_USen.pack (Message/Msg_USen.product.ssarc).
Requires your own legal BotW Switch 1.9.0 RomFS dump (`BOTW_ROMFS` env var).
"""
import os
import struct
import zipfile
import oead

VAN_ROMFS = os.environ.get('BOTW_ROMFS', r'./extracted/romfs')
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.join(OUT_DIR, 'Shrine_of_Transition_Switch', '01007EF00011E000', 'romfs')
ZIP_OUT = os.path.join(OUT_DIR, 'Shrine_of_Transition_Switch.zip')

OLD_STR = 'Shrine of Resurrection'
NEW_STR = 'Shrine of Transition'


def replace_in_msbt(raw: bytes, old_s: str, new_s: str):
    old_b = old_s.encode('utf-16-le')
    if old_b not in raw:
        return None
    assert raw[:8] == b'MsgStdBn'
    pos = 0x20
    sections = []
    changed = False
    while pos + 16 <= len(raw):
        magic = raw[pos:pos + 4]
        sz = struct.unpack_from('<I', raw, pos + 4)[0]
        body = raw[pos + 16:pos + 16 + sz]
        if magic == b'TXT2':
            n = struct.unpack_from('<I', body, 0)[0]
            offs = struct.unpack_from(f'<{n}I', body, 4)
            new_chunks = []
            for i in range(n):
                end = offs[i + 1] if i + 1 < n else len(body)
                ch = body[offs[i]:end]
                if old_b in ch:
                    ch = ch.replace(old_b, new_s.encode('utf-16-le'))
                    changed = True
                new_chunks.append(ch)
            tbl_sz = 4 + n * 4
            blob = bytearray()
            new_offs = []
            for ch in new_chunks:
                new_offs.append(tbl_sz + len(blob))
                blob += ch
            body = struct.pack('<I', n) + struct.pack(f'<{n}I', *new_offs) + bytes(blob)
        sections.append((magic, body))
        pos = ((pos + 16 + sz + 15) // 16) * 16
    if not changed:
        return None
    out = bytearray(raw[:0x20])
    for magic, body in sections:
        out += magic + struct.pack('<I', len(body)) + bytes(8) + body
        pad = (-len(body)) % 16
        if pad:
            out += bytes([0xAB] * pad)
    struct.pack_into('<I', out, 0x12, len(out))
    return bytes(out)


def main():
    usen_path = os.path.join(VAN_ROMFS, 'Pack', 'Bootup_USen.pack')
    usen = oead.Sarc(open(usen_path, 'rb').read())
    msg = oead.Sarc(oead.yaz0.decompress(usen.get_file('Message/Msg_USen.product.ssarc').data))
    msg_w = oead.SarcWriter(endian=oead.Endianness.Little)
    patched = 0
    for f in msg.get_files():
        raw = bytes(f.data)
        upd = replace_in_msbt(raw, OLD_STR, NEW_STR)
        if upd is not None:
            msg_w.files[f.name] = upd
            patched += 1
        else:
            msg_w.files[f.name] = raw
    _, msg_bytes = msg_w.write()
    usen_w = oead.SarcWriter.from_sarc(usen)
    usen_w.files['Message/Msg_USen.product.ssarc'] = oead.yaz0.compress(msg_bytes)
    _, usen_bytes = usen_w.write()

    os.makedirs(os.path.join(STAGE, 'Pack'), exist_ok=True)
    open(os.path.join(STAGE, 'Pack', 'Bootup_USen.pack'), 'wb').write(usen_bytes)

    root = os.path.join(OUT_DIR, 'Shrine_of_Transition_Switch')
    with zipfile.ZipFile(ZIP_OUT, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for dp, _, fns in os.walk(root):
            for fn in fns:
                full = os.path.join(dp, fn)
                zf.write(full, os.path.relpath(full, root).replace('\\', '/'))
    print(f'Patched {patched} MSBT files -> {ZIP_OUT}')


if __name__ == '__main__':
    main()
