"""Build the Link_House_Tables_Switch mod for Breath of the Wild (Switch v1.9.0 / Savage Wind):
  1. Clears all clutter + old small table + cramped chairs from Link's House
     (`Model/TwnObj_Village_Hateno_A-35.sbfres`, keeping floor rug & all other furniture intact).
  2. Adds a clean, enlarged wooden indoor dining/feast table (`TwnObj_LinkHouseTable_In`,
     4.53m x 2.37m x 1.14m) centered on the rug in Link's House.
  3. Adds a HUGE outdoor wooden banquet table (`TwnObj_LinkHouseTable_Out`,
     10.46m x 3.71m x 1.075m) on the flat front grassy lawn right outside Link's House.

Both tables use exact primitive Havok box colliders (`from_shape_type` / `box` / `Fixed` /
`EntityGround` / `Wood`) matching their scaled visual tabletops to the millimeter, so 3D cooked
dishes sit completely flat and solid everywhere on both tables.
"""
import copy
import math
import os
import struct
import zipfile
import zlib
import numpy as np
import oead

ROOT = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind'
ROMFS = os.path.join(ROOT, 'extracted', 'romfs')
AOC1 = os.path.join(ROOT, 'extracted', 'aoc1')
SWMM_OV = r'C:\Users\etert\AppData\Local\SWMM\overlay'
MOD_SRC = os.path.join(ROOT, 'mods-src', 'link-house-tables')
OUT_DIR = os.path.join(MOD_SRC, 'Link_House_Tables_Switch')
OUT_BASE = os.path.join(OUT_DIR, '01007EF00011E000', 'romfs')
OUT_AOC = os.path.join(OUT_DIR, '01007EF00011F001', 'romfs')
OUT_ZIP = os.path.join(MOD_SRC, 'Link_House_Tables_Switch.zip')

# Link's House transform in I-7_Static.smubin
HOUSE_X, HOUSE_Y, HOUSE_Z = 3314.399, 235.500, 2290.090
HOUSE_ROT = 2.844679

def vec3(x: float, y: float, z: float) -> oead.Vector3f:
    v = oead.Vector3f()
    v.x, v.y, v.z = float(x), float(y), float(z)
    return v


