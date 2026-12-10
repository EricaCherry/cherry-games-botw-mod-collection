"""Assemble the complete Dish3D_Demo_Switch mod for ALL 133 playable 3D BotW + Second Wind dishes,
plus renaming "Shrine of Resurrection" -> "Shrine of Transition" across all English MSBT files.

Creates:
  Dish3D_Demo_Switch/
    romfs/
      Model/<dish>.sbfres + <dish>.Tex.sbfres          (133 dishes = 266 files)
      Actor/Pack/<dish>.sbactorpack                    (133 dishes)
      Actor/ActorInfo.product.sbyml                    (vanilla + ONLY our 133 modeled dishes updated/added!)
      Pack/Bootup_USen.pack                            (vanilla + 133 dishes in Item.msbt + Shrine of Transition rename!)
"""
from concurrent.futures import ThreadPoolExecutor
import copy
import glob
import os
import re
import struct
import oead
from build_dish_bfres import build_dish

ROOT = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind'
ROMFS = os.path.join(ROOT, 'extracted', 'romfs')
SWMM_OV = r'C:\Users\etert\AppData\Local\SWMM\overlay'
DEMO = os.path.join(ROOT, 'mods-src', 'dish-3d-demo')
MOD_DIR = os.path.join(DEMO, 'Dish3D_Demo_Switch', 'romfs')
BLENDER_OUT = os.path.join(DEMO, 'blender_out')


def _find_actor_pack(dish: str) -> str | None:
    van = os.path.join(ROMFS, 'Actor', 'Pack', f'{dish}.sbactorpack')
    if os.path.exists(van):
        return van
    ov = os.path.join(SWMM_OV, 'Actor', 'Pack', f'{dish}.sbactorpack')
    if os.path.exists(ov):
        return ov
    return None


# Discover every modeled Item_Cook_*.obj in blender_out/ that exists in vanilla ROMFS or SWMM overlay (Second Wind)
DISH_PACKS: dict[str, str] = {}
for p in sorted(glob.glob(os.path.join(BLENDER_OUT, 'Item_Cook_*.obj'))):
    dish = os.path.splitext(os.path.basename(p))[0]
    src = _find_actor_pack(dish)
    if src is not None:
        DISH_PACKS[dish] = src

DISHES = sorted(DISH_PACKS.keys())
n_van = sum(1 for s in DISH_PACKS.values() if s.startswith(ROMFS))
n_sw = len(DISHES) - n_van
print(f'Discovered {len(DISHES)} modeled dishes to compile ({n_van} vanilla + {n_sw} Second Wind)!')

# Shared template files from Item_Roast_01.sbactorpack
roast_sarc = oead.Sarc(oead.yaz0.decompress(open(os.path.join(ROMFS, 'Actor', 'Pack', 'Item_Roast_01.sbactorpack'), 'rb').read()))
roast_shared_paths = [
    'Actor/AttClient/Item_Catch.batcl',
    'Actor/AttClientList/GetItemCatch_Aim.batcllist',
    'Actor/AttClient/Item_NoticeDo.batcl',
    'Actor/AttClient/Item_Buy.batcl',
    'Actor/AttClient/NameBalloon.batcl',
    'Actor/AttClient/AutoAim_Obj45.batcl',
    'Actor/Physics/Item_Meat_B.bphysics',
    'Actor/DamageParam/Item_Processed.bdmgparam',
]
roast_shared_bytes = {p: bytes(roast_sarc.get_file(p).data) for p in roast_shared_paths}
roast_gia_bytes = bytes(roast_sarc.get_file('Actor/AIProgram/GetItemAttention.baiprog').data)
roast_ml_bytes = bytes(roast_sarc.get_file('Actor/ModelList/Item_Roast_01.bmodellist').data)
roast_gp_liftable_bin = bytes(roast_sarc.get_file('Actor/GeneralParamList/Item_Roast_01.bgparamlist').data)
roast_bxml_bin = bytes(roast_sarc.get_file('Actor/ActorLink/Item_Roast_01.bxml').data)

pack_dir = os.path.join(MOD_DIR, 'Actor', 'Pack')
os.makedirs(pack_dir, exist_ok=True)
model_dir = os.path.join(MOD_DIR, 'Model')
os.makedirs(model_dir, exist_ok=True)


