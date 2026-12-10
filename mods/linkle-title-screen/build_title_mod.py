"""Clean up Linkle_Edited_v2 transparent splash elements and pack into Switch v1.9.0 Pack/Title.pack."""
import os
import shutil
import struct
import subprocess
import tempfile
import numpy as np
import oead
from PIL import Image

ROOT = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind'
ROMFS = os.path.join(ROOT, 'extracted', 'romfs')
TEXCONV = os.path.join(ROOT, 'tools-mod', 'texconv.exe')
V2_DIR = r'C:\Users\etert\Desktop\BOTW_Menu_Art\Linkle_Edited_v2'
OUT_ROOT = os.path.join(ROOT, 'mods-src', 'linkle-title-screen')
CLEAN_DIR = os.path.join(OUT_ROOT, 'cleaned')
MOD_DIR = os.path.join(OUT_ROOT, 'Linkle_Title_Screen_Switch')
os.makedirs(CLEAN_DIR, exist_ok=True)
os.makedirs(os.path.join(MOD_DIR, 'romfs', 'Pack'), exist_ok=True)

def div_up(a, b): return (a + b - 1) // b
def round_up(a, b): return div_up(a, b) * b

def tegra_addr(x, y, wb, bpe, bh):
    gobs_per_row = div_up(wb * bpe, 64)
    xb = x * bpe
    gob = (y // (8 * bh)) * 512 * bh * gobs_per_row + (xb // 64) * 512 * bh + ((y % (8 * bh)) // 8) * 512
    return gob + ((xb % 64) // 32) * 256 + ((y % 8) // 2) * 64 + ((xb % 32) // 16) * 32 + (y % 2) * 16 + (xb % 16)

def swizzle_bc3(linear_blocks, w, h, bh):
    wb = div_up(w, 4)
    hb = div_up(h, 4)
    bpe = 16  # BC3 = 16 bytes per 4x4 block
    pitch = round_up(wb * bpe, 64)
    out = bytearray(pitch * round_up(hb, bh * 8))
    for y in range(hb):
        for x in range(wb):
            src = (y * wb + x) * bpe
            dst = tegra_addr(x, y, wb, bpe, bh)
            out[dst:dst+bpe] = linear_blocks[src:src+bpe]
    return bytes(out)

def clean_alpha_fringe(img: Image.Image, remove_light_sky_smudge=False, remove_sunset_ghost_boot=False) -> Image.Image:
    """Remove low-alpha halo/fringe and specific stray artifacts while preserving exact pixel alignment."""
    arr = np.array(img.convert('RGBA'), dtype=np.float32)
    r, g, b, a = arr[:,:,0], arr[:,:,1], arr[:,:,2], arr[:,:,3]

    # 1. Zero out very faint stray alpha dust (< 18/255)
    a = np.where(a < 18.0, 0.0, a)

    # 2. Specific cleanup for Overlook foreground: faint sky smudge in upper right (y < 520, x > 1160)
    if remove_light_sky_smudge:
        a[:520, 1160:] = 0.0

    # 3. Specific cleanup for Sunset Rock foreground: faint blue ghost silhouette right of Linkle's right leg
    # Linkle stands around x=580..750, y=50..440; ghost boot is cool blue-white pixels right of her calf/boot
    if remove_sunset_ghost_boot:
        # Check region around her lower legs (y=280..430, x=630..760): remove pale desaturated blue-white pixels
        sub_r = r[280:435, 630:760]
        sub_g = g[280:435, 630:760]
        sub_b = b[280:435, 630:760]
        sub_a = a[280:435, 630:760]
        # Ghost leg is distinctly blueish (b > r + 15) and semi-transparent or light blue-gray
        ghost = (sub_b > sub_r + 18) & (sub_b > 110) & ((sub_a < 235) | (sub_g > sub_r + 8))
        a[280:435, 630:760] = np.where(ghost, 0.0, sub_a)

    # 4. Decontaminate white/bright-sky matte bleed on semi-transparent edge pixels (18 <= a < 220)
    # Undo premultiplied white/light-blue background slightly so edges don't glow gray/white in-game
    semi = (a >= 18.0) & (a < 220.0)
    # Remove overly bright gray/white/sky-blue halo pixels at low alpha
    halo = semi & (a < 110.0) & (((r + g + b) / 3.0 > 180.0) | ((b > r + 25.0) & (b > 140.0)))
    a = np.where(halo, 0.0, a)

    # Zero RGB where alpha == 0 (prevents BC3 block color bleeding from transparent pixels!)
    zero_mask = (a == 0.0)
    r = np.where(zero_mask, 0.0, r)
    g = np.where(zero_mask, 0.0, g)
    b = np.where(zero_mask, 0.0, b)

    out = np.stack([r, g, b, a], axis=-1).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')

def encode_bc3_linear(png_path: str, work_dir: str) -> bytes:
    cmd = [TEXCONV, '-f', 'BC3_UNORM_SRGB', '-m', '1', '-y', '-o', work_dir, png_path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'texconv failed on {png_path}: {r.stdout}\n{r.stderr}')
    dds_path = os.path.join(work_dir, os.path.splitext(os.path.basename(png_path))[0] + '.dds')
    raw = open(dds_path, 'rb').read()
    assert raw[:4] == b'DDS '
    # Check if DX10 extended header is present (fourCC at offset 0x54 == 'DX10')
    fourcc = raw[0x54:0x58]
    data_off = 0x94 if fourcc == b'DX10' else 0x80
    return raw[data_off:]

# Map BNTX texture name -> (source file, clean flags)
REPLACEMENTS = {
    'TitleBGLink_00^q':  ('BOTW_Menu_Link_Climbing_Transparent_Girl.png',            dict()),
    'TitleBGMainA_01^q': ('BOTW_Menu_Sunset_Rock_Foreground_Transparent_Girl.png',   dict(remove_sunset_ghost_boot=True)),
    'TitleBGMainB_01^q': ('BOTW_Menu_Overlook_Foreground_Transparent_Girl.png',      dict(remove_light_sky_smudge=True)),
    'TitleBG_01^q':      ('BOTW_Menu_TitleBG_01_Girl.png',                           dict()),
    'TitleBG_02^q':      ('BOTW_Menu_TitleBG_02_Girl.png',                           dict()),
    'TitleBG_04^q':      ('BOTW_Menu_TitleBG_04_Girl.png',                           dict()),
}

# Load Title.pack -> Layout/Title.sblarc -> timg/__Combined.bntx
tpack_path = os.path.join(ROMFS, 'Pack', 'Title.pack')
tpack = oead.Sarc(open(tpack_path, 'rb').read())
sblarc_raw = oead.yaz0.decompress(tpack.get_file('Layout/Title.sblarc').data)
sblarc = oead.Sarc(sblarc_raw)
bntx = bytearray(sblarc.get_file('timg/__Combined.bntx').data)

count = struct.unpack_from('<I', bntx, 0x24)[0]
info_ptrs_off = struct.unpack_from('<Q', bntx, 0x28)[0]

with tempfile.TemporaryDirectory() as tmp:
    replaced = 0
    for i in range(count):
        brti = struct.unpack_from('<Q', bntx, info_ptrs_off + i * 8)[0]
        fmt = struct.unpack_from('<I', bntx, brti + 0x1c)[0]
        w, h = struct.unpack_from('<II', bntx, brti + 0x24)
        bh = 1 << struct.unpack_from('<I', bntx, brti + 0x34)[0]
        mip_arr_off = struct.unpack_from('<Q', bntx, brti + 0x70)[0]
        data_off = struct.unpack_from('<Q', bntx, mip_arr_off)[0]
        name_ptr = struct.unpack_from('<Q', bntx, brti + 0x60)[0]
        nlen = struct.unpack_from('<H', bntx, name_ptr)[0]
        tname = bntx[name_ptr+2:name_ptr+2+nlen].decode('ascii')

        if tname in REPLACEMENTS:
            assert fmt == 0x1c06, f'Expected BC3_SRGB (0x1c06) for {tname}, got {fmt:#x}'
            src_fn, clean_kw = REPLACEMENTS[tname]
            src_img = Image.open(os.path.join(V2_DIR, src_fn))
            if src_img.size != (w, h):
                src_img = src_img.resize((w, h), Image.Resampling.LANCZOS)
            cleaned = clean_alpha_fringe(src_img, **clean_kw)
            clean_png = os.path.join(CLEAN_DIR, f'{tname.replace("^", "_")}.png')
            cleaned.save(clean_png)

            lin = encode_bc3_linear(clean_png, tmp)
            swiz = swizzle_bc3(lin, w, h, bh)
            # Verify destination fits inside existing allocated buffer
            assert data_off + len(swiz) <= len(bntx), f'Overflow for {tname}'
            bntx[data_off:data_off+len(swiz)] = swiz
            print(f'[OK] Replaced {tname:20s} ({w}x{h}, bh={bh}, {len(swiz)} bytes @ {data_off:#x})')
            replaced += 1

assert replaced == len(REPLACEMENTS), f'Only replaced {replaced}/{len(REPLACEMENTS)}'

# Repack Title.sblarc (Yaz0 compressed) and Title.pack (uncompressed SARC)
sblarc_w = oead.SarcWriter.from_sarc(sblarc)
sblarc_w.files['timg/__Combined.bntx'] = bytes(bntx)
_, new_sblarc_uncomp = sblarc_w.write()
new_sblarc = oead.yaz0.compress(new_sblarc_uncomp)

tpack_w = oead.SarcWriter.from_sarc(tpack)
tpack_w.files['Layout/Title.sblarc'] = new_sblarc
_, new_tpack = tpack_w.write()

out_tpack = os.path.join(MOD_DIR, 'romfs', 'Pack', 'Title.pack')
open(out_tpack, 'wb').write(new_tpack)
print(f'\nWrote Switch Title.pack mod: {out_tpack} ({len(new_tpack)} bytes)')

# Also set Savage Wind launcher splash.png for both app-windows and SavageWindRecomp source build
splash_src = os.path.join(V2_DIR, 'BOTW_Menu_Overlook_Full_Girl.png')
for dst in [
    os.path.join(ROOT, 'app-windows', 'Savage Wind', 'splash.png'),
    os.path.join(ROOT, 'SavageWindRecomp', 'splash.png'),
]:
    shutil.copy2(splash_src, dst)
    print(f'Copied launcher splash.png -> {dst}')
