"""Build Mushroom Skewer (Item_Cook_A_01) in Blender 4.3 matching BotW's icon and painterly cel-shaded art style.

Outputs:
  - Item_Cook_A_01.blend          (editable Blender source file)
  - Item_Cook_A_01.obj            (triangulated game-ready mesh in BotW Y-up meters, single material Mt_Body)
  - Item_Cook_A_01_Alb.png        (256x256 sRGB painterly albedo texture)
  - Item_Cook_A_01_Nrm.png        (128x128 tangent-space normal map)
  - Item_Cook_A_01_Spm.png        (128x128 grayscale specular/gloss mask)
  - preview_render.png            (512x512 studio preview matching icon angle)
"""
import math
import os
import sys
sys.path.append(r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\tools-mod\venv\Lib\site-packages')
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

OUT_DIR = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\mods-src\dish-3d-demo\blender_out'
os.makedirs(OUT_DIR, exist_ok=True)

# Reset scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------------------
# Procedural BotW-style painterly texture generator (exact UV atlas layout!)
# Each mesh component gets its own clean non-overlapping UV tile in [0,1]^2:
#   Tile layout (3x3 grid of clean tiles in 512x512 -> downsampled to 256x256 for crisp AA):
#     (0,2) Bamboo skewer stick         (1,2) Spotted Brown Hyrule Shroom cap
#     (2,2) Dark Purple Ribbed Truffle  (0,1) Terracotta Orange Shroom cap + gills
#     (1,1) Golden Honey/Zap Shroom cap (2,1) Rust-Red Spotted Shroom cap
#     (0,0) Cream Mushroom Slices       (1,0) Roasted underside / dark gill rims
# ---------------------------------------------------------------------------
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 512  # paint at 2x then LANCZOS downsample to 256x256 for crisp anti-aliased BotW look
alb = Image.new('RGB', (S, S), (90, 65, 45))
nrm = Image.new('RGB', (S, S), (128, 128, 255))
spm = Image.new('L',   (S, S), 70)

T = S // 3  # 170 px per tile (col in 0..2, row in 0..2; PIL y=0 is top = UV v=1!)

def tile_box(col, row):
    """Return PIL pixel box (x0, y0, x1, y1) for UV grid cell (col, row) where row=2 is top (v in 2/3..1)."""
    x0 = col * T
    y0 = (2 - row) * T
    return x0, y0, x0 + T, y0 + T

def paint_radial_cap(col, row, center_rgb, mid_rgb, edge_rgb, spots=None, ribs=0, gills=False, spec_val=150):
    x0, y0, x1, y1 = tile_box(col, row)
    yy, xx = np.mgrid[0:T, 0:T]
    u = xx / float(T - 1)  # 0..1 around circumference
    v = 1.0 - yy / float(T - 1)  # 0=bottom/underside, 1=cap top center

    # Base gradient from underside (v < 0.35) to cap rim (v ~ 0.45) to cap dome (v = 1.0)
    img_arr = np.zeros((T, T, 3), dtype=np.float32)
    nrm_arr = np.zeros((T, T, 3), dtype=np.float32)
    nrm_arr[:, :, 0] = 128.0
    nrm_arr[:, :, 1] = 128.0
    nrm_arr[:, :, 2] = 255.0
    spm_arr = np.full((T, T), float(spec_val), dtype=np.float32)

    # Painterly subtle brushstroke variation along u
    brush = (np.sin(u * math.tau * 7.0) * 0.5 + np.sin(u * math.tau * 17.0 + 1.3) * 0.3 + np.sin(v * math.tau * 5.0) * 0.2) * 8.0

    for c in range(3):
        top_col = center_rgb[c] * np.clip((v - 0.45) / 0.55, 0, 1) + mid_rgb[c] * (1.0 - np.clip((v - 0.45) / 0.55, 0, 1))
        rim_blend = np.clip((v - 0.30) / 0.22, 0, 1)
        col_val = top_col * rim_blend + edge_rgb[c] * (1.0 - rim_blend)
        img_arr[:, :, c] = np.clip(col_val + brush, 0, 255)

    # Radial gill lines on underside (v < 0.38)
    if gills:
        gill_wave = np.sin(u * math.tau * 22.0)
        under = np.clip((0.40 - v) / 0.12, 0, 1)
        g_base = np.array([222.0, 212.0, 180.0])
        g_dark = np.array([120.0, 108.0, 82.0])
        t = (gill_wave * 0.5 + 0.5)
        for c in range(3):
            g_col = g_dark[c] * (1 - t) + g_base[c] * t
            img_arr[:, :, c] = img_arr[:, :, c] * (1 - under) + g_col * under
        nrm_arr[:, :, 0] = np.clip(128.0 + gill_wave * 48.0 * under, 0, 255)
        spm_arr = spm_arr * (1 - under) + 45.0 * under

    # Ribbed truffle stripes
    if ribs > 0:
        rib_wave = np.cos(u * math.tau * ribs)
        rib_hi = np.clip((rib_wave - 0.65) / 0.35, 0, 1) * np.clip((v - 0.15) / 0.2, 0, 1) * np.clip((0.95 - v) / 0.15, 0, 1)
        for c, val in enumerate([130.0, 118.0, 134.0]):
            img_arr[:, :, c] = img_arr[:, :, c] * (1 - rib_hi * 0.65) + val * (rib_hi * 0.65)
        nrm_arr[:, :, 0] = np.clip(128.0 + np.sin(u * math.tau * ribs) * 42.0, 0, 255)

    tile_im = Image.fromarray(img_arr.astype(np.uint8), 'RGB')
    tile_nrm = Image.fromarray(nrm_arr.astype(np.uint8), 'RGB')
    tile_spm = Image.fromarray(np.clip(spm_arr, 0, 255).astype(np.uint8), 'L')

    # Painted BotW mushroom spots
    if spots:
        draw = ImageDraw.Draw(tile_im)
        sdraw = ImageDraw.Draw(tile_spm)
        for su, sv, sr, sc in spots:
            cx, cy = int(su * T), int((1.0 - sv) * T)
            # Compensate for polar UV circumferential compression near dome apex (v -> 1)
            cos_lat = max(0.32, 1.0 - max(0.0, sv - 0.45) * 1.15)
            rx = max(2, int((sr / cos_lat) * T * 0.72))
            ry = max(2, int(sr * T * 1.05))
            draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=sc)
            sdraw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=min(255, spec_val + 40))

    alb.paste(tile_im, (x0, y0))
    nrm.paste(tile_nrm, (x0, y0))
    spm.paste(tile_spm, (x0, y0))

