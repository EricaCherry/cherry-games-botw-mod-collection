"""Reusable BotW painterly cel-shaded 3D Dish toolkit for Blender 4.3.

Provides:
  - DishAtlas: 3x3 UV tile painterly albedo (512->256), tangent normal (128), specular (128) generator
  - DishMesh:  bmesh geometry helpers (plates, bowls, banana leaves, skewers, mushrooms, meat, fish,
               drumsticks, pies, cakes, loaves, bottles, wings, rocks, herbs, organic blobs)
  - export_and_preview(): triangulates, assigns Mt_Body, exports BotW Y-up OBJ, renders 256x256 studio preview
"""
import math
import os
import sys
sys.path.append(r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\tools-mod\venv\Lib\site-packages')

import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix
from PIL import Image, ImageDraw, ImageFilter

S = 512
T = S // 3  # 170 px per tile (col in 0..2, row in 0..2; row=2 is top = UV v in [2/3, 1])


def map_uv(u, v, col, row, pad=0.045):
    u0 = (col + pad) / 3.0
    u1 = (col + 1.0 - pad) / 3.0
    v0 = (row + pad) / 3.0
    v1 = (row + 1.0 - pad) / 3.0
    return (u0 + (u1 - u0) * max(0.0, min(1.0, u)), v0 + (v1 - v0) * max(0.0, min(1.0, v)))


class DishAtlas:
    def __init__(self, bg=(90, 68, 48)):
        self.alb = Image.new('RGB', (S, S), bg)
        self.nrm = Image.new('RGB', (S, S), (128, 128, 255))
        self.spm = Image.new('L',   (S, S), 70)

    def _box(self, col, row):
        return col * T, (2 - row) * T

    def _paste(self, col, row, a_arr, n_arr=None, s_arr=None):
        x0, y0 = self._box(col, row)
        self.alb.paste(Image.fromarray(np.clip(a_arr, 0, 255).astype(np.uint8), 'RGB'), (x0, y0))
        if n_arr is not None:
            self.nrm.paste(Image.fromarray(np.clip(n_arr, 0, 255).astype(np.uint8), 'RGB'), (x0, y0))
        if s_arr is not None:
            self.spm.paste(Image.fromarray(np.clip(s_arr, 0, 255).astype(np.uint8), 'L'), (x0, y0))

    def paint_gradient(self, col, row, bot_rgb, top_rgb, brush_amp=7.0, spec=100, rim_rgb=None, rim_v=None,
                       stripes=0, stripe_rgb=None, stripe_amp=0.4, bump_u=0.0, bump_v=0.0, spots=None):
        yy, xx = np.mgrid[0:T, 0:T]
        u = xx / float(T - 1)
        v = 1.0 - yy / float(T - 1)
        brush = (np.sin(u * math.tau * 6.0) * 0.5 + np.sin(u * math.tau * 15.0 + 1.1) * 0.3 +
                 np.sin(v * math.tau * 5.0 + 0.4) * 0.2) * brush_amp
        arr = np.zeros((T, T, 3), dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = bot_rgb[c] * (1.0 - v) + top_rgb[c] * v + brush
        if rim_rgb is not None and rim_v is not None:
            w = np.exp(-((v - rim_v) / 0.08) ** 2)
            for c in range(3):
                arr[:, :, c] = arr[:, :, c] * (1.0 - w) + rim_rgb[c] * w
        nrm = np.zeros((T, T, 3), dtype=np.float32)
        nrm[:, :, 0] = 128.0 + np.sin(u * math.tau * max(1, stripes or 8)) * bump_u
        nrm[:, :, 1] = 128.0 + np.sin(v * math.tau * 6.0) * bump_v
        nrm[:, :, 2] = 255.0
        if stripes > 0 and stripe_rgb is not None:
            sw = (np.cos(u * math.tau * stripes) * 0.5 + 0.5) ** 2 * stripe_amp
            for c in range(3):
                arr[:, :, c] = arr[:, :, c] * (1.0 - sw) + stripe_rgb[c] * sw
        spm = np.full((T, T), float(spec), dtype=np.float32)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')
        sim = Image.fromarray(np.clip(spm, 0, 255).astype(np.uint8), 'L')
        if spots:
            d = ImageDraw.Draw(im)
            sd = ImageDraw.Draw(sim)
            for su, sv, sr, sc in spots:
                cx, cy = int(su * T), int((1.0 - sv) * T)
                rx = max(2, int(sr * T))
                ry = max(2, int(sr * T))
                d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=sc)
                sd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=min(255, int(spec + 35)))
        x0, y0 = self._box(col, row)
        self.alb.paste(im, (x0, y0))
        self.nrm.paste(Image.fromarray(np.clip(nrm, 0, 255).astype(np.uint8), 'RGB'), (x0, y0))
        self.spm.paste(sim, (x0, y0))

    def paint_bamboo(self, col, row):
        yy, xx = np.mgrid[0:T, 0:T]
        u = xx / float(T - 1)
        v = 1.0 - yy / float(T - 1)
        grain = np.sin(u * math.tau * 14.0) * 9.0 + np.sin(v * math.tau * 3.0) * 6.0
        char = np.exp(-((v - 0.5) / 0.25) ** 2) * 25.0
        arr = np.stack([206 + grain - char, 173 + grain - char * 1.1, 88 + grain * 0.7 - char * 1.2], axis=-1)
        nrm = np.full((T, T, 3), 128.0, dtype=np.float32)
        nrm[:, :, 0] = 128.0 + np.sin(u * math.tau * 14.0) * 18.0
        nrm[:, :, 2] = 255.0
        self._paste(col, row, arr, nrm, np.full((T, T), 45.0))

    def paint_meat(self, col, row, base_rgb=(112, 58, 38), sear_rgb=(54, 24, 18), fat_rgb=(194, 152, 118),
                   grill_grid=False, salt_flakes=False, spec=165):
        yy, xx = np.mgrid[0:T, 0:T]
        u = xx / float(T - 1)
        v = 1.0 - yy / float(T - 1)
        grain = np.sin(u * math.tau * 11.0 + np.sin(v * math.tau * 3.0) * 1.6) * 10.0
        edge = np.clip(1.0 - np.sin(v * math.pi), 0, 1) ** 1.4
        arr = np.zeros((T, T, 3), dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = base_rgb[c] * (1.0 - edge * 0.55) + sear_rgb[c] * (edge * 0.55) + grain
        # Subtle roasted fat marbling wave
        marb = np.clip(np.sin((u * 3.0 + v * 2.0) * math.tau + np.sin(u * 9.0)) - 0.78, 0, 1) * 2.2
        for c in range(3):
            arr[:, :, c] = arr[:, :, c] * (1.0 - marb * 0.45) + fat_rgb[c] * (marb * 0.45)
        nrm = np.full((T, T, 3), 128.0, dtype=np.float32)
        nrm[:, :, 0] = 128.0 + np.cos(u * math.tau * 11.0) * 20.0
        nrm[:, :, 2] = 255.0
        if grill_grid:
            d1 = np.abs(np.sin((u + v) * math.pi * 5.0))
            d2 = np.abs(np.sin((u - v) * math.pi * 5.0))
            gr = np.clip(1.0 - np.minimum(d1, d2) * 5.5, 0, 1)
            for c in range(3):
                arr[:, :, c] = arr[:, :, c] * (1.0 - gr * 0.65) + sear_rgb[c] * (gr * 0.65)
            nrm[:, :, 1] = np.clip(128.0 - gr * 35.0, 0, 255)
        spm = np.full((T, T), float(spec), dtype=np.float32)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')
        sim = Image.fromarray(np.clip(spm, 0, 255).astype(np.uint8), 'L')
        if salt_flakes:
            rng = np.random.default_rng(42 + col * 7 + row)
            dr = ImageDraw.Draw(im)
            sd = ImageDraw.Draw(sim)
            for _ in range(42):
                sx, sy = int(rng.uniform(0.08, 0.92) * T), int(rng.uniform(0.12, 0.88) * T)
                sr = int(rng.integers(2, 5))
                dr.rectangle([sx - sr, sy - sr, sx + sr, sy + sr], fill=(248, 248, 242))
                sd.rectangle([sx - sr, sy - sr, sx + sr, sy + sr], fill=245)
        x0, y0 = self._box(col, row)
        self.alb.paste(im, (x0, y0))
        self.nrm.paste(Image.fromarray(np.clip(nrm, 0, 255).astype(np.uint8), 'RGB'), (x0, y0))
        self.spm.paste(sim, (x0, y0))

    def paint_ceramic(self, col, row, base_rgb=(236, 232, 220), rim_rgb=(210, 198, 172), shadow_rgb=(176, 172, 162), spec=190):
        self.paint_gradient(col, row, shadow_rgb, base_rgb, brush_amp=4.0, spec=spec, rim_rgb=rim_rgb, rim_v=0.82)

    def paint_wood(self, col, row, base_rgb=(128, 86, 52), dark_rgb=(74, 46, 26), spec=95):
        yy, xx = np.mgrid[0:T, 0:T]
        u = xx / float(T - 1)
        v = 1.0 - yy / float(T - 1)
        rings = np.sin((v * 8.0 + np.sin(u * math.tau * 2.0) * 0.35) * math.tau) * 0.5 + 0.5
        grain = np.sin(u * math.tau * 20.0) * 5.0
        arr = np.zeros((T, T, 3), dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = dark_rgb[c] * (1.0 - rings * 0.7) + base_rgb[c] * (rings * 0.7) + grain
        nrm = np.full((T, T, 3), 128.0, dtype=np.float32)
        nrm[:, :, 1] = 128.0 + np.cos(v * 8.0 * math.tau) * 16.0
        nrm[:, :, 2] = 255.0
        self._paste(col, row, arr, nrm, np.full((T, T), float(spec)))

    def paint_leaf(self, col, row, base_rgb=(82, 148, 52), dark_rgb=(44, 88, 30), vein_rgb=(136, 196, 82), spec=130):
        yy, xx = np.mgrid[0:T, 0:T]
        u = xx / float(T - 1)
        v = 1.0 - yy / float(T - 1)
        # Central midrib along u=0.5 + chevron side veins
        mid = np.exp(-((u - 0.5) / 0.03) ** 2)
        chev = np.clip(np.cos((v * 10.0 - np.abs(u - 0.5) * 6.0) * math.tau) - 0.65, 0, 1) * 2.5
        vein = np.clip(mid + chev * 0.45, 0, 1)
        shade = np.clip(1.0 - np.abs(u - 0.5) * 1.4, 0.25, 1.0)
        arr = np.zeros((T, T, 3), dtype=np.float32)
        for c in range(3):
            col_b = dark_rgb[c] * (1.0 - shade) + base_rgb[c] * shade
            arr[:, :, c] = col_b * (1.0 - vein * 0.65) + vein_rgb[c] * (vein * 0.65)
        nrm = np.full((T, T, 3), 128.0, dtype=np.float32)
        nrm[:, :, 0] = 128.0 + np.sin((v * 10.0 - np.abs(u - 0.5) * 6.0) * math.tau) * 22.0
        nrm[:, :, 2] = 255.0
        self._paste(col, row, arr, nrm, np.full((T, T), float(spec)))

    def paint_lattice_crust(self, col, row, crust_rgb=(218, 152, 62), gap_rgb=(142, 54, 24), hi_rgb=(244, 202, 114), spec=120):
        yy, xx = np.mgrid[0:T, 0:T]
        u = xx / float(T - 1)
        v = 1.0 - yy / float(T - 1)
        s1 = np.abs(np.sin((u + v) * math.pi * 4.5))
        s2 = np.abs(np.sin((u - v) * math.pi * 4.5))
        bar = np.maximum(np.clip(1.0 - s1 * 2.4, 0, 1), np.clip(1.0 - s2 * 2.4, 0, 1))
        arr = np.zeros((T, T, 3), dtype=np.float32)
        for c in range(3):
            c_top = crust_rgb[c] * (1.0 - bar * 0.35) + hi_rgb[c] * (bar * 0.35)
            arr[:, :, c] = gap_rgb[c] * (1.0 - bar) + c_top * bar
        nrm = np.full((T, T, 3), 128.0, dtype=np.float32)
        nrm[:, :, 0] = 128.0 + (s1 - s2) * 32.0
        nrm[:, :, 1] = 128.0 + (bar - 0.5) * 40.0
        nrm[:, :, 2] = 255.0
        self._paste(col, row, arr, nrm, np.full((T, T), float(spec)))

    def paint_dubious_mosaic(self, col, row):
        """Chunky BotW censor-mosaic pixel art tile (greens, purples, teals, dark blobs)."""
        rng = np.random.default_rng(777)
        palette = [
            (46, 138, 72), (62, 168, 84), (36, 98, 66),
            (116, 48, 148), (146, 56, 178), (74, 38, 108),
            (88, 142, 64), (58, 118, 112), (48, 42, 58),
            (168, 104, 174), (104, 178, 92),
        ]
        grid = 10
        arr = np.zeros((T, T, 3), dtype=np.uint8)
        step = T / float(grid)
        for gy in range(grid):
            for gx in range(grid):
                c = palette[int(rng.integers(0, len(palette)))]
                y0, y1 = int(gy * step), min(T, int((gy + 1) * step) + 1)
                x0, x1 = int(gx * step), min(T, int((gx + 1) * step) + 1)
                arr[y0:y1, x0:x1] = c
        self._paste(col, row, arr, np.full((T, T, 3), [128, 128, 255]), np.full((T, T), 165.0))

    def paint_rice(self, col, row, base_rgb=(242, 238, 224), shade_rgb=(196, 192, 176), flecks=None, spec=115):
        rng = np.random.default_rng(101 + col * 11 + row)
        yy, xx = np.mgrid[0:T, 0:T]
        v = 1.0 - yy / float(T - 1)
        arr = np.zeros((T, T, 3), dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = shade_rgb[c] * (1.0 - v * 0.7) + base_rgb[c] * (v * 0.7)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')
        dr = ImageDraw.Draw(im)
        for _ in range(180):
            gx, gy = int(rng.uniform(0.03, 0.97) * T), int(rng.uniform(0.03, 0.97) * T)
            dc = int(rng.integers(-18, 14))
            c = tuple(max(0, min(255, base_rgb[k] + dc)) for k in range(3))
            dr.ellipse([gx - 3, gy - 2, gx + 3, gy + 2], fill=c)
        if flecks:
            for fc, cnt, rad in flecks:
                for _ in range(cnt):
                    gx, gy = int(rng.uniform(0.06, 0.94) * T), int(rng.uniform(0.06, 0.94) * T)
                    dr.ellipse([gx - rad, gy - rad, gx + rad, gy + rad], fill=fc)
        x0, y0 = self._box(col, row)
        self.alb.paste(im, (x0, y0))
        self.nrm.paste(Image.new('RGB', (T, T), (128, 128, 255)), (x0, y0))
        self.spm.paste(Image.new('L', (T, T), spec), (x0, y0))

    def paint_mushroom_cap(self, col, row, center_rgb, mid_rgb, edge_rgb, spots=None, ribs=0, gills=False, spec=145):
        yy, xx = np.mgrid[0:T, 0:T]
        u = xx / float(T - 1)
        v = 1.0 - yy / float(T - 1)
        arr = np.zeros((T, T, 3), dtype=np.float32)
        nrm = np.full((T, T, 3), 128.0, dtype=np.float32)
        nrm[:, :, 2] = 255.0
        spm = np.full((T, T), float(spec), dtype=np.float32)
        brush = (np.sin(u * math.tau * 7.0) * 0.5 + np.sin(u * math.tau * 17.0 + 1.3) * 0.3) * 8.0
        for c in range(3):
            top_col = center_rgb[c] * np.clip((v - 0.45) / 0.55, 0, 1) + mid_rgb[c] * (1.0 - np.clip((v - 0.45) / 0.55, 0, 1))
            rim_b = np.clip((v - 0.30) / 0.22, 0, 1)
            arr[:, :, c] = np.clip(top_col * rim_b + edge_rgb[c] * (1.0 - rim_b) + brush, 0, 255)
        if gills:
            gw = np.sin(u * math.tau * 20.0)
            under = np.clip((0.40 - v) / 0.12, 0, 1)
            t = gw * 0.5 + 0.5
            for c, (gd, gb) in enumerate([(120, 222), (108, 212), (82, 180)]):
                arr[:, :, c] = arr[:, :, c] * (1 - under) + (gd * (1 - t) + gb * t) * under
            nrm[:, :, 0] = np.clip(128.0 + gw * 42.0 * under, 0, 255)
        if ribs > 0:
            rw = np.cos(u * math.tau * ribs)
            rh = np.clip((rw - 0.65) / 0.35, 0, 1) * np.clip((v - 0.15) / 0.2, 0, 1)
            for c, val in enumerate([130.0, 118.0, 134.0]):
                arr[:, :, c] = arr[:, :, c] * (1 - rh * 0.65) + val * (rh * 0.65)
            nrm[:, :, 0] = np.clip(128.0 + np.sin(u * math.tau * ribs) * 40.0, 0, 255)
        im = Image.fromarray(arr.astype(np.uint8), 'RGB')
        sim = Image.fromarray(np.clip(spm, 0, 255).astype(np.uint8), 'L')
        if spots:
            d = ImageDraw.Draw(im)
            sd = ImageDraw.Draw(sim)
            for su, sv, sr, sc in spots:
                cx, cy = int(su * T), int((1.0 - sv) * T)
                cos_lat = max(0.35, 1.0 - max(0.0, sv - 0.45) * 1.1)
                rx = max(2, int((sr / cos_lat) * T * 0.7))
                ry = max(2, int(sr * T))
                d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=sc)
                sd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=min(255, spec + 35))
        x0, y0 = self._box(col, row)
        self.alb.paste(im, (x0, y0))
        self.nrm.paste(Image.fromarray(nrm.astype(np.uint8), 'RGB'), (x0, y0))
        self.spm.paste(sim, (x0, y0))

    def save(self, out_dir, dish_name, smooth=True):
        a = self.alb.filter(ImageFilter.SMOOTH_MORE) if smooth else self.alb
        alb_256 = a.resize((256, 256), Image.Resampling.LANCZOS)
        nrm_128 = self.nrm.resize((128, 128), Image.Resampling.LANCZOS)
        spm_128 = self.spm.resize((128, 128), Image.Resampling.LANCZOS)
        p_a = os.path.join(out_dir, f'{dish_name}_Alb.png')
        p_n = os.path.join(out_dir, f'{dish_name}_Nrm.png')
        p_s = os.path.join(out_dir, f'{dish_name}_Spm.png')
        alb_256.save(p_a)
        nrm_128.save(p_n)
        spm_128.save(p_s)
        return p_a, p_n, p_s


class DishMesh:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('UVMap')

    def _xf(self, center=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        m = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
        sm = Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        return m @ sm

    def add_lathe(self, profile, col, row, center=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1),
                  segs=22, wob_fn=None, smooth=True):
        """profile: list of (radius, z, tv). radius==0 makes a pole vertex."""
        mat = self._xf(center, rot, scale)
        rings = []
        for r, z, tv in profile:
            if r <= 1e-6:
                rings.append(([self.bm.verts.new(mat @ Vector((0, 0, z)))], tv))
            else:
                rv = []
                for i in range(segs):
                    ang = i * math.tau / segs
                    rm = wob_fn(ang, z, tv) if wob_fn else 1.0
                    rv.append(self.bm.verts.new(mat @ Vector((math.cos(ang) * r * rm, math.sin(ang) * r * rm, z))))
                rings.append((rv, tv))

        for ri in range(len(rings) - 1):
            rv0, tv0 = rings[ri]
            rv1, tv1 = rings[ri + 1]
            if len(rv0) == 1 and len(rv1) == 1:
                continue
            elif len(rv0) == 1:
                c0 = rv0[0]
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((c0, rv1[j], rv1[i]))
                    f.smooth = smooth
                    f.loops[0][self.uv].uv = map_uv((i + 0.5) / segs, tv0, col, row)
                    f.loops[1][self.uv].uv = map_uv((i + 1) / segs, tv1, col, row)
                    f.loops[2][self.uv].uv = map_uv(i / segs, tv1, col, row)
            elif len(rv1) == 1:
                c1 = rv1[0]
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((rv0[i], rv0[j], c1))
                    f.smooth = smooth
                    f.loops[0][self.uv].uv = map_uv(i / segs, tv0, col, row)
                    f.loops[1][self.uv].uv = map_uv((i + 1) / segs, tv0, col, row)
                    f.loops[2][self.uv].uv = map_uv((i + 0.5) / segs, tv1, col, row)
            else:
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((rv0[i], rv0[j], rv1[j], rv1[i]))
                    f.smooth = smooth
                    f.loops[0][self.uv].uv = map_uv(i / segs, tv0, col, row)
                    f.loops[1][self.uv].uv = map_uv((i + 1) / segs, tv0, col, row)
                    f.loops[2][self.uv].uv = map_uv((i + 1) / segs, tv1, col, row)
                    f.loops[3][self.uv].uv = map_uv(i / segs, tv1, col, row)

    def add_sphere(self, center, radii, col, row, rot=(0, 0, 0), segs=18, rings=10, wob_fn=None, smooth=True):
        rx, ry, rz = radii
        prof = []
        for k in range(rings + 1):
            th = -math.pi * 0.5 + math.pi * k / rings
            prof.append((math.cos(th) if 0 < k < rings else 0.0, math.sin(th), k / rings))
        self.add_lathe(prof, col, row, center=center, rot=rot, scale=(rx, ry, rz), segs=segs, wob_fn=wob_fn, smooth=smooth)

    def add_round_plate(self, r=0.22, h=0.032, col=0, row=2, scalloped=0, segs=28):
        prof = [
            (0.0, 0.0, 0.05),
            (r * 0.62, 0.0, 0.16),
            (r * 0.74, h * 0.25, 0.30),
            (r * 1.00, h * 0.92, 0.72),
            (r * 1.02, h * 1.00, 0.84),
            (r * 0.94, h * 0.95, 0.86),
            (r * 0.68, h * 0.35, 0.94),
            (0.0, h * 0.32, 0.98),
        ]
        wob = (lambda a, z, tv: 1.0 + (0.055 * math.cos(a * scalloped) if tv > 0.55 and tv < 0.90 else 0.0)) if scalloped else None
        self.add_lathe(prof, col, row, segs=segs, wob_fn=wob)

    def add_bowl(self, r=0.185, h=0.115, col=0, row=2, handles=False, segs=26):
        prof = [
            (0.0, 0.0, 0.05),
            (r * 0.58, 0.0, 0.14),
            (r * 0.86, h * 0.28, 0.34),
            (r * 1.00, h * 0.76, 0.62),
            (r * 1.03, h * 0.98, 0.82),
            (r * 0.94, h * 1.00, 0.88),
            (r * 0.88, h * 0.82, 0.92),
            (r * 0.55, h * 0.30, 0.96),
            (0.0, h * 0.26, 0.99),
        ]
        self.add_lathe(prof, col, row, segs=segs)
        if handles:
            for side in (-1, 1):
                self.add_torus_arc(center=(side * r * 1.00, 0, h * 0.64), major_r=0.036, minor_r=0.011,
                                   rot=(math.pi * 0.5, 0, 0 if side > 0 else math.pi),
                                   col=col, row=row, arc=math.pi * 1.15)

    def add_torus_arc(self, center, major_r, minor_r, rot, col, row, arc=math.tau, seg_u=14, seg_v=10):
        mat = self._xf(center, rot)
        rings = []
        closed = abs(arc - math.tau) < 1e-3
        steps = seg_u if closed else seg_u + 1
        for iu in range(steps):
            u_t = iu / float(seg_u)
            ang = -arc * 0.5 + arc * u_t
            ca, sa = math.cos(ang), math.sin(ang)
            rv = []
            for iv in range(seg_v):
                phi = iv * math.tau / seg_v
                r = major_r + math.cos(phi) * minor_r
                z = math.sin(phi) * minor_r
                rv.append(self.bm.verts.new(mat @ Vector((ca * r, sa * r, z))))
            rings.append((rv, u_t))
        n_ring = len(rings)
        for ri in range(n_ring if closed else n_ring - 1):
            rv0, tu0 = rings[ri]
            rv1, tu1 = rings[(ri + 1) % n_ring]
            for iv in range(seg_v):
                jv = (iv + 1) % seg_v
                f = self.bm.faces.new((rv0[iv], rv0[jv], rv1[jv], rv1[iv]))
                f.smooth = True
                f.loops[0][self.uv].uv = map_uv(tu0, iv / seg_v, col, row)
                f.loops[1][self.uv].uv = map_uv(tu0, (iv + 1) / seg_v, col, row)
                f.loops[2][self.uv].uv = map_uv(tu1, (iv + 1) / seg_v, col, row)
                f.loops[3][self.uv].uv = map_uv(tu1, iv / seg_v, col, row)

    def add_square_plate(self, rx=0.22, ry=0.18, h=0.026, col=0, row=2):
        # Soft rounded-square ceramic plate via superellipse lathe
        prof = [
            (0.0, 0.0, 0.05),
            (0.68, 0.0, 0.16),
            (0.84, h * 0.35, 0.42),
            (1.00, h * 0.95, 0.80),
            (1.02, h * 1.00, 0.86),
            (0.92, h * 0.90, 0.88),
            (0.72, h * 0.38, 0.95),
            (0.0, h * 0.34, 0.99),
        ]
        def sq_wob(a, z, tv):
            ca, sa = abs(math.cos(a)), abs(math.sin(a))
            return 1.0 / ((ca ** 4 + sa ** 4) ** 0.25)
        self.add_lathe(prof, col, row, scale=(rx, ry, 1.0), segs=32, wob_fn=sq_wob)

    def add_banana_leaf(self, rx=0.24, ry=0.16, z0=0.008, col=0, row=2, curl=0.045):
        nx, ny = 14, 10
        thick = 0.009
        top_grid = []
        bot_grid = []
        for ix in range(nx + 1):
            u = ix / float(nx)
            lx = (u * 2.0 - 1.0) * rx
            # Leaf taper at both tips
            taper = math.sin(u * math.pi) ** 0.55
            row_t, row_b = [], []
            for iy in range(ny + 1):
                v = iy / float(ny)
                ly = (v * 2.0 - 1.0) * ry * max(0.08, taper)
                # Gentle curved cradle upwards at sides and tips
                cup = ((v * 2.0 - 1.0) ** 2) * curl + ((u * 2.0 - 1.0) ** 2) * (curl * 0.7)
                wave = math.sin(u * math.pi * 3.0) * 0.006 * abs(v * 2.0 - 1.0)
                lz = z0 + cup + wave
                row_t.append(self.bm.verts.new((lx, ly, lz + thick * 0.5)))
                row_b.append(self.bm.verts.new((lx, ly, lz - thick * 0.5)))
            top_grid.append(row_t)
            bot_grid.append(row_b)
        for ix in range(nx):
            for iy in range(ny):
                u0, u1 = ix / nx, (ix + 1) / nx
                v0, v1 = iy / ny, (iy + 1) / ny
                ft = self.bm.faces.new((top_grid[ix][iy], top_grid[ix+1][iy], top_grid[ix+1][iy+1], top_grid[ix][iy+1]))
                ft.smooth = True
                ft.loops[0][self.uv].uv = map_uv(v0, u0, col, row)
                ft.loops[1][self.uv].uv = map_uv(v0, u1, col, row)
                ft.loops[2][self.uv].uv = map_uv(v1, u1, col, row)
                ft.loops[3][self.uv].uv = map_uv(v1, u0, col, row)
                fb = self.bm.faces.new((bot_grid[ix][iy], bot_grid[ix][iy+1], bot_grid[ix+1][iy+1], bot_grid[ix+1][iy]))
                fb.smooth = True
                for lp in fb.loops:
                    lp[self.uv].uv = map_uv(0.15, 0.5, col, row)
        # Stitch outer rim
        for ix in range(nx):
            for iy, flip in ((0, False), (ny, True)):
                a, b, c, d = top_grid[ix][iy], top_grid[ix+1][iy], bot_grid[ix+1][iy], bot_grid[ix][iy]
                f = self.bm.faces.new((a, b, c, d) if flip else (d, c, b, a))
                f.smooth = True
                for lp in f.loops: lp[self.uv].uv = map_uv(0.2, 0.5, col, row)
        for iy in range(ny):
            for ix, flip in ((0, True), (nx, False)):
                a, b, c, d = top_grid[ix][iy], top_grid[ix][iy+1], bot_grid[ix][iy+1], bot_grid[ix][iy]
                f = self.bm.faces.new((a, b, c, d) if flip else (d, c, b, a))
                f.smooth = True
                for lp in f.loops: lp[self.uv].uv = map_uv(0.2, 0.5, col, row)

    def add_skewer_stick(self, length=0.58, r_handle=0.011, r_tip=0.002, z_center=0.082, col=0, row=2):
        prof = [
            (0.0, -length * 0.50, 0.02),
            (r_handle, -length * 0.50, 0.04),
            (r_handle * 0.96, -length * 0.42, 0.12),
            (r_handle * 0.85,  length * 0.30, 0.78),
            (r_handle * 0.48,  length * 0.44, 0.92),
            (r_tip,            length * 0.50, 0.98),
            (0.0,              length * 0.50, 1.00),
        ]
        self.add_lathe(prof, col, row, center=(0, 0, z_center), rot=(0, math.pi * 0.5, 0), segs=10)

    def add_box_rounded(self, center, dims, col, row, rot=(0, 0, 0), segs=16, rings=8, power=4.0, wob_amp=0.0, smooth=True):
        rx, ry, rz = dims
        prof = []
        for k in range(rings + 1):
            th = -math.pi * 0.5 + math.pi * k / rings
            ct, st = math.cos(th), math.sin(th)
            r = (abs(ct) ** (2.0 / power)) if 0 < k < rings else 0.0
            z = math.copysign(abs(st) ** (2.0 / power), st)
            prof.append((r, z, k / rings))
        def wob(a, z, tv):
            ca, sa = abs(math.cos(a)), abs(math.sin(a))
            sq = 1.0 / ((ca ** power + sa ** power) ** (1.0 / power))
            return sq * (1.0 + wob_amp * math.sin(a * 3.0 + z * 4.0))
        self.add_lathe(prof, col, row, center=center, rot=rot, scale=(rx, ry, rz), segs=segs, wob_fn=wob, smooth=smooth)

    def add_wedge(self, center, radius, height, angle_deg, col_top, row_top, col_side, row_side,
                  col_crust=None, row_crust=None, rot_z=0.0, segs=12, crust_lip=False):
        """Triangular pie/cake slice wedge! Apex at (-radius*0.42, 0), curved back arc at +X."""
        mat = self._xf(center, (0, 0, rot_z))
        half_a = math.radians(angle_deg * 0.5)
        ox = -radius * 0.40
        v_bot_tip = self.bm.verts.new(mat @ Vector((ox, 0, 0)))
        v_top_tip = self.bm.verts.new(mat @ Vector((ox, 0, height)))
        arc_bot, arc_top = [], []
        for i in range(segs + 1):
            t = i / float(segs)
            a = -half_a + 2.0 * half_a * t
            px, py = ox + math.cos(a) * radius, math.sin(a) * radius
            arc_bot.append(self.bm.verts.new(mat @ Vector((px, py, 0))))
            arc_top.append(self.bm.verts.new(mat @ Vector((px, py, height))))
        # Top & bottom fans
        for i in range(segs):
            t0, t1 = i / segs, (i + 1) / segs
            ft = self.bm.faces.new((v_top_tip, arc_top[i], arc_top[i+1]))
            ft.smooth = False
            ft.loops[0][self.uv].uv = map_uv(0.5, 0.1, col_top, row_top)
            ft.loops[1][self.uv].uv = map_uv(t0, 0.9, col_top, row_top)
            ft.loops[2][self.uv].uv = map_uv(t1, 0.9, col_top, row_top)
            fb = self.bm.faces.new((v_bot_tip, arc_bot[i+1], arc_bot[i]))
            for lp in fb.loops: lp[self.uv].uv = map_uv(0.5, 0.1, col_side, row_side)
            # Back curved wall
            cc, cr = (col_crust, row_crust) if col_crust is not None else (col_side, row_side)
            fw = self.bm.faces.new((arc_bot[i], arc_bot[i+1], arc_top[i+1], arc_top[i]))
            fw.smooth = True
            fw.loops[0][self.uv].uv = map_uv(t0, 0.05, cc, cr)
            fw.loops[1][self.uv].uv = map_uv(t1, 0.05, cc, cr)
            fw.loops[2][self.uv].uv = map_uv(t1, 0.95, cc, cr)
            fw.loops[3][self.uv].uv = map_uv(t0, 0.95, cc, cr)
        # Left & right flat cut sides
        f_r = self.bm.faces.new((v_bot_tip, arc_bot[0], arc_top[0], v_top_tip))
        f_r.loops[0][self.uv].uv = map_uv(0.05, 0.05, col_side, row_side)
        f_r.loops[1][self.uv].uv = map_uv(0.95, 0.05, col_side, row_side)
        f_r.loops[2][self.uv].uv = map_uv(0.95, 0.95, col_side, row_side)
        f_r.loops[3][self.uv].uv = map_uv(0.05, 0.95, col_side, row_side)
        f_l = self.bm.faces.new((arc_bot[-1], v_bot_tip, v_top_tip, arc_top[-1]))
        f_l.loops[0][self.uv].uv = map_uv(0.05, 0.05, col_side, row_side)
        f_l.loops[1][self.uv].uv = map_uv(0.95, 0.05, col_side, row_side)
        f_l.loops[2][self.uv].uv = map_uv(0.95, 0.95, col_side, row_side)
        f_l.loops[3][self.uv].uv = map_uv(0.05, 0.95, col_side, row_side)
        if crust_lip:
            cc, cr = (col_crust, row_crust) if col_crust is not None else (col_top, row_top)
            for i in range(segs + 1):
                t = i / float(segs)
                a = -half_a + 2.0 * half_a * t
                px, py = ox + math.cos(a) * (radius * 1.01), math.sin(a) * (radius * 1.01)
                self.add_sphere(mat @ Vector((px, py, height + 0.011)), (0.017, 0.017, 0.016), cc, cr, segs=8, rings=5)

    def add_fish(self, center, rot, length, col_body, row_body, col_fin, row_fin):
        """Stylized whole grilled BotW Hyrule Bass (tapered fish body + forked tail + dorsal fin)."""
        mat = self._xf(center, rot)
        # Body loft along X (-length*0.5 tail -> +length*0.5 nose)
        stations = [
            (-0.46, 0.004, 0.014, 0.04),
            (-0.34, 0.014, 0.022, 0.16),
            (-0.18, 0.026, 0.046, 0.34),
            ( 0.02, 0.032, 0.056, 0.56),
            ( 0.22, 0.028, 0.048, 0.76),
            ( 0.38, 0.016, 0.028, 0.90),
            ( 0.48, 0.003, 0.006, 0.98),
        ]
        segs = 14
        rings = []
        for sx, wy, hz, tu in stations:
            rv = []
            for i in range(segs):
                a = i * math.tau / segs
                rv.append(self.bm.verts.new(mat @ Vector((sx * length, math.cos(a) * wy, math.sin(a) * hz))))
            rings.append((rv, tu))
        for ri in range(len(rings) - 1):
            rv0, tu0 = rings[ri]
            rv1, tu1 = rings[ri + 1]
            for i in range(segs):
                j = (i + 1) % segs
                f = self.bm.faces.new((rv0[i], rv0[j], rv1[j], rv1[i]))
                f.smooth = True
                # v=0 belly (-Z), v=1 dorsal back (+Z)
                v0 = 0.5 + 0.5 * math.sin(i * math.tau / segs)
                v1 = 0.5 + 0.5 * math.sin(j * math.tau / segs)
                f.loops[0][self.uv].uv = map_uv(tu0, v0, col_body, row_body)
                f.loops[1][self.uv].uv = map_uv(tu0, v1, col_body, row_body)
                f.loops[2][self.uv].uv = map_uv(tu1, v1, col_body, row_body)
                f.loops[3][self.uv].uv = map_uv(tu1, v0, col_body, row_body)
        # Cap nose & tail root
        c_tail = self.bm.verts.new(mat @ Vector((-0.47 * length, 0, 0)))
        c_nose = self.bm.verts.new(mat @ Vector(( 0.50 * length, 0, 0)))
        for i in range(segs):
            j = (i + 1) % segs
            f0 = self.bm.faces.new((c_tail, rings[0][0][j], rings[0][0][i]))
            for lp in f0.loops: lp[self.uv].uv = map_uv(0.05, 0.5, col_body, row_body)
            f1 = self.bm.faces.new((rings[-1][0][i], rings[-1][0][j], c_nose))
            for lp in f1.loops: lp[self.uv].uv = map_uv(0.95, 0.5, col_body, row_body)
        # Forked tail fin (thin 3D diamond prism)
        def add_fin_prism(pts_xz, half_y):
            n = len(pts_xz)
            vl = [self.bm.verts.new(mat @ Vector((x, -half_y, z))) for x, z in pts_xz]
            vr = [self.bm.verts.new(mat @ Vector((x,  half_y, z))) for x, z in pts_xz]
            fl = self.bm.faces.new(vl)
            fr = self.bm.faces.new(list(reversed(vr)))
            for f in (fl, fr):
                for lp in f.loops: lp[self.uv].uv = map_uv(0.5, 0.5, col_fin, row_fin)
            for i in range(n):
                j = (i + 1) % n
                fe = self.bm.faces.new((vl[i], vr[i], vr[j], vl[j]))
                for lp in fe.loops: lp[self.uv].uv = map_uv(0.5, 0.5, col_fin, row_fin)
        # Tail
        add_fin_prism([
            (-0.42 * length,  0.010),
            (-0.60 * length,  0.050),
            (-0.52 * length,  0.000),
            (-0.60 * length, -0.048),
            (-0.42 * length, -0.010),
        ], 0.004)
        # Dorsal fin
        add_fin_prism([
            (-0.14 * length, 0.040),
            (-0.08 * length, 0.074),
            ( 0.14 * length, 0.068),
            ( 0.18 * length, 0.044),
        ], 0.0035)

    def add_mushroom(self, center, rot, radius_xy, height, col, row, is_truffle=False, segs=18, stem_col=None, stem_row=None):
        rx, ry = radius_xy
        if is_truffle:
            prof = [
                (0.0, -height * 0.45, 0.04), (0.55, -height * 0.42, 0.18),
                (0.95, -height * 0.18, 0.36), (1.00, height * 0.10, 0.56),
                (0.82, height * 0.36, 0.76), (0.36, height * 0.52, 0.90), (0.0, height * 0.62, 1.00),
            ]
            wob = lambda a, z, tv: 1.0 + 0.07 * math.cos(a * 10.0)
        else:
            prof = [
                (0.0, -height * 0.10, 0.02), (0.48, -height * 0.20, 0.18),
                (0.88, -height * 0.22, 0.34), (1.00, 0.0, 0.48),
                (0.90, height * 0.35, 0.68), (0.60, height * 0.66, 0.84), (0.0, height * 0.82, 1.00),
            ]
            wob = lambda a, z, tv: 1.0 + 0.03 * math.sin(a * 3.0 + 0.5)
        self.add_lathe(prof, col, row, center=center, rot=rot, scale=(rx, ry, 1.0), segs=segs, wob_fn=wob)
        if stem_col is not None:
            mat = self._xf(center, rot)
            s_center = mat @ Vector((0, 0, -height * 0.45))
            s_prof = [
                (0.0, -height * 0.45, 0.05), (rx * 0.36, -height * 0.42, 0.15),
                (rx * 0.30, height * 0.05, 0.55), (rx * 0.28, height * 0.45, 0.92), (0.0, height * 0.48, 0.98),
            ]
            self.add_lathe(s_prof, stem_col, stem_row, center=s_center, rot=rot, segs=12)

    def add_herb_sprig(self, center, rot, scale, col, row):
        mat = self._xf(center, rot, (scale, scale, scale))
        for ang, tilt, r in [(0.0, 0.45, 0.022), (2.1, 0.55, 0.020), (4.2, 0.50, 0.019)]:
            p = mat @ Vector((math.cos(ang) * 0.018, math.sin(ang) * 0.018, 0.012))
            self.add_sphere(p, (r * scale, r * 0.65 * scale, r * 0.25 * scale), col, row,
                            rot=(tilt * math.sin(ang), tilt * math.cos(ang), ang), segs=8, rings=4)

    def add_onigiri(self, center, rot, size, col_rice, row_rice, col_nori=None, row_nori=None):
        """Plump triangular Japanese rice ball (rounded triangle cross-section)."""
        r, h, thick = size, size * 0.92, size * 0.52
        prof = []
        rings = 10
        for k in range(rings + 1):
            th = -math.pi * 0.5 + math.pi * k / rings
            prof.append((math.cos(th) if 0 < k < rings else 0.0, math.sin(th) * thick, k / rings))
        # Rounded triangle in XY: flat base at bottom, cute rounded peak pointing UP!
        def tri_wob(a, z, tv):
            return 1.0 - 0.19 * math.cos(3.0 * a - math.pi * 0.5)
        # Stand upright (rotate 90 deg X so triangle faces forward)
        mat_rot = (Euler(rot, 'XYZ').to_matrix() @ Euler((math.pi * 0.5, 0, 0), 'XYZ').to_matrix()).to_euler()
        self.add_lathe(prof, col_rice, row_rice, center=center, rot=mat_rot, scale=(r, h, 1.0), segs=24, wob_fn=tri_wob)

    def add_bone(self, center, rot, length, col, row):
        mat = self._xf(center, rot)
        prof = [
            (0.0, -length * 0.5, 0.05), (0.014, -length * 0.48, 0.10),
            (0.010, 0.0, 0.50), (0.014, length * 0.48, 0.90), (0.0, length * 0.5, 0.98),
        ]
        self.add_lathe(prof, col, row, center=center, rot=rot, segs=10)
        for sign in (-1, 1):
            p = mat @ Vector((sign * 0.013, 0, length * 0.48))
            self.add_sphere(p, (0.015, 0.014, 0.014), col, row, segs=10, rings=6)

    def add_rock(self, center, radii, col, row, seed=1):
        rng = np.random.default_rng(seed)
        rx, ry, rz = radii
        p1, p2, p3 = rng.uniform(0, 6.28, 3)
        def wob(a, z, tv):
            return 1.0 + 0.22 * math.sin(a * 3.0 + p1) + 0.15 * math.cos(a * 5.0 + z * 3.0 + p2)
        self.add_sphere(center, (rx, ry, rz), col, row,
                        rot=tuple(rng.uniform(0, 3.14, 3)), segs=7, rings=4, wob_fn=wob, smooth=False)

    def add_curved_tube(self, pts_r, col, row, segs=12, smooth=True):
        """Loft a smooth organic tube along [(Vector, radius, tv), ...]."""
        rings = []
        n = len(pts_r)
        for idx, (pt, r, tv) in enumerate(pts_r):
            p = Vector(pt)
            if idx == 0:
                tang = (Vector(pts_r[1][0]) - p).normalized()
            elif idx == n - 1:
                tang = (p - Vector(pts_r[-2][0])).normalized()
            else:
                tang = (Vector(pts_r[idx + 1][0]) - Vector(pts_r[idx - 1][0])).normalized()
            up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
            b1 = tang.cross(up).normalized()
            b2 = tang.cross(b1).normalized()
            if r <= 1e-6:
                rings.append(([self.bm.verts.new(p)], tv))
            else:
                rv = []
                for i in range(segs):
                    a = i * math.tau / segs
                    off = (b1 * math.cos(a) + b2 * math.sin(a)) * r
                    rv.append(self.bm.verts.new(p + off))
                rings.append((rv, tv))
        for ri in range(len(rings) - 1):
            rv0, tv0 = rings[ri]
            rv1, tv1 = rings[ri + 1]
            if len(rv0) == 1 and len(rv1) == 1:
                continue
            elif len(rv0) == 1:
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((rv0[0], rv1[j], rv1[i]))
                    f.smooth = smooth
                    for lp in f.loops: lp[self.uv].uv = map_uv(i / segs, tv0, col, row)
            elif len(rv1) == 1:
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((rv0[i], rv0[j], rv1[0]))
                    f.smooth = smooth
                    for lp in f.loops: lp[self.uv].uv = map_uv(i / segs, tv1, col, row)
            else:
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((rv0[i], rv0[j], rv1[j], rv1[i]))
                    f.smooth = smooth
                    f.loops[0][self.uv].uv = map_uv(i / segs, tv0, col, row)
                    f.loops[1][self.uv].uv = map_uv((i + 1) / segs, tv0, col, row)
                    f.loops[2][self.uv].uv = map_uv((i + 1) / segs, tv1, col, row)
                    f.loops[3][self.uv].uv = map_uv(i / segs, tv1, col, row)

    def add_banana(self, center, rot, length, col, row):
        mat = self._xf(center, rot)
        pts = []
        for k in range(9):
            t = k / 8.0
            x = (t - 0.5) * length
            z = -0.22 * length * ((t - 0.5) * 2.0) ** 2 + 0.06 * length
            r = 0.0 if k in (0, 8) else (0.14 * length * math.sin(t * math.pi) ** 0.65)
            pts.append((mat @ Vector((x, 0, z)), r, t))
        self.add_curved_tube(pts, col, row, segs=10)

    def add_shrimp(self, center, rot, scale, col, row):
        mat = self._xf(center, rot, (scale, scale, scale))
        pts = []
        for k in range(9):
            t = k / 8.0
            ang = -0.6 + t * 3.8
            rad = 0.036
            p = Vector((math.cos(ang) * rad, math.sin(ang) * rad, 0.0))
            r = 0.0 if k in (0, 8) else (0.017 * (1.0 - 0.55 * t) + 0.004)
            pts.append((mat @ p, r * scale, t))
        self.add_curved_tube(pts, col, row, segs=10)

    def add_crab(self, center, rot, scale, col, row):
        mat = self._xf(center, rot, (scale, scale, scale))
        # Plump domed crab carapace
        self.add_sphere(mat @ Vector((0, 0, 0.038)), (0.072 * scale, 0.058 * scale, 0.034 * scale), col, row, rot=rot, segs=16, rings=8)
        # 2 big front pincers curved forward
        for side in (-1, 1):
            p_base = mat @ Vector((side * 0.052, 0.052, 0.044))
            p_claw = mat @ Vector((side * 0.032, 0.098, 0.058))
            self.add_sphere(p_base, (0.022 * scale, 0.026 * scale, 0.018 * scale), col, row, segs=10, rings=6)
            self.add_sphere(p_claw, (0.026 * scale, 0.034 * scale, 0.022 * scale), col, row, rot=rot, segs=10, rings=6)
            # 3 legs per side
            for li in range(3):
                ly = 0.022 - li * 0.028
                pts = [
                    (mat @ Vector((side * 0.055, ly, 0.032)), 0.008 * scale, 0.1),
                    (mat @ Vector((side * 0.098, ly - 0.01, 0.042)), 0.006 * scale, 0.5),
                    (mat @ Vector((side * 0.118, ly - 0.02, 0.010)), 0.002 * scale, 0.95),
                ]
                self.add_curved_tube(pts, col, row, segs=6)

    def add_crab_claw(self, center, rot, scale, col, row):
        mat = self._xf(center, rot, (scale, scale, scale))
        pts = [
            (mat @ Vector((0.0, 0.0, -0.045)), 0.012 * scale, 0.1),
            (mat @ Vector((0.005, 0.0, 0.000)), 0.022 * scale, 0.45),
            (mat @ Vector((0.018, 0.0, 0.048)), 0.018 * scale, 0.78),
            (mat @ Vector((0.004, 0.0, 0.082)), 0.003 * scale, 0.98),
        ]
        self.add_curved_tube(pts, col, row, segs=10)
        # Small inner pincer thumb
        pts2 = [
            (mat @ Vector((-0.008, 0.0, 0.018)), 0.010 * scale, 0.2),
            (mat @ Vector((-0.024, 0.0, 0.052)), 0.004 * scale, 0.9),
        ]
        self.add_curved_tube(pts2, col, row, segs=8)

    def add_carrot(self, center, rot, scale, col_body, row_body, col_leaf, row_leaf):
        mat = self._xf(center, rot, (scale, scale, scale))
        prof = [
            (0.0, -0.055, 0.02), (0.007, -0.042, 0.18),
            (0.020, 0.005, 0.62), (0.024, 0.036, 0.88), (0.0, 0.044, 0.98),
        ]
        self.add_lathe(prof, col_body, row_body, center=center, rot=rot, scale=(scale, scale, scale), segs=12)
        self.add_herb_sprig(mat @ Vector((0, 0, 0.046)), rot, scale * 0.95, col_leaf, row_leaf)

    def add_crepe(self, center, rot_z, col_crepe, row_crepe, col_fill=None, row_fill=None):
        """Folded triangular golden crepe cone resting on plate."""
        # Thin folded wedge cone
        self.add_wedge(center, radius=0.22, height=0.042, angle_deg=54,
                       col_top=col_crepe, row_top=row_crepe,
                       col_side=col_fill if col_fill is not None else col_crepe,
                       row_side=row_fill if row_fill is not None else row_crepe,
                       col_crust=col_fill if col_fill is not None else col_crepe,
                       row_crust=row_fill if row_fill is not None else row_crepe,
                       rot_z=rot_z, segs=10)

    def add_skillet(self, r=0.20, h=0.044, col=0, row=2):
        prof = [
            (0.0, 0.0, 0.05), (r * 0.82, 0.0, 0.18), (r * 0.96, h * 0.25, 0.36),
            (r * 1.00, h * 0.95, 0.78), (r * 0.93, h * 1.00, 0.86),
            (r * 0.88, h * 0.36, 0.94), (0.0, h * 0.32, 0.99),
        ]
        self.add_lathe(prof, col, row, segs=26)
        # Cast-iron side handles
        for side in (-1, 1):
            self.add_box_rounded((side * r * 1.04, 0, h * 0.72), (0.030, 0.042, 0.012), col, row, power=3.5)

    def add_mug(self, r=0.115, h=0.195, col_mug=0, row_mug=2, col_liq=1, row_liq=2):
        prof = [
            (0.0, 0.0, 0.04), (r * 0.88, 0.0, 0.12), (r * 0.98, h * 0.28, 0.35),
            (r * 1.00, h * 0.78, 0.72), (r * 0.96, h * 0.98, 0.88),
            (r * 0.86, h * 1.00, 0.92), (r * 0.82, h * 0.72, 0.96), (0.0, h * 0.68, 0.99),
        ]
        self.add_lathe(prof, col_mug, row_mug, segs=22)
        self.add_torus_arc((r * 1.02, 0, h * 0.54), major_r=0.052, minor_r=0.015,
                           rot=(math.pi * 0.5, 0, 0), col=col_mug, row=row_mug, arc=math.pi * 1.25)
        self.add_sphere((0, 0, h * 0.84), (r * 0.85, r * 0.85, 0.012), col_liq, row_liq, segs=20, rings=6)

    def finalize_export_preview(self, out_dir, dish_name, alb_path, nrm_path, cam_pos=(0.04, -0.68, 0.56), target_z=0.06, lens=52.0):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene

        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces)

        mesh = bpy.data.meshes.new('Root__Mt_Body')
        self.bm.to_mesh(mesh)
        self.bm.free()

        obj = bpy.data.objects.new('Root__Mt_Body', mesh)
        scene.collection.objects.link(obj)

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

        obj_path = os.path.join(out_dir, f'{dish_name}.obj')
        bpy.ops.wm.obj_export(
            filepath=obj_path,
            export_triangulated_mesh=True,
            export_normals=True,
            export_uv=True,
            export_materials=False,
            forward_axis='NEGATIVE_Z',
            up_axis='Y',
        )

        # Crisp 256x256 studio preview (fast ~0.6s per dish!)
        cam_data = bpy.data.cameras.new('Camera')
        cam_obj = bpy.data.objects.new('Camera', cam_data)
        scene.collection.objects.link(cam_obj)
        scene.camera = cam_obj
        cam_obj.location = Vector(cam_pos)
        direction = Vector((0.0, 0.0, target_z)) - cam_obj.location
        cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        cam_data.lens = lens

        for name, loc, energy, color in [
            ('Key',  ( 0.6, -0.7, 0.9), 48.0, (1.0, 0.94, 0.84)),
            ('Fill', (-0.7, -0.4, 0.4), 18.0, (0.72, 0.86, 1.0)),
            ('Rim',  ( 0.0,  0.8, 0.6), 24.0, (1.0, 0.96, 0.88)),
        ]:
            ld = bpy.data.lights.new(name, type='POINT')
            ld.energy = energy
            ld.color = color
            lo = bpy.data.objects.new(name, ld)
            lo.location = Vector(loc)
            scene.collection.objects.link(lo)

        scene.render.engine = 'CYCLES'
        scene.cycles.device = 'CPU'
        scene.cycles.samples = 16
        scene.render.resolution_x = 256
        scene.render.resolution_y = 256
        scene.render.film_transparent = True
        prev_path = os.path.join(out_dir, f'{dish_name}_preview.png')
        scene.render.filepath = prev_path
        bpy.ops.render.render(write_still=True)

        print(f'[{dish_name}] {len(mesh.vertices)} verts, {len(mesh.polygons)} tris -> {obj_path}')
        return obj_path, prev_path
