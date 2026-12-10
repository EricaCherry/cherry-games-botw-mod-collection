"""Part 2 of remaining BotW 3D dishes (48 dishes: G_17 through P_05)."""
import math
from dish_kit import DishAtlas, DishMesh


# ---------------------------------------------------------------------------
# G_17 Crab Risotto & H_01..H_03 Meunieres
# ---------------------------------------------------------------------------
def build_G_17(out):  # Crab Risotto (terracotta plate + creamy risotto + red crab claw!)
    at = DishAtlas((192, 128, 86))
    at.paint_ceramic(0, 2, base_rgb=(196, 134, 92), rim_rgb=(224, 166, 122), shadow_rgb=(128, 78, 48), spec=195)
    at.paint_rice(1, 2, base_rgb=(242, 232, 212), shade_rgb=(194, 182, 158), flecks=[((74, 138, 46), 16, 3)])
    at.paint_gradient(2, 2, (158, 28, 22), (236, 68, 38), spec=205)  # crab claw
    p_a, p_n, _ = at.save(out, 'Item_Cook_G_17')
    m = DishMesh()
    m.add_round_plate(r=0.225, h=0.034, col=0, row=2)
    m.add_sphere((0, 0, 0.042), (0.145, 0.138, 0.046), 1, 2)
    m.add_crab_claw((0.015, 0.018, 0.105), (0.35, 0.65, 0.25), 1.35, 2, 2)
    m.finalize_export_preview(out, 'Item_Cook_G_17', p_a, p_n, target_z=0.055)


def _build_meuniere(out, dish_id, plate_rgb, plate_hi, plate_sh, fish_bot, fish_top):
    at = DishAtlas(fish_top)
    at.paint_ceramic(0, 2, base_rgb=plate_rgb, rim_rgb=plate_hi, shadow_rgb=plate_sh, spec=200)
    at.paint_gradient(1, 2, fish_bot, fish_top, brush_amp=7.0, spec=185)  # seared fish fillet
    at.paint_gradient(2, 2, (236, 206, 86), (254, 242, 156), spec=215)    # creamy lemon-butter sauce
    at.paint_gradient(0, 1, (158, 28, 24), (228, 56, 42), spec=195)       # tomatoes
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, dish_id)
    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    # Pan-seared fish fillet
    m.add_box_rounded((0.0, -0.015, 0.058), (0.155, 0.072, 0.032), 1, 2, rot=(0.06, 0.04, 0.08), power=2.6)
    # Creamy yellow lemon-butter sauce draped over front-right of fillet
    m.add_sphere((0.035, -0.038, 0.078), (0.064, 0.046, 0.018), 2, 2, wob_fn=lambda a, z, tv: 1.0 + 0.12 * math.sin(a * 4.0))
    # Parsley & 2 tomato slices behind fillet
    m.add_herb_sprig((-0.078, 0.065, 0.065), (0.1, 0.1, 0.3), 1.5, 1, 1)
    m.add_wedge((0.032, 0.068, 0.032), 0.056, 0.030, 52, 0, 1, 0, 1, rot_z=0.3)
    m.add_wedge((0.088, 0.060, 0.032), 0.054, 0.028, 52, 0, 1, 0, 1, rot_z=-0.2)
    m.finalize_export_preview(out, dish_id, p_a, p_n, target_z=0.05)


def build_H_01(out): _build_meuniere(out, 'Item_Cook_H_01', (240, 238, 232), (248, 246, 240), (172, 174, 170), (192, 164, 108), (74, 78, 92))
def build_H_02(out): _build_meuniere(out, 'Item_Cook_H_02', (208, 186, 128), (232, 214, 158), (146, 124, 74), (218, 168, 96), (146, 94, 52))
def build_H_03(out): _build_meuniere(out, 'Item_Cook_H_03', (240, 238, 232), (248, 246, 240), (172, 174, 170), (226, 94, 62), (248, 156, 118))


# ---------------------------------------------------------------------------
# Pies, Tarts, Sweets, Crepes, Bananas, Pudding, Fish Pie, Candy: I_01..I_17
# ---------------------------------------------------------------------------
def build_I_01(out):  # Fruit Pie (whole golden tartlet overflowing with colorful fruits!)
    at = DishAtlas((196, 134, 56))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (168, 106, 36), (236, 186, 86), spec=115, stripes=14, stripe_rgb=(132, 78, 24), stripe_amp=0.35)
    at.paint_gradient(2, 2, (148, 26, 36), (228, 48, 56), spec=215)   # red berries
    at.paint_gradient(0, 1, (118, 168, 34), (198, 228, 72), spec=195) # green fruit
    at.paint_gradient(1, 1, (226, 128, 24), (252, 188, 52), spec=190) # orange slice
    at.paint_gradient(2, 1, (42, 48, 134), (86, 98, 208), spec=210)   # blueberries
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_01')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    # Fluted golden tart shell
    tart_p = [(0.0, 0.018, 0.04), (0.115, 0.018, 0.14), (0.145, 0.095, 0.78), (0.132, 0.105, 0.88), (0.0, 0.088, 0.99)]
    m.add_lathe(tart_p, 1, 2, segs=28, wob_fn=lambda a, z, tv: 1.0 + (0.05 * math.cos(a * 14.0) if tv > 0.35 else 0.0))
    m.add_wedge((-0.055, 0.042, 0.102), 0.095, 0.034, 62, 1, 1, 1, 1, rot_z=2.0)
    for fx, fy, fz, c, r in [(0.055, 0.012, 0.118, 2, 2), (0.012, -0.052, 0.116, 2, 2),
                             (-0.048, -0.032, 0.114, 0, 1), (0.015, 0.058, 0.114, 0, 1)]:
        m.add_sphere((fx, fy, fz), (0.042, 0.038, 0.034), c, r)
    for bx, by, bz in [(0.0, 0.0, 0.132), (0.022, -0.012, 0.128), (-0.018, 0.016, 0.128)]:
        m.add_sphere((bx, by, bz), (0.018, 0.018, 0.016), 2, 1, segs=10, rings=5)
    m.finalize_export_preview(out, 'Item_Cook_I_01', p_a, p_n, target_z=0.075)


