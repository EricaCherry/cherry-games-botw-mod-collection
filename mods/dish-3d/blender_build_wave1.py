"""Build 21 new Wave-1 BotW 3D dishes in Blender 4.3 (22 total with Item_Cook_A_01 Mushroom Skewer).

Each dish is modeled & textured specifically to match its BotW UI icon, exported as a BotW Y-up OBJ
+ 256x256 Alb / 128x128 Nrm / 128x128 Spm textures, and rendered into a 22-dish preview contact sheet
for visual quality inspection before compiling to Switch .sbfres!
"""
import math
import os
import sys

SCRIPT_DIR = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\mods-src\dish-3d-demo'
sys.path.insert(0, SCRIPT_DIR)
sys.path.append(r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\tools-mod\venv\Lib\site-packages')

import numpy as np
from PIL import Image, ImageDraw
from dish_kit import DishAtlas, DishMesh

OUT_DIR = os.path.join(SCRIPT_DIR, 'blender_out')
os.makedirs(OUT_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. Item_Cook_B_06 — Meat Skewer (4 thick seared brown steak slabs on bamboo)
# ---------------------------------------------------------------------------
def build_B_06():
    at = DishAtlas((75, 42, 30))
    at.paint_bamboo(0, 2)
    at.paint_meat(1, 2, base_rgb=(104, 52, 38), sear_rgb=(44, 22, 18), fat_rgb=(176, 134, 108), spec=165)
    at.paint_meat(2, 2, base_rgb=(92, 46, 34),  sear_rgb=(38, 18, 16), fat_rgb=(162, 122, 96),  spec=155)
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_B_06')

    m = DishMesh()
    Z0 = 0.082
    m.add_skewer_stick(length=0.58, z_center=Z0, col=0, row=2)
    # 4 plump seared steak blocks along the skewer
    chunks = [
        ( 0.145, (0.044, 0.068, 0.062), (0.18, 0.05,  0.22), 1, 2),
        ( 0.050, (0.046, 0.072, 0.066), (-0.12, 0.08, -0.15), 2, 2),
        (-0.048, (0.045, 0.070, 0.064), (0.22, -0.06,  0.18), 1, 2),
        (-0.142, (0.042, 0.064, 0.058), (-0.18, 0.04, -0.20), 2, 2),
    ]
    for x, dims, rot, c, r in chunks:
        m.add_box_rounded((x, 0.0, Z0), dims, c, r, rot=rot, segs=18, rings=10, power=3.2, wob_amp=0.06)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_B_06', p_a, p_n, target_z=Z0)


# ---------------------------------------------------------------------------
# 2. Item_Cook_B_05 — Fish Skewer (2 whole golden-brown grilled Hyrule Bass)
# ---------------------------------------------------------------------------
def build_B_05():
    at = DishAtlas((110, 82, 44))
    at.paint_bamboo(0, 2)
    # Fish body: golden-cream belly (v=0) -> warm seared bronze flanks -> dark roasted olive-brown back (v=1)
    at.paint_gradient(1, 2, (218, 178, 92), (82, 54, 28), brush_amp=9.0, spec=175,
                      rim_rgb=(172, 128, 56), rim_v=0.45, stripes=14, stripe_rgb=(54, 34, 18), stripe_amp=0.22, bump_u=22.0,
                      spots=[(0.86, 0.62, 0.045, (28, 22, 18)), (0.86, 0.62, 0.020, (235, 228, 200))])
    # Crisp charred fins
    at.paint_gradient(2, 2, (74, 48, 24), (168, 122, 56), brush_amp=7.0, spec=110, stripes=10, stripe_rgb=(42, 26, 14), stripe_amp=0.45)
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_B_05')

    m = DishMesh()
    Z0 = 0.085
    m.add_skewer_stick(length=0.58, z_center=Z0, col=0, row=2)
    # Two whole roasted bass skewered side-by-side cleanly just like the icon!
    m.add_fish(( 0.088,  0.052, Z0 + 0.008), (0.18, -0.10,  1.08), length=0.31, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.add_fish((-0.088, -0.042, Z0 - 0.004), (0.18,  0.08,  1.08), length=0.30, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_B_05', p_a, p_n, target_z=Z0)


# ---------------------------------------------------------------------------
# 3. Item_Cook_A_09 — Meat and Mushroom Skewer (big meat steak + mushrooms + cream slices)
# ---------------------------------------------------------------------------
def build_A_09():
    at = DishAtlas((88, 54, 36))
    at.paint_bamboo(0, 2)
    at.paint_meat(1, 2, base_rgb=(116, 62, 42), sear_rgb=(48, 24, 18), fat_rgb=(192, 148, 114), spec=170)
    at.paint_mushroom_cap(2, 2, (142, 108, 70), (116, 82, 50), (58, 38, 24),
                          spots=[(0.2, 0.74, 0.06, (218, 200, 168)), (0.55, 0.78, 0.07, (224, 206, 174)), (0.8, 0.70, 0.055, (212, 194, 162))], gills=True)
    at.paint_mushroom_cap(0, 1, (212, 108, 48), (178, 78, 34), (88, 40, 24),
                          spots=[(0.25, 0.76, 0.055, (238, 160, 92)), (0.68, 0.76, 0.055, (242, 162, 96))], gills=True)
    at.paint_gradient(1, 1, (112, 120, 112), (238, 234, 214), brush_amp=4.0, spec=95)
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_A_09')

    m = DishMesh()
    Z0 = 0.082
    m.add_skewer_stick(length=0.58, z_center=Z0, col=0, row=2)
    # Giant juicy seared meat slab right in the center!
    m.add_box_rounded((0.0, 0.0, Z0 + 0.005), (0.095, 0.090, 0.082), 1, 2, rot=(0.25, 0.12, 0.15), power=2.8, wob_amp=0.07)
    # Brown mushroom + cream slice on +X side
    m.add_mushroom(( 0.165, -0.014, Z0 + 0.006), (0.35, 1.25, 0.20), (0.068, 0.058), 0.058, 2, 2)
    m.add_sphere(( 0.118,  0.022, Z0 + 0.015), (0.018, 0.052, 0.058), 1, 1, rot=(0.2, -0.35, 0.4))
    # Orange mushroom + cream slice on -X side
    m.add_sphere((-0.118,  0.018, Z0 + 0.008), (0.018, 0.048, 0.054), 1, 1, rot=(-0.2, 0.35, -0.3))
    m.add_mushroom((-0.162, -0.018, Z0 - 0.002), (0.65, -1.15, -0.25), (0.060, 0.054), 0.054, 0, 1)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_A_09', p_a, p_n, target_z=Z0)


# ---------------------------------------------------------------------------
# 4. Item_Cook_B_02 — Simmered Fruit (cream gold-rimmed plate + amber glaze + glossy fruits)
# ---------------------------------------------------------------------------
def build_B_02():
    at = DishAtlas((195, 130, 52))
    at.paint_ceramic(0, 2, base_rgb=(242, 238, 224), rim_rgb=(218, 178, 86), shadow_rgb=(172, 166, 152), spec=195)
    at.paint_gradient(1, 2, (164, 78, 24), (218, 128, 38), brush_amp=6.0, spec=225)   # amber fruit glaze
    at.paint_gradient(2, 2, (132, 22, 34), (212, 42, 56),  brush_amp=5.0, spec=215)   # glossy red apple/berry
    at.paint_gradient(0, 1, (112, 158, 34), (192, 218, 72), brush_amp=5.0, spec=195)  # lime-green melon/fruit
    at.paint_gradient(1, 1, (226, 128, 24), (252, 186, 48), brush_amp=5.0, spec=190,
                      stripes=8, stripe_rgb=(248, 224, 154), stripe_amp=0.35)          # orange citrus wedge
    at.paint_gradient(2, 1, (38, 44, 118), (82, 92, 194),  brush_amp=4.0, spec=210)   # blueberries
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_B_02')

    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.036, col=0, row=2)
    # Glossy amber fruit sauce pool
    m.add_sphere((0, 0, 0.018), (0.165, 0.165, 0.016), 1, 2, segs=24, rings=8)
    # Orange citrus wedge perched on back-left rim
    m.add_wedge((-0.095, 0.072, 0.034), radius=0.095, height=0.038, angle_deg=65,
                col_top=1, row_top=1, col_side=1, row_side=1, rot_z=2.1)
    # Glossy ruby-red simmered fruit halves
    m.add_sphere(( 0.072, -0.024, 0.052), (0.052, 0.048, 0.040), 2, 2)
    m.add_sphere(( 0.056,  0.072, 0.046), (0.042, 0.040, 0.034), 2, 2)
    # Bright green simmered fruit halves
    m.add_sphere((-0.052, -0.046, 0.048), (0.048, 0.044, 0.036), 0, 1)
    m.add_sphere((-0.096, -0.008, 0.042), (0.038, 0.034, 0.030), 0, 1)
    # Little blueberries clustered in center
    for bx, by, bz in [(-0.008, 0.024, 0.054), (0.018, 0.034, 0.052), (-0.018, -0.004, 0.050), (0.008, 0.006, 0.056)]:
        m.add_sphere((bx, by, bz), (0.018, 0.018, 0.016), 2, 1, segs=12, rings=6)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_B_02', p_a, p_n, target_z=0.04)


# ---------------------------------------------------------------------------
# 5. Item_Cook_B_01 — Fried Wild Greens (white square plate + plump green greens + herbs)
# ---------------------------------------------------------------------------
def build_B_01():
    at = DishAtlas((86, 128, 48))
    at.paint_ceramic(0, 2, base_rgb=(242, 240, 234), rim_rgb=(216, 214, 206), shadow_rgb=(172, 174, 170), spec=195)
    at.paint_leaf(1, 2, base_rgb=(98, 164, 44), dark_rgb=(46, 94, 24), vein_rgb=(156, 208, 78))
    at.paint_gradient(2, 2, (92, 146, 36), (172, 212, 68), brush_amp=6.0, spec=175)    # plump green fruit/veg
    at.paint_gradient(0, 1, (186, 198, 128), (236, 232, 184), brush_amp=5.0, spec=120) # sliced cream veg interior
    at.paint_gradient(1, 1, (148, 52, 66), (92, 152, 54), brush_amp=6.0, spec=125)     # reddish-stem hyssop herb
    at.paint_gradient(2, 1, (164, 154, 78), (222, 212, 134), brush_amp=5.0, spec=110)  # golden root stalks
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_B_01')

    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    # Bed of sautéed dark-green leafy greens
    for lx, ly, rotz in [(-0.04, 0.0, 0.2), (0.04, 0.02, -0.3), (0.0, -0.04, 0.9)]:
        m.add_sphere((lx, ly, 0.036), (0.115, 0.075, 0.022), 1, 2, rot=(0.05, 0.04, rotz))
    # Two large plump green radishes/fruits on the right side (one whole, one sliced showing cream face)
    m.add_sphere((0.065, 0.048, 0.088), (0.058, 0.052, 0.068), 2, 2, rot=(0.2, 0.15, 0.3))
    m.add_sphere((0.112, -0.032, 0.068), (0.052, 0.046, 0.048), 2, 2, rot=(-0.2, 0.3, -0.4))
    m.add_sphere((0.110, -0.042, 0.072), (0.036, 0.036, 0.020), 0, 1, rot=(1.1, 0.1, 0.2))
    # Golden root stalks on the left
    for i, (rx, ry, rz) in enumerate([(-0.115, 0.035, 0.055), (-0.105, -0.005, 0.050), (-0.095, 0.055, 0.062)]):
        m.add_box_rounded((rx, ry, rz), (0.075, 0.015, 0.014), 2, 1, rot=(0.1, -0.25, 0.35 + i * 0.22), power=2.4)
    # Red-stemmed herb sprigs & leafy florets in center
    for hx, hy, hz in [(-0.02, -0.035, 0.062), (-0.06, -0.048, 0.056), (0.01, 0.018, 0.072)]:
        m.add_herb_sprig((hx, hy, hz), (0.2, -0.1, hx * 6.0), 1.4, 1, 1)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_B_01', p_a, p_n, target_z=0.05)


# ---------------------------------------------------------------------------
# 6. Item_Cook_A_02 — Steamed Mushrooms (bright green banana leaf cradling 4 mushrooms)
# ---------------------------------------------------------------------------
def build_A_02():
    at = DishAtlas((68, 112, 42))
    at.paint_leaf(0, 2, base_rgb=(88, 158, 46), dark_rgb=(42, 92, 26), vein_rgb=(152, 208, 78))
    at.paint_mushroom_cap(1, 2, (132, 94, 58), (102, 68, 40), (54, 34, 22),
                          spots=[(0.22, 0.72, 0.055, (214, 194, 162)), (0.62, 0.76, 0.06, (220, 202, 170))], gills=True)
    at.paint_mushroom_cap(2, 2, (74, 54, 82), (56, 40, 66), (34, 24, 42), ribs=10, gills=False)
    at.paint_mushroom_cap(0, 1, (206, 98, 46), (172, 72, 34), (82, 38, 22), gills=True)
    at.paint_gradient(1, 1, (148, 142, 118), (236, 228, 198), brush_amp=5.0, spec=85)  # mushroom stems & gills
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_A_02')

    m = DishMesh()
    m.add_banana_leaf(rx=0.25, ry=0.17, z0=0.008, col=0, row=2, curl=0.055)
    # 1. Tall brown cap mushroom back-left
    m.add_mushroom((-0.055,  0.036, 0.125), ( 0.15, -0.22,  0.30), (0.088, 0.078), 0.072, 1, 2, stem_col=1, stem_row=1)
    # 2. Ribbed purple truffle center-front
    m.add_mushroom((-0.025, -0.048, 0.074), ( 0.25,  0.18, -0.20), (0.058, 0.055), 0.078, 2, 2, is_truffle=True)
    # 3. Tilted mushroom showing radial cream gills on the right
    m.add_mushroom(( 0.088, -0.015, 0.088), (-0.75,  0.65,  0.20), (0.076, 0.068), 0.062, 1, 2, stem_col=1, stem_row=1)
    # 4. Small rust-orange mushroom tucked on left
    m.add_mushroom((-0.132, -0.022, 0.078), ( 0.32, -0.45,  0.40), (0.052, 0.048), 0.052, 0, 1, stem_col=1, stem_row=1)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_A_02', p_a, p_n, target_z=0.065)


# ---------------------------------------------------------------------------
# 7. Item_Cook_A_10 — Omelet (sky-blue rimmed plate + golden folded omelet + parsley + tomatoes)
# ---------------------------------------------------------------------------
def build_A_10():
    at = DishAtlas((218, 178, 56))
    at.paint_ceramic(0, 2, base_rgb=(228, 238, 244), rim_rgb=(112, 168, 204), shadow_rgb=(142, 176, 198), spec=205)
    at.paint_gradient(1, 2, (206, 146, 26), (250, 214, 68), brush_amp=7.0, spec=145,
                      rim_rgb=(176, 118, 22), rim_v=0.18)  # golden fluffy omelet
    at.paint_gradient(2, 2, (148, 28, 24), (226, 56, 42), brush_amp=4.0, spec=195)  # tomato wedges
    at.paint_leaf(0, 1, base_rgb=(66, 152, 48), dark_rgb=(32, 92, 26), vein_rgb=(122, 198, 76))  # parsley
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_A_10')

    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.034, col=0, row=2)
    # Plump half-moon folded golden omelet!
    m.add_box_rounded((-0.022, -0.022, 0.062), (0.155, 0.074, 0.046), 1, 2, rot=(0.08, 0.0, -0.22), segs=22, rings=10, power=2.3, wob_amp=0.04)
    # Two juicy red tomato wedges on the right
    m.add_wedge((0.088, 0.028, 0.032), radius=0.068, height=0.038, angle_deg=52, col_top=2, row_top=2, col_side=2, row_side=2, rot_z=0.5)
    m.add_wedge((0.108, -0.024, 0.032), radius=0.064, height=0.034, angle_deg=50, col_top=2, row_top=2, col_side=2, row_side=2, rot_z=-0.3)
    # Fluffy green parsley cluster behind omelet
    for px, py, pz in [(-0.02, 0.085, 0.062), (0.035, 0.092, 0.065), (-0.065, 0.072, 0.056)]:
        m.add_herb_sprig((px, py, pz), (0.15, 0.1, px * 8.0), 1.65, 0, 1)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_A_10', p_a, p_n, target_z=0.045)


# ---------------------------------------------------------------------------
# 8. Item_Cook_D_04 — Salt-Grilled Meat (white square plate + diamond-seared steak + drumstick + lemon + salt)
# ---------------------------------------------------------------------------
def build_D_04():
    at = DishAtlas((110, 62, 42))
    at.paint_ceramic(0, 2, base_rgb=(242, 240, 234), rim_rgb=(214, 212, 206), shadow_rgb=(172, 174, 170), spec=195)
    at.paint_meat(1, 2, base_rgb=(118, 62, 42), sear_rgb=(42, 20, 16), fat_rgb=(186, 146, 114),
                  grill_grid=True, salt_flakes=True, spec=175)
    at.paint_meat(2, 2, base_rgb=(146, 86, 44), sear_rgb=(64, 32, 18), fat_rgb=(210, 168, 114),
                  grill_grid=False, salt_flakes=True, spec=170)  # roasted drumstick
    at.paint_leaf(0, 1, base_rgb=(74, 148, 44), dark_rgb=(36, 86, 22), vein_rgb=(132, 196, 72))
    at.paint_gradient(1, 1, (226, 186, 38), (252, 236, 114), brush_amp=4.0, spec=165)  # lemon wedge
    at.paint_gradient(2, 1, (198, 190, 168), (246, 242, 228), brush_amp=3.0, spec=110) # drumstick bone
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_D_04')

    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    # Green herb bed on plate
    m.add_sphere((-0.01, -0.01, 0.032), (0.15, 0.10, 0.014), 0, 1)
    # Big thick diamond-grilled steak on back-left
    m.add_box_rounded((-0.038, 0.042, 0.068), (0.115, 0.082, 0.036), 1, 2, rot=(0.06, 0.05, 0.12), power=3.0, wob_amp=0.05)
    # Roasted poultry drumstick on front-right + bone sticking out
    m.add_sphere((0.062, -0.032, 0.066), (0.068, 0.042, 0.038), 2, 2, rot=(0.05, 0.12, -0.45))
    m.add_bone((0.128, -0.056, 0.072), (0.0, 1.48, -0.45), length=0.085, col=2, row=1)
    # Bright yellow lemon wedge tucked in front-left
    m.add_wedge((-0.095, -0.055, 0.032), radius=0.068, height=0.034, angle_deg=54, col_top=1, row_top=1, col_side=1, row_side=1, rot_z=0.6)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_D_04', p_a, p_n, target_z=0.05)


# ---------------------------------------------------------------------------
# 9. Item_Cook_B_20 — Meat-Stuffed Pumpkin (carved orange Fortified Pumpkin filled with savory meat + lid)
# ---------------------------------------------------------------------------
def build_B_20():
    at = DishAtlas((196, 118, 32))
    at.paint_gradient(0, 2, (164, 78, 18), (236, 152, 38), brush_amp=7.0, spec=155,
                      stripes=12, stripe_rgb=(122, 56, 14), stripe_amp=0.45, bump_u=28.0)  # ribbed orange pumpkin
    at.paint_gradient(1, 2, (52, 28, 18), (94, 52, 30), brush_amp=9.0, spec=165,
                      spots=[(0.25, 0.65, 0.08, (196, 98, 28)), (0.68, 0.52, 0.07, (72, 134, 42)),
                             (0.45, 0.35, 0.08, (212, 114, 34)), (0.78, 0.74, 0.06, (88, 152, 48))])  # savory meat stuffing
    at.paint_leaf(2, 2, base_rgb=(78, 138, 42), dark_rgb=(42, 78, 24), vein_rgb=(128, 176, 62))
    at.paint_gradient(0, 1, (226, 168, 68), (248, 206, 112), brush_amp=4.0, spec=115)  # carved pumpkin rim flesh
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_B_20')

    m = DishMesh()
    # Hollowed ribbed pumpkin body
    def pump_wob(a, z, tv):
        return 1.0 + 0.095 * abs(math.cos(a * 5.0))
    prof = [
        (0.0, 0.0, 0.04), (0.09, 0.0, 0.14), (0.148, 0.032, 0.34),
        (0.165, 0.088, 0.58), (0.152, 0.142, 0.78), (0.122, 0.162, 0.90),
        (0.105, 0.155, 0.94), (0.0, 0.132, 0.99),
    ]
    m.add_lathe(prof, 0, 2, center=(-0.045, -0.01, 0.0), segs=30, wob_fn=pump_wob)
    # Bright yellow carved rim ring
    m.add_torus_arc((-0.045, -0.01, 0.156), major_r=0.114, minor_r=0.016, rot=(0, 0, 0), col=0, row=1, seg_u=24, seg_v=8)
    # Heaping dark braised meat stuffing inside
    m.add_sphere((-0.045, -0.01, 0.145), (0.112, 0.112, 0.034), 1, 2, segs=20, rings=8)
    m.add_herb_sprig((-0.045, -0.01, 0.175), (0.05, 0.05, 0.4), 1.4, 2, 2)
    # Carved pumpkin lid propped leaning against the back-right side!
    lid_prof = [
        (0.0, 0.0, 0.10), (0.105, 0.008, 0.45), (0.098, 0.032, 0.70), (0.055, 0.052, 0.88), (0.0, 0.058, 0.98)
    ]
    m.add_lathe(lid_prof, 0, 2, center=(0.135, 0.035, 0.098), rot=(0.25, 1.15, 0.35), segs=24, wob_fn=pump_wob)
    # Stem on lid
    m.add_box_rounded((0.185, 0.048, 0.120), (0.032, 0.016, 0.016), 2, 2, rot=(0.2, 0.4, 0.3), power=2.5)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_B_20', p_a, p_n, target_z=0.085)


# ---------------------------------------------------------------------------
# 10. Item_Cook_F_04 — Creamy Heart Soup (mauve 2-handled bowl + pale-pink soup + BIG PINK HEART RADISH!)
# ---------------------------------------------------------------------------
def build_F_04():
    at = DishAtlas((196, 128, 146))
    at.paint_ceramic(0, 2, base_rgb=(176, 106, 128), rim_rgb=(218, 156, 174), shadow_rgb=(104, 58, 76), spec=190)  # mauve ceramic pot
    at.paint_gradient(1, 2, (232, 188, 198), (252, 228, 234), brush_amp=5.0, spec=215)  # creamy pink soup
    at.paint_gradient(2, 2, (218, 98, 132), (248, 168, 186), brush_amp=4.0, spec=165)   # iconic pink heart radish
    at.paint_gradient(0, 1, (104, 178, 92), (176, 224, 152), brush_amp=4.0, spec=165)   # green floating melon balls
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_F_04')

    m = DishMesh()
    m.add_bowl(r=0.185, h=0.118, col=0, row=2, handles=True)
    # Creamy pale-pink soup surface
    m.add_sphere((0, 0, 0.094), (0.168, 0.168, 0.016), 1, 2, segs=24, rings=6)
    # Big adorable pink HEART radish slice floating in center (2 angled lobes + lower point)!
    m.add_sphere((-0.022,  0.024, 0.110), (0.044, 0.044, 0.018), 2, 2, segs=16, rings=6)
    m.add_sphere(( 0.026,  0.024, 0.110), (0.044, 0.044, 0.018), 2, 2, segs=16, rings=6)
    m.add_wedge(( 0.002, -0.018, 0.096), radius=0.072, height=0.026, angle_deg=82,
                col_top=2, row_top=2, col_side=2, row_side=2, rot_z=math.pi * 0.5)
    # Cute green & pink floating balls around the heart
    for bx, by, c, r in [(-0.088, 0.015, 0, 1), (-0.068, -0.056, 2, 2), (0.082, -0.042, 0, 1),
                         (0.018, -0.088, 2, 2), (-0.018, -0.082, 0, 1)]:
        m.add_sphere((bx, by, 0.106), (0.022, 0.022, 0.016), c, r, segs=12, rings=6)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_F_04', p_a, p_n, target_z=0.075)


# ---------------------------------------------------------------------------
# 11. Item_Cook_K_01 — Meat Stew (rustic brown ceramic bowl + glossy dark stew + meat/carrot chunks)
# ---------------------------------------------------------------------------
def build_K_01():
    at = DishAtlas((110, 74, 46))
    at.paint_ceramic(0, 2, base_rgb=(142, 114, 78), rim_rgb=(176, 146, 102), shadow_rgb=(82, 62, 42), spec=155)
    at.paint_gradient(1, 2, (58, 32, 20), (104, 58, 32), brush_amp=6.0, spec=225)     # rich glossy brown stew broth
    at.paint_meat(2, 2, base_rgb=(98, 46, 30), sear_rgb=(44, 20, 14), fat_rgb=(162, 118, 86), spec=185)
    at.paint_gradient(0, 1, (192, 82, 22), (242, 134, 42), brush_amp=5.0, spec=165)   # orange carrot chunks
    at.paint_leaf(1, 1, base_rgb=(76, 148, 46), dark_rgb=(38, 84, 24), vein_rgb=(128, 192, 74))
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_K_01')

    m = DishMesh()
    m.add_bowl(r=0.19, h=0.115, col=0, row=2, handles=False)
    # Glossy stew broth surface
    m.add_sphere((0, 0, 0.094), (0.172, 0.172, 0.014), 1, 2, segs=24, rings=6)
    # Chunky braised meat cubes poking out of the stew
    for mx, my, rotz in [(-0.056, 0.022, 0.4), (0.054, 0.008, -0.5), (-0.005, -0.052, 0.9)]:
        m.add_box_rounded((mx, my, 0.108), (0.044, 0.038, 0.028), 2, 2, rot=(0.15, -0.1, rotz), power=3.0)
    # Bright orange carrot chunks
    for cx, cy in [(0.004, 0.054), (-0.072, -0.046), (0.078, -0.052), (0.015, -0.008)]:
        m.add_box_rounded((cx, cy, 0.104), (0.024, 0.022, 0.018), 0, 1, rot=(0.2, 0.3, cx * 8.0), power=2.6)
    m.add_herb_sprig((-0.012, 0.012, 0.114), (0.0, 0.0, 0.2), 1.0, 1, 1)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_K_01', p_a, p_n, target_z=0.07)


# ---------------------------------------------------------------------------
# 12. Item_Cook_J_01 — Curry Rice (white plate, left half golden curry + chunks, right half fluffy rice + pickle)
# ---------------------------------------------------------------------------
def build_J_01():
    at = DishAtlas((196, 152, 82))
    at.paint_ceramic(0, 2, base_rgb=(244, 242, 236), rim_rgb=(218, 216, 210), shadow_rgb=(172, 174, 176), spec=205)
    at.paint_gradient(1, 2, (118, 72, 22), (174, 114, 34), brush_amp=7.0, spec=220)   # rich golden-brown curry sauce
    at.paint_rice(2, 2, base_rgb=(246, 244, 236), shade_rgb=(204, 202, 194),
                  flecks=[((68, 74, 58), 18, 2)])                                     # fluffy white rice w/ herb specks
    at.paint_gradient(0, 1, (198, 92, 26), (238, 138, 48), brush_amp=4.0, spec=155)   # carrot & potato chunks
    at.paint_gradient(1, 1, (158, 26, 28), (218, 52, 48), brush_amp=4.0, spec=175)    # red fukujinzuke pickle
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_J_01')

    m = DishMesh()
    m.add_round_plate(r=0.225, h=0.036, col=0, row=2)
    # Left half: rich curry sauce pool
    m.add_sphere((-0.032, -0.005, 0.022), (0.145, 0.148, 0.018), 1, 2, segs=22, rings=8)
    # Right half: plump domed mound of fluffy white rice
    m.add_sphere(( 0.056,  0.012, 0.044), (0.118, 0.132, 0.044), 2, 2, segs=22, rings=10,
                 wob_fn=lambda a, z, tv: 1.0 + 0.03 * math.sin(a * 7.0))
    # Savory curry chunks in the curry side
    for cx, cy in [(-0.088, 0.024), (-0.064, -0.048), (-0.112, -0.022)]:
        m.add_box_rounded((cx, cy, 0.042), (0.026, 0.022, 0.016), 0, 1, rot=(0.2, 0.1, cx * 5.0), power=2.5)
    # Red pickled radish garnish on front edge
    m.add_box_rounded((0.062, -0.095, 0.044), (0.028, 0.020, 0.015), 1, 1, rot=(0.1, 0.2, 0.4), power=2.4)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_J_01', p_a, p_n, target_z=0.045)


# ---------------------------------------------------------------------------
# 13. Item_Cook_G_04 — Mushroom Rice Balls (banana leaf + 2 plump seasoned triangular onigiri + mushroom topper)
# ---------------------------------------------------------------------------
def build_G_04():
    at = DishAtlas((158, 134, 96))
    at.paint_leaf(0, 2, base_rgb=(82, 148, 44), dark_rgb=(42, 86, 24), vein_rgb=(136, 194, 72))
    at.paint_rice(1, 2, base_rgb=(196, 174, 132), shade_rgb=(134, 114, 82),
                  flecks=[((98, 62, 38), 28, 4), ((186, 108, 48), 16, 3), ((68, 98, 44), 12, 3)])  # seasoned mushroom rice
    at.paint_mushroom_cap(2, 2, (148, 112, 72), (118, 84, 52), (58, 38, 24), gills=True)
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_G_04')

    m = DishMesh()
    m.add_banana_leaf(rx=0.24, ry=0.16, z0=0.008, col=0, row=2, curl=0.045)
    # Two plump triangular seasoned onigiri resting side-by-side!
    m.add_onigiri((-0.062, -0.020, 0.092), (0.18, 0.06,  0.22), size=0.095, col_rice=1, row_rice=2)
    m.add_onigiri(( 0.068,  0.025, 0.095), (0.15, -0.08, -0.18), size=0.092, col_rice=1, row_rice=2)
    # Cute sliced mushroom perched on top of the front-left rice ball
    m.add_mushroom((-0.068, -0.012, 0.175), (0.45, -0.25, 0.30), (0.040, 0.035), 0.032, 2, 2)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_G_04', p_a, p_n, target_z=0.075)


# ---------------------------------------------------------------------------
# 14. Item_Cook_I_02 — Apple Pie (dark-wood round plate + lattice-crust pie slice + fresh apple slices)
# ---------------------------------------------------------------------------
def build_I_02():
    at = DishAtlas((164, 108, 48))
    at.paint_wood(0, 2, base_rgb=(118, 76, 44), dark_rgb=(64, 38, 22), spec=95)
    at.paint_lattice_crust(1, 2, crust_rgb=(218, 152, 58), gap_rgb=(148, 52, 22), hi_rgb=(246, 206, 114))
    at.paint_gradient(2, 2, (166, 62, 24), (218, 126, 44), brush_amp=7.0, spec=155,
                      rim_rgb=(218, 168, 84), rim_v=0.14)  # warm spiced apple filling cut side
    at.paint_gradient(0, 1, (186, 122, 44), (236, 182, 86), brush_amp=5.0, spec=115)  # golden crimped back crust
    at.paint_gradient(1, 1, (196, 36, 38), (246, 236, 198), brush_amp=4.0, spec=165)  # red-skinned cream apple slice
    at.paint_leaf(2, 1, base_rgb=(74, 148, 46), dark_rgb=(36, 84, 24), vein_rgb=(132, 196, 74))
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_I_02')

    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.028, col=0, row=2)
    # Generous triangular lattice-crust Apple Pie wedge!
    m.add_wedge((-0.015, 0.018, 0.020), radius=0.215, height=0.072, angle_deg=66,
                col_top=1, row_top=2, col_side=2, row_side=2, col_crust=0, row_crust=1,
                rot_z=0.55, segs=12, crust_lip=True)
    # Two fresh red-and-cream apple slices + tiny green leaf garnish in front-right
    m.add_wedge((0.062, -0.095, 0.026), radius=0.068, height=0.022, angle_deg=44,
                col_top=1, row_top=1, col_side=1, row_side=1, rot_z=-0.5)
    m.add_wedge((0.096, -0.078, 0.032), radius=0.062, height=0.020, angle_deg=44,
                col_top=1, row_top=1, col_side=1, row_side=1, rot_z=-0.1)
    m.add_herb_sprig((0.052, -0.072, 0.052), (0.1, 0.1, 0.5), 1.1, 2, 1)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_I_02', p_a, p_n, target_z=0.055)


# ---------------------------------------------------------------------------
# 15. Item_Cook_I_05 — Carrot Cake (dark-wood plate + tall golden cake slice + cream dollop + mini carrot!)
# ---------------------------------------------------------------------------
def build_I_05():
    at = DishAtlas((192, 138, 64))
    at.paint_wood(0, 2, base_rgb=(104, 72, 48), dark_rgb=(56, 38, 26), spec=95)
    at.paint_gradient(1, 2, (218, 166, 74), (246, 212, 126), brush_amp=5.0, spec=125)  # golden icing top
    at.paint_gradient(2, 2, (164, 108, 44), (218, 156, 72), brush_amp=7.0, spec=85,
                      rim_rgb=(242, 224, 186), rim_v=0.50)                             # sponge cake cut side w/ cream layer
    at.paint_gradient(0, 1, (226, 226, 224), (252, 252, 250), brush_amp=3.0, spec=165) # whipped cream
    at.paint_gradient(1, 1, (206, 74, 18), (246, 124, 32), brush_amp=4.0, spec=155)    # mini orange Swift Carrot
    at.paint_leaf(2, 1, base_rgb=(74, 154, 48), dark_rgb=(36, 88, 24), vein_rgb=(132, 202, 76))
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_I_05')

    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    # Tall plump Carrot Cake wedge!
    m.add_wedge((0.0, 0.0, 0.018), radius=0.225, height=0.118, angle_deg=54,
                col_top=1, row_top=2, col_side=2, row_side=2, col_crust=1, row_crust=2, rot_z=2.35, segs=12)
    # Whipped cream dollop on top-back
    m.add_sphere((0.056, 0.022, 0.148), (0.036, 0.036, 0.032), 0, 1)
    m.add_sphere((0.056, 0.022, 0.172), (0.020, 0.020, 0.020), 0, 1)
    # Cute miniature orange Swift Carrot topper!
    c_prof = [(0.0, -0.048, 0.04), (0.006, -0.038, 0.2), (0.018, 0.005, 0.6), (0.020, 0.034, 0.9), (0.0, 0.040, 0.98)]
    m.add_lathe(c_prof, 1, 1, center=(0.012, 0.042, 0.162), rot=(0.25, 1.32, -0.55), segs=12)
    m.add_herb_sprig((0.054, 0.020, 0.172), (0.2, 0.4, -0.4), 1.0, 2, 1)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_I_05', p_a, p_n, target_z=0.075)


# ---------------------------------------------------------------------------
# 16. Item_Cook_L_03 — Monster Cake (scalloped silver plate + purple-choco round cake + pink band + swirl + 2 horns!)
# ---------------------------------------------------------------------------
def build_L_03():
    at = DishAtlas((110, 62, 128))
    at.paint_ceramic(0, 2, base_rgb=(142, 152, 168), rim_rgb=(192, 202, 218), shadow_rgb=(82, 92, 108), spec=215)  # silver scalloped plate
    at.paint_gradient(1, 2, (62, 34, 58), (94, 48, 72), brush_amp=5.0, spec=115,
                      rim_rgb=(196, 118, 178), rim_v=0.46,
                      spots=[(0.12, 0.46, 0.035, (242, 232, 246)), (0.37, 0.46, 0.035, (242, 232, 246)),
                             (0.62, 0.46, 0.035, (242, 232, 246)), (0.87, 0.46, 0.035, (242, 232, 246))])  # dark cake + pink polka band
    at.paint_gradient(2, 2, (124, 96, 68), (186, 152, 112), brush_amp=6.0, spec=135)  # swirled frosting peak
    at.paint_gradient(0, 1, (98, 42, 152), (186, 98, 224), brush_amp=4.0, spec=195)   # bright purple monster horns!
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_L_03')

    m = DishMesh()
    m.add_round_plate(r=0.205, h=0.028, col=0, row=2, scalloped=12, segs=36)
    # Round layered Monster Cake cylinder
    cake_prof = [
        (0.0, 0.018, 0.02), (0.105, 0.018, 0.08), (0.112, 0.078, 0.46),
        (0.116, 0.148, 0.88), (0.110, 0.158, 0.94), (0.0, 0.158, 0.99),
    ]
    m.add_lathe(cake_prof, 1, 2, segs=24)
    # Swirled brown frosting crown (3 tiered dollops)
    m.add_sphere((0, 0, 0.172), (0.086, 0.086, 0.034), 2, 2, wob_fn=lambda a, z, tv: 1.0 + 0.10 * math.cos(a * 6.0))
    m.add_sphere((0, 0, 0.200), (0.060, 0.060, 0.028), 2, 2, wob_fn=lambda a, z, tv: 1.0 + 0.10 * math.cos(a * 6.0 + 0.6))
    m.add_sphere((0, 0, 0.224), (0.032, 0.032, 0.024), 2, 2)
    # Two iconic curved bright-purple monster horns!
    for side in (-1, 1):
        # Tapered curved horn built from 6 spheres along an upward-curving arc
        for k in range(6):
            t = k / 5.0
            hx = side * (0.072 + 0.052 * math.sin(t * 1.45))
            hz = 0.168 + 0.078 * t + 0.018 * (t ** 2)
            hr = 0.024 * (1.0 - 0.72 * t)
            m.add_sphere((hx, 0.0, hz), (hr, hr, hr * 1.15), 0, 1, segs=10, rings=6)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_L_03', p_a, p_n, target_z=0.11)


# ---------------------------------------------------------------------------
# 17. Item_Cook_M_01 — Wheat Bread (square white plate + scored golden loaf + butter pat!)
# ---------------------------------------------------------------------------
def build_M_01():
    at = DishAtlas((196, 146, 78))
    at.paint_ceramic(0, 2, base_rgb=(242, 240, 234), rim_rgb=(214, 212, 206), shadow_rgb=(172, 174, 176), spec=200)
    # Crusty golden bread loaf with 3 pale-cream baked score slashes across the top!
    at.paint_gradient(1, 2, (148, 86, 32), (232, 172, 78), brush_amp=6.0, spec=105,
                      rim_rgb=(248, 232, 178), rim_v=0.72)
    at.paint_gradient(0, 1, (218, 178, 102), (250, 238, 192), brush_amp=4.0, spec=85)  # pale baked score slashes
    at.paint_gradient(2, 2, (226, 208, 118), (252, 244, 174), brush_amp=3.0, spec=175)  # pat of goat butter
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_M_01')

    m = DishMesh()
    m.add_square_plate(rx=0.23, ry=0.17, h=0.026, col=0, row=2)
    # Plump rustic crusty artisan wheat loaf!
    m.add_box_rounded((-0.028, 0.018, 0.078), (0.165, 0.088, 0.062), 1, 2, rot=(0.0, 0.0, 0.14),
                      segs=22, rings=10, power=2.2, wob_amp=0.03)
    # 3 crisp diagonal baked score slashes along the top of the loaf!
    for sx in (-0.085, -0.025, 0.035):
        m.add_box_rounded((sx, 0.024, 0.132), (0.014, 0.058, 0.012), 0, 1, rot=(0.08, -0.10, 0.55), power=2.5)
    # Cute rectangular pat of creamy pale-yellow goat butter beside the loaf!
    m.add_box_rounded((0.125, -0.062, 0.044), (0.046, 0.032, 0.022), 2, 2, rot=(0.0, 0.0, -0.25), power=4.5)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_M_01', p_a, p_n, target_z=0.055)


# ---------------------------------------------------------------------------
# 18. Item_Cook_C_16 — Fairy Tonic (crystal glass flask + cork + glowing rose-pink liquid + fairy wings!)
# ---------------------------------------------------------------------------
def build_C_16():
    at = DishAtlas((168, 192, 198))
    # Bottle glass: lower half glowing rose-pink tonic, upper half translucent cool cyan-glass highlight!
    at.paint_gradient(0, 2, (228, 118, 134), (178, 212, 218), brush_amp=4.0, spec=240,
                      rim_rgb=(246, 182, 192), rim_v=0.48)
    at.paint_gradient(1, 2, (132, 92, 54), (186, 142, 88), brush_amp=7.0, spec=65)     # natural cork stopper
    at.paint_gradient(2, 2, (136, 196, 206), (222, 246, 250), brush_amp=5.0, spec=235,
                      stripes=4, stripe_rgb=(88, 142, 156), stripe_amp=0.4)            # fairy wing ornament
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_C_16')

    m = DishMesh()
    # Elegant bulbous glass apothecary flask with slender neck & flared lip
    flask_prof = [
        (0.0, 0.0, 0.02), (0.058, 0.0, 0.08), (0.095, 0.038, 0.24),
        (0.102, 0.088, 0.42), (0.082, 0.138, 0.56), (0.036, 0.178, 0.68),
        (0.030, 0.242, 0.84), (0.044, 0.258, 0.92), (0.034, 0.264, 0.96), (0.0, 0.260, 0.99),
    ]
    m.add_lathe(flask_prof, 0, 2, segs=24)
    # Cork stopper on top
    cork_prof = [
        (0.0, 0.255, 0.05), (0.026, 0.255, 0.15), (0.033, 0.295, 0.85), (0.0, 0.298, 0.98)
    ]
    m.add_lathe(cork_prof, 1, 2, segs=14)
    # Pair of decorative BotW fairy wings on the right side of the bottle!
    m.add_sphere((0.105, 0.0, 0.152), (0.068, 0.008, 0.042), 2, 2, rot=(0.15, -0.55, 0.12), segs=14, rings=6)
    m.add_sphere((0.086, 0.0, 0.098), (0.048, 0.008, 0.028), 2, 2, rot=(-0.10, -0.25, -0.10), segs=12, rings=6)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_C_16', p_a, p_n, cam_pos=(0.06, -0.66, 0.34), target_z=0.145)


# ---------------------------------------------------------------------------
# 19. Item_Cook_C_17 — Elixir (classic BotW glass potion flask + glowing emerald elixir + leather neck + cork)
# ---------------------------------------------------------------------------
def build_C_17():
    at = DishAtlas((74, 178, 108))
    # Lower 55% glowing emerald-green elixir, upper 45% clear glass reflection
    at.paint_gradient(0, 2, (36, 148, 72), (186, 224, 226), brush_amp=4.0, spec=245,
                      rim_rgb=(118, 236, 134), rim_v=0.52)
    at.paint_gradient(1, 2, (132, 92, 54), (186, 142, 88), brush_amp=7.0, spec=65)     # cork
    at.paint_gradient(2, 2, (98, 56, 30), (146, 94, 52), brush_amp=5.0, spec=110)      # leather collar strap
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_C_17')

    m = DishMesh()
    flask_prof = [
        (0.0, 0.0, 0.02), (0.065, 0.0, 0.08), (0.108, 0.042, 0.25),
        (0.114, 0.098, 0.45), (0.090, 0.152, 0.60), (0.040, 0.188, 0.72),
        (0.036, 0.238, 0.86), (0.050, 0.254, 0.94), (0.036, 0.260, 0.97), (0.0, 0.256, 0.99),
    ]
    m.add_lathe(flask_prof, 0, 2, segs=24)
    # Leather collar wrapped around bottle neck
    m.add_torus_arc((0, 0, 0.198), major_r=0.042, minor_r=0.011, rot=(0, 0, 0), col=2, row=2, seg_u=18, seg_v=8)
    cork_prof = [
        (0.0, 0.252, 0.05), (0.028, 0.252, 0.15), (0.036, 0.292, 0.85), (0.0, 0.296, 0.98)
    ]
    m.add_lathe(cork_prof, 1, 2, segs=14)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_C_17', p_a, p_n, cam_pos=(0.06, -0.66, 0.34), target_z=0.145)


# ---------------------------------------------------------------------------
# 20. Item_Cook_O_01 — Dubious Food (white plate + lumpy censored-mosaic green/purple glop + cartoon bone!)
# ---------------------------------------------------------------------------
def build_O_01():
    at = DishAtlas((86, 62, 98))
    at.paint_ceramic(0, 2, base_rgb=(238, 236, 224), rim_rgb=(208, 206, 194), shadow_rgb=(168, 168, 162), spec=195)
    at.paint_dubious_mosaic(1, 2)  # hilarious chunky BotW mosaic pixel censor!
    at.paint_gradient(2, 2, (194, 186, 162), (246, 240, 218), brush_amp=3.0, spec=115)  # cartoon bone
    # Keep mosaic crisp without blur!
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_O_01', smooth=False)

    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.032, col=0, row=2)
    # Lumpy bubbling mystery glop mound
    m.add_sphere((0.0, 0.0, 0.072), (0.148, 0.138, 0.074), 1, 2, segs=16, rings=10,
                 wob_fn=lambda a, z, tv: 1.0 + 0.14 * math.sin(a * 4.0 + z * 5.0) + 0.08 * math.cos(a * 7.0), smooth=False)
    for bx, by, bz, br in [(-0.075, 0.055, 0.095, 0.048), (0.065, -0.052, 0.088, 0.045), (-0.015, 0.025, 0.128, 0.052)]:
        m.add_sphere((bx, by, bz), (br, br * 0.9, br * 0.8), 1, 2, segs=10, rings=6, smooth=False)
    # Cartoon bone poking out top-right!
    m.add_bone((0.095, 0.052, 0.132), (0.25, 0.72, 0.40), length=0.115, col=2, row=2)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_O_01', p_a, p_n, target_z=0.065)


