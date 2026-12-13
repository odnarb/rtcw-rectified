"""Build the Sigil briefing dossier cards (2026-12-01).

Input:  dossier-candidates/<map>_print.png  (generated recon prints, cropped to the print)
Output: source/gfx/briefing/dossier_<map>.png  (1024x1024 grey+alpha, a power of two so the
        renderer does not resample it; the UI tints it warm at draw time: print with transparent
        surroundings, a slight alternating tilt and a baked soft drop shadow)

The briefing UI (ui_main.c, ownerdraw 993) draws gfx/briefing/dossier_<mapname> when present.
"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "dossier-candidates")
OUT = os.path.join(HERE, "source", "gfx", "briefing")
S = 1024

def print_alpha(im):
    """Opaque print, transparent background showing through the deckled edge (border-connected dark pixels)."""
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    dark = a.mean(axis=2) < 165
    # Background only shows through the deckled edge, so keep the fill inside a thin band at the crop
    # edge; otherwise it can leak through a gap in the white border into dark parts of the photo.
    h, w = dark.shape
    band = max(6, int(0.035 * max(h, w)))
    yy, xx = np.mgrid[0:h, 0:w]
    near_edge = (yy < band) | (yy >= h - band) | (xx < band) | (xx >= w - band)
    dark &= near_edge
    bg = np.zeros_like(dark)
    bg[0, :], bg[-1, :], bg[:, 0], bg[:, -1] = dark[0, :], dark[-1, :], dark[:, 0], dark[:, -1]
    for _ in range(200):
        grown = bg.copy()
        grown[1:, :] |= bg[:-1, :]; grown[:-1, :] |= bg[1:, :]
        grown[:, 1:] |= bg[:, :-1]; grown[:, :-1] |= bg[:, 1:]
        grown &= dark
        if (grown == bg).all():
            break
        bg = grown
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    return Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(0.8))

os.makedirs(OUT, exist_ok=True)
names = sorted(os.path.basename(f)[:-len("_print.png")] for f in glob.glob(os.path.join(SRC, "*_print.png")))
for i, m in enumerate(names):
    im = Image.open(os.path.join(SRC, m + "_print.png")).convert("RGB")
    rgba = im.convert("RGBA")
    rgba.putalpha(print_alpha(im))
    scale = 0.84 * S / max(rgba.size)
    rgba = rgba.resize((round(rgba.size[0] * scale), round(rgba.size[1] * scale)), Image.LANCZOS)
    angle = (1.4 if i % 2 == 0 else -1.1) * (0.6 + 0.4 * ((i * 37) % 10) / 9)
    rgba = rgba.rotate(angle, resample=Image.BICUBIC, expand=True)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ox, oy = (S - rgba.size[0]) // 2, (S - rgba.size[1]) // 2
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh_alpha = Image.new("L", (S, S), 0)
    sh_alpha.paste(rgba.getchannel("A"), (ox + 10, oy + 18))
    sh_alpha = sh_alpha.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.6))
    shadow.putalpha(sh_alpha)
    canvas = Image.alpha_composite(canvas, shadow)
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    layer.paste(rgba, (ox, oy), rgba)
    canvas = Image.alpha_composite(canvas, layer)
    canvas.convert("LA").save(os.path.join(OUT, "dossier_%s.png" % m), optimize=True)
    print(m, "%.1f deg" % angle, os.path.getsize(os.path.join(OUT, "dossier_%s.png" % m)) // 1024, "KB")