def build_I_03(out):  # Egg Tart (golden fluted pastry + blistered caramelized custard center!)
    at = DishAtlas((218, 168, 68))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (164, 104, 36), (234, 182, 82), spec=115, stripes=14, stripe_rgb=(128, 76, 24), stripe_amp=0.35)
    at.paint_gradient(2, 2, (238, 198, 78), (254, 232, 128), spec=195,
                      spots=[(0.32, 0.55, 0.08, (148, 86, 28)), (0.64, 0.48, 0.09, (136, 74, 24)), (0.48, 0.70, 0.06, (158, 94, 32))])
    at.paint_leaf(0, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_03')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    tart_p = [(0.0, 0.018, 0.04), (0.115, 0.018, 0.14), (0.145, 0.098, 0.80), (0.132, 0.106, 0.90), (0.0, 0.086, 0.99)]
    m.add_lathe(tart_p, 1, 2, segs=28, wob_fn=lambda a, z, tv: 1.0 + (0.05 * math.cos(a * 14.0) if tv > 0.35 else 0.0))
    m.add_sphere((0, 0, 0.092), (0.125, 0.125, 0.018), 2, 2)
    m.add_herb_sprig((0.068, -0.095, 0.042), (0.1, 0.1, 0.4), 1.25, 0, 1)
    m.finalize_export_preview(out, 'Item_Cook_I_03', p_a, p_n, target_z=0.06)


def build_I_04(out):  # Meat Pie (golden domed savory meat pie split into 2 halves showing dark meat filling!)
    at = DishAtlas((178, 122, 48))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (164, 98, 34), (236, 178, 76), spec=125)  # golden baked pastry dome
    at.paint_meat(2, 2, base_rgb=(88, 42, 26), sear_rgb=(36, 18, 12), fat_rgb=(162, 118, 86), spec=185)
    at.paint_leaf(0, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_04')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.026, col=0, row=2)
    # Two halves of golden meat pie propped slightly open with savory dark meat peeking out!
    m.add_wedge((-0.055, -0.005, 0.022), 0.165, 0.068, 150, 1, 2, 2, 2, col_crust=1, row_crust=2, rot_z=2.7, crust_lip=True)
    m.add_wedge(( 0.062,  0.018, 0.032), 0.155, 0.066, 145, 1, 2, 2, 2, col_crust=1, row_crust=2, rot_z=-0.35, crust_lip=True)
    m.add_sphere((0.005, -0.028, 0.056), (0.042, 0.036, 0.028), 2, 2)
    m.add_herb_sprig((0.022, -0.068, 0.045), (0.1, 0.1, 0.3), 1.1, 0, 1)
    m.finalize_export_preview(out, 'Item_Cook_I_04', p_a, p_n, target_z=0.055)


def build_I_06(out):  # Pumpkin Pie (golden-orange custard pie wedge + white whipped cream swirl!)
    at = DishAtlas((196, 134, 48))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (196, 128, 32), (236, 176, 58), spec=155)  # smooth pumpkin custard top
    at.paint_gradient(2, 2, (168, 102, 28), (218, 152, 48), spec=115, rim_rgb=(218, 174, 96), rim_v=0.14)
    at.paint_gradient(0, 1, (176, 122, 46), (232, 184, 96), spec=110)  # crimped crust
    at.paint_gradient(1, 1, (226, 226, 224), (252, 252, 250), spec=170) # whipped cream
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_06')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    m.add_wedge((0.0, 0.0, 0.020), 0.22, 0.072, 58, 1, 2, 2, 2, col_crust=0, row_crust=1, rot_z=2.3, crust_lip=True)
    m.add_sphere((0.032, 0.025, 0.105), (0.036, 0.036, 0.028), 1, 1)
    m.add_sphere((0.032, 0.025, 0.128), (0.020, 0.020, 0.018), 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_I_06', p_a, p_n, target_z=0.06)


def build_I_07(out):  # Hot Buttered Apple (whole glazed red apple + melting butter pat + fanned apple slices!)
    at = DishAtlas((196, 48, 42))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (132, 22, 26), (218, 46, 42), spec=225)   # glossy red baked apple
    at.paint_gradient(2, 2, (232, 206, 92), (254, 242, 152), spec=195) # melting golden butter!
    at.paint_gradient(0, 1, (226, 226, 224), (252, 252, 250), spec=170) # whipped cream
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_07')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    m.add_sphere((0.008, 0.038, 0.108), (0.088, 0.084, 0.084), 1, 2)
    # Melting butter cube + drip on apple crown
    m.add_box_rounded((0.012, 0.038, 0.194), (0.038, 0.034, 0.024), 2, 2, rot=(0.08, -0.06, 0.3), power=4.0)
    m.add_sphere((0.008, 0.038, 0.180), (0.056, 0.052, 0.018), 2, 2)
    # Fanned apple slices in front-left + cream on right
    for i in range(4):
        m.add_wedge((-0.095 + i * 0.026, -0.065 - i * 0.008, 0.026), 0.068, 0.022, 42, 1, 2, 0, 1, rot_z=-0.8 + i * 0.25)
    m.add_sphere((0.095, -0.048, 0.052), (0.034, 0.034, 0.030), 0, 1)
    m.add_herb_sprig((0.095, -0.048, 0.082), (0.1, 0.1, 0.3), 1.0, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_I_07', p_a, p_n, target_z=0.085)


def build_I_08(out):  # Honeyed Apple (red apple dripping honey + golden honeycomb chunk + slices!)
    at = DishAtlas((218, 148, 36))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (132, 22, 26), (218, 46, 42), spec=225)
    at.paint_gradient(2, 2, (196, 118, 18), (252, 198, 48), spec=220,
                      spots=[(0.25, 0.25, 0.08, (138, 72, 14)), (0.55, 0.25, 0.08, (138, 72, 14)),
                             (0.80, 0.25, 0.08, (138, 72, 14)), (0.40, 0.55, 0.08, (138, 72, 14)),
                             (0.70, 0.55, 0.08, (138, 72, 14)), (0.25, 0.80, 0.08, (138, 72, 14)),
                             (0.55, 0.80, 0.08, (138, 72, 14))])  # golden honeycomb!
    at.paint_gradient(0, 1, (226, 226, 218), (252, 248, 226), spec=140)
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_08')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    m.add_sphere((-0.065, -0.015, 0.095), (0.074, 0.072, 0.072), 1, 2)
    m.add_sphere((-0.065, -0.015, 0.158), (0.054, 0.052, 0.020), 2, 2)  # honey glaze cap
    # Iconic Courser Bee Honeycomb chunk leaning behind right!
    m.add_box_rounded((0.058, 0.045, 0.115), (0.082, 0.058, 0.085), 2, 2, rot=(0.15, -0.18, 0.35), power=2.6)
    for i in range(3):
        m.add_wedge((0.042 + i * 0.028, -0.072, 0.026), 0.064, 0.020, 44, 1, 2, 0, 1, rot_z=-0.5 + i * 0.28)
    m.finalize_export_preview(out, 'Item_Cook_I_08', p_a, p_n, target_z=0.085)


def build_I_09(out):  # Honeyed Fruits (dark wood plate + honeycomb + honey-glazed mixed fruits!)
    at = DishAtlas((218, 152, 42))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (196, 118, 18), (252, 198, 48), spec=220,
                      spots=[(0.25, 0.3, 0.08, (138, 72, 14)), (0.6, 0.3, 0.08, (138, 72, 14)),
                             (0.4, 0.65, 0.08, (138, 72, 14)), (0.75, 0.65, 0.08, (138, 72, 14))])
    at.paint_gradient(2, 2, (148, 26, 36), (228, 48, 56), spec=215)
    at.paint_gradient(0, 1, (118, 168, 34), (198, 228, 72), spec=195)
    at.paint_gradient(1, 1, (226, 128, 24), (252, 188, 52), spec=190)
    at.paint_gradient(2, 1, (42, 48, 134), (86, 98, 208), spec=210)
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_09')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    m.add_box_rounded((0.015, 0.058, 0.112), (0.082, 0.056, 0.078), 1, 2, rot=(0.15, -0.15, 0.25), power=2.6)
    for fx, fy, fz, c, r in [(-0.075, 0.015, 0.072, 0, 1), (0.082, -0.025, 0.068, 1, 1),
                             (0.015, -0.055, 0.066, 2, 2), (-0.055, -0.058, 0.064, 1, 1)]:
        m.add_sphere((fx, fy, fz), (0.044, 0.040, 0.036), c, r)
    for bx, by in [(-0.01, -0.008), (0.022, -0.018), (-0.025, -0.028)]:
        m.add_sphere((bx, by, 0.072), (0.018, 0.018, 0.016), 2, 1, segs=10, rings=5)
    m.finalize_export_preview(out, 'Item_Cook_I_09', p_a, p_n, target_z=0.07)