def _compile_one(dish: str):
    geom = build_dish(
        dish,
        os.path.join(BLENDER_OUT, f'{dish}.obj'),
        os.path.join(BLENDER_OUT, f'{dish}_Alb.png'),
        os.path.join(BLENDER_OUT, f'{dish}_Nrm.png'),
        os.path.join(BLENDER_OUT, f'{dish}_Spm.png'),
        model_dir,
    )

    cook_sarc = oead.Sarc(oead.yaz0.decompress(open(DISH_PACKS[dish], 'rb').read()))
    w = oead.SarcWriter(endian=oead.Endianness.Little)
    for p, dat in roast_shared_bytes.items():
        w.files[p] = dat

    al_orig = oead.aamp.ParameterIO.from_binary(bytes(cook_sarc.get_file(f'Actor/ActorLink/{dish}.bxml').data))
    ai_user = str(al_orig.objects['LinkTarget'].params['AIProgramUser'].v)
    gia_pio = oead.aamp.ParameterIO.from_binary(roast_gia_bytes)
    cr_file = cook_sarc.get_file(f'Actor/AIProgram/{ai_user}.baiprog') or cook_sarc.get_file('Actor/AIProgram/CookResult.baiprog')
    cr_pio = oead.aamp.ParameterIO.from_binary(bytes(cr_file.data))
    if 'Query' in cr_pio.lists:
        gia_pio.lists['Query'] = copy.deepcopy(cr_pio.lists['Query'])
    w.files[f'Actor/AIProgram/{dish}.baiprog'] = gia_pio.to_binary()

    ml_pio = oead.aamp.ParameterIO.from_binary(roast_ml_bytes)
    ml_pio.lists['ModelData'].lists['ModelData_0'].objects['Base'].params['Folder'] = oead.aamp.Parameter(oead.FixedSafeString64(dish))
    ml_pio.lists['ModelData'].lists['ModelData_0'].lists['Unit'].objects['Unit_0'].params['UnitName'] = oead.aamp.Parameter(oead.FixedSafeString64(dish))
    w.files[f'Actor/ModelList/{dish}.bmodellist'] = ml_pio.to_binary()

    gp_user = str(al_orig.objects['LinkTarget'].params['GParamUser'].v)
    gp_cook = oead.aamp.ParameterIO.from_binary(bytes(cook_sarc.get_file(f'Actor/GeneralParamList/{gp_user}.bgparamlist').data))
    roast_liftable = oead.aamp.ParameterIO.from_binary(roast_gp_liftable_bin).objects['Liftable']
    gp_cook.objects['Liftable'] = copy.deepcopy(roast_liftable)
    if 'CureItem' in gp_cook.objects and 'HitPointRecover' in gp_cook.objects['CureItem'].params:
        if gp_cook.objects['CureItem'].params['HitPointRecover'].v == 0:
            gp_cook.objects['CureItem'].params['HitPointRecover'] = oead.aamp.Parameter(oead.S32(4))
    w.files[f'Actor/GeneralParamList/{dish}.bgparamlist'] = gp_cook.to_binary()

    lt = al_orig.objects['LinkTarget']
    lt.params['AIProgramUser']   = oead.aamp.Parameter(dish)
    lt.params['AttentionUser']   = oead.aamp.Parameter('GetItemCatch_Aim')
    lt.params['DamageParamUser'] = oead.aamp.Parameter('Item_Processed')
    lt.params['ElinkUser']       = oead.aamp.Parameter('GetItem')
    lt.params['GParamUser']      = oead.aamp.Parameter(dish)
    lt.params['ModelUser']       = oead.aamp.Parameter(dish)
    lt.params['PhysicsUser']     = oead.aamp.Parameter('Item_Meat_B')
    lt.params['ProfileUser']     = oead.aamp.Parameter('Item')

    orig_tags = []
    if 'Tags' in al_orig.objects:
        for _, pv in al_orig.objects['Tags'].params.items():
            tv = str(pv.v)
            if tv != 'CantPut':
                orig_tags.append(tv)
    tags_obj = oead.aamp.ParameterObject()
    for idx, tname in enumerate(orig_tags):
        tags_obj.params[f'Tag{idx}'] = oead.aamp.Parameter(tname)
    al_orig.objects['Tags'] = tags_obj
    roast_phys = oead.aamp.ParameterIO.from_binary(roast_bxml_bin).objects[1115720914]
    al_orig.objects[1115720914] = copy.deepcopy(roast_phys)
    w.files[f'Actor/ActorLink/{dish}.bxml'] = al_orig.to_binary()

    _, sarc_bytes = w.write()
    pack_out = os.path.join(pack_dir, f'{dish}.sbactorpack')
    open(pack_out, 'wb').write(oead.yaz0.compress(sarc_bytes))
    return dish, geom