def local_to_world(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
    c, s = math.cos(HOUSE_ROT), math.sin(HOUSE_ROT)
    return (HOUSE_X + lx * c + lz * s, HOUSE_Y + ly, HOUSE_Z - lx * s + lz * c)

def read_fres_str(buf: bytes | bytearray, off: int) -> str:
    if off == 0 or off >= len(buf):
        return ''
    slen = struct.unpack_from('<H', buf, off)[0]
    return bytes(buf[off + 2 : off + 2 + slen]).decode('utf-8', errors='replace')


# ---------------------------------------------------------------------------
# 1. Surgically clear old small indoor table + clutter in Hateno_A-35.sbfres
# ---------------------------------------------------------------------------
def build_cleared_houseset(out_path: str):
    src_path = os.path.join(ROMFS, 'Model', 'TwnObj_Village_Hateno_A-35.sbfres')
    raw = bytearray(oead.yaz0.decompress(open(src_path, 'rb').read()))

    fmdl_off = struct.unpack_from('<Q', raw, 0x28)[0]
    buf_info = struct.unpack_from('<Q', raw, 0x90)[0]
    buf_data = struct.unpack_from('<Q', raw, buf_info + 8)[0]

    mname = read_fres_str(raw, struct.unpack_from('<Q', raw, fmdl_off + 0x10)[0])
    assert mname == 'TwnObj_Village_HatenoHouseSet_A_L_03', mname
    fvtx_off = struct.unpack_from('<Q', raw, fmdl_off + 0x28)[0]
    fshp_off = struct.unpack_from('<Q', raw, fmdl_off + 0x30)[0]
    fvtx_cnt, fshp_cnt, fmat_cnt = struct.unpack_from('<HHH', raw, fmdl_off + 0x68)

    # Removal zone in HouseSet local coords:
    # Old small table: X=[-3.92,-2.46], Y=[0.37,1.35], Z=[-1.06,+1.44]
    # Chairs flanking: X=[-4.15,-2.27], Y=[0.37,1.51], Z=[-0.24,+0.60]
    # Clutter on top:  X=[-3.84,-2.59], Y=[1.33,2.18], Z=[-0.86,+0.99]
    # Floor rug (shape 13 mat13) is at Y=0.38 -> preserved by requiring Y >= 1.0 for mat13!
    X_MIN, X_MAX = -4.28, -2.18
    Y_MIN, Y_MAX = 0.42, 2.30
    Z_MIN, Z_MAX = -1.18, 1.52

    print('=== Step 1: Clearing old small table + clutter in TwnObj_Village_Hateno_A-35.sbfres ===')
    total_removed = 0
    for si in range(fshp_cnt):
        so = fshp_off + si * 0x70
        sname = read_fres_str(raw, struct.unpack_from('<Q', raw, so + 0x10)[0])
        vidx = struct.unpack_from('<H', raw, so + 0x62)[0]
        meshes_off = struct.unpack_from('<Q', raw, so + 0x20)[0]
        mesh_cnt = raw[so + 0x67]

        # Read vertex positions for this shape's FVTX
        vo = fvtx_off + vidx * 0x60
        attr_off = struct.unpack_from('<Q', raw, vo + 0x10)[0]
        sz_off = struct.unpack_from('<Q', raw, vo + 0x38)[0]
        st_off = struct.unpack_from('<Q', raw, vo + 0x40)[0]
        vstart = struct.unpack_from('<I', raw, vo + 0x50)[0]
        nattr = raw[vo + 0x54]
        vcnt = struct.unpack_from('<I', raw, vo + 0x58)[0]
        p_buf = p_off = p_fmt = 0
        for a in range(nattr):
            ao = attr_off + a * 0x10
            if read_fres_str(raw, struct.unpack_from('<Q', raw, ao)[0]) == '_p0':
                p_fmt = struct.unpack_from('<I', raw, ao + 8)[0]
                p_off = struct.unpack_from('<H', raw, ao + 0xC)[0]
                p_buf = struct.unpack_from('<H', raw, ao + 0xE)[0]
        off = buf_data + vstart
        for bi in range(p_buf):
            bsz = struct.unpack_from('<I', raw, sz_off + bi * 0x10)[0]
            off = ((off - buf_data + bsz + 7) // 8) * 8 + buf_data
        stride = struct.unpack_from('<I', raw, st_off + p_buf * 0x10)[0]

        pts = np.zeros((vcnt, 3), dtype=np.float32)
        for i in range(vcnt):
            o = off + i * stride + p_off
            if p_fmt == 0x1805:
                pts[i] = struct.unpack_from('<3f', raw, o)
            elif p_fmt == 0x1505:
                pts[i] = np.frombuffer(raw[o : o + 6], dtype=np.float16).astype(np.float32)
            else:
                raise ValueError(f'Unsupported _p0 fmt {p_fmt:#x}')

        is_rug_shape = 'mat13' in sname
        y_lo = 1.00 if is_rug_shape else Y_MIN
        in_box = (
            (pts[:, 0] >= X_MIN) & (pts[:, 0] <= X_MAX) &
            (pts[:, 1] >= y_lo)  & (pts[:, 1] <= Y_MAX) &
            (pts[:, 2] >= Z_MIN) & (pts[:, 2] <= Z_MAX)
        )
        # Also catch bottom endpoints of table/chair legs touching floor (Y in [0.35, 0.42])
        # when connected to a vertex inside the box (handled by checking `any` vertex in_box!).
        shape_removed = 0
        rm_pts = []
        for mi in range(mesh_cnt):
            mp = meshes_off + mi * 0x38
            idx_off = struct.unpack_from('<I', raw, mp + 0x20)[0]
            idx_fmt = struct.unpack_from('<I', raw, mp + 0x28)[0]
            idx_cnt = struct.unpack_from('<I', raw, mp + 0x2C)[0]
            first_v = struct.unpack_from('<I', raw, mp + 0x30)[0]
            ioff = buf_data + idx_off
            elem_sz = 2 if idx_fmt == 1 else 4
            fmt_ch = '<3H' if idx_fmt == 1 else '<3I'
            for t in range(0, idx_cnt, 3):
                a, b, c = struct.unpack_from(fmt_ch, raw, ioff + t * elem_sz)
                va, vb, vc = a + first_v, b + first_v, c + first_v
                if va < vcnt and vb < vcnt and vc < vcnt:
                    if in_box[va] or in_box[vb] or in_box[vc]:
                        # Safety check: never remove a triangle whose centroid is far outside the box
                        cent = (pts[va] + pts[vb] + pts[vc]) / 3.0
                        if (X_MIN - 0.3 <= cent[0] <= X_MAX + 0.3 and
                            0.35 <= cent[1] <= Y_MAX + 0.2 and
                            Z_MIN - 0.3 <= cent[2] <= Z_MAX + 0.3):
                            if is_rug_shape and cent[1] < 0.9:
                                continue
                            struct.pack_into(fmt_ch, raw, ioff + t * elem_sz, 0, 0, 0)
                            shape_removed += 1
                            rm_pts.append(cent)
        if shape_removed:
            arr = np.array(rm_pts)
            mn, mx = arr.min(axis=0), arr.max(axis=0)
            print(f'  [{si:2d}] {sname:46s} removed {shape_removed:4d} tris (LODs={mesh_cnt}) cent=[({mn[0]:.2f},{mn[1]:.2f},{mn[2]:.2f})..({mx[0]:.2f},{mx[1]:.2f},{mx[2]:.2f})]')
            total_removed += shape_removed

    print(f'  Total removed triangles across HouseSet: {total_removed}')
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    open(out_path, 'wb').write(oead.yaz0.compress(bytes(raw)))


# ---------------------------------------------------------------------------
# 2. Scale TwnObj_Village_IchikaraShopTable_A_01 cleanly in-place inside cloned BFRES
# ---------------------------------------------------------------------------
def build_scaled_table_bfres(out_folder_name: str, sx: float, sy: float, sz: float, extend_legs_y: float | None = None):
    src_bfres = os.path.join(ROMFS, 'Model', 'TwnObj_Village_IchikaraFurniture_A.sbfres')
    src_tex = os.path.join(ROMFS, 'Model', 'TwnObj_Village_IchikaraFurniture_A.Tex.sbfres')
    raw = bytearray(oead.yaz0.decompress(open(src_bfres, 'rb').read()))

    fmdl_off = struct.unpack_from('<Q', raw, 0x28)[0]
    buf_info = struct.unpack_from('<Q', raw, 0x90)[0]
    buf_data = struct.unpack_from('<Q', raw, buf_info + 8)[0]

    # Locate TwnObj_Village_IchikaraShopTable_A_01 FMDL
    target_m = None
    idx = 0
    while fmdl_off + (idx + 1) * 0x78 <= len(raw) and raw[fmdl_off + idx * 0x78 : fmdl_off + idx * 0x78 + 4] == b'FMDL':
        m = fmdl_off + idx * 0x78
        if read_fres_str(raw, struct.unpack_from('<Q', raw, m + 0x10)[0]) == 'TwnObj_Village_IchikaraShopTable_A_01':
            target_m = m
            break
        idx += 1
    assert target_m is not None, 'ShopTable FMDL not found!'

    fvtx_off = struct.unpack_from('<Q', raw, target_m + 0x28)[0]
    fshp_off = struct.unpack_from('<Q', raw, target_m + 0x30)[0]
    fvtx_cnt, fshp_cnt, fmat_cnt = struct.unpack_from('<HHH', raw, target_m + 0x68)

    # Native center offset of ShopTable wood: X=[-2.900, 2.912] -> cx=+0.006; Z=[-1.027, 0.979] -> cz=-0.024
    CX_SHIFT = 0.006
    CZ_SHIFT = -0.024

    overall_mn = np.array([1e9, 1e9, 1e9], dtype=np.float64)
    overall_mx = np.array([-1e9, -1e9, -1e9], dtype=np.float64)
    scaled_fvtx = set()

    for si in range(fshp_cnt):
        so = fshp_off + si * 0x70
        sname = read_fres_str(raw, struct.unpack_from('<Q', raw, so + 0x10)[0])
        vidx = struct.unpack_from('<H', raw, so + 0x62)[0]
        if vidx not in scaled_fvtx:
            scaled_fvtx.add(vidx)
            vo = fvtx_off + vidx * 0x60
            attr_off = struct.unpack_from('<Q', raw, vo + 0x10)[0]
            sz_off = struct.unpack_from('<Q', raw, vo + 0x38)[0]
            st_off = struct.unpack_from('<Q', raw, vo + 0x40)[0]
            vstart = struct.unpack_from('<I', raw, vo + 0x50)[0]
            nattr = raw[vo + 0x54]
            vcnt = struct.unpack_from('<I', raw, vo + 0x58)[0]
            p_buf = p_off = p_fmt = 0
            for a in range(nattr):
                ao = attr_off + a * 0x10
                if read_fres_str(raw, struct.unpack_from('<Q', raw, ao)[0]) == '_p0':
                    p_fmt = struct.unpack_from('<I', raw, ao + 8)[0]
                    p_off = struct.unpack_from('<H', raw, ao + 0xC)[0]
                    p_buf = struct.unpack_from('<H', raw, ao + 0xE)[0]
            off = buf_data + vstart
            for bi in range(p_buf):
                bsz = struct.unpack_from('<I', raw, sz_off + bi * 0x10)[0]
                off = ((off - buf_data + bsz + 7) // 8) * 8 + buf_data
            stride = struct.unpack_from('<I', raw, st_off + p_buf * 0x10)[0]

            s_mn = np.array([1e9, 1e9, 1e9], dtype=np.float64)
            s_mx = np.array([-1e9, -1e9, -1e9], dtype=np.float64)
            for i in range(vcnt):
                o = off + i * stride + p_off
                if p_fmt == 0x1805:
                    x, y, z = struct.unpack_from('<3f', raw, o)
                elif p_fmt == 0x1505:
                    x, y, z = np.frombuffer(raw[o : o + 6], dtype=np.float16).astype(np.float32)
                else:
                    raise ValueError(f'Unknown _p0 fmt {p_fmt:#x}')
                nx = (float(x) - CX_SHIFT) * sx
                ny = float(y) * sy
                if extend_legs_y is not None and y < 0.05:
                    ny = extend_legs_y
                nz = (float(z) - CZ_SHIFT) * sz
                if p_fmt == 0x1805:
                    struct.pack_into('<3f', raw, o, nx, ny, nz)
                elif p_fmt == 0x1505:
                    raw[o : o + 6] = np.array([nx, ny, nz], dtype=np.float16).tobytes()
                s_mn = np.minimum(s_mn, [nx, ny, nz])
                s_mx = np.maximum(s_mx, [nx, ny, nz])

            # Update FSHP bounding box (center + extent) & radii for all LODs/nodes
            bbox_off = struct.unpack_from('<Q', raw, so + 0x40)[0]
            radii_off = struct.unpack_from('<Q', raw, so + 0x48)[0]
            mesh_cnt = raw[so + 0x67]
            # First bounding box is root AABB (submesh nodes follow if any; scale every 6-float AABB)
            cx, cy, cz, ex, ey, ez = struct.unpack_from('<6f', raw, bbox_off)
            nc = (s_mn + s_mx) * 0.5
            ne = (s_mx - s_mn) * 0.5
            struct.pack_into('<6f', raw, bbox_off, nc[0], nc[1], nc[2], ne[0], ne[1], ne[2])
            # Update bounding sphere radii for each mesh LOD
            rad = float(np.linalg.norm(ne)) + 0.5
            for mi in range(mesh_cnt):
                struct.pack_into('<f', raw, radii_off + mi * 4, rad)

            overall_mn = np.minimum(overall_mn, s_mn)
            overall_mx = np.maximum(overall_mx, s_mx)

    os.makedirs(os.path.join(OUT_BASE, 'Model'), exist_ok=True)
    out_bfres = os.path.join(OUT_BASE, 'Model', f'{out_folder_name}.sbfres')
    out_tex = os.path.join(OUT_BASE, 'Model', f'{out_folder_name}.Tex.sbfres')
    open(out_bfres, 'wb').write(oead.yaz0.compress(bytes(raw)))
    open(out_tex, 'wb').write(open(src_tex, 'rb').read())
    sz_v = overall_mx - overall_mn
    print(f'  Built {out_folder_name}.sbfres: X=[{overall_mn[0]:.3f},{overall_mx[0]:.3f}] Y=[{overall_mn[1]:.3f},{overall_mx[1]:.3f}] Z=[{overall_mn[2]:.3f},{overall_mx[2]:.3f}] ({sz_v[0]:.2f}L x {sz_v[1]:.2f}H x {sz_v[2]:.2f}W)')
    return overall_mn, overall_mx


# ---------------------------------------------------------------------------
# 3. Build MapDynamicPassive .sbactorpack with exact Fixed EntityGround box collider
# ---------------------------------------------------------------------------
def build_table_actorpack(actor_name: str, model_folder: str, box_w: float, box_h: float, box_d: float, y_bottom: float = 0.0):
    # Clone ActorLink & ModelList from vanilla TwnObj_Village_IchikaraShopTable_A_01
    van_pack = os.path.join(ROMFS, 'Actor', 'Pack', 'TwnObj_Village_IchikaraShopTable_A_01.sbactorpack')
    van_sarc = oead.Sarc(oead.yaz0.decompress(open(van_pack, 'rb').read()))

    # Clone LifeCondition Landmark200m from Second Wind's TableSet_B_01C (or vanilla)
    lc_bytes = None
    for p in [
        os.path.join(SWMM_OV, 'Actor', 'Pack', 'TwnObj_HyruleCastleObject_TableSet_B_01C.sbactorpack'),
        os.path.join(ROMFS, 'Actor', 'Pack', 'TwnObj_Village_HatenoHouse_A_L_03.sbactorpack'),
    ]:
        if os.path.exists(p):
            s = oead.Sarc(oead.yaz0.decompress(open(p, 'rb').read()))
            for f in s.get_files():
                if f.name.endswith('.blifecondition'):
                    lc_name = os.path.splitext(os.path.basename(f.name))[0]
                    lc_path = f.name
                    lc_bytes = bytes(f.data)
                    break
        if lc_bytes:
            break

    # 3a. ActorLink (.bxml)
    bxml = oead.aamp.ParameterIO.from_binary(van_sarc.get_file('Actor/ActorLink/TwnObj_Village_IchikaraShopTable_A_01.bxml').data)
    lt = bxml.objects['LinkTarget'].params
    lt['ProfileUser'] = oead.aamp.Parameter('MapDynamicPassive')
    lt['ModelUser'] = oead.aamp.Parameter(actor_name)
    lt['PhysicsUser'] = oead.aamp.Parameter(actor_name)
    lt['LifeConditionUser'] = oead.aamp.Parameter(lc_name)
    lt['ActorScale'] = oead.aamp.Parameter(1.0)

    # 3b. ModelList (.bmodellist)
    ml = oead.aamp.ParameterIO.from_binary(van_sarc.get_file('Actor/ModelList/TwnObj_Village_IchikaraShopTable_A_01.bmodellist').data)
    md0 = ml.lists['ModelData'].lists['ModelData_0']
    md0.objects['Base'].params['Folder'] = oead.aamp.Parameter(oead.FixedSafeString64(model_folder))
    md0.lists['Unit'].objects['Unit_0'].params['UnitName'] = oead.aamp.Parameter(oead.FixedSafeString64('TwnObj_Village_IchikaraShopTable_A_01'))

    # 3c. Physics (.bphysics): clone DgnObj_BeltConveyor_DLC.bphysics Fixed box template!
    bc_pack = os.path.join(ROMFS, 'Actor', 'Pack', 'DgnObj_BeltConveyor_DLC.sbactorpack')
    bc_sarc = oead.Sarc(oead.yaz0.decompress(open(bc_pack, 'rb').read()))
    bp = oead.aamp.ParameterIO.from_binary(bc_sarc.get_file('Actor/Physics/DgnObj_BeltConveyor_DLC.bphysics').data)
    ps = bp.lists['ParamSet']
    # Disable contact_info and remove RigidContactInfo list
    for _, obj in ps.objects.items():
        obj.params['use_rigid_body_set_num'] = oead.aamp.Parameter(oead.S32(1))
        obj.params['use_contact_info'] = oead.aamp.Parameter(False)
    if 'RigidContactInfo' in ps.lists:
        del ps.lists['RigidContactInfo']

    rbs0 = ps.lists['RigidBodySet'].lists['RigidBodySet_0']
    for _, obj in rbs0.objects.items():
        obj.params['num'] = oead.aamp.Parameter(oead.S32(1))
    # Remove second rigid body (hash 882113641 = RigidBody_1)
    for k in list(rbs0.lists.keys()):
        if k != 'RigidBody_0':
            del rbs0.lists[k]

    cy = y_bottom + box_h * 0.5
    rb0 = rbs0.lists['RigidBody_0']
    for k, obj in rb0.objects.items():
        if k == 'ShapeParam_0':
            obj.params['shape_type'] = oead.aamp.Parameter(oead.FixedSafeString32('box'))
            obj.params['convex_radius'] = oead.aamp.Parameter(0.02)
            obj.params['rotate'] = oead.aamp.Parameter(vec3(0.0, 0.0, 0.0))
            obj.params['translate_0'] = oead.aamp.Parameter(vec3(0.0, cy, 0.0))
            obj.params['translate_1'] = oead.aamp.Parameter(vec3(box_w, box_h, box_d))
            obj.params['material'] = oead.aamp.Parameter(oead.FixedSafeString32('Wood'))
            obj.params['sub_material'] = oead.aamp.Parameter(oead.FixedSafeString32('Wood'))
            obj.params['wall_code'] = oead.aamp.Parameter(oead.FixedSafeString32('None'))
            obj.params['floor_code'] = oead.aamp.Parameter(oead.FixedSafeString32('None'))
        else:
            obj.params['rigid_body_name'] = oead.aamp.Parameter(oead.FixedSafeString64('Body'))
            obj.params['volume'] = oead.aamp.Parameter(float(box_w * box_h * box_d))
            obj.params['center_of_mass'] = oead.aamp.Parameter(vec3(0.0, cy, 0.0))
            obj.params['bounding_center'] = oead.aamp.Parameter(vec3(0.0, cy, 0.0))
            obj.params['bounding_extents'] = oead.aamp.Parameter(vec3(box_w, box_h, box_d))
            obj.params['motion_type'] = oead.aamp.Parameter(oead.FixedSafeString32('Fixed'))
            obj.params['layer'] = oead.aamp.Parameter(oead.FixedSafeString32('EntityGround'))
            obj.params['no_hit_ground'] = oead.aamp.Parameter(False)
            obj.params['no_char_standing_on'] = oead.aamp.Parameter(False)
            obj.params['navmesh'] = oead.aamp.Parameter(oead.FixedSafeString32('STATIC_WALKABLE_AND_CUTTING'))
            for drop_k in ('contact_point_info', 'collision_info'):
                if drop_k in obj.params:
                    del obj.params[drop_k]

    writer = oead.SarcWriter(endian=oead.Endianness.Little)
    writer.files[f'Actor/ActorLink/{actor_name}.bxml'] = bytes(bxml.to_binary())
    writer.files[f'Actor/ModelList/{actor_name}.bmodellist'] = bytes(ml.to_binary())
    writer.files[f'Actor/Physics/{actor_name}.bphysics'] = bytes(bp.to_binary())
    writer.files[lc_path] = lc_bytes
    _, sarc_bytes = writer.write()

    out_p = os.path.join(OUT_BASE, 'Actor', 'Pack', f'{actor_name}.sbactorpack')
    os.makedirs(os.path.dirname(out_p), exist_ok=True)
    open(out_p, 'wb').write(oead.yaz0.compress(bytes(sarc_bytes)))
    print(f'  Built {actor_name}.sbactorpack (box={box_w:.3f} x {box_h:.3f} x {box_d:.3f}, topY={y_bottom + box_h:.3f})')


# ---------------------------------------------------------------------------
# 4. Build ActorInfo.product.sbyml (vanilla + ONLY our 2 new actors)
# ---------------------------------------------------------------------------
def build_actor_info(entries: list[tuple[str, str, np.ndarray, np.ndarray]]):
    van_ai_p = os.path.join(ROMFS, 'Actor', 'ActorInfo.product.sbyml')
    ai = oead.byml.from_binary(oead.yaz0.decompress(open(van_ai_p, 'rb').read()))
    hashes = list(ai['Hashes'])
    actors = list(ai['Actors'])

    # Map existing unsigned hash -> actor
    by_hash = {}
    for h, a in zip(hashes, actors):
        uh = int(h) & 0xFFFFFFFF
        by_hash[uh] = a

    for actor_name, model_folder, mn, mx in entries:
        h = zlib.crc32(actor_name.encode('utf-8')) & 0xFFFFFFFF
        ext = mx - mn
        rad = float(math.hypot(ext[0] * 0.5, ext[2] * 0.5)) + 0.5
        ent = oead.byml.Hash({
            'aabbMax': oead.byml.Hash({'X': oead.F32(mx[0]), 'Y': oead.F32(mx[1]), 'Z': oead.F32(mx[2])}),
            'aabbMin': oead.byml.Hash({'X': oead.F32(mn[0]), 'Y': oead.F32(mn[1]), 'Z': oead.F32(mn[2])}),
            'bfres': model_folder,
            'boundingForTraverse': oead.F32(rad),
            'bugMask': oead.S32(0),
            'cursorOffsetY': oead.F32(0.5),
            'instSize': oead.S32(180000),
            'mainModel': 'TwnObj_Village_IchikaraShopTable_A_01',
            'name': actor_name,
            'profile': 'MapDynamicPassive',
            'sortKey': oead.S32(3),
            'yLimitAlgorithm': 'NoLimit',
        })
        by_hash[h] = ent
        print(f'  Added ActorInfo entry: {actor_name} (CRC32={h:#010x})')

    sorted_keys = sorted(by_hash.keys())
    new_hashes = oead.byml.Array([oead.S32(k) if k < 0x80000000 else oead.U32(k) for k in sorted_keys])
    new_actors = oead.byml.Array([by_hash[k] for k in sorted_keys])
    ai['Hashes'] = new_hashes
    ai['Actors'] = new_actors

    out_p = os.path.join(OUT_BASE, 'Actor', 'ActorInfo.product.sbyml')
    os.makedirs(os.path.dirname(out_p), exist_ok=True)
    open(out_p, 'wb').write(oead.yaz0.compress(oead.byml.to_binary(ai, big_endian=False)))


# ---------------------------------------------------------------------------
# 5. Patch I-7_Dynamic.smubin (vanilla base + vanilla DLC -> SWMM merges with Second Wind!)
# ---------------------------------------------------------------------------
def patch_i7_dynamic(src_path: str, out_path: str):
    doc = oead.byml.from_binary(oead.yaz0.decompress(open(src_path, 'rb').read()))
    objs = doc['Objs']

    # Verify our new HashIds don't collide
    existing_ids = {int(o.get('HashId', 0)) & 0xFFFFFFFF for o in objs}
    ID_IN  = 0xED100001 # 3977248769
    ID_OUT = 0xED100002 # 3977248770
    assert ID_IN not in existing_ids and ID_OUT not in existing_ids

    # Nudge the tiny liftable rock Obj_LiftRockWhite_A_01 (id=2670470141) out from under the outdoor banquet table
    for o in objs:
        if int(o.get('HashId', 0)) == 2670470141:
            rx, ry, rz = local_to_world(12.0, -0.36, 17.5)
            o['Translate'] = oead.byml.Array([oead.F32(rx), oead.F32(ry), oead.F32(rz)])
            print(f'  Moved pebble rock 2670470141 aside to ({rx:.2f}, {ry:.2f}, {rz:.2f})')

    # Indoor table: centered on Link's House living room rug at local (-3.19, 0.37, +0.19)
    # Rotated 90 deg from house so 4.53m length runs along Z (front-to-back) and 2.37m width along X!
    ix, iy, iz = local_to_world(-3.19, 0.370, 0.19)
    in_rot = HOUSE_ROT - math.pi * 0.5  # 1.273883 rad (same axis as ShieldBase / BowBase!)
    objs.append(oead.byml.Hash({
        'HashId': oead.U32(ID_IN),
        'Rotate': oead.F32(in_rot),
        'SRTHash': oead.S32(101010101),
        'Translate': oead.byml.Array([oead.F32(ix), oead.F32(iy), oead.F32(iz)]),
        'UnitConfigName': 'TwnObj_LinkHouseTable_In',
    }))

    # Huge outdoor table: centered on the flat front grassy lawn at local (+5.50, -0.46, +18.80)
    # Parallel to the front fence & house!
    ox, oy, oz = local_to_world(5.50, -0.46, 18.80)
    objs.append(oead.byml.Hash({
        'HashId': oead.U32(ID_OUT),
        'Rotate': oead.F32(HOUSE_ROT),
        'SRTHash': oead.S32(101010102),
        'Translate': oead.byml.Array([oead.F32(ox), oead.F32(oy), oead.F32(oz)]),
        'UnitConfigName': 'TwnObj_LinkHouseTable_Out',
    }))

    print(f'  Placed TwnObj_LinkHouseTable_In  at world ({ix:.3f}, {iy:.3f}, {iz:.3f}) rot={in_rot:.4f}')
    print(f'  Placed TwnObj_LinkHouseTable_Out at world ({ox:.3f}, {oy:.3f}, {oz:.3f}) rot={HOUSE_ROT:.4f}')
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    open(out_path, 'wb').write(oead.yaz0.compress(oead.byml.to_binary(doc, big_endian=False)))


def main():
    # Step 1: Clear old indoor table + clutter
    build_cleared_houseset(os.path.join(OUT_BASE, 'Model', 'TwnObj_Village_Hateno_A-35.sbfres'))

    # Step 2: Build scaled indoor & huge outdoor table BFRES models
    print('\n=== Step 2: Building scaled table BFRES models ===')
    mn_in, mx_in = build_scaled_table_bfres('TwnObj_LinkHouseTable_In', sx=0.78, sy=0.875, sz=1.18, extend_legs_y=None)
    mn_out, mx_out = build_scaled_table_bfres('TwnObj_LinkHouseTable_Out', sx=1.80, sy=0.96, sz=1.85, extend_legs_y=-0.35)

    # Step 3: Build .sbactorpacks with exact Fixed EntityGround Wood box colliders
    print('\n=== Step 3: Building table ActorPacks ===')
    in_w = float(mx_in[0] - mn_in[0])
    in_h = float(mx_in[1] - 0.0) # visual top is at mx_in[1], floor at 0.0
    in_d = float(mx_in[2] - mn_in[2])
    build_table_actorpack('TwnObj_LinkHouseTable_In', 'TwnObj_LinkHouseTable_In', in_w, in_h, in_d, y_bottom=0.0)

    out_w = float(mx_out[0] - mn_out[0])
    out_h = float(mx_out[1] - 0.0) # visual top is at mx_out[1], ground reference at 0.0
    out_d = float(mx_out[2] - mn_out[2])
    build_table_actorpack('TwnObj_LinkHouseTable_Out', 'TwnObj_LinkHouseTable_Out', out_w, out_h, out_d, y_bottom=0.0)

    # Step 4: Build ActorInfo.product.sbyml
    print('\n=== Step 4: Building ActorInfo.product.sbyml ===')
    build_actor_info([
        ('TwnObj_LinkHouseTable_In', 'TwnObj_LinkHouseTable_In', mn_in, mx_in),
        ('TwnObj_LinkHouseTable_Out', 'TwnObj_LinkHouseTable_Out', mn_out, mx_out),
    ])

    # Step 5: Patch I-7_Dynamic.smubin (both base and AOC1)
    print('\n=== Step 5: Patching I-7_Dynamic.smubin ===')
    patch_i7_dynamic(
        os.path.join(ROMFS, 'Map', 'MainField', 'I-7', 'I-7_Dynamic.smubin'),
        os.path.join(OUT_BASE, 'Map', 'MainField', 'I-7', 'I-7_Dynamic.smubin'),
    )
    patch_i7_dynamic(
        os.path.join(AOC1, 'Map', 'MainField', 'I-7', 'I-7_Dynamic.smubin'),
        os.path.join(OUT_AOC, 'Map', 'MainField', 'I-7', 'I-7_Dynamic.smubin'),
    )

    # Step 6: Zip into Switch Atmosphere mod package for SWMM+
    print('\n=== Step 6: Packaging Link_House_Tables_Switch.zip ===')
    with zipfile.ZipFile(OUT_ZIP, 'w', zipfile.ZIP_DEFLATED) as zf:
        for dirpath, _, filenames in os.walk(OUT_DIR):
            for fn in sorted(filenames):
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, OUT_DIR).replace('\\', '/')
                zf.write(full, rel)
                print(f'  + {rel} ({os.path.getsize(full):,} B)')
    print(f'\nDONE -> {OUT_ZIP} ({os.path.getsize(OUT_ZIP):,} B)')


if __name__ == '__main__':
    main()