def _build_crepe(out, dish_id, kind='plain'):
    at = DishAtlas((212, 168, 86))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    # Golden crepe pastry (honey crepe gets golden zig-zag stripes!)
    if kind == 'honey':
        at.paint_gradient(1, 2, (196, 146, 56), (242, 206, 114), spec=175,
                          stripes=9, stripe_rgb=(218, 128, 18), stripe_amp=0.65)
    else:
        at.paint_gradient(1, 2, (192, 144, 62), (240, 204, 118), spec=125)
    at.paint_gradient(2, 2, (232, 208, 96), (254, 244, 158), spec=185)  # butter
    at.paint_gradient(0, 1, (226, 226, 224), (252, 252, 250), spec=175) # whipped cream
    at.paint_gradient(1, 1, (158, 24, 38), (236, 56, 72), spec=215)     # bright red wildberries
    at.paint_leaf(2, 1)
    p_a, p_n, _ = at.save(out, dish_id)
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    m.add_crepe((0.0, 0.0, 0.022), rot_z=2.25, col_crepe=1, row_crepe=2,
                col_fill=0 if kind == 'berry' else 1, row_fill=1 if kind == 'berry' else 2)
    if kind == 'plain':
        m.add_box_rounded((-0.015, 0.015, 0.072), (0.036, 0.032, 0.014), 2, 2, rot=(0.0, 0.0, 0.4), power=4.0)
    elif kind == 'berry':
        for bx, by in [(-0.045, 0.055), (0.005, 0.048), (0.052, 0.025), (-0.018, 0.015), (0.032, -0.015)]:
            m.add_sphere((bx, by, 0.076), (0.026, 0.026, 0.024), 0, 1)
            m.add_sphere((bx + 0.012, by + 0.008, 0.092), (0.018, 0.018, 0.018), 1, 1)
    else:
        m.add_sphere((0.088, -0.048, 0.056), (0.036, 0.036, 0.032), 0, 1)
        m.add_herb_sprig((0.088, -0.048, 0.086), (0.1, 0.1, 0.3), 1.0, 2, 1)
    m.finalize_export_preview(out, dish_id, p_a, p_n, target_z=0.05)


def build_I_10(out): _build_crepe(out, 'Item_Cook_I_10', 'plain')
def build_I_11(out): _build_crepe(out, 'Item_Cook_I_11', 'berry')
def build_I_17(out): _build_crepe(out, 'Item_Cook_I_17', 'honey')


def build_I_12(out):  # Nutcake (dark wood plate + tall rustic nutty pound-cake slice + cream!)
    at = DishAtlas((158, 118, 68))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (164, 128, 78), (218, 186, 128), spec=85,
                      spots=[(0.25, 0.35, 0.07, (112, 68, 32)), (0.62, 0.45, 0.08, (98, 58, 28)),
                             (0.45, 0.72, 0.06, (124, 78, 38)), (0.76, 0.25, 0.06, (108, 64, 30))])
    at.paint_gradient(2, 2, (88, 54, 28), (146, 98, 48), spec=95)       # dark roasted nut crust top
    at.paint_gradient(0, 1, (226, 226, 224), (252, 252, 250), spec=170) # cream dollop
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_12')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    m.add_box_rounded((0.015, 0.015, 0.098), (0.095, 0.056, 0.082), 1, 2, rot=(0.0, 0.0, -0.45), power=4.0)
    m.add_box_rounded((0.015, 0.015, 0.174), (0.098, 0.058, 0.018), 2, 2, rot=(0.0, 0.0, -0.45), power=2.5)
    m.add_sphere((-0.095, -0.055, 0.056), (0.036, 0.036, 0.032), 0, 1)
    m.add_herb_sprig((-0.095, -0.055, 0.086), (0.1, 0.1, 0.3), 1.0, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_I_12', p_a, p_n, target_z=0.08)


def build_I_13(out):  # Fried Bananas (banana leaf + 2 plump golden fried bananas + pink flower!)
    at = DishAtlas((218, 178, 56))
    at.paint_leaf(0, 2)
    at.paint_gradient(1, 2, (196, 134, 28), (250, 214, 76), spec=185)   # caramelized golden bananas
    at.paint_gradient(2, 2, (206, 72, 168), (248, 152, 224), spec=165)  # tropical pink flower
    at.paint_gradient(0, 1, (226, 226, 224), (252, 252, 250), spec=170) # cream
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_13')
    m = DishMesh()
    m.add_banana_leaf(rx=0.24, ry=0.16, col=0, row=2, curl=0.045)
    m.add_banana((-0.012,  0.032, 0.088), (0.28, -0.10, 0.25), length=0.31, col=1, row=2)
    m.add_banana(( 0.015, -0.025, 0.068), (0.22,  0.08, 0.20), length=0.30, col=1, row=2)
    # Cute pink tropical flower on front-right
    for k in range(5):
        a = k * math.tau / 5.0
        m.add_sphere((0.095 + math.cos(a) * 0.022, -0.062 + math.sin(a) * 0.022, 0.052), (0.018, 0.014, 0.008), 2, 2, rot=(0, 0, a))
    m.add_sphere((0.115, -0.025, 0.056), (0.028, 0.028, 0.024), 0, 1)
    m.finalize_export_preview(out, 'Item_Cook_I_13', p_a, p_n, target_z=0.065)


def build_I_14(out):  # Egg Pudding (dark wood plate + wobbly golden custard flan + glossy dark caramel cap!)
    at = DishAtlas((226, 198, 108))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    # Custard body with glossy dark-brown caramel sauce pooling on top (v > 0.72)!
    at.paint_gradient(1, 2, (238, 212, 118), (94, 44, 18), spec=225, rim_rgb=(156, 76, 24), rim_v=0.72)
    at.paint_leaf(2, 2)
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_14')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    flan_p = [
        (0.0, 0.018, 0.04), (0.105, 0.018, 0.10), (0.100, 0.058, 0.35),
        (0.082, 0.135, 0.72), (0.074, 0.158, 0.88), (0.0, 0.162, 0.99),
    ]
    m.add_lathe(flan_p, 1, 2, segs=24)
    m.add_herb_sprig((0.0, 0.0, 0.165), (0.0, 0.0, 0.3), 1.15, 2, 2)
    m.finalize_export_preview(out, 'Item_Cook_I_14', p_a, p_n, target_z=0.085)