# (0,2) Bamboo skewer stick: warm golden bamboo with grain + dark grill scorch rings
def paint_bamboo():
    x0, y0, x1, y1 = tile_box(0, 2)
    yy, xx = np.mgrid[0:T, 0:T]
    u = xx / float(T - 1)
    v = 1.0 - yy / float(T - 1)
    grain = np.sin(u * math.tau * 14.0) * 9.0 + np.sin(v * math.tau * 3.0) * 6.0
    # Slight darkening near the middle (roasted) and bright tip
    char = np.exp(-((v - 0.5) / 0.25) ** 2) * 25.0
    r = np.clip(206 + grain - char, 60, 240)
    g = np.clip(173 + grain - char * 1.1, 45, 220)
    b = np.clip(88  + grain * 0.7 - char * 1.2, 25, 160)
    arr = np.stack([r, g, b], axis=-1).astype(np.uint8)
    n_arr = np.zeros((T, T, 3), dtype=np.uint8)
    n_arr[:, :, 0] = np.clip(128 + np.sin(u * math.tau * 14.0) * 18, 0, 255).astype(np.uint8)
    n_arr[:, :, 1] = 128
    n_arr[:, :, 2] = 255
    alb.paste(Image.fromarray(arr, 'RGB'), (x0, y0))
    nrm.paste(Image.fromarray(n_arr, 'RGB'), (x0, y0))
    spm.paste(Image.new('L', (T, T), 40), (x0, y0))

