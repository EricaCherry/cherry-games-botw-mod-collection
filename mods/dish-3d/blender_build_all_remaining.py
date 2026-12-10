"""Run all 96 remaining BotW 3D dish builders (Part 1 + Part 2) and generate 2 preview contact sheets."""
import os
import sys

SCRIPT_DIR = r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\mods-src\dish-3d-demo'
sys.path.insert(0, SCRIPT_DIR)
sys.path.append(r'C:\Users\etert\.gemini\antigravity\scratch\savage-wind\tools-mod\venv\Lib\site-packages')

from PIL import Image, ImageDraw
from build_dishes_part1 import PART1_BUILDERS
from build_dishes_part2 import PART2_BUILDERS

OUT_DIR = os.path.join(SCRIPT_DIR, 'blender_out')
os.makedirs(OUT_DIR, exist_ok=True)


def run_and_sheet(builders, sheet_name):
    for dish_id, label, fn in builders:
        fn(OUT_DIR)
    cols = 10
    rows = (len(builders) + cols - 1) // cols
    cw, ch = 152, 174
    sheet = Image.new('RGB', (cols * cw, rows * ch), (26, 28, 34))
    draw = ImageDraw.Draw(sheet)
    for idx, (dish_id, label, _) in enumerate(builders):
        r, c = divmod(idx, cols)
        x0, y0 = c * cw, r * ch
        p = os.path.join(OUT_DIR, f'{dish_id}_preview.png')
        im = Image.open(p).convert('RGBA').resize((136, 136), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0 + 8, y0 + 4), im)
        draw.text((x0 + 6, y0 + 142), dish_id.replace('Item_Cook_', ''), fill=(180, 210, 255))
        draw.text((x0 + 6, y0 + 156), label[:21], fill=(240, 240, 240))
    out_p = os.path.join(OUT_DIR, sheet_name)
    sheet.save(out_p)
    print(f'Saved preview sheet ({len(builders)} dishes): {out_p}')


run_and_sheet(PART1_BUILDERS, 'remaining_preview_A.png')
run_and_sheet(PART2_BUILDERS, 'remaining_preview_B.png')
print(f'ALL {len(PART1_BUILDERS) + len(PART2_BUILDERS)} REMAINING DISHES BUILT & RENDERED!')
