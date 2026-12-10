"""Part 1 of remaining BotW 3D dishes (48 dishes: A_03 through G_16)."""
import math
import os
from dish_kit import DishAtlas, DishMesh


def _std_fish_atlas(at, col=1, row=2, fin_col=2, fin_row=2, belly=(218, 178, 92), back=(82, 54, 28)):
    at.paint_gradient(col, row, belly, back, brush_amp=8.0, spec=175,
                      rim_rgb=(172, 128, 56), rim_v=0.45, stripes=14, stripe_rgb=(54, 34, 18), stripe_amp=0.22,
                      bump_u=20.0, spots=[(0.86, 0.62, 0.045, (28, 22, 18)), (0.86, 0.62, 0.020, (235, 228, 200))])
    at.paint_gradient(fin_col, fin_row, (74, 48, 24), (168, 122, 56), brush_amp=7.0, spec=110,
                      stripes=10, stripe_rgb=(42, 26, 14), stripe_amp=0.45)


def _add_skewer_mushrooms(m, x_off=0.0, y_off=0.0, z_off=0.082, rot_z=0.0, cols=((1, 2), (2, 2), (0, 1), (1, 1))):
    # Simple helper for multi-skewer bundles
    cz, sz = math.cos(rot_z), math.sin(rot_z)
    def pt(lx, ly, lz):
        return (x_off + lx * cz - ly * sz, y_off + lx * sz + ly * cz, z_off + lz)
    # Stick along local X
    m.add_curved_tube([(pt(-0.24, 0, 0), 0.009, 0.05), (pt(0.24, 0, 0), 0.003, 0.95)], 0, 2, segs=8)
    m.add_mushroom(pt( 0.12, -0.01, 0.005), (0.3, 1.2, rot_z), (0.055, 0.048), 0.048, *cols[0])
    m.add_mushroom(pt( 0.02,  0.01, 0.008), (0.4, 0.2, rot_z), (0.052, 0.048), 0.068, *cols[1], is_truffle=True)
    m.add_mushroom(pt(-0.07, -0.01, 0.005), (-0.9, -0.3, rot_z), (0.054, 0.048), 0.046, *cols[2])
    m.add_mushroom(pt(-0.14,  0.01, 0.002), (0.5, -1.0, rot_z), (0.046, 0.042), 0.044, *cols[3])


# ---------------------------------------------------------------------------
# Steamed on Banana Leaf: A_03, A_04, A_05
# ---------------------------------------------------------------------------
def build_A_03(out):  # Steamed Fruit (banana leaf + red apple + yellow banana + 2 acorns)
    at = DishAtlas((74, 128, 42))
    at.paint_leaf(0, 2)
    at.paint_gradient(1, 2, (132, 22, 26), (218, 48, 44), brush_amp=5.0, spec=195)   # red apple
    at.paint_gradient(2, 2, (196, 146, 28), (248, 212, 68), brush_amp=5.0, spec=155) # yellow banana
    at.paint_gradient(0, 1, (72, 42, 24), (138, 86, 48), brush_amp=6.0, spec=140)    # roasted acorns
    p_a, p_n, _ = at.save(out, 'Item_Cook_A_03')
    m = DishMesh()
    m.add_banana_leaf(rx=0.24, ry=0.16, col=0, row=2, curl=0.05)
    m.add_sphere((-0.02, 0.045, 0.115), (0.068, 0.064, 0.064), 1, 2)
    m.add_banana((0.02, -0.012, 0.078), (0.25, -0.18, 0.25), length=0.28, col=2, row=2)
    m.add_sphere((-0.09, -0.045, 0.060), (0.036, 0.032, 0.038), 0, 1, rot=(0.2, 0.4, 0.1))
    m.add_sphere((-0.01, -0.065, 0.056), (0.034, 0.030, 0.034), 0, 1, rot=(-0.2, 0.3, 0.6))
    m.finalize_export_preview(out, 'Item_Cook_A_03', p_a, p_n, target_z=0.065)


def build_A_04(out):  # Steamed Fish (banana leaf + whole steamed golden-olive Hyrule Bass)
    at = DishAtlas((86, 124, 48))
    at.paint_leaf(0, 2)
    _std_fish_atlas(at, 1, 2, 2, 2, belly=(208, 178, 108), back=(112, 86, 52))
    p_a, p_n, _ = at.save(out, 'Item_Cook_A_04')
    m = DishMesh()
    m.add_banana_leaf(rx=0.25, ry=0.16, col=0, row=2, curl=0.05)
    m.add_fish((0.01, 0.0, 0.072), (1.35, 0.08, -0.15), length=0.38, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.finalize_export_preview(out, 'Item_Cook_A_04', p_a, p_n, target_z=0.055)


def build_A_05(out):  # Steamed Meat (banana leaf + thick round braised steak)
    at = DishAtlas((92, 112, 46))
    at.paint_leaf(0, 2)
    at.paint_meat(1, 2, base_rgb=(132, 74, 52), sear_rgb=(64, 34, 26), fat_rgb=(198, 162, 134), spec=155)
    p_a, p_n, _ = at.save(out, 'Item_Cook_A_05')
    m = DishMesh()
    m.add_banana_leaf(rx=0.24, ry=0.16, col=0, row=2, curl=0.05)
    m.add_box_rounded((0.0, 0.0, 0.068), (0.142, 0.098, 0.044), 1, 2, rot=(0.05, 0.04, 0.12), power=2.8, wob_amp=0.05)
    m.finalize_export_preview(out, 'Item_Cook_A_05', p_a, p_n, target_z=0.055)


# ---------------------------------------------------------------------------
# A_07, A_08, A_11..A_14
# ---------------------------------------------------------------------------
def build_A_07(out):  # Fruit and Mushroom Mix (white round plate + mushrooms + glossy fruits)
    at = DishAtlas((158, 128, 72))
    at.paint_ceramic(0, 2)
    at.paint_mushroom_cap(1, 2, (142, 104, 64), (112, 78, 46), (54, 36, 22), gills=True)
    at.paint_mushroom_cap(2, 2, (74, 54, 82), (56, 40, 66), (34, 24, 42), ribs=10)
    at.paint_gradient(0, 1, (148, 26, 36), (226, 48, 56), spec=210)     # red fruit
    at.paint_gradient(1, 1, (118, 168, 36), (196, 226, 74), spec=195)   # green fruit
    at.paint_gradient(2, 1, (226, 128, 24), (252, 188, 52), spec=190)   # orange wedge
    at.paint_gradient(0, 0, (42, 48, 134), (86, 98, 208), spec=205)     # blueberries
    p_a, p_n, _ = at.save(out, 'Item_Cook_A_07')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.036, col=0, row=2)
    m.add_mushroom((-0.02, 0.075, 0.108), (0.2, -0.15, 0.2), (0.075, 0.068), 0.062, 1, 2)
    m.add_mushroom((-0.095, -0.015, 0.068), (0.3, 0.2, -0.3), (0.054, 0.050), 0.068, 2, 2, is_truffle=True)
    m.add_mushroom(( 0.088,  0.032, 0.078), (-0.7, 0.5, 0.2), (0.064, 0.058), 0.052, 1, 2)
    m.add_sphere(( 0.055, -0.052, 0.056), (0.044, 0.042, 0.036), 0, 1)
    m.add_sphere((-0.025, -0.058, 0.054), (0.042, 0.038, 0.034), 1, 1)
    m.add_wedge((-0.048, 0.012, 0.044), 0.072, 0.032, 58, 2, 1, 2, 1, rot_z=1.8)
    for bx, by in [(0.01, -0.082), (0.028, -0.024), (-0.01, -0.018)]:
        m.add_sphere((bx, by, 0.060), (0.016, 0.016, 0.015), 0, 0, segs=10, rings=5)
    m.finalize_export_preview(out, 'Item_Cook_A_07', p_a, p_n, target_z=0.055)