# (0,0) Cream mushroom slices: warm ivory top, cool sage-gray shaded underside
def paint_cream_slice():
    x0, y0, x1, y1 = tile_box(0, 0)
    yy, xx = np.mgrid[0:T, 0:T]
    u = xx / float(T - 1)
    v = 1.0 - yy / float(T - 1)
    # Soft warm-to-cool cel gradient like the icon's curved white slices
    t = np.clip((v - 0.25) / 0.55, 0, 1)
    r = 102 * (1 - t) + 238 * t
    g = 116 * (1 - t) + 235 * t
    b = 108 * (1 - t) + 216 * t
    # Subtle inner crease line
    crease = np.exp(-((v - 0.55) / 0.08) ** 2) * 14.0
    arr = np.stack([np.clip(r - crease, 0, 255), np.clip(g - crease, 0, 255), np.clip(b - crease * 0.7, 0, 255)], axis=-1).astype(np.uint8)
    alb.paste(Image.fromarray(arr, 'RGB'), (x0, y0))
    nrm.paste(Image.new('RGB', (T, T), (128, 128, 255)), (x0, y0))
    spm.paste(Image.new('L', (T, T), 95), (x0, y0))

paint_bamboo()
paint_cream_slice()

# (1,2) Spotted Brown Hyrule Shroom cap (top-left of icon)
paint_radial_cap(
    1, 2,
    center_rgb=(142, 108, 70), mid_rgb=(118, 84, 52), edge_rgb=(58, 38, 24),
    spots=[
        (0.18, 0.74, 0.06, (218, 200, 168)),
        (0.45, 0.80, 0.07, (226, 208, 178)),
        (0.74, 0.72, 0.06, (214, 196, 164)),
        (0.32, 0.58, 0.045, (208, 190, 158)),
        (0.62, 0.56, 0.05, (215, 198, 166)),
        (0.88, 0.62, 0.045, (208, 190, 158)),
    ],
    gills=True, spec_val=135
)

# (2,2) Dark Purple-Brown Ribbed Truffle cap (center-left of icon)
paint_radial_cap(
    2, 2,
    center_rgb=(68, 52, 70), mid_rgb=(54, 40, 58), edge_rgb=(32, 24, 36),
    ribs=10, gills=False, spec_val=155
)

# (0,1) Terracotta Orange Shroom cap with prominent cream gills (center-right of icon)
paint_radial_cap(
    0, 1,
    center_rgb=(216, 114, 54), mid_rgb=(188, 86, 40), edge_rgb=(96, 44, 26),
    spots=[
        (0.25, 0.76, 0.05, (238, 158, 92)),
        (0.68, 0.78, 0.055, (242, 162, 96)),
    ],
    gills=True, spec_val=160
)

# (1,1) Golden Honey/Zap Shroom cap (lower-middle of icon)
paint_radial_cap(
    1, 1,
    center_rgb=(228, 178, 56), mid_rgb=(196, 138, 38), edge_rgb=(98, 84, 38),
    spots=[
        (0.22, 0.72, 0.065, (252, 242, 168)),
        (0.55, 0.78, 0.075, (255, 246, 182)),
        (0.82, 0.68, 0.055, (248, 234, 154)),
        (0.40, 0.56, 0.045, (244, 228, 146)),
    ],
    gills=False, spec_val=180
)

# (2,1) Rust-Red Spotted Shroom cap (bottom of icon)
paint_radial_cap(
    2, 1,
    center_rgb=(208, 98, 44), mid_rgb=(172, 72, 34), edge_rgb=(82, 36, 24),
    spots=[
        (0.20, 0.74, 0.06, (108, 44, 28)),
        (0.50, 0.80, 0.065, (102, 40, 26)),
        (0.78, 0.72, 0.055, (112, 46, 30)),
        (0.35, 0.58, 0.045, (96, 38, 24)),
        (0.66, 0.58, 0.05, (104, 42, 26)),
    ],
    gills=True, spec_val=145
)