geoms = {}
with ThreadPoolExecutor(max_workers=8) as pool:
    for dish, geom in pool.map(_compile_one, DISHES):
        geoms[dish] = geom

print(f'Built {len(DISHES)} .sbactorpack archives + .sbfres + .Tex.sbfres!')


def _apply_dish_actorinfo(actor, name: str, geom: dict):
    pmin, pmax = geom['pmin'], geom['pmax']
    actor['aabbMin'] = oead.byml.Hash({'X': oead.F32(pmin[0]), 'Y': oead.F32(pmin[1]), 'Z': oead.F32(pmin[2])})
    actor['aabbMax'] = oead.byml.Hash({'X': oead.F32(pmax[0]), 'Y': oead.F32(pmax[1]), 'Z': oead.F32(pmax[2])})
    actor['bfres'] = name
    actor['mainModel'] = name
    actor['profile'] = 'Item'
    actor['boundingForTraverse'] = oead.F32(geom['radius'])
    actor['cursorOffsetY'] = oead.F32(0.4)
    actor['elink'] = 'GetItem'
    actor['rigidBodyCenterY'] = oead.F32(max(0.05, (pmin[1] + pmax[1]) * 0.5))
    actor['instSize'] = oead.S32(163840)
    if actor.get('cureItemHitPointRecover', 0) == 0:
        actor['cureItemHitPointRecover'] = oead.S32(4)
    if 'tags' in actor and 'tag80e484a4' in actor['tags']:
        del actor['tags']['tag80e484a4']


# 3. Update Actor/ActorInfo.product.sbyml (vanilla + ONLY our 133 modeled dishes updated/added!)
ai_raw = oead.yaz0.decompress(open(os.path.join(ROMFS, 'Actor', 'ActorInfo.product.sbyml'), 'rb').read())
ai = oead.byml.from_binary(ai_raw)

# Also load SWMM overlay ActorInfo so we can source Second Wind's custom dish base entries
ov_ai_path = os.path.join(SWMM_OV, 'Actor', 'ActorInfo.product.sbyml')
ov_actors_by_name = {}
if os.path.exists(ov_ai_path):
    ov_ai = oead.byml.from_binary(oead.yaz0.decompress(open(ov_ai_path, 'rb').read()))
    ov_actors_by_name = {a['name']: a for a in ov_ai['Actors']}

seen_in_van = set()
updated = 0
for actor in ai['Actors']:
    name = actor['name']
    if name in geoms:
        _apply_dish_actorinfo(actor, name, geoms[name])
        seen_in_van.add(name)
        updated += 1

added_sw = 0
for name in DISHES:
    if name in seen_in_van:
        continue
    assert name in ov_actors_by_name, f'Custom dish {name} missing from SWMM overlay ActorInfo!'
    actor = ov_actors_by_name[name]
    _apply_dish_actorinfo(actor, name, geoms[name])
    ai['Actors'].append(actor)
    # Also ensure its CRC32 hash is present in ai['Hashes'] (kept sorted alongside Actors? No, let's check!)
    added_sw += 1

# BotW ActorInfo.product.sbyml has parallel sorted Hashes (CRC32) & Actors arrays!
# Maintain exact ascending uint32 hash order when custom actors are appended.
if added_sw > 0:
    import zlib
    pairs = []
    for actor in ai['Actors']:
        h = zlib.crc32(actor['name'].encode('utf-8')) & 0xFFFFFFFF
        # Hashes are stored as S32 (signed 32-bit) or U32 in oead; match existing hash element type!
        pairs.append((h, actor))
    pairs.sort(key=lambda x: x[0])
    ai['Hashes'] = oead.byml.Array(
        [oead.S32(h) if h < 0x80000000 else oead.U32(h) for h, _ in pairs]
    )
    ai['Actors'] = oead.byml.Array([a for _, a in pairs])

assert updated + added_sw == len(DISHES), f'Expected {len(DISHES)} ActorInfo entries, got {updated}+{added_sw}'
ai_out = os.path.join(MOD_DIR, 'Actor', 'ActorInfo.product.sbyml')
ai_bin = oead.byml.to_binary(ai, big_endian=False, version=2)
open(ai_out, 'wb').write(oead.yaz0.compress(ai_bin))
print(f'Built {ai_out} ({updated} vanilla updated + {added_sw} Second Wind added, {os.path.getsize(ai_out)} Yaz0 bytes)')