# ---------------------------------------------------------------------------
# 21. Item_Cook_O_02 — Rock-Hard Food (white plate + pile of jagged dark-slate mineral rocks + tiny leaf sprig!)
# ---------------------------------------------------------------------------
def build_O_02():
    at = DishAtlas((68, 62, 74))
    at.paint_ceramic(0, 2, base_rgb=(238, 236, 226), rim_rgb=(208, 206, 196), shadow_rgb=(168, 168, 164), spec=195)
    at.paint_gradient(1, 2, (46, 40, 52), (96, 86, 102), brush_amp=9.0, spec=140)   # dark charcoal-purple mineral rock
    at.paint_gradient(2, 2, (36, 32, 42), (76, 68, 84),  brush_amp=8.0, spec=125)   # darker basalt rock
    at.paint_leaf(0, 1, base_rgb=(82, 158, 48), dark_rgb=(42, 92, 26), vein_rgb=(138, 206, 78))
    p_a, p_n, _ = at.save(OUT_DIR, 'Item_Cook_O_02')

    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.032, col=0, row=2)
    # Pile of 9 jagged faceted dark rocks stacked on the plate
    rocks = [
        (( 0.00,  0.00, 0.095), (0.068, 0.062, 0.058), 1, 2, 1),
        ((-0.075, 0.032, 0.062), (0.056, 0.048, 0.046), 2, 2, 2),
        (( 0.078, 0.025, 0.066), (0.058, 0.052, 0.048), 1, 2, 3),
        ((-0.048, -0.065, 0.058), (0.052, 0.046, 0.042), 1, 2, 4),
        (( 0.055, -0.062, 0.060), (0.054, 0.048, 0.044), 2, 2, 5),
        (( 0.005,  0.072, 0.064), (0.052, 0.046, 0.044), 2, 2, 6),
        ((-0.098, -0.028, 0.050), (0.042, 0.038, 0.036), 1, 2, 7),
        (( 0.102, -0.018, 0.052), (0.044, 0.038, 0.036), 2, 2, 8),
        ((-0.015, -0.012, 0.132), (0.046, 0.042, 0.038), 2, 2, 9),
    ]
    for pos, rads, c, r, seed in rocks:
        m.add_rock(pos, rads, c, r, seed=seed)
    # Tiny hopeful green herb sprig perched right on top of the rocks!
    m.add_herb_sprig((-0.010, -0.005, 0.168), (0.1, -0.1, 0.4), 1.35, 0, 1)
    m.finalize_export_preview(OUT_DIR, 'Item_Cook_O_02', p_a, p_n, target_z=0.07)