def build_A_08(out):  # Fish and Mushroom Skewer
    at = DishAtlas((110, 78, 42))
    at.paint_bamboo(0, 2)
    _std_fish_atlas(at, 1, 2, 2, 2)
    at.paint_mushroom_cap(0, 1, (142, 108, 70), (116, 82, 50), (58, 38, 24), gills=True)
    at.paint_mushroom_cap(1, 1, (212, 108, 48), (178, 78, 34), (88, 40, 24), gills=True)
    at.paint_gradient(2, 1, (112, 120, 112), (238, 234, 214), spec=95)
    p_a, p_n, _ = at.save(out, 'Item_Cook_A_08')
    m = DishMesh()
    Z0 = 0.082
    m.add_skewer_stick(length=0.58, z_center=Z0, col=0, row=2)
    m.add_fish((-0.02, 0.0, Z0 + 0.005), (0.25, 0.05, 0.95), length=0.33, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.add_mushroom(( 0.155, -0.012, Z0 + 0.006), (0.35, 1.25, 0.2), (0.064, 0.056), 0.056, 0, 1)
    m.add_sphere(( 0.105,  0.022, Z0 + 0.014), (0.018, 0.050, 0.056), 2, 1, rot=(0.2, -0.35, 0.4))
    m.add_mushroom((-0.155, -0.016, Z0 - 0.002), (0.65, -1.15, -0.25), (0.058, 0.052), 0.052, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_A_08', p_a, p_n, target_z=Z0)


def build_A_11(out):  # Glazed Mushrooms (white plate + glossy amber glaze + mushrooms)
    at = DishAtlas((110, 74, 42))
    at.paint_ceramic(0, 2)
    at.paint_gradient(1, 2, (98, 52, 18), (168, 96, 32), spec=235)  # glossy amber glaze
    at.paint_mushroom_cap(2, 2, (124, 86, 48), (94, 62, 34), (48, 30, 18), gills=True, spec=215)
    at.paint_mushroom_cap(0, 1, (68, 48, 72), (48, 34, 54), (28, 20, 34), ribs=10, spec=220)
    at.paint_gradient(1, 1, (164, 154, 128), (236, 228, 198), spec=165)
    p_a, p_n, _ = at.save(out, 'Item_Cook_A_11')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.036, col=0, row=2)
    m.add_sphere((0, 0, 0.020), (0.165, 0.165, 0.015), 1, 2)
    m.add_mushroom(( 0.02,  0.055, 0.095), (0.2, -0.2, 0.3), (0.068, 0.062), 0.058, 2, 2, stem_col=1, stem_row=1)
    m.add_mushroom((-0.075, -0.025, 0.072), (0.3, 0.2, -0.2), (0.058, 0.054), 0.074, 0, 1, is_truffle=True)
    m.add_mushroom(( 0.088, -0.028, 0.074), (-0.7, 0.6, 0.2), (0.062, 0.056), 0.052, 2, 2, stem_col=1, stem_row=1)
    m.add_mushroom((-0.082,  0.058, 0.076), (0.25, -0.4, 0.5), (0.052, 0.048), 0.048, 2, 2)
    m.finalize_export_preview(out, 'Item_Cook_A_11', p_a, p_n, target_z=0.055)


def build_A_12(out):  # Glazed Meat (white plate + 2 thick layered honey-glazed pork slabs in sauce)
    at = DishAtlas((110, 62, 36))
    at.paint_ceramic(0, 2)
    at.paint_gradient(1, 2, (74, 34, 16), (134, 68, 28), spec=235)  # glossy sauce
    at.paint_meat(2, 2, base_rgb=(122, 66, 42), sear_rgb=(54, 24, 16), fat_rgb=(218, 184, 152), spec=215)
    p_a, p_n, _ = at.save(out, 'Item_Cook_A_12')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.036, col=0, row=2)
    m.add_sphere((0, 0, 0.020), (0.165, 0.165, 0.015), 1, 2)
    m.add_box_rounded((-0.068, 0.012, 0.076), (0.072, 0.078, 0.056), 2, 2, rot=(0.08, -0.08, 0.22), power=3.6)
    m.add_box_rounded(( 0.058, -0.012, 0.072), (0.072, 0.076, 0.052), 2, 2, rot=(-0.06, 0.10, -0.18), power=3.6)
    m.finalize_export_preview(out, 'Item_Cook_A_12', p_a, p_n, target_z=0.055)


def build_A_13(out):  # Glazed Seafood (white plate + glossy glazed fish fillet in dark sauce)
    at = DishAtlas((132, 92, 42))
    at.paint_ceramic(0, 2)
    at.paint_gradient(1, 2, (74, 38, 18), (138, 76, 30), spec=235)  # glaze sauce
    at.paint_gradient(2, 2, (206, 156, 62), (62, 68, 86), brush_amp=7.0, spec=220,
                      rim_rgb=(188, 134, 48), rim_v=0.45)  # seared fish fillet w/ dark skin edge
    p_a, p_n, _ = at.save(out, 'Item_Cook_A_13')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.036, col=0, row=2)
    m.add_sphere((0, 0, 0.020), (0.165, 0.165, 0.015), 1, 2)
    m.add_box_rounded((0.0, 0.0, 0.062), (0.145, 0.078, 0.038), 2, 2, rot=(0.12, 0.04, 0.18), power=2.6)
    m.finalize_export_preview(out, 'Item_Cook_A_13', p_a, p_n, target_z=0.05)


def build_A_14(out):  # Glazed Veggies (white plate + glazed pumpkin wedges, leafy greens & orange cubes)
    at = DishAtlas((110, 128, 48))
    at.paint_ceramic(0, 2)
    at.paint_gradient(1, 2, (78, 44, 18), (144, 84, 30), spec=235)  # amber glaze
    at.paint_gradient(2, 2, (168, 76, 22), (234, 136, 44), spec=205) # glazed pumpkin/carrot cubes
    at.paint_leaf(0, 1, base_rgb=(82, 148, 48), dark_rgb=(42, 86, 26), vein_rgb=(142, 202, 82), spec=190)
    p_a, p_n, _ = at.save(out, 'Item_Cook_A_14')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.036, col=0, row=2)
    m.add_sphere((0, 0, 0.020), (0.165, 0.165, 0.015), 1, 2)
    # Leafy greens on left
    m.add_sphere((-0.075, 0.025, 0.056), (0.078, 0.058, 0.032), 0, 1, rot=(0.1, 0.1, 0.4))
    # Glazed pumpkin wedge & cubes on right
    m.add_wedge((0.045, 0.032, 0.030), 0.105, 0.052, 54, 2, 2, 2, 2, col_crust=0, row_crust=1, rot_z=0.5)
    for cx, cy in [(-0.02, -0.055), (0.045, -0.052), (0.095, -0.015)]:
        m.add_box_rounded((cx, cy, 0.056), (0.034, 0.030, 0.028), 2, 2, rot=(0.1, 0.15, cx * 6.0), power=3.2)
    m.finalize_export_preview(out, 'Item_Cook_A_14', p_a, p_n, target_z=0.05)


