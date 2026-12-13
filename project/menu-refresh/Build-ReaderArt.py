"""Sigil reader art (2026-12-01): clean paper behind the retail notebook / book content.

Output (menu pack source):
  source/gfx/sigil/reader/spread.png   1024x512 RGBA. Two cream pages with a centre gutter, page-stack edges
                                        and a baked soft shadow. The spread itself is SPREAD_W x SPREAD_H px,
                                        centred, so a 600x420 design spread maps to a 955.3x477.9 item rect.
  source/gfx/sigil/reader/shadow.png   256x256 grey+alpha soft shadow; the shadowed rectangle is the central
                                        SHADOW_INNER fraction (used behind clipboard documents).
Retail document art (maps, portraits, letters, clipboards) is kept: it is the content.
"""
import os
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "source", "gfx", "sigil", "reader")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1944)

W, H = 1024, 512
SPREAD_H = 450
SPREAD_W = round(SPREAD_H * 600 / 420)          # 643
x0, y0 = (W - SPREAD_W) // 2, (H - SPREAD_H) // 2

# --- paper colour field
yy, xx = np.mgrid[0:SPREAD_H, 0:SPREAD_W].astype(np.float32)
base = np.array([232, 223, 203], np.float32)        # warm cream, matches the dossier tint
grain = rng.normal(0, 1, (SPREAD_H, SPREAD_W)).astype(np.float32)
grain = np.asarray(Image.fromarray(((grain * 18) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) - 128
fibre = rng.normal(0, 1, (SPREAD_H // 6, SPREAD_W // 2)).astype(np.float32)
fibre = np.asarray(Image.fromarray(((fibre * 30) + 128).clip(0, 255).astype(np.uint8)).resize((SPREAD_W, SPREAD_H), Image.BICUBIC), np.float32) - 128
cx = SPREAD_W / 2
u = np.abs(xx - cx) / cx                              # 0 at gutter, 1 at outer edge
v = np.abs(yy - SPREAD_H / 2) / (SPREAD_H / 2)
shade = 1.0
shade = shade - 0.20 * np.exp(-((xx - cx) / 10.0) ** 2)            # gutter crease
shade = shade - 0.07 * np.exp(-((xx - cx) / 46.0) ** 2)            # gutter curve
shade = shade - 0.06 * np.clip((u - 0.80) / 0.20, 0, 1) ** 2        # outer edge falloff
shade = shade - 0.05 * np.clip((v - 0.78) / 0.22, 0, 1) ** 2
shade = shade + 0.025 * (1 - u)                                      # page bulge highlight
rgb = base[None, None, :] * shade[..., None] + (grain * 0.35 + fibre * 0.06)[..., None]
# page-stack lines along the outer edges
for k in range(1, 5):
    for side in (k, SPREAD_W - 1 - k):
        rgb[:, side, :] *= 0.86 + 0.03 * k
rgb = rgb.clip(0, 255)

spread = np.zeros((H, W, 4), np.float32)
spread[y0:y0 + SPREAD_H, x0:x0 + SPREAD_W, :3] = rgb
spread[y0:y0 + SPREAD_H, x0:x0 + SPREAD_W, 3] = 255

# --- soft shadow under the spread
sh = Image.new("L", (W, H), 0)
sh.paste(255, (x0 + 6, y0 + 12, x0 + SPREAD_W + 6, y0 + SPREAD_H + 12))
sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(11)), np.float32) * 0.62
alpha = spread[..., 3]
out = np.zeros_like(spread)
a_s = sh / 255.0
a_p = alpha / 255.0
a_o = a_p + a_s * (1 - a_p)
out[..., :3] = np.where(a_o[..., None] > 0, (spread[..., :3] * a_p[..., None]) / np.maximum(a_o, 1e-6)[..., None], 0)
out[..., 3] = a_o * 255
Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "spread.png"), optimize=True)

# --- generic soft shadow
S = 256
SHADOW_INNER = 0.72
m = int(S * (1 - SHADOW_INNER) / 2)
g = Image.new("L", (S, S), 0)
g.paste(255, (m, m + 6, S - m, S - m + 6))
g = g.filter(ImageFilter.GaussianBlur(13)).point(lambda p: int(p * 0.7))
Image.merge("LA", (Image.new("L", (S, S), 0), g)).save(os.path.join(OUT, "shadow.png"), optimize=True)
print("spread", SPREAD_W, SPREAD_H, "item scale", W / SPREAD_W * 600 / 600, "shadow inner", SHADOW_INNER)