# 4. MSBT helpers (both full Item.msbt rebuild and lossless TXT2-only patch for dialogue/UI MSBTs)
def _msbt_hash(label: str, n_groups: int) -> int:
    h = 0
    for ch in label.encode('utf-8'):
        h = (h * 0x492 + ch) & 0xFFFFFFFF
    return h % n_groups


def _parse_msbt_sections(data: bytes):
    assert data[:8] == b'MsgStdBn' and data[8:10] == b'\xff\xfe'
    n_sec = struct.unpack_from('<H', data, 14)[0]
    pos = 0x20
    secs = []
    for _ in range(n_sec):
        magic = data[pos:pos + 4]
        sz = struct.unpack_from('<I', data, pos + 4)[0]
        secs.append((magic, data[pos + 16:pos + 16 + sz]))
        pos += 16 + ((sz + 15) & ~15)
    return data[:0x20], secs


def _parse_msbt(data: bytes):
    _, sec_list = _parse_msbt_sections(data)
    secs = dict(sec_list)
    lbl = secs[b'LBL1']
    n_groups = struct.unpack_from('<I', lbl, 0)[0]
    labels = {}
    for g in range(n_groups):
        cnt, off = struct.unpack_from('<II', lbl, 4 + g * 8)
        p = off
        for _ in range(cnt):
            ln = lbl[p]
            name = lbl[p + 1:p + 1 + ln].decode('utf-8')
            idx = struct.unpack_from('<I', lbl, p + 1 + ln)[0]
            assert _msbt_hash(name, n_groups) == g, f'MSBT hash mismatch for {name}'
            labels[name] = idx
            p += 1 + ln + 4
    txt = secs[b'TXT2']
    n_txt = struct.unpack_from('<I', txt, 0)[0]
    offs = [struct.unpack_from('<I', txt, 4 + 4 * i)[0] for i in range(n_txt)]
    texts = [txt[offs[i]:(offs[i + 1] if i + 1 < n_txt else len(txt))] for i in range(n_txt)]
    return n_groups, labels, texts


def _pack_msbt_section(magic: bytes, payload: bytes) -> bytes:
    pad = (-len(payload)) & 15
    return magic + struct.pack('<I', len(payload)) + b'\x00' * 8 + payload + (b'\xab' * pad)


def _build_msbt(n_groups: int, entries: list[tuple[str, bytes]]) -> bytes:
    buckets = [[] for _ in range(n_groups)]
    for idx, (name, _) in enumerate(entries):
        buckets[_msbt_hash(name, n_groups)].append((name.encode('utf-8'), idx))
    header_sz = 4 + 8 * n_groups
    lbl_body = bytearray()
    lbl_hdr = bytearray(struct.pack('<I', n_groups))
    for bkt in buckets:
        lbl_hdr += struct.pack('<II', len(bkt), header_sz + len(lbl_body))
        for nb, idx in bkt:
            lbl_body += bytes([len(nb)]) + nb + struct.pack('<I', idx)
    lbl1 = bytes(lbl_hdr + lbl_body)
    atr1 = struct.pack('<II', len(entries), 0)
    n_txt = len(entries)
    txt_hdr_sz = 4 + 4 * n_txt
    txt_body = bytearray()
    txt_offs = []
    for _, tb in entries:
        txt_offs.append(txt_hdr_sz + len(txt_body))
        txt_body += tb
    txt2 = struct.pack('<I', n_txt) + struct.pack(f'<{n_txt}I', *txt_offs) + bytes(txt_body)

    body = _pack_msbt_section(b'LBL1', lbl1) + _pack_msbt_section(b'ATR1', atr1) + _pack_msbt_section(b'TXT2', txt2)
    total = 0x20 + len(body)
    hdr = b'MsgStdBn\xff\xfe\x00\x00\x01\x03' + struct.pack('<HHI', 3, 0, total) + b'\x00' * 10
    return hdr + body