BUILDERS = [
    ('Item_Cook_B_06', 'Meat Skewer', build_B_06),
    ('Item_Cook_B_05', 'Fish Skewer', build_B_05),
    ('Item_Cook_A_09', 'Meat & Mush Skewer', build_A_09),
    ('Item_Cook_B_02', 'Simmered Fruit', build_B_02),
    ('Item_Cook_B_01', 'Fried Wild Greens', build_B_01),
    ('Item_Cook_A_02', 'Steamed Mushrooms', build_A_02),
    ('Item_Cook_A_10', 'Omelet', build_A_10),
    ('Item_Cook_D_04', 'Salt-Grilled Meat', build_D_04),
    ('Item_Cook_B_20', 'Meat-Stuffed Pumpkin', build_B_20),
    ('Item_Cook_F_04', 'Creamy Heart Soup', build_F_04),
    ('Item_Cook_K_01', 'Meat Stew', build_K_01),
    ('Item_Cook_J_01', 'Curry Rice', build_J_01),
    ('Item_Cook_G_04', 'Mushroom Rice Balls', build_G_04),
    ('Item_Cook_I_02', 'Apple Pie', build_I_02),
    ('Item_Cook_I_05', 'Carrot Cake', build_I_05),
    ('Item_Cook_L_03', 'Monster Cake', build_L_03),
    ('Item_Cook_M_01', 'Wheat Bread', build_M_01),
    ('Item_Cook_C_16', 'Fairy Tonic', build_C_16),
    ('Item_Cook_C_17', 'Elixir', build_C_17),
    ('Item_Cook_O_01', 'Dubious Food', build_O_01),
    ('Item_Cook_O_02', 'Rock-Hard Food', build_O_02),
]

