"""Build all 14 unique Second Wind custom 3D dishes in Blender 4.3 (+ R_02_00 alias for Fairy Sundae)."""
import math
import os
import shutil
import sys

SCRIPT_DIR = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\mods-src\dish-3d-demo'
sys.path.insert(0, SCRIPT_DIR)
sys.path.append(r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\tools-mod\venv\Lib\site-packages')

import numpy as np
from PIL import Image, ImageDraw
from dish_kit import DishAtlas, DishMesh

OUT_DIR = os.path.join(SCRIPT_DIR, 'blender_out')
os.makedirs(OUT_DIR, exist_ok=True)


# 1. Item_Cook_I_18 — Ice Cream (waffle cone + tall swirled vanilla soft-serve!)
def build_I_18(out):
    at = DishAtlas((226, 224, 218))
    at.paint_lattice_crust(0, 2, crust_rgb=(194, 146, 86), gap_rgb=(132, 92, 48), hi_rgb=(228, 186, 122), spec=85)
    at.paint_gradient(1, 2, (206, 216, 226), (254, 254, 252), brush_amp=3.0, spec=175)  # creamy vanilla soft-serve
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_18')
    m = DishMesh()
    # Tapered waffle cone
    cone_p = [(0.0, 0.0, 0.02), (0.036, 0.0, 0.08), (0.044, 0.055, 0.40),
              (0.062, 0.118, 0.80), (0.068, 0.132, 0.90), (0.058, 0.136, 0.96), (0.0, 0.125, 0.99)]
    m.add_lathe(cone_p, 0, 2, segs=22)
    # Tall swirled vanilla soft-serve tiers!
    tiers = [
        (0.155, 0.074, 0.034), (0.192, 0.062, 0.030), (0.226, 0.048, 0.026),
        (0.256, 0.032, 0.022), (0.282, 0.016, 0.018), (0.302, 0.006, 0.014),
    ]
    for k, (tz, r, h) in enumerate(tiers):
        ox = 0.008 * math.sin(k * 1.4)
        oy = 0.008 * math.cos(k * 1.4)
        m.add_sphere((ox, oy, tz), (r, r, h), 1, 2, segs=18, rings=6,
                     wob_fn=lambda a, z, tv, ph=k: 1.0 + 0.10 * math.cos(a * 5.0 + ph * 0.9))
    m.finalize_export_preview(out, 'Item_Cook_I_18', p_a, p_n, cam_pos=(0.05, -0.66, 0.34), target_z=0.155)


# 2. Item_Cook_R_03 — Chuchu Dumplings (wooden board + 2 tri-color dango skewers + pink blossom!)
def build_R_03(out):
    at = DishAtlas((138, 92, 56))
    at.paint_wood(0, 2, base_rgb=(132, 88, 54), dark_rgb=(74, 48, 28), spec=95)
    at.paint_bamboo(1, 2)
    at.paint_gradient(2, 2, (218, 128, 164), (252, 188, 212), spec=215)  # pink Chuchu mochi
    at.paint_gradient(0, 1, (216, 224, 226), (252, 254, 254), spec=215)  # white mochi
    at.paint_gradient(1, 1, (86, 178, 72), (168, 234, 146), spec=215)    # bright-green Chuchu mochi
    at.paint_gradient(2, 1, (226, 118, 168), (254, 198, 226), spec=165)  # sakura blossom
    p_a, p_n, _ = at.save(out, 'Item_Cook_R_03')
    m = DishMesh()
    # Rectangular wooden sushi/dango board
    m.add_box_rounded((0.0, 0.0, 0.016), (0.21, 0.135, 0.016), 0, 2, power=5.0)
    # 2 dango skewers with pink -> white -> green glossy mochi balls!
    for oy, oz, rz in [(-0.025, 0.062, -0.18), (0.045, 0.064, -0.18)]:
        cz, sz = math.cos(rz), math.sin(rz)
        def pt(lx): return (lx * cz, oy + lx * sz, oz)
        m.add_curved_tube([(pt(-0.18), 0.005, 0.05), (pt(0.24), 0.004, 0.95)], 1, 2, segs=8)
        for lx, c, r in [(-0.088, 2, 2), (-0.012, 0, 1), (0.064, 1, 1)]:
            m.add_sphere(pt(lx), (0.036, 0.036, 0.034), c, r)
    # Cute pink sakura flower on front-left of board
    for k in range(5):
        a = k * math.tau / 5.0
        m.add_sphere((-0.115 + math.cos(a) * 0.020, -0.072 + math.sin(a) * 0.020, 0.040), (0.017, 0.013, 0.008), 2, 1, rot=(0, 0, a))
    m.finalize_export_preview(out, 'Item_Cook_R_03', p_a, p_n, target_z=0.05)


# 3. Item_Cook_AOC_04 — Noble Pursuit (tall faceted cocktail glass + glowing orange drink + melon slice + mint!)
def build_AOC_04(out):
    at = DishAtlas((236, 178, 78))
    # Lower glass filled with glowing peach-orange Noble Pursuit, upper icy crystal glass!
    at.paint_gradient(0, 2, (238, 134, 48), (222, 240, 248), brush_amp=4.0, spec=245,
                      rim_rgb=(252, 196, 86), rim_v=0.68)
    at.paint_gradient(1, 2, (226, 118, 28), (252, 186, 62), spec=185, rim_rgb=(74, 158, 56), rim_v=0.88)  # melon slice
    at.paint_leaf(2, 2, base_rgb=(68, 168, 56), dark_rgb=(32, 98, 28), vein_rgb=(128, 218, 92))           # mint leaf
    p_a, p_n, _ = at.save(out, 'Item_Cook_AOC_04')
    m = DishMesh()
    # Tall faceted Gerudo cocktail glass
    glass_p = [
        (0.0, 0.0, 0.02), (0.052, 0.0, 0.06), (0.044, 0.035, 0.14),
        (0.066, 0.115, 0.42), (0.082, 0.215, 0.76), (0.088, 0.278, 0.94),
        (0.078, 0.282, 0.97), (0.0, 0.258, 0.99),
    ]
    m.add_lathe(glass_p, 0, 2, segs=12, smooth=False)
    # Hydromelon slice perched on left rim!
    m.add_wedge((-0.078, 0.0, 0.275), 0.088, 0.022, 62, 1, 2, 1, 2, col_crust=2, row_crust=2, rot_z=1.7)
    m.add_herb_sprig((0.015, 0.012, 0.275), (0.2, 0.1, 0.4), 1.35, 2, 2)
    m.finalize_export_preview(out, 'Item_Cook_AOC_04', p_a, p_n, cam_pos=(0.05, -0.68, 0.36), target_z=0.15)


# 4. Item_Cook_F_05 — Rustic Superb Soup (dark brown 2-handled pot + golden broth + pumpkin + fish tail!)
def build_F_05(out):
    at = DishAtlas((158, 134, 42))
    at.paint_ceramic(0, 2, base_rgb=(104, 68, 52), rim_rgb=(142, 98, 76), shadow_rgb=(54, 34, 28), spec=165)
    at.paint_gradient(1, 2, (148, 128, 28), (218, 194, 48), spec=225)   # rich golden-olive broth
    at.paint_gradient(2, 2, (198, 92, 24), (242, 148, 48), spec=170)    # pumpkin wedge
    at.paint_gradient(0, 1, (146, 52, 64), (208, 108, 86), spec=185)    # fish tail
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_F_05')
    m = DishMesh()
    m.add_bowl(r=0.19, h=0.118, col=0, row=2, handles=True)
    m.add_sphere((0, 0, 0.095), (0.172, 0.172, 0.015), 1, 2)
    m.add_wedge((-0.052, 0.012, 0.095), 0.105, 0.036, 54, 2, 2, 2, 2, col_crust=1, row_crust=1, rot_z=0.5)
    m.add_fish((0.068, 0.035, 0.118), (0.55, -0.65, -0.35), length=0.20, col_body=0, row_body=1, col_fin=0, row_fin=1)
    m.add_herb_sprig((-0.01, -0.045, 0.110), (0.0, 0.0, 0.3), 1.2, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_F_05', p_a, p_n, target_z=0.075)


# 5. Item_Cook_AOC_05 — Ceremonial Platter (bright blue platter + 4 cute skewered sliders + center sauce cup!)
def build_AOC_05(out):
    at = DishAtlas((68, 148, 226))
    at.paint_ceramic(0, 2, base_rgb=(62, 148, 224), rim_rgb=(128, 198, 248), shadow_rgb=(34, 88, 156), spec=215)
    at.paint_gradient(1, 2, (168, 98, 36), (236, 178, 82), spec=125)    # golden slider buns
    at.paint_meat(2, 2, base_rgb=(104, 48, 30), sear_rgb=(44, 20, 14), fat_rgb=(176, 134, 102))
    at.paint_leaf(0, 1)
    at.paint_ceramic(1, 1, base_rgb=(242, 240, 234), rim_rgb=(96, 62, 34), shadow_rgb=(172, 172, 168))  # dip cup
    at.paint_bamboo(2, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_AOC_05')
    m = DishMesh()
    m.add_round_plate(r=0.235, h=0.034, col=0, row=2, scalloped=12, segs=36)
    # Center dipping sauce cup
    m.add_bowl(r=0.056, h=0.068, col=1, row=1)
    # 4 cute mini sliders arranged around the sauce cup!
    for ang in (0.35, 1.92, 3.49, 5.06):
        sx, sy = math.cos(ang) * 0.128, math.sin(ang) * 0.128
        m.add_sphere((sx, sy, 0.042), (0.052, 0.052, 0.018), 1, 2)  # bottom bun
        m.add_sphere((sx, sy, 0.058), (0.056, 0.056, 0.014), 0, 1)  # lettuce
        m.add_sphere((sx, sy, 0.070), (0.052, 0.052, 0.016), 2, 2)  # patty
        m.add_sphere((sx, sy, 0.088), (0.052, 0.052, 0.022), 1, 2)  # domed top bun
        m.add_curved_tube([((sx, sy, 0.098), 0.004, 0.1), ((sx, sy, 0.145), 0.002, 0.95)], 2, 1, segs=6)
    m.finalize_export_preview(out, 'Item_Cook_AOC_05', p_a, p_n, target_z=0.06)


# 6. Item_Cook_AOC_01 — Deya Hot Pot (black cast-iron pot + golden seafood broth + mussels + clams + herbs!)
def build_AOC_01(out):
    at = DishAtlas((68, 66, 72))
    at.paint_ceramic(0, 2, base_rgb=(54, 56, 62), rim_rgb=(96, 98, 108), shadow_rgb=(28, 30, 34), spec=165)
    at.paint_gradient(1, 2, (186, 126, 48), (238, 186, 86), spec=225)   # rich hot-pot broth
    at.paint_gradient(2, 2, (32, 38, 52), (72, 82, 106), spec=190)      # dark mussel shells
    at.paint_gradient(0, 1, (218, 96, 76), (252, 168, 146), spec=185)   # seafood/shrimp
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_AOC_01')
    m = DishMesh()
    m.add_bowl(r=0.195, h=0.115, col=0, row=2, handles=True)
    m.add_sphere((0, 0, 0.094), (0.176, 0.176, 0.014), 1, 2)
    for mx, my, rz in [(-0.065, -0.025, 0.4), (0.058, 0.032, -0.5), (-0.015, 0.065, 1.1)]:
        m.add_sphere((mx, my, 0.106), (0.048, 0.024, 0.022), 2, 2, rot=(0.35, 0.1, rz))
    for sx, sy, rz in [(0.052, -0.042, 0.5), (-0.068, 0.045, -0.8)]:
        m.add_shrimp((sx, sy, 0.110), (0.15, 0.0, rz), 1.25, 0, 1)
    m.add_herb_sprig((0.0, 0.012, 0.116), (0.1, 0.0, 0.3), 1.45, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_AOC_01', p_a, p_n, target_z=0.07)


# 7. Item_Cook_R_06 — Jelly Rupees (wood bowl + wax paper + colorful faceted Rupee gummy candies!)
def build_R_06(out):
    at = DishAtlas((110, 74, 44))
    at.paint_wood(0, 2, base_rgb=(112, 72, 42), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (206, 212, 216), (250, 252, 252), spec=110)  # white paper liner
    at.paint_gradient(2, 2, (28, 158, 52), (86, 236, 108), spec=245)     # green rupee
    at.paint_gradient(0, 1, (32, 98, 218), (96, 178, 252), spec=245)     # blue rupee
    at.paint_gradient(1, 1, (198, 28, 38), (252, 86, 92), spec=245)      # red rupee
    at.paint_gradient(2, 1, (148, 38, 198), (218, 96, 248), spec=245)    # purple rupee
    at.paint_gradient(0, 0, (226, 176, 24), (254, 236, 86), spec=245)    # gold rupee
    p_a, p_n, _ = at.save(out, 'Item_Cook_R_06')
    m = DishMesh()
    m.add_bowl(r=0.195, h=0.095, col=0, row=2)
    m.add_sphere((0, 0, 0.072), (0.188, 0.168, 0.022), 1, 2, wob_fn=lambda a, z, tv: 1.0 + 0.08 * math.cos(a * 6.0))
    # Faceted hexagonal Rupee gems piled in the bowl!
    rupees = [
        ((-0.055,  0.032, 0.105), (0.2, 0.3,  0.5), 2, 2),
        (( 0.058,  0.028, 0.105), (-0.2, 0.4, -0.4), 0, 1),
        (( 0.005, -0.042, 0.102), (0.3, -0.2,  1.1), 1, 1),
        ((-0.078, -0.032, 0.098), (-0.1, 0.3,  2.1), 2, 1),
        (( 0.082, -0.025, 0.098), (0.2, -0.3, -1.3), 0, 0),
        ((-0.015,  0.042, 0.128), (0.3, 0.2,  0.2), 1, 1),
        (( 0.032,  0.005, 0.132), (-0.2, 0.3, -0.8), 2, 2),
        ((-0.022, -0.008, 0.136), (0.1, -0.4,  0.9), 0, 1),
        (( 0.012,  0.025, 0.152), (0.2, 0.1,  1.5), 0, 0),
    ]
    for pos, rot, c, r in rupees:
        # Faceted hexagonal rupee crystal via 6-sided lathe!
        rp = [(0.0, -0.046, 0.05), (0.028, -0.022, 0.28), (0.028, 0.022, 0.72), (0.0, 0.046, 0.95)]
        m.add_lathe(rp, c, r, center=pos, rot=rot, scale=(1.0, 0.58, 1.0), segs=6, smooth=False)
    m.finalize_export_preview(out, 'Item_Cook_R_06', p_a, p_n, target_z=0.075)


# 8. Item_Cook_R_02 (+ R_02_00) — Fairy Sundae (tall glass parfait + pink ice cream + berries + wafer + wings!)
def build_R_02(out):
    at = DishAtlas((236, 158, 196))
    at.paint_gradient(0, 2, (202, 220, 232), (242, 248, 254), spec=245, rim_rgb=(236, 108, 168), rim_v=0.52)  # glass parfait cup
    at.paint_gradient(1, 2, (218, 86, 152), (254, 178, 214), spec=195)   # pink fairy ice cream scoop!
    at.paint_gradient(2, 2, (226, 226, 226), (254, 254, 254), spec=175)  # whipped cream
    at.paint_gradient(0, 1, (118, 66, 32), (178, 118, 62), spec=110)     # chocolate wafer sticks
    at.paint_gradient(1, 1, (128, 212, 218), (222, 250, 252), spec=240)  # fairy wings
    at.paint_gradient(2, 1, (176, 24, 48), (242, 58, 82), spec=220)      # red berries
    p_a, p_n, _ = at.save(out, 'Item_Cook_R_02')
    m = DishMesh()
    # Tall stemmed glass parfait chalice
    cup_p = [
        (0.0, 0.0, 0.02), (0.064, 0.0, 0.06), (0.058, 0.018, 0.10), (0.018, 0.032, 0.16),
        (0.018, 0.088, 0.28), (0.058, 0.125, 0.42), (0.076, 0.195, 0.72),
        (0.082, 0.228, 0.88), (0.072, 0.232, 0.94), (0.0, 0.205, 0.99),
    ]
    m.add_lathe(cup_p, 0, 2, segs=22)
    # Whipped cream collar + big pink fairy ice cream scoop on top!
    m.add_torus_arc((0, 0, 0.232), 0.062, 0.022, (0, 0, 0), 2, 2, seg_u=16, seg_v=8)
    m.add_sphere((0, 0, 0.268), (0.064, 0.064, 0.056), 1, 2)
    # 2 chocolate wafer sticks tucked on the left
    m.add_curved_tube([((-0.032, 0.0, 0.245), 0.008, 0.1), ((-0.082, 0.0, 0.342), 0.008, 0.95)], 0, 1, segs=8)
    m.add_curved_tube([((-0.018, 0.015, 0.248), 0.008, 0.1), ((-0.056, 0.015, 0.348), 0.008, 0.95)], 0, 1, segs=8)
    # Fairy wings fanning out the right!
    m.add_sphere((0.088, 0.0, 0.312), (0.072, 0.008, 0.034), 1, 1, rot=(0.1, -0.65, 0.1))
    m.add_sphere((0.068, 0.0, 0.265), (0.048, 0.008, 0.024), 1, 1, rot=(-0.1, -0.35, -0.1))
    # Red berries around collar
    for ang in (0.4, 2.2, 4.0, 5.2):
        m.add_sphere((math.cos(ang) * 0.064, math.sin(ang) * 0.064, 0.244), (0.016, 0.016, 0.015), 2, 1, segs=8, rings=4)
    m.finalize_export_preview(out, 'Item_Cook_R_02', p_a, p_n, cam_pos=(0.05, -0.74, 0.38), target_z=0.175)
    # Also copy outputs for Item_Cook_R_02_00 (Second Wind variant of Fairy Sundae!)
    for ext in ('.obj', '_Alb.png', '_Nrm.png', '_Spm.png', '_preview.png'):
        shutil.copyfile(os.path.join(out, f'Item_Cook_R_02{ext}'), os.path.join(out, f'Item_Cook_R_02_00{ext}'))


# 9. Item_Cook_R_10 — Rito Festive Eggs (woven wicker basket w/ handle + colorful pastel Easter eggs!)
def build_R_10(out):
    at = DishAtlas((118, 76, 42))
    at.paint_lattice_crust(0, 2, crust_rgb=(132, 82, 42), gap_rgb=(64, 38, 18), hi_rgb=(176, 118, 64), spec=75)  # woven wicker!
    at.paint_gradient(1, 2, (218, 108, 148), (252, 186, 212), spec=195)  # pastel pink egg
    at.paint_gradient(2, 2, (98, 206, 178), (178, 246, 224), spec=195)   # pastel mint egg
    at.paint_gradient(0, 1, (226, 204, 86), (254, 244, 158), spec=195)   # pastel yellow egg
    at.paint_gradient(1, 1, (148, 112, 218), (208, 182, 252), spec=195)  # pastel lavender egg
    at.paint_gradient(2, 1, (108, 168, 232), (186, 224, 254), spec=195)  # pastel sky-blue egg
    p_a, p_n, _ = at.save(out, 'Item_Cook_R_10')
    m = DishMesh()
    # Woven wicker basket + arched carry handle!
    m.add_bowl(r=0.175, h=0.115, col=0, row=2)
    m.add_torus_arc((0, 0, 0.115), major_r=0.165, minor_r=0.016, rot=(math.pi * 0.5, 0, math.pi * 0.5),
                    col=0, row=2, arc=math.pi * 1.05, seg_u=18, seg_v=8)
    # Pile of adorable pastel-colored Rito festive eggs!
    eggs = [
        ((-0.068,  0.025, 0.118), (0.3, 0.4,  0.5), 1, 2),
        (( 0.065,  0.028, 0.120), (-0.2, 0.3, -0.4), 2, 2),
        (( 0.005, -0.052, 0.118), (0.4, -0.2,  0.8), 0, 1),
        ((-0.055, -0.045, 0.114), (-0.3, 0.2,  1.5), 1, 1),
        (( 0.068, -0.038, 0.114), (0.2, -0.4, -1.2), 2, 1),
        ((-0.015,  0.048, 0.138), (0.2, 0.2,  0.3), 2, 2),
        (( 0.025, -0.005, 0.145), (-0.3, 0.2, -0.6), 1, 2),
    ]
    for pos, rot, c, r in eggs:
        m.add_sphere(pos, (0.038, 0.038, 0.052), c, r, rot=rot, segs=14, rings=8)
    m.finalize_export_preview(out, 'Item_Cook_R_10', p_a, p_n, cam_pos=(0.06, -0.72, 0.44), target_z=0.125)


# 10. Item_Cook_K_10 — Hot Chocolate (rustic wooden/ceramic mug brimming with dark rich cocoa!)
def build_K_10(out):
    at = DishAtlas((138, 96, 56))
    at.paint_wood(0, 2, base_rgb=(142, 102, 58), dark_rgb=(82, 54, 28), spec=115)
    at.paint_gradient(1, 2, (48, 28, 18), (92, 56, 36), spec=230)  # glossy rich dark hot chocolate!
    p_a, p_n, _ = at.save(out, 'Item_Cook_K_10')
    m = DishMesh()
    m.add_mug(r=0.118, h=0.195, col_mug=0, row_mug=2, col_liq=1, row_liq=2)
    m.finalize_export_preview(out, 'Item_Cook_K_10', p_a, p_n, cam_pos=(0.06, -0.62, 0.38), target_z=0.105)


# 11. Item_Cook_AOC_03 — Stuffed Nut Bun (round wood plate + split golden bun spilling cream & roasted nuts!)
def build_AOC_03(out):
    at = DishAtlas((186, 128, 62))
    at.paint_wood(0, 2, base_rgb=(122, 82, 46), dark_rgb=(66, 42, 22))
    at.paint_gradient(1, 2, (158, 92, 34), (228, 162, 76), spec=120)     # crusty golden bun
    at.paint_gradient(2, 2, (224, 214, 188), (250, 246, 232), spec=140)  # creamy split interior
    at.paint_gradient(0, 1, (108, 72, 42), (176, 128, 78), spec=155)     # roasted nuts
    p_a, p_n, _ = at.save(out, 'Item_Cook_AOC_03')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    # Two halves of golden bun cracked open
    m.add_box_rounded((-0.078, 0.015, 0.072), (0.078, 0.072, 0.052), 1, 2, rot=(0.12, -0.25, 0.35), power=2.6)
    m.add_box_rounded(( 0.078, 0.012, 0.072), (0.078, 0.072, 0.052), 1, 2, rot=(0.12,  0.25, -0.35), power=2.6)
    # Cream filling & nuts spilling out center
    m.add_sphere((0.0, 0.005, 0.075), (0.058, 0.056, 0.042), 2, 2)
    for nx, ny, nz in [(-0.042, -0.058, 0.046), (0.008, -0.068, 0.044), (0.045, -0.052, 0.046), (0.0, 0.012, 0.112)]:
        m.add_sphere((nx, ny, nz), (0.024, 0.022, 0.020), 0, 1)
    m.finalize_export_preview(out, 'Item_Cook_AOC_03', p_a, p_n, target_z=0.06)


# 12. Item_Cook_AOC_06 — Mabe Souffle (fluted white porcelain ramekin + puffy golden souffle + lemon topper!)
def build_AOC_06(out):
    at = DishAtlas((236, 224, 158))
    at.paint_gradient(0, 2, (186, 194, 198), (250, 252, 252), spec=215,
                      stripes=18, stripe_rgb=(156, 164, 170), stripe_amp=0.35, bump_u=24.0)  # fluted white ramekin!
    at.paint_gradient(1, 2, (206, 158, 48), (248, 222, 108), spec=115)   # puffy golden baked souffle dome
    at.paint_gradient(2, 2, (218, 196, 24), (254, 242, 72), spec=210)    # bright yellow lemon/fruit garnish
    at.paint_leaf(0, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_AOC_06')
    m = DishMesh()
    # Fluted porcelain ramekin cup
    ram_p = [(0.0, 0.0, 0.04), (0.112, 0.0, 0.12), (0.128, 0.115, 0.86), (0.132, 0.128, 0.94), (0.0, 0.118, 0.99)]
    m.add_lathe(ram_p, 0, 2, segs=32, wob_fn=lambda a, z, tv: 1.0 + (0.03 * math.cos(a * 16.0) if 0.15 < tv < 0.88 else 0.0))
    # Tall risen fluffy golden souffle crown!
    m.add_sphere((0, 0, 0.152), (0.132, 0.132, 0.056), 1, 2, segs=24, rings=10)
    # Citrus garnish + green leaf on top
    m.add_sphere((0.0, 0.008, 0.222), (0.044, 0.038, 0.038), 2, 2)
    m.add_herb_sprig((0.0, 0.008, 0.254), (0.1, 0.1, 0.4), 1.25, 0, 1)
    m.finalize_export_preview(out, 'Item_Cook_AOC_06', p_a, p_n, cam_pos=(0.05, -0.62, 0.40), target_z=0.115)


# 13. Item_Cook_AOC_02 — Dubious Leaf Wrap (banana leaf + earthy pixel-censored dubious blob!)
def build_AOC_02(out):
    at = DishAtlas((92, 112, 54))
    at.paint_leaf(0, 2)
    # Earthy-brown & mossy-green pixelated dubious censor mosaic matching AOC_02 icon!
    rng = np.random.default_rng(2026)
    pal = [(118, 92, 68), (82, 74, 52), (146, 118, 86), (92, 128, 52), (156, 134, 72), (68, 62, 54), (112, 134, 62)]
    T = 170
    arr = np.zeros((T, T, 3), dtype=np.uint8)
    step = T / 9.0
    for gy in range(9):
        for gx in range(9):
            arr[int(gy*step):min(T, int((gy+1)*step)+1), int(gx*step):min(T, int((gx+1)*step)+1)] = pal[int(rng.integers(0, len(pal)))]
    at._paste(1, 2, arr, np.full((T, T, 3), [128, 128, 255]), np.full((T, T), 150.0))
    p_a, p_n, _ = at.save(out, 'Item_Cook_AOC_02', smooth=False)
    m = DishMesh()
    m.add_banana_leaf(rx=0.24, ry=0.16, col=0, row=2, curl=0.05)
    m.add_sphere((0, 0, 0.088), (0.135, 0.125, 0.074), 1, 2, segs=14, rings=8,
                 wob_fn=lambda a, z, tv: 1.0 + 0.15 * math.sin(a * 4.0 + z * 5.0), smooth=False)
    m.finalize_export_preview(out, 'Item_Cook_AOC_02', p_a, p_n, target_z=0.07)


# 14. Item_Cook_R_01 — Fudge Cake (dark wood plate + rich dark-chocolate fudge cake slice + berries + cream!)
def build_R_01(out):
    at = DishAtlas((74, 42, 28))
    at.paint_wood(0, 2, base_rgb=(104, 72, 54), dark_rgb=(54, 36, 28))
    at.paint_gradient(1, 2, (48, 24, 16), (86, 46, 30), spec=195)   # glossy dark chocolate ganache frosting
    at.paint_gradient(2, 2, (62, 32, 20), (108, 62, 38), spec=95,
                      rim_rgb=(42, 20, 14), rim_v=0.50)             # layered chocolate sponge + fudge filling!
    at.paint_gradient(0, 1, (226, 226, 226), (252, 252, 252), spec=175)  # whipped cream
    at.paint_gradient(1, 1, (108, 34, 58), (168, 62, 88), spec=215)      # dark berries
    p_a, p_n, _ = at.save(out, 'Item_Cook_R_01')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    m.add_wedge((0.0, 0.0, 0.018), 0.225, 0.118, 54, 1, 2, 2, 2, col_crust=1, row_crust=2, rot_z=2.35)
    m.add_sphere((0.056, 0.022, 0.148), (0.036, 0.036, 0.030), 0, 1)
    m.add_sphere((0.056, 0.022, 0.172), (0.020, 0.020, 0.018), 0, 1)
    for bx, by in [(-0.022, 0.032), (0.008, 0.048), (0.018, 0.012)]:
        m.add_sphere((bx, by, 0.152), (0.020, 0.020, 0.018), 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_R_01', p_a, p_n, target_z=0.08)


SW_BUILDERS = [
    ('Item_Cook_I_18', 'Ice Cream', build_I_18),
    ('Item_Cook_R_03', 'Chuchu Dumplings', build_R_03),
    ('Item_Cook_AOC_04', 'Noble Pursuit', build_AOC_04),
    ('Item_Cook_F_05', 'Rustic Superb Soup', build_F_05),
    ('Item_Cook_AOC_05', 'Ceremonial Platter', build_AOC_05),
    ('Item_Cook_AOC_01', 'Deya Hot Pot', build_AOC_01),
    ('Item_Cook_R_06', 'Jelly Rupees', build_R_06),
    ('Item_Cook_R_02', 'Fairy Sundae', build_R_02),
    ('Item_Cook_R_10', 'Rito Festive Eggs', build_R_10),
    ('Item_Cook_K_10', 'Hot Chocolate', build_K_10),
    ('Item_Cook_AOC_03', 'Stuffed Nut Bun', build_AOC_03),
    ('Item_Cook_AOC_06', 'Mabe Souffle', build_AOC_06),
    ('Item_Cook_AOC_02', 'Dubious Leaf Wrap', build_AOC_02),
    ('Item_Cook_R_01', 'Fudge Cake', build_R_01),
]

for dish_id, label, fn in SW_BUILDERS:
    fn(OUT_DIR)

cols = 5
rows = (len(SW_BUILDERS) + cols - 1) // cols
cw, ch = 176, 198
sheet = Image.new('RGB', (cols * cw, rows * ch), (26, 28, 34))
draw = ImageDraw.Draw(sheet)
for idx, (dish_id, label, _) in enumerate(SW_BUILDERS):
    r, c = divmod(idx, cols)
    x0, y0 = c * cw, r * ch
    im = Image.open(os.path.join(OUT_DIR, f'{dish_id}_preview.png')).convert('RGBA').resize((156, 156), Image.Resampling.LANCZOS)
    sheet.paste(im, (x0 + 10, y0 + 6), im)
    draw.text((x0 + 8, y0 + 164), dish_id.replace('Item_Cook_', ''), fill=(180, 210, 255))
    draw.text((x0 + 8, y0 + 178), label[:22], fill=(240, 240, 240))

sp = os.path.join(OUT_DIR, 'secondwind_preview.png')
sheet.save(sp)
print(f'ALL {len(SW_BUILDERS)} SECOND WIND CUSTOM DISHES (+ R_02_00) BUILT! Preview sheet: {sp}')