def _patch_msbt_txt2_only(raw_msbt: bytes, updates_by_label: dict[str, bytes]) -> bytes:
    """Replace only specific TXT2 entries by label while keeping LBL1, ATR1, TSY1, NLI1 and section order byte-identical."""
    hdr, sec_list = _parse_msbt_sections(raw_msbt)
    _, labels, texts = _parse_msbt(raw_msbt)
    new_texts = list(texts)
    for label, new_raw in updates_by_label.items():
        assert label in labels, f'Label {label} not found in MSBT!'
        new_texts[labels[label]] = new_raw

    n_txt = len(new_texts)
    txt_hdr_sz = 4 + 4 * n_txt
    txt_body = bytearray()
    txt_offs = []
    for tb in new_texts:
        txt_offs.append(txt_hdr_sz + len(txt_body))
        txt_body += tb
    new_txt2 = struct.pack('<I', n_txt) + struct.pack(f'<{n_txt}I', *txt_offs) + bytes(txt_body)

    out_body = bytearray()
    for magic, payload in sec_list:
        out_body += _pack_msbt_section(magic, new_txt2 if magic == b'TXT2' else payload)
    total = 0x20 + len(out_body)
    new_hdr = bytearray(hdr)
    struct.pack_into('<I', new_hdr, 18, total)
    return bytes(new_hdr) + bytes(out_body)


def _replace_shrine_in_msbt_entry(raw_entry: bytes) -> tuple[bytes, int]:
    """Safely replace 'Shrine of Resurrection' -> 'Shrine of Transition' in UTF-16-LE MSBT entry bytes,
    leaving all 0x000E / 0x000F control tags and trailing nulls completely untouched."""
    out = bytearray()
    text_buf = bytearray()
    total_subs = 0

    def _flush_text():
        nonlocal total_subs
        if not text_buf:
            return
        s = text_buf.decode('utf-16-le')
        s2, n1 = re.subn(r'Shrine of(\s+)Resurrection', r'Shrine of\1Transition', s)
        s3, n2 = re.subn(r'SHRINE OF(\s+)RESURRECTION', r'SHRINE OF\1TRANSITION', s2)
        total_subs += n1 + n2
        out.extend(s3.encode('utf-16-le'))
        text_buf.clear()

    i = 0
    n = len(raw_entry)
    while i + 1 < n:
        ch = struct.unpack_from('<H', raw_entry, i)[0]
        if ch == 0x000E and i + 8 <= n:
            _flush_text()
            _, _, sz = struct.unpack_from('<HHH', raw_entry, i + 2)
            tag_end = min(n, i + 8 + sz)
            out.extend(raw_entry[i:tag_end])
            i = tag_end
        elif ch == 0x000F and i + 6 <= n:
            _flush_text()
            out.extend(raw_entry[i:i + 6])
            i += 6
        elif ch == 0x0000:
            _flush_text()
            out.extend(raw_entry[i:])
            i = n
        else:
            text_buf.extend(raw_entry[i:i + 2])
            i += 2
    _flush_text()
    if i < n:
        out.extend(raw_entry[i:])
    return bytes(out), total_subs


def _has_shrine_of_resurrection(raw_entry: bytes) -> bool:
    _, subs = _replace_shrine_in_msbt_entry(raw_entry)
    return subs > 0


# 4a. Copy ALL 133 modeled dishes' text entries from vanilla + Second Wind CookResult.msbt into ActorType/Item.msbt
boot_path = os.path.join(ROMFS, 'Pack', 'Bootup_USen.pack')
boot_sarc = oead.Sarc(open(boot_path, 'rb').read())
msg_raw = oead.yaz0.decompress(bytes(boot_sarc.get_file('Message/Msg_USen.product.ssarc').data))
msg_sarc = oead.Sarc(msg_raw)

ov_boot_path = os.path.join(SWMM_OV, 'Pack', 'Bootup_USen.pack')
ov_boot_sarc = oead.Sarc(open(ov_boot_path, 'rb').read())
ov_msg_sarc = oead.Sarc(oead.yaz0.decompress(bytes(ov_boot_sarc.get_file('Message/Msg_USen.product.ssarc').data)))

_, van_cr_labels, van_cr_texts = _parse_msbt(bytes(msg_sarc.get_file('ActorType/CookResult.msbt').data))
_, ov_cr_labels, ov_cr_texts = _parse_msbt(bytes(ov_msg_sarc.get_file('ActorType/CookResult.msbt').data))
it_groups, it_labels, it_texts = _parse_msbt(bytes(msg_sarc.get_file('ActorType/Item.msbt').data))

# Merge CookResult text map (overlay takes precedence so Second Wind additions/fixes are included)
merged_cr: dict[str, bytes] = {k: van_cr_texts[idx] for k, idx in van_cr_labels.items()}
for k, idx in ov_cr_labels.items():
    merged_cr[k] = ov_cr_texts[idx]