# ---------------------------------------------------------------------------
# Copious Dishes: B_11, B_12, B_13, B_15, B_16
# ---------------------------------------------------------------------------
def build_B_11(out):  # Copious Fried Wild Greens (overflowing white square plate of greens)
    at = DishAtlas((86, 134, 48))
    at.paint_ceramic(0, 2)
    at.paint_leaf(1, 2, base_rgb=(96, 168, 44), dark_rgb=(44, 96, 24), vein_rgb=(156, 212, 78))
    at.paint_gradient(2, 2, (92, 148, 36), (176, 218, 70), spec=175)
    at.paint_gradient(0, 1, (186, 198, 128), (238, 234, 186), spec=120)
    at.paint_gradient(1, 1, (152, 52, 66), (92, 156, 54), spec=125)
    at.paint_gradient(2, 1, (164, 154, 78), (224, 214, 136), spec=110)
    p_a, p_n, _ = at.save(out, 'Item_Cook_B_11')
    m = DishMesh()
    m.add_square_plate(rx=0.23, ry=0.18, h=0.028, col=0, row=2)
    for lx, ly, rz in [(-0.05, 0.0, 0.2), (0.05, 0.02, -0.3), (0.0, -0.04, 0.8), (0.0, 0.05, -0.8)]:
        m.add_sphere((lx, ly, 0.044), (0.125, 0.082, 0.028), 1, 2, rot=(0.05, 0.04, rz))
    for gx, gy, gz, sc in [(0.065, 0.052, 0.105, 1.0), (0.125, 0.025, 0.092, 0.88), (0.015, 0.068, 0.112, 0.86)]:
        m.add_sphere((gx, gy, gz), (0.055 * sc, 0.050 * sc, 0.066 * sc), 2, 2, rot=(0.2, 0.1, gx * 4.0))
    m.add_sphere((0.115, -0.042, 0.068), (0.052, 0.046, 0.046), 2, 2)
    m.add_sphere((0.112, -0.052, 0.072), (0.036, 0.036, 0.020), 0, 1, rot=(1.1, 0.1, 0.2))
    for i, (rx, ry, rz) in enumerate([(-0.12, 0.05, 0.065), (-0.11, 0.01, 0.060), (-0.10, 0.08, 0.082), (-0.13, -0.02, 0.055)]):
        m.add_box_rounded((rx, ry, rz), (0.080, 0.015, 0.014), 2, 1, rot=(0.1, -0.25, 0.35 + i * 0.18), power=2.4)
    for hx, hy, hz in [(-0.03, -0.035, 0.076), (-0.07, -0.052, 0.068), (0.02, -0.01, 0.088)]:
        m.add_herb_sprig((hx, hy, hz), (0.2, -0.1, hx * 6.0), 1.5, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_B_11', p_a, p_n, target_z=0.065)


def build_B_12(out):  # Copious Simmered Fruit (deep white bowl overflowing with simmered fruits!)
    at = DishAtlas((195, 130, 52))
    at.paint_ceramic(0, 2, base_rgb=(242, 238, 228), rim_rgb=(220, 198, 162), shadow_rgb=(172, 168, 162), spec=200)
    at.paint_gradient(1, 2, (164, 78, 24), (218, 128, 38), spec=225)
    at.paint_gradient(2, 2, (132, 22, 34), (218, 42, 56), spec=215)
    at.paint_gradient(0, 1, (112, 158, 34), (196, 224, 72), spec=195)
    at.paint_gradient(1, 1, (226, 128, 24), (252, 188, 52), spec=190)
    at.paint_gradient(2, 1, (38, 44, 124), (86, 98, 202), spec=210)
    p_a, p_n, _ = at.save(out, 'Item_Cook_B_12')
    m = DishMesh()
    m.add_bowl(r=0.19, h=0.125, col=0, row=2)
    m.add_sphere((0, 0, 0.104), (0.172, 0.172, 0.018), 1, 2)
    m.add_wedge((-0.075, 0.065, 0.112), 0.105, 0.036, 62, 1, 1, 1, 1, rot_z=2.1)
    m.add_wedge(( 0.075, 0.065, 0.112), 0.090, 0.032, 54, 1, 1, 1, 1, rot_z=0.9)
    for fx, fy, fz, c, r in [(0.075, -0.02, 0.128, 2, 2), (0.015, 0.055, 0.132, 2, 2),
                             (-0.068, -0.035, 0.126, 0, 1), (-0.012, -0.078, 0.124, 0, 1)]:
        m.add_sphere((fx, fy, fz), (0.048, 0.044, 0.038), c, r)
    for bx, by, bz in [(0.0, 0.01, 0.140), (0.025, 0.022, 0.138), (-0.024, 0.018, 0.136), (0.012, -0.018, 0.138)]:
        m.add_sphere((bx, by, bz), (0.019, 0.019, 0.017), 2, 1, segs=10, rings=5)
    m.finalize_export_preview(out, 'Item_Cook_B_12', p_a, p_n, target_z=0.08)


def build_B_13(out):  # Copious Mushroom Skewers (white plate + 2 crisscrossed mushroom skewers!)
    at = DishAtlas((120, 92, 62))
    at.paint_bamboo(0, 2)
    at.paint_mushroom_cap(1, 2, (142, 108, 70), (116, 82, 50), (58, 38, 24), gills=True)
    at.paint_mushroom_cap(2, 2, (74, 54, 82), (56, 40, 66), (34, 24, 42), ribs=10)
    at.paint_mushroom_cap(0, 1, (216, 114, 54), (184, 82, 36), (92, 42, 24), gills=True)
    at.paint_mushroom_cap(1, 1, (226, 178, 56), (192, 138, 38), (96, 82, 38))
    at.paint_ceramic(2, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_B_13')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.032, col=2, row=1)
    _add_skewer_mushrooms(m, x_off=0.0, y_off=-0.042, z_off=0.072, rot_z= 0.25)
    _add_skewer_mushrooms(m, x_off=0.0, y_off= 0.042, z_off=0.105, rot_z=-0.28)
    m.finalize_export_preview(out, 'Item_Cook_B_13', p_a, p_n, target_z=0.065)


def build_B_15(out):  # Copious Seafood Skewers (2 stacked fish skewers with 3 golden fish!)
    at = DishAtlas((110, 82, 44))
    at.paint_bamboo(0, 2)
    _std_fish_atlas(at, 1, 2, 2, 2)
    p_a, p_n, _ = at.save(out, 'Item_Cook_B_15')
    m = DishMesh()
    m.add_skewer_stick(length=0.56, z_center=0.068, col=0, row=2)
    m.add_curved_tube([((-0.26, 0.065, 0.118), 0.009, 0.05), ((0.26, 0.055, 0.118), 0.003, 0.95)], 0, 2, segs=8)
    m.add_fish(( 0.075, -0.015, 0.072), (0.18, -0.10, 1.05), length=0.30, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.add_fish((-0.075, -0.045, 0.064), (0.18,  0.08, 1.05), length=0.29, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.add_fish(( 0.015,  0.068, 0.122), (0.16, -0.06, 1.02), length=0.31, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.finalize_export_preview(out, 'Item_Cook_B_15', p_a, p_n, target_z=0.085)


def build_B_16(out):  # Copious Meat Skewers (2 crossed meat skewers!)
    at = DishAtlas((75, 42, 30))
    at.paint_bamboo(0, 2)
    at.paint_meat(1, 2, base_rgb=(104, 52, 38), sear_rgb=(44, 22, 18), fat_rgb=(176, 134, 108), spec=165)
    at.paint_meat(2, 2, base_rgb=(92, 46, 34),  sear_rgb=(38, 18, 16), fat_rgb=(162, 122, 96),  spec=155)
    p_a, p_n, _ = at.save(out, 'Item_Cook_B_16')
    m = DishMesh()
    for oy, oz, rz, n_c in [(-0.048, 0.068, 0.18, 4), (0.048, 0.115, -0.22, 4)]:
        cz, sz = math.cos(rz), math.sin(rz)
        def pt(lx):
            return (lx * cz, oy + lx * sz, oz)
        m.add_curved_tube([(pt(-0.27), 0.010, 0.05), (pt(0.27), 0.002, 0.95)], 0, 2, segs=8)
        for k, lx in enumerate([0.13, 0.042, -0.045, -0.13]):
            m.add_box_rounded(pt(lx), (0.040, 0.062, 0.056), 1 if k % 2 == 0 else 2, 2, rot=(0.15 * k, 0.05, rz), power=3.2)
    m.finalize_export_preview(out, 'Item_Cook_B_16', p_a, p_n, target_z=0.085)


# ---------------------------------------------------------------------------
# Meat & Seafood Fry Skillets: B_17, B_18, B_19 + B_21, B_22, B_23
# ---------------------------------------------------------------------------
def _build_meat_seafood_fry(out, dish_id, tier=1):
    at = DishAtlas((64, 58, 56))
    at.paint_ceramic(0, 2, base_rgb=(66, 68, 76), rim_rgb=(104, 108, 118), shadow_rgb=(36, 38, 44), spec=160)  # dark cast iron skillet
    at.paint_meat(1, 2, base_rgb=(124, 62, 40), sear_rgb=(46, 22, 16), fat_rgb=(192, 152, 118), grill_grid=True, spec=175)
    at.paint_gradient(2, 2, (206, 178, 118), (82, 86, 98), spec=180, stripes=8, stripe_rgb=(54, 48, 42), stripe_amp=0.3) # fish steak
    at.paint_meat(0, 1, base_rgb=(156, 96, 44), sear_rgb=(72, 38, 18), fat_rgb=(218, 178, 122), spec=170)  # golden poultry leg
    at.paint_gradient(1, 1, (158, 28, 24), (228, 56, 42), spec=195)   # tomato wedge
    at.paint_leaf(2, 1)
    at.paint_gradient(0, 0, (198, 190, 168), (246, 242, 228), spec=110)  # bone
    p_a, p_n, _ = at.save(out, dish_id)
    m = DishMesh()
    m.add_skillet(r=0.215, h=0.044, col=0, row=2)
    # Fish steak/fillet back
    if tier == 3:
        m.add_fish((0.02, 0.068, 0.072), (0.95, 0.05, 0.15), length=0.28, col_body=2, row_body=2, col_fin=2, row_fin=2)
    else:
        m.add_box_rounded((-0.02, 0.055, 0.062), (0.115, 0.066, 0.032), 2, 2, rot=(0.08, 0.04, 0.12), power=2.6)
    # Seared steak left/front
    m.add_box_rounded((-0.072, -0.032, 0.066), (0.082 + 0.012 * tier, 0.064, 0.036 + 0.006 * tier), 1, 2, rot=(0.06, -0.05, 0.25), power=3.0)
    # Golden poultry drumstick right/front
    m.add_sphere((0.055, -0.042, 0.068), (0.066 + 0.008 * tier, 0.046, 0.038), 0, 1, rot=(0.05, 0.12, -0.45))
    m.add_bone((0.122, -0.062, 0.076), (0.0, 1.48, -0.45), length=0.080, col=0, row=0)
    # Tomato & greens garnish
    m.add_wedge((0.115, 0.042, 0.034), 0.058, 0.032, 54, 1, 1, 1, 1, rot_z=0.4)
    m.add_herb_sprig((0.088, 0.085, 0.068), (0.1, 0.1, 0.3), 1.35, 2, 1)
    m.finalize_export_preview(out, dish_id, p_a, p_n, target_z=0.055)


def build_B_17(out): _build_meat_seafood_fry(out, 'Item_Cook_B_17', tier=1)
def build_B_18(out): _build_meat_seafood_fry(out, 'Item_Cook_B_18', tier=2)
def build_B_19(out): _build_meat_seafood_fry(out, 'Item_Cook_B_19', tier=3)


def build_B_21(out):  # Sautéed Peppers (white plate + pile of bright red-orange roasted Spicy Peppers)
    at = DishAtlas((196, 54, 28))
    at.paint_ceramic(0, 2)
    at.paint_gradient(1, 2, (154, 28, 18), (236, 72, 32), spec=215)   # glossy red-orange spicy pepper
    at.paint_gradient(2, 2, (186, 52, 22), (248, 118, 36), spec=210)  # lighter orange-red pepper
    at.paint_leaf(0, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_B_21')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.034, col=0, row=2)
    m.add_sphere((0, 0, 0.036), (0.155, 0.145, 0.018), 0, 1)
    peppers = [
        ((-0.065,  0.035, 0.075), (0.2, 0.4,  0.5), 1, 2),
        (( 0.055,  0.042, 0.078), (-0.2, 0.3, -0.6), 2, 2),
        (( 0.005, -0.035, 0.072), (0.3, -0.2,  1.2), 1, 2),
        ((-0.072, -0.042, 0.066), (-0.1, 0.5,  2.1), 2, 2),
        (( 0.078, -0.025, 0.068), (0.2, -0.4, -1.4), 1, 2),
        (( 0.002,  0.015, 0.112), (0.1, 0.2,  0.8), 2, 2),
    ]
    for pos, rot, c, r in peppers:
        m.add_banana(pos, rot, length=0.145, col=c, row=r)
    m.add_herb_sprig((0.0, 0.015, 0.138), (0.0, 0.0, 0.3), 1.1, 0, 1)
    m.finalize_export_preview(out, 'Item_Cook_B_21', p_a, p_n, target_z=0.06)


def build_B_22(out):  # Sautéed Nuts (white plate + tall mound of golden roasted acorns & tree nuts)
    at = DishAtlas((168, 128, 68))
    at.paint_ceramic(0, 2)
    at.paint_gradient(1, 2, (132, 88, 42), (218, 168, 92), spec=165)  # golden roasted nut
    at.paint_gradient(2, 2, (74, 46, 26), (138, 92, 52), spec=150)    # dark acorn cap/nut
    p_a, p_n, _ = at.save(out, 'Item_Cook_B_22')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.034, col=0, row=2)
    nuts = [
        (( 0.00,  0.00, 0.065), (0.125, 0.115, 0.045), 1, 2),
        ((-0.075, 0.035, 0.068), (0.042, 0.036, 0.034), 1, 2),
        (( 0.072, 0.032, 0.070), (0.044, 0.038, 0.034), 2, 2),
        ((-0.042, -0.065, 0.065), (0.040, 0.036, 0.032), 2, 2),
        (( 0.052, -0.058, 0.066), (0.042, 0.036, 0.032), 1, 2),
        ((-0.035,  0.015, 0.105), (0.042, 0.038, 0.036), 1, 2),
        (( 0.042, -0.008, 0.102), (0.040, 0.036, 0.034), 1, 2),
        (( 0.002,  0.010, 0.142), (0.044, 0.038, 0.042), 2, 2),
    ]
    for pos, rads, c, r in nuts:
        m.add_sphere(pos, rads, c, r, rot=(pos[0] * 3.0, pos[1] * 3.0, pos[2] * 4.0))
    m.finalize_export_preview(out, 'Item_Cook_B_22', p_a, p_n, target_z=0.07)


def build_B_23(out):  # Seafood Skewer (skewer piercing snail shell + golden fish + bright red crab!)
    at = DishAtlas((132, 74, 42))
    at.paint_bamboo(0, 2)
    _std_fish_atlas(at, 1, 2, 2, 2)
    at.paint_gradient(0, 1, (148, 28, 22), (232, 62, 34), spec=195)   # bright red crab
    at.paint_gradient(1, 1, (112, 108, 92), (188, 178, 148), spec=150, stripes=6, stripe_rgb=(64, 62, 54)) # snail shell
    p_a, p_n, _ = at.save(out, 'Item_Cook_B_23')
    m = DishMesh()
    Z0 = 0.085
    m.add_skewer_stick(length=0.58, z_center=Z0, col=0, row=2)
    m.add_sphere((0.155, 0.01, Z0 + 0.008), (0.056, 0.048, 0.048), 1, 1)
    m.add_fish((0.0, 0.008, Z0 + 0.006), (0.22, 0.05, 0.92), length=0.31, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.add_crab((-0.125, -0.012, Z0 - 0.012), (0.35, -0.25, -0.55), scale=0.88, col=0, row=1)
    m.finalize_export_preview(out, 'Item_Cook_B_23', p_a, p_n, target_z=Z0)


# ---------------------------------------------------------------------------
# Salt-Grilled & Pepper Series: D_01..D_10 (D_04 already done!)
# ---------------------------------------------------------------------------
def build_D_01(out):  # Salt-Grilled Mushrooms
    at = DishAtlas((110, 82, 58))
    at.paint_ceramic(0, 2)
    at.paint_mushroom_cap(1, 2, (138, 98, 62), (106, 72, 42), (54, 34, 22),
                          spots=[(0.25, 0.72, 0.04, (248, 248, 242)), (0.62, 0.68, 0.035, (248, 248, 242))], gills=True)
    at.paint_mushroom_cap(2, 2, (74, 54, 82), (56, 40, 66), (34, 24, 42), ribs=10,
                          spots=[(0.35, 0.70, 0.035, (248, 248, 242)), (0.72, 0.65, 0.03, (248, 248, 242))])
    at.paint_leaf(0, 1)
    at.paint_gradient(1, 1, (164, 154, 128), (242, 236, 214), spec=95)
    p_a, p_n, _ = at.save(out, 'Item_Cook_D_01')
    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    m.add_sphere((0, 0, 0.032), (0.145, 0.095, 0.014), 0, 1)
    m.add_mushroom((-0.055, 0.038, 0.105), (0.2, -0.2, 0.3), (0.072, 0.064), 0.062, 1, 2, stem_col=1, stem_row=1)
    m.add_mushroom((-0.015, -0.042, 0.068), (0.25, 0.15, -0.2), (0.052, 0.048), 0.068, 2, 2, is_truffle=True)
    m.add_mushroom(( 0.082, -0.015, 0.076), (-0.75, 0.60, 0.2), (0.062, 0.056), 0.054, 1, 2, stem_col=1, stem_row=1)
    m.add_mushroom((-0.118, -0.025, 0.072), (0.3, -0.4, 0.4), (0.048, 0.044), 0.046, 1, 2)
    m.finalize_export_preview(out, 'Item_Cook_D_01', p_a, p_n, target_z=0.055)


def build_D_02(out):  # Salt-Grilled Greens
    at = DishAtlas((86, 134, 48))
    at.paint_ceramic(0, 2)
    at.paint_leaf(1, 2, base_rgb=(96, 162, 44), dark_rgb=(44, 92, 24), vein_rgb=(156, 208, 78))
    at.paint_gradient(2, 2, (92, 146, 36), (176, 214, 70), spec=175,
                      spots=[(0.3, 0.7, 0.035, (250, 250, 245)), (0.65, 0.62, 0.03, (250, 250, 245))])
    at.paint_gradient(0, 1, (186, 198, 128), (238, 234, 186), spec=120)
    at.paint_gradient(1, 1, (164, 154, 78), (226, 216, 138), spec=110)
    p_a, p_n, _ = at.save(out, 'Item_Cook_D_02')
    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    m.add_sphere((0, 0, 0.036), (0.145, 0.095, 0.018), 1, 2)
    m.add_sphere((0.062, 0.045, 0.088), (0.056, 0.050, 0.066), 2, 2, rot=(0.2, 0.15, 0.3))
    m.add_sphere((0.108, -0.032, 0.066), (0.050, 0.045, 0.046), 2, 2)
    m.add_sphere((0.105, -0.042, 0.070), (0.034, 0.034, 0.018), 0, 1, rot=(1.1, 0.1, 0.2))
    for i, (rx, ry, rz) in enumerate([(-0.11, 0.035, 0.056), (-0.10, -0.008, 0.052), (-0.09, 0.058, 0.064)]):
        m.add_box_rounded((rx, ry, rz), (0.074, 0.015, 0.014), 1, 1, rot=(0.1, -0.25, 0.35 + i * 0.2), power=2.4)
    m.finalize_export_preview(out, 'Item_Cook_D_02', p_a, p_n, target_z=0.055)


def build_D_03(out):  # Salt-Grilled Fish
    at = DishAtlas((112, 86, 48))
    at.paint_ceramic(0, 2)
    _std_fish_atlas(at, 1, 2, 2, 2)
    at.paint_leaf(0, 1)
    at.paint_gradient(1, 1, (226, 178, 168), (248, 224, 218), spec=125)  # grated radish garnish
    p_a, p_n, _ = at.save(out, 'Item_Cook_D_03')
    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    m.add_sphere((0, 0, 0.032), (0.145, 0.095, 0.014), 0, 1)
    m.add_fish((0.0, 0.015, 0.074), (1.35, 0.08, -0.10), length=0.38, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.add_sphere((0.115, -0.055, 0.048), (0.034, 0.028, 0.026), 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_D_03', p_a, p_n, target_z=0.055)


def build_D_05(out):  # Salt-Grilled Prime Meat
    at = DishAtlas((122, 68, 42))
    at.paint_ceramic(0, 2)
    at.paint_meat(1, 2, base_rgb=(118, 60, 40), sear_rgb=(42, 20, 16), fat_rgb=(192, 154, 122), grill_grid=True, salt_flakes=True)
    at.paint_meat(2, 2, base_rgb=(186, 128, 56), sear_rgb=(98, 54, 22), fat_rgb=(236, 204, 142), grill_grid=True, salt_flakes=True)
    at.paint_leaf(0, 1)
    at.paint_gradient(1, 1, (226, 188, 38), (252, 238, 118), spec=165)
    p_a, p_n, _ = at.save(out, 'Item_Cook_D_05')
    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    m.add_sphere((0, 0, 0.032), (0.15, 0.10, 0.014), 0, 1)
    m.add_box_rounded((-0.042, 0.044, 0.072), (0.118, 0.084, 0.040), 1, 2, rot=(0.06, 0.05, 0.15), power=3.0)
    m.add_box_rounded(( 0.065, -0.028, 0.064), (0.095, 0.066, 0.032), 2, 2, rot=(0.04, -0.08, -0.35), power=2.8)
    m.add_wedge((-0.098, -0.055, 0.032), 0.068, 0.034, 54, 1, 1, 1, 1, rot_z=0.6)
    m.finalize_export_preview(out, 'Item_Cook_D_05', p_a, p_n, target_z=0.055)


def build_D_06(out):  # Salt-Grilled Gourmet Meat (massive bone-in gourmet ham + seared chop!)
    at = DishAtlas((116, 62, 38))
    at.paint_ceramic(0, 2)
    at.paint_meat(1, 2, base_rgb=(104, 52, 34), sear_rgb=(40, 18, 14), fat_rgb=(196, 152, 118), grill_grid=True, salt_flakes=True)
    at.paint_meat(2, 2, base_rgb=(156, 88, 46), sear_rgb=(64, 32, 18), fat_rgb=(224, 178, 132), salt_flakes=True)
    at.paint_leaf(0, 1)
    at.paint_gradient(1, 1, (226, 188, 38), (252, 238, 118), spec=165)
    at.paint_gradient(2, 1, (206, 198, 176), (248, 244, 232), spec=115)  # ham bone
    p_a, p_n, _ = at.save(out, 'Item_Cook_D_06')
    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    m.add_sphere((0, 0, 0.032), (0.15, 0.10, 0.014), 0, 1)
    # Huge gourmet roast ham back-left with big bone protruding!
    m.add_sphere((-0.025, 0.038, 0.102), (0.105, 0.088, 0.072), 1, 2, rot=(0.15, 0.25, 0.35))
    m.add_bone((-0.118, 0.048, 0.082), (0.0, 1.35, 0.25), length=0.085, col=2, row=1)
    m.add_box_rounded((0.068, -0.042, 0.062), (0.086, 0.062, 0.034), 2, 2, rot=(0.06, -0.08, -0.35), power=2.8)
    m.add_wedge((-0.075, -0.068, 0.032), 0.065, 0.032, 52, 1, 1, 1, 1, rot_z=0.5)
    m.finalize_export_preview(out, 'Item_Cook_D_06', p_a, p_n, target_z=0.065)


def build_D_07(out):  # Pepper Steak (dark cast iron plate + grilled steak + golden chop + red chili pepper!)
    at = DishAtlas((110, 56, 36))
    at.paint_ceramic(0, 2, base_rgb=(68, 66, 72), rim_rgb=(108, 106, 114), shadow_rgb=(36, 36, 42), spec=165)
    at.paint_meat(1, 2, base_rgb=(118, 56, 36), sear_rgb=(40, 18, 14), fat_rgb=(186, 146, 114), grill_grid=True)
    at.paint_meat(2, 2, base_rgb=(188, 128, 54), sear_rgb=(96, 52, 22), fat_rgb=(236, 204, 142), grill_grid=True)
    at.paint_gradient(0, 1, (158, 22, 18), (236, 54, 30), spec=205)  # bright red chili pepper
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_D_07')
    m = DishMesh()
    m.add_skillet(r=0.215, h=0.042, col=0, row=2)
    m.add_box_rounded((-0.042, 0.044, 0.072), (0.115, 0.080, 0.038), 1, 2, rot=(0.06, 0.05, 0.15), power=3.0)
    m.add_box_rounded(( 0.062, -0.025, 0.064), (0.092, 0.064, 0.032), 2, 2, rot=(0.04, -0.08, -0.35), power=2.8)
    m.add_banana((-0.072, -0.058, 0.056), (0.15, 0.1, 0.55), length=0.14, col=0, row=1)
    m.add_herb_sprig((0.098, 0.065, 0.062), (0.1, 0.1, 0.4), 1.3, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_D_07', p_a, p_n, target_z=0.055)


def build_D_08(out):  # Pepper Seafood (dark skillet + whole grilled fish + red pepper + garlic)
    at = DishAtlas((110, 74, 42))
    at.paint_ceramic(0, 2, base_rgb=(68, 66, 72), rim_rgb=(108, 106, 114), shadow_rgb=(36, 36, 42), spec=165)
    _std_fish_atlas(at, 1, 2, 2, 2)
    at.paint_gradient(0, 1, (158, 22, 18), (236, 54, 30), spec=205)
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_D_08')
    m = DishMesh()
    m.add_skillet(r=0.215, h=0.042, col=0, row=2)
    m.add_fish((0.0, 0.025, 0.076), (1.35, 0.08, -0.10), length=0.38, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.add_banana((0.035, -0.075, 0.055), (0.15, 0.1, -0.4), length=0.13, col=0, row=1)
    m.add_herb_sprig((-0.085, -0.065, 0.055), (0.1, 0.1, 0.2), 1.2, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_D_08', p_a, p_n, target_z=0.055)


def build_D_09(out):  # Salt-Grilled Crab (white square plate + herb bed + whole bright-red crab!)
    at = DishAtlas((188, 52, 32))
    at.paint_ceramic(0, 2)
    at.paint_gradient(1, 2, (142, 24, 18), (228, 56, 32), spec=205,
                      spots=[(0.35, 0.72, 0.03, (250, 250, 245)), (0.68, 0.68, 0.03, (250, 250, 245))])
    at.paint_leaf(2, 2)
    p_a, p_n, _ = at.save(out, 'Item_Cook_D_09')
    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    m.add_sphere((0, 0, 0.032), (0.145, 0.095, 0.014), 2, 2)
    m.add_crab((0.0, -0.012, 0.032), (0.05, 0.0, 0.15), scale=1.35, col=1, row=2)
    m.finalize_export_preview(out, 'Item_Cook_D_09', p_a, p_n, target_z=0.065)


def build_D_10(out):  # Crab Stir-Fry (dark-wood round plate + red crab in glossy stir-fry sauce + herbs)
    at = DishAtlas((158, 62, 32))
    at.paint_wood(0, 2, base_rgb=(112, 72, 42), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (148, 28, 20), (232, 62, 34), spec=215)   # glossy red crab
    at.paint_gradient(2, 2, (98, 48, 18), (168, 92, 32), spec=230)    # stir-fry glaze
    at.paint_leaf(0, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_D_10')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.032, col=0, row=2)
    m.add_sphere((0, 0, 0.020), (0.165, 0.165, 0.015), 2, 2)
    m.add_crab((0.0, -0.010, 0.034), (0.08, 0.0, 0.25), scale=1.32, col=1, row=2)
    m.add_herb_sprig((-0.095, -0.068, 0.052), (0.1, 0.1, 0.5), 1.2, 0, 1)
    m.finalize_export_preview(out, 'Item_Cook_D_10', p_a, p_n, target_z=0.065)


# ---------------------------------------------------------------------------
# Pilafs & Fried Egg Rice: E_01..E_04
# ---------------------------------------------------------------------------
def _build_pilaf(out, dish_id, tier=1):
    at = DishAtlas((212, 168, 52))
    at.paint_ceramic(0, 2, base_rgb=(236, 218, 108), rim_rgb=(196, 172, 58), shadow_rgb=(156, 138, 48), spec=195)
    at.paint_rice(1, 2, base_rgb=(236, 188, 52), shade_rgb=(176, 126, 28),
                  flecks=[((68, 138, 42), 24, 3), ((198, 72, 24), 16, 3)])  # saffron golden pilaf
    at.paint_meat(2, 2, base_rgb=(164, 102, 48), sear_rgb=(78, 42, 18), fat_rgb=(228, 192, 136), spec=175)
    at.paint_leaf(0, 1)
    at.paint_gradient(1, 1, (158, 28, 24), (226, 56, 42), spec=185)  # tomato/cranberry garnish
    at.paint_gradient(2, 1, (198, 190, 168), (246, 242, 228), spec=110)
    p_a, p_n, _ = at.save(out, dish_id)
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.034, col=0, row=2)
    m.add_sphere((0, 0, 0.048), (0.165, 0.158, 0.062), 1, 2, segs=22, rings=10,
                 wob_fn=lambda a, z, tv: 1.0 + 0.03 * math.sin(a * 7.0))
    if tier == 1:
        for mx, my in [(-0.048, 0.025), (0.052, -0.020), (0.005, 0.055)]:
            m.add_box_rounded((mx, my, 0.095), (0.036, 0.028, 0.022), 2, 2, rot=(0.15, 0.1, mx * 5.0), power=2.8)
    elif tier == 2:
        m.add_box_rounded((-0.02, 0.035, 0.105), (0.092, 0.056, 0.030), 2, 2, rot=(0.1, 0.05, 0.35), power=2.8)
        m.add_wedge((-0.075, -0.058, 0.058), 0.055, 0.026, 52, 1, 1, 1, 1, rot_z=0.4)
    else:
        m.add_sphere((0.0, 0.035, 0.118), (0.088, 0.058, 0.048), 2, 2, rot=(0.12, 0.08, -0.25))
        m.add_bone((0.095, 0.012, 0.125), (0.0, 1.48, -0.25), length=0.085, col=2, row=1)
        m.add_wedge((-0.082, -0.052, 0.056), 0.058, 0.028, 52, 1, 1, 1, 1, rot_z=0.4)
    m.add_herb_sprig((0.032, 0.075, 0.105), (0.1, 0.1, 0.4), 1.2, 0, 1)
    m.finalize_export_preview(out, dish_id, p_a, p_n, target_z=0.06)


def build_E_01(out): _build_pilaf(out, 'Item_Cook_E_01', tier=1)
def build_E_02(out): _build_pilaf(out, 'Item_Cook_E_02', tier=2)
def build_E_03(out): _build_pilaf(out, 'Item_Cook_E_03', tier=3)


def build_E_04(out):  # Fried Egg and Rice (pink-rimmed plate + white rice + sunny-side-up egg!)
    at = DishAtlas((236, 224, 218))
    at.paint_ceramic(0, 2, base_rgb=(218, 128, 134), rim_rgb=(238, 168, 174), shadow_rgb=(142, 74, 82), spec=195)
    at.paint_rice(1, 2, base_rgb=(244, 242, 232), shade_rgb=(196, 194, 184))
    at.paint_gradient(2, 2, (226, 224, 212), (252, 252, 246), spec=185)  # glossy egg white
    at.paint_gradient(0, 1, (228, 128, 18), (254, 198, 42), spec=235)    # bright glossy egg yolk!
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_E_04')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.034, col=0, row=2)
    m.add_sphere((0, 0, 0.046), (0.165, 0.158, 0.056), 1, 2, segs=22, rings=10)
    # Sunny-side-up egg draped over top of rice
    m.add_sphere((-0.025, 0.015, 0.095), (0.118, 0.096, 0.020), 2, 2, rot=(0.08, -0.10, 0.25),
                 wob_fn=lambda a, z, tv: 1.0 + 0.08 * math.sin(a * 5.0))
    m.add_sphere((-0.022, 0.022, 0.116), (0.044, 0.044, 0.026), 0, 1)
    m.add_herb_sprig((0.088, 0.055, 0.088), (0.1, 0.1, 0.3), 1.35, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_E_04', p_a, p_n, target_z=0.06)


# ---------------------------------------------------------------------------
# Creamy Soups: F_01, F_02, F_03 (F_04 already done!)
# ---------------------------------------------------------------------------
def _build_cream_soup(out, dish_id, bowl_rgb, bowl_hi, bowl_sh, soup_bot, soup_top, kind='meat'):
    at = DishAtlas(bowl_rgb)
    at.paint_ceramic(0, 2, base_rgb=bowl_rgb, rim_rgb=bowl_hi, shadow_rgb=bowl_sh, spec=195)
    at.paint_gradient(1, 2, soup_bot, soup_top, spec=215)
    at.paint_meat(2, 2, base_rgb=(112, 58, 38), sear_rgb=(46, 22, 16), fat_rgb=(188, 148, 118))
    at.paint_gradient(0, 1, (206, 178, 128), (94, 96, 108), spec=175)  # fish chunk
    at.paint_gradient(1, 1, (198, 86, 22), (246, 142, 42), spec=165)   # carrot / pumpkin
    at.paint_leaf(2, 1)
    p_a, p_n, _ = at.save(out, dish_id)
    m = DishMesh()
    m.add_bowl(r=0.185, h=0.118, col=0, row=2, handles=True)
    m.add_sphere((0, 0, 0.094), (0.168, 0.168, 0.016), 1, 2)
    if kind == 'meat':
        m.add_box_rounded((-0.032, 0.015, 0.108), (0.062, 0.044, 0.026), 2, 2, rot=(0.1, 0.05, 0.3), power=3.0)
        m.add_box_rounded(( 0.052, -0.022, 0.106), (0.054, 0.040, 0.024), 2, 2, rot=(-0.1, 0.1, -0.4), power=3.0)
    elif kind == 'seafood':
        m.add_box_rounded((-0.035, 0.020, 0.108), (0.066, 0.042, 0.024), 0, 1, rot=(0.1, 0.1, 0.4), power=2.6)
        m.add_box_rounded(( 0.055, -0.018, 0.106), (0.056, 0.038, 0.022), 0, 1, rot=(-0.1, 0.05, -0.3), power=2.6)
    else:
        m.add_wedge((-0.038, 0.012, 0.096), 0.095, 0.036, 52, 1, 1, 1, 1, col_crust=2, row_crust=1, rot_z=0.5)
        m.add_carrot((0.088, 0.062, 0.138), (0.25, 0.72, -0.4), 1.15, 1, 1, 2, 1)
    m.add_herb_sprig((0.005, -0.045, 0.110), (0.1, 0.0, 0.3), 1.25, 2, 1)
    m.finalize_export_preview(out, dish_id, p_a, p_n, target_z=0.075)


def build_F_01(out): _build_cream_soup(out, 'Item_Cook_F_01', (168, 72, 62), (208, 118, 106), (96, 36, 32), (222, 208, 186), (248, 240, 224), 'meat')
def build_F_02(out): _build_cream_soup(out, 'Item_Cook_F_02', (68, 118, 162), (118, 164, 204), (36, 68, 102), (224, 218, 202), (250, 246, 236), 'seafood')
def build_F_03(out): _build_cream_soup(out, 'Item_Cook_F_03', (138, 92, 66), (178, 132, 102), (76, 48, 34), (206, 148, 96), (242, 194, 144), 'veggie')


# ---------------------------------------------------------------------------
# Rice Balls, Rice Bowls, Fried Rice, Risottos, Crab Omelet: G_02..G_16
# ---------------------------------------------------------------------------
def build_G_02(out):  # Seafood Rice Balls (white onigiri + dark nori wrap + bright orange roe!)
    at = DishAtlas((236, 236, 228))
    at.paint_leaf(0, 2)
    at.paint_rice(1, 2, base_rgb=(246, 246, 240), shade_rgb=(202, 204, 198))
    at.paint_gradient(2, 2, (24, 34, 26), (48, 62, 46), spec=65)      # crisp dark nori seaweed
    at.paint_gradient(0, 1, (218, 68, 22), (252, 128, 42), spec=225)  # orange salmon roe!
    p_a, p_n, _ = at.save(out, 'Item_Cook_G_02')
    m = DishMesh()
    m.add_banana_leaf(rx=0.24, ry=0.16, col=0, row=2, curl=0.045)
    for ox, oy, rz in [(-0.062, -0.020, 0.22), (0.068, 0.025, -0.18)]:
        m.add_onigiri((ox, oy, 0.092), (0.18, 0.05, rz), size=0.094, col_rice=1, row_rice=2)
        # Black nori wrap patch at bottom-front of each onigiri
        m.add_box_rounded((ox, oy - 0.036, 0.062), (0.044, 0.016, 0.036), 2, 2, rot=(0.15, 0.0, rz), power=4.5)
        # Little cluster of orange roe perched on peak!
        for dx, dy in [(-0.010, 0.0), (0.010, 0.004), (0.0, -0.008)]:
            m.add_sphere((ox + dx, oy + dy, 0.172), (0.014, 0.014, 0.012), 0, 1, segs=8, rings=4)
    m.finalize_export_preview(out, 'Item_Cook_G_02', p_a, p_n, target_z=0.075)


def build_G_03(out):  # Veggie Rice Balls (herb-flecked green-tinted onigiri + leaf sprigs)
    at = DishAtlas((158, 178, 122))
    at.paint_leaf(0, 2)
    at.paint_rice(1, 2, base_rgb=(194, 206, 154), shade_rgb=(134, 148, 98),
                  flecks=[((58, 118, 38), 34, 4), ((98, 156, 52), 24, 3)])
    p_a, p_n, _ = at.save(out, 'Item_Cook_G_03')
    m = DishMesh()
    m.add_banana_leaf(rx=0.24, ry=0.16, col=0, row=2, curl=0.045)
    m.add_onigiri((-0.062, -0.020, 0.092), (0.18, 0.06, 0.22), size=0.094, col_rice=1, row_rice=2)
    m.add_onigiri(( 0.068,  0.025, 0.095), (0.15, -0.08, -0.18), size=0.092, col_rice=1, row_rice=2)
    m.add_herb_sprig((-0.062, -0.012, 0.174), (0.1, 0.0, 0.3), 1.15, 0, 2)
    m.finalize_export_preview(out, 'Item_Cook_G_03', p_a, p_n, target_z=0.075)


def _build_rice_bowl(out, dish_id, bowl_rgb, bowl_hi, bowl_sh, tier=1):
    at = DishAtlas(bowl_rgb)
    at.paint_ceramic(0, 2, base_rgb=bowl_rgb, rim_rgb=bowl_hi, shadow_rgb=bowl_sh, spec=195)
    at.paint_rice(1, 2, base_rgb=(246, 244, 236), shade_rgb=(204, 202, 194))
    at.paint_meat(2, 2, base_rgb=(104, 52, 34), sear_rgb=(42, 20, 14), fat_rgb=(188, 146, 114), spec=195)
    at.paint_leaf(0, 1)
    at.paint_gradient(1, 1, (176, 36, 48), (234, 82, 92), spec=165)  # pickled red ginger
    p_a, p_n, _ = at.save(out, dish_id)
    m = DishMesh()
    m.add_bowl(r=0.175, h=0.125, col=0, row=2)
    m.add_sphere((0, 0, 0.118), (0.156, 0.156, 0.048), 1, 2)
    # Sliced glazed beef layered over the rice dome (more & thicker per tier!)
    n_slices = 2 + tier * 2
    for i in range(n_slices):
        ang = (i / float(n_slices)) * math.tau + 0.3
        rad = 0.052 if i < 4 else 0.022
        hz = 0.152 + (0.018 if i >= 4 else 0.0)
        m.add_box_rounded((math.cos(ang) * rad, math.sin(ang) * rad, hz),
                          (0.068, 0.044, 0.022), 2, 2, rot=(0.25, -0.15, ang + 0.5), power=2.8)
    m.add_herb_sprig((0.0, 0.015, 0.178 + 0.008 * tier), (0.0, 0.0, 0.3), 1.2, 0, 1)
    m.add_sphere((0.088, -0.052, 0.132), (0.026, 0.020, 0.016), 1, 1)
    m.finalize_export_preview(out, dish_id, p_a, p_n, target_z=0.095)


def build_G_05(out): _build_rice_bowl(out, 'Item_Cook_G_05', (206, 192, 152), (234, 222, 186), (138, 124, 92), tier=1)
def build_G_06(out): _build_rice_bowl(out, 'Item_Cook_G_06', (72, 96, 178), (118, 144, 218), (38, 52, 112), tier=2)
def build_G_09(out): _build_rice_bowl(out, 'Item_Cook_G_09', (148, 52, 58), (192, 88, 94), (82, 26, 30), tier=3)


def build_G_10(out):  # Seafood Fried Rice (sky-blue plate + fluffy fried rice + 3 pink curled shrimp!)
    at = DishAtlas((158, 198, 218))
    at.paint_ceramic(0, 2, base_rgb=(132, 184, 214), rim_rgb=(176, 216, 238), shadow_rgb=(78, 124, 156), spec=205)
    at.paint_rice(1, 2, base_rgb=(242, 236, 214), shade_rgb=(196, 188, 162),
                  flecks=[((68, 148, 46), 24, 3), ((228, 178, 54), 22, 3)])
    at.paint_gradient(2, 2, (218, 92, 84), (252, 178, 168), spec=195,
                      stripes=6, stripe_rgb=(238, 72, 62), stripe_amp=0.4)  # pink curled shrimp!
    p_a, p_n, _ = at.save(out, 'Item_Cook_G_10')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.034, col=0, row=2)
    m.add_sphere((0, 0, 0.048), (0.162, 0.156, 0.058), 1, 2)
    for sx, sy, sz, rz in [(-0.055, 0.035, 0.098, 0.4), (0.058, 0.025, 0.100, -1.2), (0.005, -0.045, 0.094, 2.2)]:
        m.add_shrimp((sx, sy, sz), (0.15, 0.0, rz), 1.35, 2, 2)
    m.finalize_export_preview(out, 'Item_Cook_G_10', p_a, p_n, target_z=0.06)


def build_G_11(out):  # Curry Pilaf (terracotta plate + rich golden-brown spiced pilaf dome)
    at = DishAtlas((188, 128, 52))
    at.paint_ceramic(0, 2, base_rgb=(208, 118, 66), rim_rgb=(236, 158, 102), shadow_rgb=(132, 68, 36), spec=190)
    at.paint_rice(1, 2, base_rgb=(188, 142, 46), shade_rgb=(128, 88, 24),
                  flecks=[((58, 128, 42), 28, 3), ((198, 62, 24), 18, 3)])
    p_a, p_n, _ = at.save(out, 'Item_Cook_G_11')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.034, col=0, row=2)
    m.add_sphere((0, 0, 0.052), (0.168, 0.162, 0.068), 1, 2)
    m.finalize_export_preview(out, 'Item_Cook_G_11', p_a, p_n, target_z=0.06)


def _build_risotto(out, dish_id, plate_rgb, plate_hi, plate_sh, rice_rgb, topping='mushroom'):
    at = DishAtlas(plate_rgb)
    at.paint_ceramic(0, 2, base_rgb=plate_rgb, rim_rgb=plate_hi, shadow_rgb=plate_sh, spec=200)
    at.paint_rice(1, 2, base_rgb=rice_rgb, shade_rgb=tuple(max(0, c - 45) for c in rice_rgb),
                  flecks=[((74, 138, 46), 16, 3), ((188, 128, 52), 14, 3)], spec=170)
    at.paint_mushroom_cap(2, 2, (142, 104, 64), (112, 78, 46), (54, 36, 22), gills=True)
    at.paint_gradient(0, 1, (206, 86, 22), (246, 142, 42), spec=175)    # pumpkin/carrot
    at.paint_gradient(1, 1, (226, 96, 68), (252, 162, 134), spec=185)   # flaky pink salmon
    at.paint_leaf(2, 1)
    p_a, p_n, _ = at.save(out, dish_id)
    m = DishMesh()
    m.add_round_plate(r=0.225, h=0.034, col=0, row=2)
    m.add_sphere((0, 0, 0.038), (0.145, 0.138, 0.044), 1, 2)
    if topping == 'mushroom':
        m.add_mushroom((0.0, 0.015, 0.095), (0.35, -0.25, 0.4), (0.056, 0.048), 0.046, 2, 2)
        m.add_mushroom((-0.058, -0.022, 0.072), (0.2, 0.3, -0.3), (0.038, 0.034), 0.032, 2, 2)
    elif topping == 'veggie':
        for vx, vy in [(-0.045, 0.015), (0.042, 0.022), (0.0, -0.032)]:
            m.add_box_rounded((vx, vy, 0.078), (0.042, 0.032, 0.020), 0, 1, rot=(0.15, 0.1, vx * 5.0), power=3.0)
        m.add_herb_sprig((0.0, 0.02, 0.096), (0.0, 0.0, 0.3), 1.3, 2, 1)
    elif topping == 'salmon':
        for sx, sy in [(-0.042, 0.020), (0.042, 0.015), (0.005, -0.035)]:
            m.add_box_rounded((sx, sy, 0.078), (0.046, 0.032, 0.022), 1, 1, rot=(0.12, -0.1, sx * 6.0), power=2.6)
        m.add_herb_sprig((0.0, 0.03, 0.095), (0.0, 0.0, 0.4), 1.2, 2, 1)
    m.finalize_export_preview(out, dish_id, p_a, p_n, target_z=0.055)


def build_G_12(out): _build_risotto(out, 'Item_Cook_G_12', (238, 236, 228), (248, 246, 240), (174, 174, 168), (244, 228, 174), 'mushroom')
def build_G_13(out): _build_risotto(out, 'Item_Cook_G_13', (138, 168, 118), (176, 204, 152), (82, 108, 68), (236, 214, 152), 'veggie')
def build_G_14(out): _build_risotto(out, 'Item_Cook_G_14', (206, 188, 92), (234, 218, 132), (142, 126, 52), (244, 232, 206), 'salmon')


def build_G_15(out):  # Meaty Rice Balls (2 savory seared-meat-wrapped onigiri on leaf!)
    at = DishAtlas((132, 74, 48))
    at.paint_leaf(0, 2)
    at.paint_rice(1, 2, base_rgb=(242, 238, 224), shade_rgb=(196, 192, 178))
    at.paint_meat(2, 2, base_rgb=(128, 64, 42), sear_rgb=(54, 26, 18), fat_rgb=(196, 154, 122), spec=185)
    p_a, p_n, _ = at.save(out, 'Item_Cook_G_15')
    m = DishMesh()
    m.add_banana_leaf(rx=0.24, ry=0.16, col=0, row=2, curl=0.045)
    for ox, oy, rz in [(-0.062, -0.020, 0.22), (0.068, 0.025, -0.18)]:
        m.add_onigiri((ox, oy, 0.092), (0.18, 0.05, rz), size=0.092, col_rice=1, row_rice=2)
        # Savory seared meat strip wrapped around the onigiri!
        m.add_box_rounded((ox, oy - 0.015, 0.082), (0.072, 0.048, 0.058), 2, 2, rot=(0.15, 0.0, rz), power=2.8)
    m.finalize_export_preview(out, 'Item_Cook_G_15', p_a, p_n, target_z=0.075)


def build_G_16(out):  # Crab Omelet with Rice (olive-green plate + golden omurice + red crab claw topper!)
    at = DishAtlas((196, 168, 48))
    at.paint_ceramic(0, 2, base_rgb=(104, 138, 56), rim_rgb=(146, 178, 86), shadow_rgb=(58, 84, 30), spec=195)
    at.paint_gradient(1, 2, (212, 138, 22), (252, 206, 56), spec=175)  # golden omelet blanket
    at.paint_gradient(2, 2, (158, 28, 22), (236, 68, 38), spec=205)    # bright red crab claw!
    at.paint_leaf(0, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_G_16')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.034, col=0, row=2)
    m.add_sphere((0, 0, 0.056), (0.155, 0.145, 0.064), 1, 2)
    m.add_crab_claw((0.015, 0.025, 0.128), (0.35, 0.55, 0.25), 1.35, 2, 2)
    m.add_herb_sprig((-0.025, -0.025, 0.120), (0.0, 0.0, 0.3), 1.15, 0, 1)
    m.finalize_export_preview(out, 'Item_Cook_G_16', p_a, p_n, target_z=0.065)


PART1_BUILDERS = [
    ('Item_Cook_A_03', 'Steamed Fruit', build_A_03),
    ('Item_Cook_A_04', 'Steamed Fish', build_A_04),
    ('Item_Cook_A_05', 'Steamed Meat', build_A_05),
    ('Item_Cook_A_07', 'Fruit & Mush Mix', build_A_07),
    ('Item_Cook_A_08', 'Fish & Mush Skewer', build_A_08),
    ('Item_Cook_A_11', 'Glazed Mushrooms', build_A_11),
    ('Item_Cook_A_12', 'Glazed Meat', build_A_12),
    ('Item_Cook_A_13', 'Glazed Seafood', build_A_13),
    ('Item_Cook_A_14', 'Glazed Veggies', build_A_14),
    ('Item_Cook_B_11', 'Copious Greens', build_B_11),
    ('Item_Cook_B_12', 'Copious Fruit', build_B_12),
    ('Item_Cook_B_13', 'Copious Mush Skwr', build_B_13),
    ('Item_Cook_B_15', 'Copious Fish Skwr', build_B_15),
    ('Item_Cook_B_16', 'Copious Meat Skwr', build_B_16),
    ('Item_Cook_B_17', 'Meat & Sea Fry', build_B_17),
    ('Item_Cook_B_18', 'Prime M&S Fry', build_B_18),
    ('Item_Cook_B_19', 'Gourmet M&S Fry', build_B_19),
    ('Item_Cook_B_21', 'Sauteed Peppers', build_B_21),
    ('Item_Cook_B_22', 'Sauteed Nuts', build_B_22),
    ('Item_Cook_B_23', 'Seafood Skewer', build_B_23),
    ('Item_Cook_D_01', 'Salt-Grill Mush', build_D_01),
    ('Item_Cook_D_02', 'Salt-Grill Greens', build_D_02),
    ('Item_Cook_D_03', 'Salt-Grill Fish', build_D_03),
    ('Item_Cook_D_05', 'Salt-Grill Prime', build_D_05),
    ('Item_Cook_D_06', 'Salt-Grill Gourmet', build_D_06),
    ('Item_Cook_D_07', 'Pepper Steak', build_D_07),
    ('Item_Cook_D_08', 'Pepper Seafood', build_D_08),
    ('Item_Cook_D_09', 'Salt-Grill Crab', build_D_09),
    ('Item_Cook_D_10', 'Crab Stir-Fry', build_D_10),
    ('Item_Cook_E_01', 'Poultry Pilaf', build_E_01),
    ('Item_Cook_E_02', 'Prime Poul Pilaf', build_E_02),
    ('Item_Cook_E_03', 'Gourm Poul Pilaf', build_E_03),
    ('Item_Cook_E_04', 'Fried Egg & Rice', build_E_04),
    ('Item_Cook_F_01', 'Creamy Meat Soup', build_F_01),
    ('Item_Cook_F_02', 'Creamy Sea Soup', build_F_02),
    ('Item_Cook_F_03', 'Veggie Cream Soup', build_F_03),
    ('Item_Cook_G_02', 'Seafood Rice Balls', build_G_02),
    ('Item_Cook_G_03', 'Veggie Rice Balls', build_G_03),
    ('Item_Cook_G_05', 'Meat & Rice Bowl', build_G_05),
    ('Item_Cook_G_06', 'Prime M&R Bowl', build_G_06),
    ('Item_Cook_G_09', 'Gourmet M&R Bowl', build_G_09),
    ('Item_Cook_G_10', 'Seafood Fried Rice', build_G_10),
    ('Item_Cook_G_11', 'Curry Pilaf', build_G_11),
    ('Item_Cook_G_12', 'Mushroom Risotto', build_G_12),
    ('Item_Cook_G_13', 'Vegetable Risotto', build_G_13),
    ('Item_Cook_G_14', 'Salmon Risotto', build_G_14),
    ('Item_Cook_G_15', 'Meaty Rice Balls', build_G_15),
    ('Item_Cook_G_16', 'Crab Omelet Rice', build_G_16),
]