def build_I_15(out):  # Fish Pie (ADORABLE golden fish-shaped baked pastry pie on wood plate!)
    at = DishAtlas((196, 134, 52))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    at.paint_lattice_crust(1, 2, crust_rgb=(218, 152, 58), gap_rgb=(138, 78, 28), hi_rgb=(246, 206, 118))
    at.paint_gradient(2, 2, (164, 98, 34), (236, 178, 76), spec=135)
    at.paint_leaf(0, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_15')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.026, col=0, row=2)
    # Whole golden fish-shaped baked pie lying flat on the plate!
    m.add_fish((0.0, 0.0, 0.064), (1.42, 0.04, -0.18), length=0.39, col_body=1, row_body=2, col_fin=2, row_fin=2)
    m.add_herb_sprig((0.115, -0.058, 0.048), (0.1, 0.1, 0.4), 1.3, 0, 1)
    m.finalize_export_preview(out, 'Item_Cook_I_15', p_a, p_n, target_z=0.055)


def build_I_16(out):  # Honey Candy (crinkled parchment paper + 2 wrapped golden candies + 1 glossy amber drop!)
    at = DishAtlas((238, 168, 36))
    at.paint_gradient(0, 2, (158, 162, 156), (222, 224, 218), spec=95)   # wax parchment paper
    at.paint_gradient(1, 2, (206, 184, 96), (248, 236, 156), spec=145)   # twisted candy wrappers
    at.paint_gradient(2, 2, (218, 108, 14), (254, 198, 42), spec=245)    # glowing glossy amber honey drop!
    p_a, p_n, _ = at.save(out, 'Item_Cook_I_16')
    m = DishMesh()
    # Crinkled parchment paper square resting flat
    m.add_square_plate(rx=0.20, ry=0.16, h=0.014, col=0, row=2)
    # Two twisted-wrapper golden candies
    for cx, cy, rz in [(-0.072, 0.032, 0.45), (-0.012, 0.068, -0.25)]:
        m.add_sphere((cx, cy, 0.046), (0.044, 0.032, 0.028), 1, 2, rot=(0, 0, rz))
        for side in (-1, 1):
            dx, dy = side * math.cos(rz) * 0.052, side * math.sin(rz) * 0.052
            m.add_sphere((cx + dx, cy + dy, 0.046), (0.022, 0.016, 0.012), 1, 2, rot=(0, 0, rz))
    # Big glowing unwrapped amber honey candy right in front!
    m.add_sphere((0.042, -0.025, 0.052), (0.046, 0.042, 0.036), 2, 2)
    m.finalize_export_preview(out, 'Item_Cook_I_16', p_a, p_n, target_z=0.04)


# ---------------------------------------------------------------------------
# Curries: J_02..J_09 & L_05 (J_01 already done!)
# ---------------------------------------------------------------------------
def _build_curry(out, dish_id, plate_rgb, plate_hi, plate_sh, curry_bot, curry_top, rice_rgb,
                 topping='veggie', scalloped=0):
    at = DishAtlas(curry_top)
    at.paint_ceramic(0, 2, base_rgb=plate_rgb, rim_rgb=plate_hi, shadow_rgb=plate_sh, spec=205)
    at.paint_gradient(1, 2, curry_bot, curry_top, spec=225)
    at.paint_rice(2, 2, base_rgb=rice_rgb, shade_rgb=tuple(max(0, c - 44) for c in rice_rgb),
                  flecks=[((68, 74, 58), 14, 2)])
    at.paint_meat(0, 1, base_rgb=(116, 56, 36), sear_rgb=(44, 20, 14), fat_rgb=(194, 152, 118))
    at.paint_gradient(1, 1, (198, 92, 24), (242, 148, 48), spec=170)   # pumpkin/carrot / poultry
    at.paint_gradient(2, 1, (158, 28, 22), (236, 68, 38), spec=205)    # crab / shrimp / pickle
    at.paint_leaf(0, 0)
    at.paint_gradient(1, 0, (198, 190, 168), (246, 242, 228), spec=110)
    p_a, p_n, _ = at.save(out, dish_id)
    m = DishMesh()
    m.add_round_plate(r=0.225, h=0.036, col=0, row=2, scalloped=scalloped, segs=36 if scalloped else 28)
    # Left half: curry pool; right half: rice mound
    m.add_sphere((-0.035, -0.005, 0.024), (0.148, 0.150, 0.018), 1, 2)
    m.add_sphere(( 0.056,  0.012, 0.044), (0.118, 0.132, 0.044), 2, 2)
    if topping == 'veggie':
        m.add_wedge((-0.075, 0.035, 0.036), 0.115, 0.038, 48, 1, 1, 1, 1, col_crust=0, row_crust=0, rot_z=1.5)
        m.add_sphere((-0.038, -0.055, 0.048), (0.036, 0.032, 0.022), 0, 0)
        m.add_herb_sprig((-0.025, 0.088, 0.068), (0.1, 0.1, 0.3), 1.3, 0, 0)
    elif topping == 'seafood':
        m.add_crab_claw((-0.048, 0.055, 0.095), (0.35, 0.55, 0.45), 1.3, 2, 1)
        m.add_shrimp((-0.065, -0.052, 0.052), (0.15, 0.0, 0.8), 1.3, 2, 1)
    elif topping == 'poultry':
        for cx, cy in [(-0.082, 0.025), (-0.055, -0.048), (-0.025, 0.032)]:
            m.add_box_rounded((cx, cy, 0.048), (0.034, 0.028, 0.022), 1, 1, rot=(0.15, 0.1, cx * 5.0), power=2.8)
    elif topping == 'prime_poultry':
        m.add_sphere((-0.055, 0.045, 0.068), (0.068, 0.044, 0.036), 1, 1, rot=(0.1, 0.1, 0.4))
        m.add_bone((-0.115, 0.068, 0.076), (0.0, 1.48, 0.4), 0.078, 1, 0)
    elif topping == 'gourmet_poultry':
        m.add_sphere((-0.045, 0.055, 0.082), (0.088, 0.056, 0.046), 0, 1, rot=(0.1, 0.1, 0.3))
        m.add_bone((-0.128, 0.078, 0.088), (0.0, 1.48, 0.3), 0.085, 1, 0)
        m.add_herb_sprig((0.048, 0.055, 0.088), (0.0, 0.0, 0.2), 1.2, 0, 0)
    elif topping == 'meat':
        for mx, my in [(-0.078, 0.022), (-0.052, -0.048)]:
            m.add_box_rounded((mx, my, 0.052), (0.044, 0.036, 0.028), 0, 1, rot=(0.15, 0.1, mx * 6.0), power=3.0)
    elif topping == 'prime_meat':
        m.add_box_rounded((-0.052, 0.032, 0.062), (0.092, 0.058, 0.030), 0, 1, rot=(0.1, 0.05, 0.45), power=2.8)
        m.add_herb_sprig((-0.042, 0.055, 0.092), (0.0, 0.0, 0.3), 1.15, 0, 0)
    elif topping == 'gourmet_meat':
        for k, (mx, my) in enumerate([(-0.072, 0.048), (-0.042, 0.018), (-0.015, -0.015)]):
            m.add_box_rounded((mx, my, 0.066 + k * 0.004), (0.078, 0.042, 0.024), 0, 1, rot=(0.22, -0.1, 0.65), power=2.8)
    elif topping == 'monster':
        for bx, by, br in [(-0.082, 0.035, 0.026), (-0.045, -0.048, 0.022), (-0.095, -0.018, 0.018), (-0.035, 0.065, 0.020)]:
            m.add_sphere((bx, by, 0.052), (br, br, br), 1, 2, segs=10, rings=6)
    m.finalize_export_preview(out, dish_id, p_a, p_n, target_z=0.055)


def build_J_02(out): _build_curry(out, 'Item_Cook_J_02', (114, 148, 76), (154, 186, 108), (64, 88, 42), (102, 58, 22), (156, 94, 34), (244, 242, 234), 'veggie')
def build_J_03(out): _build_curry(out, 'Item_Cook_J_03', (82, 134, 174), (126, 176, 212), (44, 78, 108), (112, 64, 24), (168, 104, 36), (244, 242, 234), 'seafood')
def build_J_04(out): _build_curry(out, 'Item_Cook_J_04', (168, 146, 74), (206, 182, 104), (104, 88, 42), (118, 72, 22), (176, 114, 34), (246, 222, 92), 'poultry')
def build_J_05(out): _build_curry(out, 'Item_Cook_J_05', (168, 146, 74), (206, 182, 104), (104, 88, 42), (118, 72, 22), (176, 114, 34), (246, 222, 92), 'prime_poultry')
def build_J_06(out): _build_curry(out, 'Item_Cook_J_06', (158, 92, 68), (196, 132, 102), (92, 48, 36), (88, 46, 20), (144, 82, 32), (244, 242, 234), 'meat')
def build_J_07(out): _build_curry(out, 'Item_Cook_J_07', (158, 92, 68), (196, 132, 102), (92, 48, 36), (88, 46, 20), (144, 82, 32), (244, 242, 234), 'prime_meat')
def build_J_08(out): _build_curry(out, 'Item_Cook_J_08', (178, 152, 64), (218, 192, 96), (112, 92, 34), (118, 72, 22), (176, 114, 34), (246, 222, 92), 'gourmet_poultry')
def build_J_09(out): _build_curry(out, 'Item_Cook_J_09', (148, 74, 58), (188, 112, 92), (82, 38, 28), (82, 42, 18), (138, 76, 30), (244, 242, 234), 'gourmet_meat')
def build_L_05(out): _build_curry(out, 'Item_Cook_L_05', (142, 152, 168), (192, 202, 218), (82, 92, 108), (88, 24, 158), (168, 56, 236), (244, 244, 248), 'monster', scalloped=12)


# ---------------------------------------------------------------------------
# Stews, Soups, Warm Milk & Monster Bowls: K_02..K_09, L_01, L_02, L_04
# ---------------------------------------------------------------------------
def _build_stew(out, dish_id, bowl_rgb, bowl_hi, bowl_sh, broth_bot, broth_top, kind='prime_meat', handles=False, scalloped=0):
    at = DishAtlas(broth_top)
    at.paint_ceramic(0, 2, base_rgb=bowl_rgb, rim_rgb=bowl_hi, shadow_rgb=bowl_sh, spec=175)
    at.paint_gradient(1, 2, broth_bot, broth_top, spec=225)
    at.paint_meat(2, 2, base_rgb=(98, 46, 30), sear_rgb=(42, 18, 14), fat_rgb=(172, 128, 96))
    at.paint_gradient(0, 1, (198, 86, 22), (246, 142, 42), spec=165)  # carrot / pumpkin
    at.paint_mushroom_cap(1, 1, (142, 104, 64), (112, 78, 46), (54, 36, 22), gills=True)
    at.paint_leaf(2, 1)
    at.paint_gradient(0, 0, (118, 124, 112), (196, 198, 186), spec=155, stripes=8, stripe_rgb=(64, 68, 62)) # clam shell
    at.paint_gradient(1, 0, (198, 190, 168), (246, 242, 228), spec=110)
    p_a, p_n, _ = at.save(out, dish_id)
    m = DishMesh()
    if scalloped:
        m.add_round_plate(r=0.20, h=0.075, col=0, row=2, scalloped=scalloped, segs=36)
        surf_z = 0.056
    else:
        m.add_bowl(r=0.19, h=0.115, col=0, row=2, handles=handles)
        surf_z = 0.094
    m.add_sphere((0, 0, surf_z), (0.172, 0.172, 0.014), 1, 2)
    if kind == 'prime_meat':
        m.add_box_rounded((-0.048, 0.025, surf_z + 0.016), (0.068, 0.048, 0.028), 2, 2, rot=(0.15, -0.1, 0.4), power=3.0)
        m.add_box_rounded(( 0.052, -0.025, surf_z + 0.014), (0.062, 0.044, 0.026), 2, 2, rot=(-0.1, 0.1, -0.3), power=3.0)
        for cx, cy in [(0.01, 0.055), (-0.065, -0.052)]:
            m.add_box_rounded((cx, cy, surf_z + 0.010), (0.024, 0.022, 0.018), 0, 1, power=2.5)
    elif kind == 'gourmet_meat':
        m.add_sphere((0.02, 0.035, surf_z + 0.032), (0.078, 0.052, 0.040), 2, 2, rot=(0.15, 0.1, -0.25))
        m.add_bone((0.105, 0.015, surf_z + 0.038), (0.0, 1.48, -0.25), 0.082, 1, 0)
        m.add_box_rounded((-0.055, -0.032, surf_z + 0.016), (0.058, 0.044, 0.026), 2, 2, rot=(0.1, 0.1, 0.4), power=3.0)
    elif kind == 'pumpkin':
        m.add_wedge((-0.052, 0.022, surf_z - 0.002), 0.095, 0.034, 52, 0, 1, 0, 1, col_crust=2, row_crust=1, rot_z=0.5)
        m.add_wedge(( 0.055, -0.015, surf_z - 0.002), 0.088, 0.032, 50, 0, 1, 0, 1, col_crust=2, row_crust=1, rot_z=2.4)
        m.add_herb_sprig((0.0, 0.0, surf_z + 0.018), (0, 0, 0.2), 1.1, 2, 1)
    elif kind == 'clam':
        m.add_sphere((0.038, 0.028, surf_z + 0.026), (0.068, 0.048, 0.046), 0, 0, rot=(0.45, -0.25, 0.5))
        m.add_sphere((-0.055, -0.022, surf_z + 0.016), (0.036, 0.028, 0.020), 0, 0)
        for cx, cy in [(-0.02, 0.058), (0.068, -0.048)]:
            m.add_box_rounded((cx, cy, surf_z + 0.010), (0.022, 0.020, 0.016), 0, 1, power=2.5)
    elif kind == 'mushroom_soup':
        for mx, my, rz in [(-0.058, 0.022, 0.3), (0.056, 0.018, -0.4), (0.005, -0.048, 0.8)]:
            m.add_mushroom((mx, my, surf_z + 0.018), (0.35, -0.2, rz), (0.042, 0.038), 0.034, 1, 1)
    elif kind == 'veg_soup':
        for lx, ly in [(-0.045, 0.025), (0.048, -0.022)]:
            m.add_sphere((lx, ly, surf_z + 0.012), (0.058, 0.038, 0.016), 2, 1)
        for cx, cy in [(0.015, 0.052), (-0.062, -0.048), (0.068, 0.032)]:
            m.add_box_rounded((cx, cy, surf_z + 0.012), (0.024, 0.022, 0.018), 0, 1, power=2.5)
    elif kind == 'carrot':
        m.add_carrot((-0.095, 0.052, surf_z + 0.035), (0.25, -0.65, 0.5), 1.25, 0, 1, 2, 1)
        m.add_carrot((-0.058, 0.075, surf_z + 0.032), (0.20, -0.55, 0.2), 1.15, 0, 1, 2, 1)
        for cx, cy in [(0.045, 0.012), (0.005, -0.048), (0.072, -0.038)]:
            m.add_box_rounded((cx, cy, surf_z + 0.012), (0.026, 0.024, 0.018), 0, 1, power=2.5)
    elif kind == 'monster':
        for bx, by, bz, br in [(-0.055, 0.025, surf_z + 0.022, 0.032), (0.058, -0.015, surf_z + 0.018, 0.026),
                               (0.005, -0.052, surf_z + 0.020, 0.024), (-0.012, 0.042, surf_z + 0.048, 0.022),
                               (0.038, 0.055, surf_z + 0.068, 0.016)]:
            m.add_sphere((bx, by, bz), (br, br, br), 1, 2, segs=12, rings=6)
    m.finalize_export_preview(out, dish_id, p_a, p_n, target_z=0.07)


def build_K_02(out): _build_stew(out, 'Item_Cook_K_02', (142, 114, 78), (176, 146, 102), (82, 62, 42), (58, 32, 20), (104, 58, 32), 'prime_meat')
def build_K_03(out): _build_stew(out, 'Item_Cook_K_03', (142, 114, 78), (176, 146, 102), (82, 62, 42), (176, 106, 22), (232, 164, 42), 'pumpkin')
def build_K_04(out): _build_stew(out, 'Item_Cook_K_04', (142, 114, 78), (176, 146, 102), (82, 62, 42), (226, 214, 188), (250, 244, 226), 'clam')
def build_K_05(out): _build_stew(out, 'Item_Cook_K_05', (142, 114, 78), (176, 146, 102), (82, 62, 42), (58, 32, 20), (104, 58, 32), 'gourmet_meat')
def build_K_06(out): _build_stew(out, 'Item_Cook_K_06', (168, 146, 76), (206, 184, 108), (98, 82, 38), (222, 212, 186), (248, 242, 224), 'mushroom_soup', handles=True)
def build_K_07(out): _build_stew(out, 'Item_Cook_K_07', (78, 128, 76), (118, 168, 112), (42, 74, 42), (204, 226, 184), (238, 248, 222), 'veg_soup', handles=True)
def build_K_08(out): _build_stew(out, 'Item_Cook_K_08', (142, 114, 78), (176, 146, 102), (82, 62, 42), (178, 108, 66), (224, 152, 102), 'carrot')
def build_L_01(out): _build_stew(out, 'Item_Cook_L_01', (66, 62, 82), (108, 102, 128), (34, 32, 46), (84, 22, 152), (168, 56, 238), 'monster', handles=True)
def build_L_02(out): _build_stew(out, 'Item_Cook_L_02', (142, 152, 168), (192, 202, 218), (82, 92, 108), (84, 22, 152), (168, 56, 238), 'monster', scalloped=12)


def build_K_09(out):  # Warm Milk (rustic wooden/ceramic mug brimming with creamy warm milk!)
    at = DishAtlas((164, 126, 78))
    at.paint_wood(0, 2, base_rgb=(156, 118, 72), dark_rgb=(98, 68, 38), spec=110)
    at.paint_gradient(1, 2, (236, 228, 198), (254, 250, 236), spec=220)  # steaming creamy milk!
    p_a, p_n, _ = at.save(out, 'Item_Cook_K_09')
    m = DishMesh()
    m.add_mug(r=0.118, h=0.195, col_mug=0, row_mug=2, col_liq=1, row_liq=2)
    m.finalize_export_preview(out, 'Item_Cook_K_09', p_a, p_n, cam_pos=(0.06, -0.62, 0.38), target_z=0.105)


def build_L_04(out):  # Monster Rice Balls (teal leaf + 2 spooky bright-purple onigiri w/ dark nori!)
    at = DishAtlas((136, 52, 188))
    at.paint_leaf(0, 2, base_rgb=(54, 128, 134), dark_rgb=(28, 74, 82), vein_rgb=(96, 174, 178))
    at.paint_rice(1, 2, base_rgb=(146, 54, 198), shade_rgb=(88, 28, 134), flecks=[((196, 98, 242), 24, 3)])
    at.paint_gradient(2, 2, (24, 22, 34), (48, 44, 62), spec=70)
    p_a, p_n, _ = at.save(out, 'Item_Cook_L_04')
    m = DishMesh()
    m.add_banana_leaf(rx=0.24, ry=0.16, col=0, row=2, curl=0.045)
    for ox, oy, rz in [(-0.062, -0.020, 0.22), (0.068, 0.025, -0.18)]:
        m.add_onigiri((ox, oy, 0.092), (0.18, 0.05, rz), size=0.094, col_rice=1, row_rice=2)
        m.add_box_rounded((ox, oy - 0.036, 0.062), (0.044, 0.016, 0.036), 2, 2, rot=(0.15, 0.0, rz), power=4.5)
    m.finalize_export_preview(out, 'Item_Cook_L_04', p_a, p_n, target_z=0.075)


# ---------------------------------------------------------------------------
# N_01..N_04 (Paella, Fruitcake, Veg/Mush Omelets) & P_01..P_05 (Sautes & Spiced Skewers)
# ---------------------------------------------------------------------------
def build_N_01(out):  # Seafood Paella (wide terracotta plate + golden saffron rice + shrimp + mussels + herbs!)
    at = DishAtlas((218, 172, 48))
    at.paint_ceramic(0, 2, base_rgb=(186, 118, 68), rim_rgb=(218, 152, 96), shadow_rgb=(116, 68, 36), spec=185)
    at.paint_rice(1, 2, base_rgb=(236, 186, 48), shade_rgb=(178, 128, 26),
                  flecks=[((68, 148, 44), 28, 3), ((226, 62, 36), 18, 3)])
    at.paint_gradient(2, 2, (218, 92, 84), (252, 178, 168), spec=195)   # pink shrimp
    at.paint_gradient(0, 1, (32, 38, 52), (68, 78, 102), spec=185)      # dark mussel shells
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_N_01')
    m = DishMesh()
    m.add_round_plate(r=0.23, h=0.036, col=0, row=2)
    m.add_sphere((0, 0, 0.044), (0.175, 0.170, 0.042), 1, 2)
    for sx, sy, rz in [(-0.078, 0.042, 0.5), (0.078, 0.032, -1.2), (0.025, -0.068, 2.1)]:
        m.add_shrimp((sx, sy, 0.088), (0.15, 0.0, rz), 1.32, 2, 2)
    for mx, my, rz in [(-0.015, 0.062, 0.3), (-0.068, -0.048, -0.6), (0.055, -0.022, 1.4)]:
        m.add_sphere((mx, my, 0.084), (0.042, 0.022, 0.018), 0, 1, rot=(0.25, 0.1, rz))
    m.add_herb_sprig((0.0, 0.0, 0.095), (0, 0, 0.3), 1.35, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_N_01', p_a, p_n, target_z=0.055)


def build_N_02(out):  # Fruitcake (dark wood plate + tall white-frosted layer cake slice + berries & orange!)
    at = DishAtlas((236, 232, 224))
    at.paint_wood(0, 2, base_rgb=(112, 74, 44), dark_rgb=(58, 36, 22))
    at.paint_gradient(1, 2, (226, 226, 224), (252, 252, 250), spec=165)  # white frosting top
    at.paint_gradient(2, 2, (238, 198, 86), (250, 222, 128), spec=95,
                      rim_rgb=(250, 246, 242), rim_v=0.50)               # layered golden sponge & cream
    at.paint_gradient(0, 1, (148, 26, 36), (228, 48, 56), spec=215)      # red berries
    at.paint_gradient(1, 1, (226, 128, 24), (252, 188, 52), spec=190)    # orange wedge
    at.paint_gradient(2, 1, (42, 48, 134), (86, 98, 208), spec=210)      # blueberries
    p_a, p_n, _ = at.save(out, 'Item_Cook_N_02')
    m = DishMesh()
    m.add_round_plate(r=0.215, h=0.026, col=0, row=2)
    m.add_wedge((0.0, 0.0, 0.018), 0.22, 0.118, 54, 1, 2, 2, 2, col_crust=1, row_crust=2, rot_z=2.35)
    m.add_wedge((0.048, 0.028, 0.138), 0.072, 0.026, 56, 1, 1, 1, 1, rot_z=0.6)
    for fx, fy, c, r in [(-0.028, 0.032, 0, 1), (0.012, -0.018, 0, 1), (-0.008, 0.015, 2, 1), (0.032, 0.005, 2, 1)]:
        m.add_sphere((fx, fy, 0.152), (0.024, 0.024, 0.022), c, r)
    m.finalize_export_preview(out, 'Item_Cook_N_02', p_a, p_n, target_z=0.08)


def build_N_03(out):  # Vegetable Omelet (cream plate + golden omelet + red tomato sauce + greens!)
    at = DishAtlas((218, 178, 56))
    at.paint_ceramic(0, 2, base_rgb=(238, 232, 212), rim_rgb=(218, 204, 168), shadow_rgb=(172, 164, 146), spec=200)
    at.paint_gradient(1, 2, (206, 146, 26), (250, 214, 68), spec=145)
    at.paint_gradient(2, 2, (148, 22, 20), (222, 46, 36), spec=220)   # rich red ketchup/tomato sauce!
    at.paint_leaf(0, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_N_03')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.034, col=0, row=2)
    m.add_box_rounded((-0.018, -0.018, 0.062), (0.155, 0.076, 0.046), 1, 2, rot=(0.08, 0.0, -0.22), power=2.3)
    # Red tomato sauce ribbon draped across omelet!
    m.add_sphere((-0.022, -0.022, 0.104), (0.048, 0.056, 0.014), 2, 2, rot=(0.1, 0.0, 0.35))
    m.add_herb_sprig((0.025, 0.085, 0.065), (0.1, 0.1, 0.3), 1.6, 0, 1)
    m.add_wedge((0.095, 0.015, 0.032), 0.064, 0.034, 52, 2, 2, 2, 2, rot_z=0.4)
    m.finalize_export_preview(out, 'Item_Cook_N_03', p_a, p_n, target_z=0.05)


def build_N_04(out):  # Mushroom Omelet (pink plate + golden omelet + creamy mushroom sauce + sliced mushroom!)
    at = DishAtlas((218, 178, 56))
    at.paint_ceramic(0, 2, base_rgb=(228, 168, 168), rim_rgb=(244, 198, 198), shadow_rgb=(156, 102, 104), spec=200)
    at.paint_gradient(1, 2, (206, 146, 26), (250, 214, 68), spec=145)
    at.paint_gradient(2, 2, (218, 206, 182), (248, 240, 224), spec=210)  # creamy mushroom sauce
    at.paint_mushroom_cap(0, 1, (142, 104, 64), (112, 78, 46), (54, 36, 22), gills=True)
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_N_04')
    m = DishMesh()
    m.add_round_plate(r=0.22, h=0.034, col=0, row=2)
    m.add_box_rounded((-0.018, -0.018, 0.062), (0.155, 0.076, 0.046), 1, 2, rot=(0.08, 0.0, -0.22), power=2.3)
    m.add_sphere((-0.025, -0.025, 0.102), (0.068, 0.058, 0.016), 2, 2)
    m.add_mushroom((0.088, 0.045, 0.072), (0.3, -0.2, 0.4), (0.056, 0.050), 0.046, 0, 1)
    m.add_herb_sprig((-0.025, 0.085, 0.065), (0.1, 0.1, 0.3), 1.4, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_N_04', p_a, p_n, target_z=0.05)


def build_P_01(out):  # Fragrant Mushroom Saute (white square plate + golden butter-sauteed mushrooms + herbs)
    at = DishAtlas((168, 128, 58))
    at.paint_ceramic(0, 2)
    at.paint_mushroom_cap(1, 2, (164, 118, 52), (128, 86, 36), (62, 42, 20), gills=True, spec=205)
    at.paint_mushroom_cap(2, 2, (226, 168, 48), (188, 128, 32), (96, 72, 28), spec=210)
    at.paint_mushroom_cap(0, 1, (74, 54, 78), (56, 40, 62), (34, 24, 38), ribs=10, spec=200)
    at.paint_leaf(1, 1)
    p_a, p_n, _ = at.save(out, 'Item_Cook_P_01')
    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    m.add_sphere((0, 0, 0.032), (0.145, 0.095, 0.014), 1, 1)
    m.add_mushroom(( 0.045,  0.035, 0.092), (0.2, -0.2, 0.3), (0.066, 0.058), 0.056, 0, 1, is_truffle=True)
    m.add_mushroom((-0.065,  0.022, 0.082), (0.3, 0.25, -0.3), (0.062, 0.056), 0.052, 1, 2)
    m.add_mushroom(( 0.015, -0.048, 0.072), (-0.4, 0.3, 0.5), (0.054, 0.048), 0.046, 2, 2)
    m.add_herb_sprig((-0.088, -0.045, 0.062), (0.1, 0.1, 0.4), 1.35, 1, 1)
    m.finalize_export_preview(out, 'Item_Cook_P_01', p_a, p_n, target_z=0.055)


def build_P_02(out):  # Herb Saute (white square plate + golden herb-roasted veggie cubes & leafy greens!)
    at = DishAtlas((156, 134, 54))
    at.paint_ceramic(0, 2)
    at.paint_gradient(1, 2, (168, 108, 32), (226, 166, 56), spec=195)  # golden sauteed veggie cubes
    at.paint_leaf(2, 2, base_rgb=(88, 156, 46), dark_rgb=(44, 92, 24), vein_rgb=(146, 206, 78))
    p_a, p_n, _ = at.save(out, 'Item_Cook_P_02')
    m = DishMesh()
    m.add_square_plate(rx=0.22, ry=0.17, h=0.026, col=0, row=2)
    m.add_sphere((-0.045, 0.025, 0.048), (0.105, 0.082, 0.028), 2, 2)
    for cx, cy, cz in [(0.042, 0.035, 0.076), (0.065, -0.035, 0.064), (-0.015, -0.038, 0.066), (0.015, 0.005, 0.088)]:
        m.add_box_rounded((cx, cy, cz), (0.048, 0.042, 0.034), 1, 2, rot=(0.15, -0.1, cx * 5.0), power=3.2)
    m.add_herb_sprig((-0.078, -0.045, 0.068), (0.1, 0.1, 0.4), 1.4, 2, 2)
    m.finalize_export_preview(out, 'Item_Cook_P_02', p_a, p_n, target_z=0.055)


def _build_spiced_skewer(out, dish_id, count=1):
    at = DishAtlas((158, 114, 46))
    at.paint_bamboo(0, 2)
    at.paint_meat(1, 2, base_rgb=(156, 106, 42), sear_rgb=(78, 46, 18), fat_rgb=(228, 194, 128), salt_flakes=True, spec=180)
    at.paint_meat(2, 2, base_rgb=(138, 92, 36),  sear_rgb=(68, 38, 16), fat_rgb=(216, 182, 114), salt_flakes=True, spec=175)
    p_a, p_n, _ = at.save(out, dish_id)
    m = DishMesh()
    configs = {
        1: [(0.0, 0.082, 0.0)],
        2: [(-0.048, 0.068, 0.18), (0.048, 0.115, -0.20)],
        3: [(-0.068, 0.066, 0.25), (0.0, 0.118, 0.0), (0.068, 0.072, -0.25)],
    }[count]
    for oy, oz, rz in configs:
        cz, sz = math.cos(rz), math.sin(rz)
        def pt(lx):
            return (lx * cz, oy + lx * sz, oz)
        m.add_curved_tube([(pt(-0.27), 0.010, 0.05), (pt(0.27), 0.002, 0.95)], 0, 2, segs=8)
        for k, lx in enumerate([0.13, 0.042, -0.045, -0.13]):
            m.add_box_rounded(pt(lx), (0.040, 0.056, 0.052), 1 if k % 2 == 0 else 2, 2, rot=(0.18 * k, 0.05, rz), power=3.2)
    m.finalize_export_preview(out, dish_id, p_a, p_n, target_z=0.085)


def build_P_03(out): _build_spiced_skewer(out, 'Item_Cook_P_03', count=1)
def build_P_04(out): _build_spiced_skewer(out, 'Item_Cook_P_04', count=2)
def build_P_05(out): _build_spiced_skewer(out, 'Item_Cook_P_05', count=3)


PART2_BUILDERS = [
    ('Item_Cook_G_17', 'Crab Risotto', build_G_17),
    ('Item_Cook_H_01', 'Seafood Meuniere', build_H_01),
    ('Item_Cook_H_02', 'Porgy Meuniere', build_H_02),
    ('Item_Cook_H_03', 'Salmon Meuniere', build_H_03),
    ('Item_Cook_I_01', 'Fruit Pie', build_I_01),
    ('Item_Cook_I_03', 'Egg Tart', build_I_03),
    ('Item_Cook_I_04', 'Meat Pie', build_I_04),
    ('Item_Cook_I_06', 'Pumpkin Pie', build_I_06),
    ('Item_Cook_I_07', 'Hot Butter Apple', build_I_07),
    ('Item_Cook_I_08', 'Honeyed Apple', build_I_08),
    ('Item_Cook_I_09', 'Honeyed Fruits', build_I_09),
    ('Item_Cook_I_10', 'Plain Crepe', build_I_10),
    ('Item_Cook_I_11', 'Wildberry Crepe', build_I_11),
    ('Item_Cook_I_12', 'Nutcake', build_I_12),
    ('Item_Cook_I_13', 'Fried Bananas', build_I_13),
    ('Item_Cook_I_14', 'Egg Pudding', build_I_14),
    ('Item_Cook_I_15', 'Fish Pie', build_I_15),
    ('Item_Cook_I_16', 'Honey Candy', build_I_16),
    ('Item_Cook_I_17', 'Honey Crepe', build_I_17),
    ('Item_Cook_J_02', 'Vegetable Curry', build_J_02),
    ('Item_Cook_J_03', 'Seafood Curry', build_J_03),
    ('Item_Cook_J_04', 'Poultry Curry', build_J_04),
    ('Item_Cook_J_05', 'Prime Poul Curry', build_J_05),
    ('Item_Cook_J_06', 'Meat Curry', build_J_06),
    ('Item_Cook_J_07', 'Prime Meat Curry', build_J_07),
    ('Item_Cook_J_08', 'Gourm Poul Curry', build_J_08),
    ('Item_Cook_J_09', 'Gourm Meat Curry', build_J_09),
    ('Item_Cook_K_02', 'Prime Meat Stew', build_K_02),
    ('Item_Cook_K_03', 'Pumpkin Stew', build_K_03),
    ('Item_Cook_K_04', 'Clam Chowder', build_K_04),
    ('Item_Cook_K_05', 'Gourmet Meat Stew', build_K_05),
    ('Item_Cook_K_06', 'Cream of Mush', build_K_06),
    ('Item_Cook_K_07', 'Cream of Veg', build_K_07),
    ('Item_Cook_K_08', 'Carrot Stew', build_K_08),
    ('Item_Cook_K_09', 'Warm Milk', build_K_09),
    ('Item_Cook_L_01', 'Monster Stew', build_L_01),
    ('Item_Cook_L_02', 'Monster Soup', build_L_02),
    ('Item_Cook_L_04', 'Monster Rice Balls', build_L_04),
    ('Item_Cook_L_05', 'Monster Curry', build_L_05),
    ('Item_Cook_N_01', 'Seafood Paella', build_N_01),
    ('Item_Cook_N_02', 'Fruitcake', build_N_02),
    ('Item_Cook_N_03', 'Vegetable Omelet', build_N_03),
    ('Item_Cook_N_04', 'Mushroom Omelet', build_N_04),
    ('Item_Cook_P_01', 'Fragrant Mush Saute', build_P_01),
    ('Item_Cook_P_02', 'Herb Saute', build_P_02),
    ('Item_Cook_P_03', 'Spiced Meat Skwr', build_P_03),
    ('Item_Cook_P_04', 'Prime Spiced Skwr', build_P_04),
    ('Item_Cook_P_05', 'Gourm Spiced Skwr', build_P_05),
]