idx_to_name = {idx: name for name, idx in it_labels.items()}
item_entries = [(idx_to_name[i], it_texts[i]) for i in range(len(it_texts))]
added_keys = []
dish_prefixes = tuple(d + '_' for d in DISHES)
for cr_key in sorted(merged_cr.keys()):
    if cr_key.startswith(dish_prefixes) and cr_key not in it_labels:
        item_entries.append((cr_key, merged_cr[cr_key]))
        added_keys.append(cr_key)

new_item_msbt = _build_msbt(it_groups, item_entries)
chk_groups, chk_labels, chk_texts = _parse_msbt(new_item_msbt)
for key in added_keys:
    assert key in chk_labels and chk_texts[chk_labels[key]] == merged_cr[key]

msg_w = oead.SarcWriter.from_sarc(msg_sarc)
msg_w.files['ActorType/Item.msbt'] = new_item_msbt

# 4b. Rename "Shrine of Resurrection" -> "Shrine of Transition" across all English MSBTs
#     Preserve Linkle/Second Wind edits in those exact entries by pulling source text from OV when available,
#     and patch ONLY those entries into the vanilla MSBT so SWMM+ diffs cleanly without clobbering unrelated lines!
shrine_files_patched = 0
shrine_entries_patched = 0
shrine_subs_total = 0

van_msbt_map = {f.name: bytes(f.data) for f in msg_sarc.get_files() if f.name.endswith('.msbt')}
ov_msbt_map = {f.name: bytes(f.data) for f in ov_msg_sarc.get_files() if f.name.endswith('.msbt')}

for msbt_name in sorted(set(van_msbt_map.keys()) | set(ov_msbt_map.keys())):
    if msbt_name == 'ActorType/Item.msbt':
        continue
    van_data = van_msbt_map.get(msbt_name)
    ov_data = ov_msbt_map.get(msbt_name)
    base_data = van_data if van_data is not None else ov_data

    # Identify all target labels that mention Shrine of Resurrection in vanilla OR overlay
    target_labels = set()
    if van_data is not None:
        _, vl, vt = _parse_msbt(van_data)
        for lbl, idx in vl.items():
            if _has_shrine_of_resurrection(vt[idx]):
                target_labels.add(lbl)
    if ov_data is not None:
        _, ol, ot = _parse_msbt(ov_data)
        for lbl, idx in ol.items():
            if _has_shrine_of_resurrection(ot[idx]):
                target_labels.add(lbl)

    if not target_labels:
        continue

    ov_entries = {}
    if ov_data is not None:
        _, ol, ot = _parse_msbt(ov_data)
        ov_entries = {lbl: ot[idx] for lbl, idx in ol.items()}
    _, bl, bt = _parse_msbt(base_data)

    updates = {}
    for lbl in sorted(target_labels):
        if lbl not in bl:
            continue
        # Pull from OV to preserve Linkle Dialogue Fix / Second Wind edits on the same line
        src_raw = ov_entries.get(lbl, bt[bl[lbl]])
        patched_raw, n_subs = _replace_shrine_in_msbt_entry(src_raw)
        updates[lbl] = patched_raw
        shrine_subs_total += n_subs
        shrine_entries_patched += 1

    if updates:
        patched_msbt = _patch_msbt_txt2_only(base_data, updates)
        # Round-trip sanity check
        _, chk_l, chk_t = _parse_msbt(patched_msbt)
        for lbl, expected in updates.items():
            assert chk_t[chk_l[lbl]] == expected
            assert not _has_shrine_of_resurrection(chk_t[chk_l[lbl]]), f'Still found Shrine of Resurrection in {msbt_name}:{lbl}'
        msg_w.files[msbt_name] = patched_msbt
        shrine_files_patched += 1

_, new_msg_bytes = msg_w.write()

boot_w = oead.SarcWriter.from_sarc(boot_sarc)
boot_w.files['Message/Msg_USen.product.ssarc'] = oead.yaz0.compress(new_msg_bytes)
_, new_boot_bytes = boot_w.write()
pack_out_dir = os.path.join(MOD_DIR, 'Pack')
os.makedirs(pack_out_dir, exist_ok=True)
boot_out = os.path.join(pack_out_dir, 'Bootup_USen.pack')
open(boot_out, 'wb').write(new_boot_bytes)
print(
    f'Built {boot_out} (added {len(added_keys)} MSBT entries across {len(DISHES)} dishes -> ActorType/Item.msbt; '
    f'renamed Shrine of Resurrection -> Shrine of Transition in {shrine_entries_patched} entries / '
    f'{shrine_subs_total} occurrences across {shrine_files_patched} MSBTs)'
)