# Slight painterly soften + downsample to exact BotW native Item_Roast sizes (256x256 Alb, 128x128 Nrm/Spm)
alb_256 = alb.filter(ImageFilter.SMOOTH_MORE).resize((256, 256), Image.Resampling.LANCZOS)
nrm_128 = nrm.resize((128, 128), Image.Resampling.LANCZOS)
spm_128 = spm.resize((128, 128), Image.Resampling.LANCZOS)

alb_path = os.path.join(OUT_DIR, 'Item_Cook_A_01_Alb.png')
nrm_path = os.path.join(OUT_DIR, 'Item_Cook_A_01_Nrm.png')
spm_path = os.path.join(OUT_DIR, 'Item_Cook_A_01_Spm.png')
alb_256.save(alb_path)
nrm_128.save(nrm_path)
spm_128.save(spm_path)

# ---------------------------------------------------------------------------
# Build clean, cohesive, low-mid poly stylized 3D Mushroom Skewer in Blender!
# All pieces are combined into ONE mesh (`Root__Mt_Body`) with clean UVs
# mapped into their respective atlas tiles (with 4px inner margin to prevent BC1 bleed).
# Coordinate system: Blender Z-up during modeling -> exported Y-up (BotW standard)!
# Skewer lies horizontally along X (-0.25..+0.25m) at Z=+0.08m so it rests nicely
# on the ground AND in Link's arms!
# ---------------------------------------------------------------------------
bm = bmesh.new()
uv_layer = bm.loops.layers.uv.new('UVMap')

def map_uv_to_tile(u, v, col, row, pad=0.04):
    u0 = (col + pad) / 3.0
    u1 = (col + 1.0 - pad) / 3.0
    v0 = (row + pad) / 3.0
    v1 = (row + 1.0 - pad) / 3.0
    return (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)