for dish_id, label, fn in BUILDERS:
    fn()

# Assemble 22-dish rendered preview contact sheet (including A_01 Mushroom Skewer!)
ALL_22 = [('Item_Cook_A_01', 'Mushroom Skewer', os.path.join(OUT_DIR, 'preview_render.png'))] + [
    (d, lbl, os.path.join(OUT_DIR, f'{d}_preview.png')) for d, lbl, _ in BUILDERS
]
cols, rows = 6, 4
cell_w, cell_h = 180, 200
sheet = Image.new('RGB', (cols * cell_w, rows * cell_h), (28, 30, 36))
draw = ImageDraw.Draw(sheet)
for idx, (dish, label, pimg) in enumerate(ALL_22):
    r, c = divmod(idx, cols)
    x0, y0 = c * cell_w, r * cell_h
    im = Image.open(pimg).convert('RGBA').resize((160, 160), Image.Resampling.LANCZOS)
    sheet.paste(im, (x0 + 10, y0 + 6), im)
    draw.text((x0 + 10, y0 + 168), dish.replace('Item_Cook_', ''), fill=(180, 210, 255))
    draw.text((x0 + 10, y0 + 182), label[:23], fill=(240, 240, 240))

sheet_path = os.path.join(OUT_DIR, 'wave1_preview_sheet.png')
sheet.save(sheet_path)
print('ALL 21 NEW DISHES BUILT & RENDERED! Contact sheet:', sheet_path)