def add_bamboo_skewer(length=0.50, r_handle=0.011, r_tip=0.002, z_center=0.078):
    segs = 10
    rings = [
        (-length * 0.50, r_handle, 0.0),
        (-length * 0.44, r_handle * 0.98, 0.08),
        ( length * 0.30, r_handle * 0.85, 0.78),
        ( length * 0.44, r_handle * 0.48, 0.92),
        ( length * 0.50, r_tip,           1.00),
    ]
    ring_verts = []
    for x, r, tv in rings:
        rv = []
        for i in range(segs):
            ang = i * math.tau / segs
            v = bm.verts.new((x, math.cos(ang) * r, z_center + math.sin(ang) * r))
            rv.append(v)
        ring_verts.append((rv, tv))

    for ri in range(len(ring_verts) - 1):
        rv0, tv0 = ring_verts[ri]
        rv1, tv1 = ring_verts[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((rv0[i], rv0[j], rv1[j], rv1[i]))
            f.smooth = True
            u0, u1 = i / segs, (i + 1) / segs
            f.loops[0][uv_layer].uv = map_uv_to_tile(u0, tv0, 0, 2)
            f.loops[1][uv_layer].uv = map_uv_to_tile(u1, tv0, 0, 2)
            f.loops[2][uv_layer].uv = map_uv_to_tile(u1, tv1, 0, 2)
            f.loops[3][uv_layer].uv = map_uv_to_tile(u0, tv1, 0, 2)

    # Cap ends
    f_back = bm.faces.new(list(reversed(ring_verts[0][0])))
    for lp in f_back.loops:
        lp[uv_layer].uv = map_uv_to_tile(0.5, 0.05, 0, 2)
    f_tip = bm.faces.new(ring_verts[-1][0])
    for lp in f_tip.loops:
        lp[uv_layer].uv = map_uv_to_tile(0.5, 0.95, 0, 2)

def add_mushroom_cap(center, rot_euler, radius_xy, height, col, row, segs=22, is_truffle=False, flatten_bottom=0.25):
    """Add an organic stylized BotW mushroom cap (dome + indented gill underside)."""
    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    if is_truffle:
        # Plump bulbous ribbed truffle with rounded top button
        profile = [
            (0.00, -height * 0.48, 0.02),
            (0.45, -height * 0.46, 0.14),
            (0.92, -height * 0.22, 0.32),
            (1.00,  height * 0.08, 0.54),
            (0.84,  height * 0.34, 0.74),
            (0.42,  height * 0.48, 0.86),
            (0.28,  height * 0.56, 0.92),
            (0.18,  height * 0.63, 0.97),
            (0.00,  height * 0.65, 1.00),
        ]
    else:
        # Classic BotW mushroom cap: concave gill underside -> rounded plump rim -> dome top
        profile = [
            (0.00, -height * 0.12, 0.02),
            (0.45, -height * 0.22, 0.18),
            (0.86, -height * flatten_bottom, 0.34),
            (1.00, -height * 0.02, 0.48),
            (0.92,  height * 0.32, 0.66),
            (0.66,  height * 0.62, 0.82),
            (0.32,  height * 0.77, 0.93),
            (0.00,  height * 0.82, 1.00),
        ]

    rx, ry = radius_xy
    rings = []
    for r_scale, z_off, tv in profile:
        if r_scale == 0.0:
            v = bm.verts.new(mat @ Vector((0.0, 0.0, z_off)))
            rings.append(([v], tv))
        else:
            rv = []
            for i in range(segs):
                ang = i * math.tau / segs
                # Slight organic BotW hand-sculpted wobble (or truffle ribbing)
                wob = 1.0 + (0.07 * math.cos(ang * 10.0) if is_truffle else 0.03 * math.sin(ang * 3.0 + 0.5))
                p = Vector((math.cos(ang) * rx * r_scale * wob, math.sin(ang) * ry * r_scale * wob, z_off))
                rv.append(bm.verts.new(mat @ p))
            rings.append((rv, tv))

    for ri in range(len(rings) - 1):
        rv0, tv0 = rings[ri]
        rv1, tv1 = rings[ri + 1]
        if len(rv0) == 1:
            c0 = rv0[0]
            for i in range(segs):
                j = (i + 1) % segs
                f = bm.faces.new((c0, rv1[j], rv1[i]))
                f.smooth = True
                f.loops[0][uv_layer].uv = map_uv_to_tile((i + 0.5) / segs, tv0, col, row)
                f.loops[1][uv_layer].uv = map_uv_to_tile((i + 1) / segs, tv1, col, row)
                f.loops[2][uv_layer].uv = map_uv_to_tile(i / segs, tv1, col, row)
        elif len(rv1) == 1:
            c1 = rv1[0]
            for i in range(segs):
                j = (i + 1) % segs
                f = bm.faces.new((rv0[i], rv0[j], c1))
                f.smooth = True
                f.loops[0][uv_layer].uv = map_uv_to_tile(i / segs, tv0, col, row)
                f.loops[1][uv_layer].uv = map_uv_to_tile((i + 1) / segs, tv0, col, row)
                f.loops[2][uv_layer].uv = map_uv_to_tile((i + 0.5) / segs, tv1, col, row)
        else:
            for i in range(segs):
                j = (i + 1) % segs
                f = bm.faces.new((rv0[i], rv0[j], rv1[j], rv1[i]))
                f.smooth = True
                f.loops[0][uv_layer].uv = map_uv_to_tile(i / segs, tv0, col, row)
                f.loops[1][uv_layer].uv = map_uv_to_tile((i + 1) / segs, tv0, col, row)
                f.loops[2][uv_layer].uv = map_uv_to_tile((i + 1) / segs, tv1, col, row)
                f.loops[3][uv_layer].uv = map_uv_to_tile(i / segs, tv1, col, row)

def add_cream_slice(center, rot_euler, width=0.075, height=0.095, thick=0.024):
    """Add a plump, curved kidney-bean/mushroom slice matching the 3 cream slices in the icon."""
    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    segs = 14
    # Rounded capsule/crescent cross-section lofted along 5 thickness layers
    layers = [(-thick * 0.5, 0.55, 0.10), (-thick * 0.35, 0.92, 0.30), (0.0, 1.0, 0.55), (thick * 0.35, 0.92, 0.80), (thick * 0.5, 0.55, 0.95)]
    rings = []
    for x_off, sc, tv in layers:
        rv = []
        for i in range(segs):
            ang = i * math.tau / segs
            cy = math.cos(ang) * width * 0.5 * sc
            cz = math.sin(ang) * height * 0.5 * sc
            # Gentle banana curve like a sliced mushroom cross-section
            cy += 0.018 * (cz / (height * 0.5 + 1e-5)) ** 2
            rv.append(bm.verts.new(mat @ Vector((x_off, cy, cz))))
        rings.append((rv, tv))

    for ri in range(len(rings) - 1):
        rv0, tv0 = rings[ri]
        rv1, tv1 = rings[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((rv0[i], rv0[j], rv1[j], rv1[i]))
            f.smooth = True
            f.loops[0][uv_layer].uv = map_uv_to_tile(i / segs, tv0, 0, 0)
            f.loops[1][uv_layer].uv = map_uv_to_tile((i + 1) / segs, tv0, 0, 0)
            f.loops[2][uv_layer].uv = map_uv_to_tile((i + 1) / segs, tv1, 0, 0)
            f.loops[3][uv_layer].uv = map_uv_to_tile(i / segs, tv1, 0, 0)

    # Smooth caps
    c0 = bm.verts.new(mat @ Vector((-thick * 0.56, 0.008, 0.0)))
    c1 = bm.verts.new(mat @ Vector(( thick * 0.56, 0.008, 0.0)))
    for i in range(segs):
        j = (i + 1) % segs
        f0 = bm.faces.new((c0, rings[0][0][j], rings[0][0][i]))
        f0.smooth = True
        for lp in f0.loops: lp[uv_layer].uv = map_uv_to_tile(0.5, 0.15, 0, 0)
        f1 = bm.faces.new((rings[-1][0][i], rings[-1][0][j], c1))
        f1.smooth = True
        for lp in f1.loops: lp[uv_layer].uv = map_uv_to_tile(0.5, 0.85, 0, 0)

# Assemble the exact Mushroom Skewer from Item_Cook_A_01.png (left-to-right along X, centered at Z=0.078)!
Z0 = 0.078
add_bamboo_skewer(length=0.60, r_handle=0.011, r_tip=0.002, z_center=Z0)

# 1. Near tip (+X = +0.165): Spotted Brown Hyrule Shroom cap
add_mushroom_cap(( 0.165, -0.020, Z0 + 0.006), (0.35,  1.25,  0.20), (0.068, 0.056), 0.058, col=1, row=2)
# 2. First curved cream slice (+X = +0.116) — broad warm cream crescent tilted toward viewer
add_cream_slice( ( 0.116,  0.022, Z0 + 0.018), (0.35, -0.55,  0.95), width=0.088, height=0.106, thick=0.024)
# 3. Dark purple ribbed truffle (+X = +0.056)
add_mushroom_cap(( 0.056, -0.006, Z0 + 0.008), (0.45,  0.20, -0.30), (0.064, 0.060), 0.086, col=2, row=2, is_truffle=True)
# 4. Terracotta orange cap tilted so radial cream gills peek out (+X = -0.006, offset +Y)
add_mushroom_cap((-0.006,  0.036, Z0 + 0.016), (-1.15, -0.35, 0.45), (0.066, 0.060), 0.054, col=0, row=1)
# 5. Second curved cream slice (-X = -0.036, offset -Y)
add_cream_slice( (-0.036, -0.020, Z0 - 0.002), (-0.30,  0.45, -0.85), width=0.084, height=0.098, thick=0.022)
# 6. Golden honey/zap mushroom cap (-X = -0.092)
add_mushroom_cap((-0.092,  0.004, Z0 + 0.004), (0.25, -0.80,  0.40), (0.054, 0.050), 0.056, col=1, row=1)
# 7. Third curved cream slice (-X = -0.132, offset +Y)
add_cream_slice( (-0.132,  0.022, Z0 + 0.008), (0.30, -0.45,  0.85), width=0.078, height=0.094, thick=0.020)
# 8. Rust-red spotted mushroom cap near handle (-X = -0.168, offset -Y)
add_mushroom_cap((-0.168, -0.020, Z0 - 0.004), (0.65, -1.15, -0.25), (0.058, 0.052), 0.052, col=2, row=1)

# Triangulate cleanly for game export
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bmesh.ops.triangulate(bm, faces=bm.faces)

mesh = bpy.data.meshes.new('Root__Mt_Body')
bm.to_mesh(mesh)
bm.free()

obj = bpy.data.objects.new('Root__Mt_Body', mesh)
scene.collection.objects.link(obj)

# Material with our baked Alb, Nrm, Spm
mat = bpy.data.materials.new('Mt_Body')
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
bsdf = nodes.get('Principled BSDF')
bsdf.inputs['Roughness'].default_value = 0.55

tex_alb = nodes.new('ShaderNodeTexImage')
tex_alb.image = bpy.data.images.load(alb_path)
links.new(tex_alb.outputs['Color'], bsdf.inputs['Base Color'])

tex_nrm = nodes.new('ShaderNodeTexImage')
tex_nrm.image = bpy.data.images.load(nrm_path)
tex_nrm.image.colorspace_settings.name = 'Non-Color'
nrm_node = nodes.new('ShaderNodeNormalMap')
links.new(tex_nrm.outputs['Color'], nrm_node.inputs['Color'])
links.new(nrm_node.outputs['Normal'], bsdf.inputs['Normal'])

obj.data.materials.append(mat)

# Report poly count & bounds
verts_count = len(mesh.vertices)
tris_count = len(mesh.polygons)
print(f'Built Mushroom Skewer mesh: {verts_count} verts, {tris_count} tris')

# Save .blend
blend_path = os.path.join(OUT_DIR, 'Item_Cook_A_01.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend_path)

# Export .obj in BotW coordinate convention (Y-up, -Z forward -> forward_axis='NEGATIVE_Z', up_axis='Y')
obj_path = os.path.join(OUT_DIR, 'Item_Cook_A_01.obj')
bpy.ops.wm.obj_export(
    filepath=obj_path,
    export_triangulated_mesh=True,
    export_normals=True,
    export_uv=True,
    export_materials=False,
    forward_axis='NEGATIVE_Z',
    up_axis='Y',
)
print(f'Exported OBJ -> {obj_path}')

# Render a crisp 512x512 studio preview matching the diagonal icon angle so we can inspect it!
cam_data = bpy.data.cameras.new('Camera')
cam_obj = bpy.data.objects.new('Camera', cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

# Place camera looking diagonally at the skewer just like the BotW inventory icon
cam_obj.location = Vector((0.02, -0.78, 0.58))
direction = Vector((0.0, 0.0, Z0)) - cam_obj.location
cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
cam_data.lens = 52.0

# Warm BotW sunlit key + cool sky fill + rim light
for name, loc, energy, color in [
    ('Key',  ( 0.6, -0.7, 0.9), 45.0, (1.0, 0.94, 0.84)),
    ('Fill', (-0.7, -0.4, 0.4), 16.0, (0.72, 0.86, 1.0)),
    ('Rim',  ( 0.0,  0.8, 0.6), 25.0, (1.0, 0.96, 0.88)),
]:
    ld = bpy.data.lights.new(name, type='POINT')
    ld.energy = energy
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    scene.collection.objects.link(lo)

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.film_transparent = True
scene.render.filepath = os.path.join(OUT_DIR, 'preview_render.png')
bpy.ops.render.render(write_still=True)
print('Rendered preview ->', scene.render.filepath)
