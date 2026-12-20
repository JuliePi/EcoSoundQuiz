"""Logo für helle und dunkle Oberfläche aus assets/logo_rm.png erzeugen:  python tools/make_logos.py

Nur nötig, wenn sich assets/logo_rm.png ändert. Hell = Originalfarben, dunkel = DARK. Die vier Farbflächen des
Logos werden nach ihrer Größe zugeordnet (Vogel, äußerer, mittlerer, innerer Bogen).
"""
from pathlib import Path

import numpy as np
from PIL import Image

ASSETS = Path(__file__).resolve().parent.parent / "assets"
DARK = ["#FFFFFF", "#BFE8CB", "#6FCB86", "#A5DC62"]     # weißer Vogel, Bögen heller als im Original, gleiches Limettengrün
SIZE, MARGIN = 512, 0.02


def main():
    source = Image.open(ASSETS / "logo_rm.png").convert("RGBA")
    left, top, right, bottom = source.getchannel("A").getbbox()
    side = round(max(right - left, bottom - top) * (1 + 2 * MARGIN))      # quadratisch, ohne den leeren Rand
    x, y = (left + right - side) // 2, (top + bottom - side) // 2
    pixels = np.array(source.crop((x, y, x + side, y + side)))

    rgb, alpha = pixels[..., :3].astype(int), pixels[..., 3]
    colors, counts = np.unique(rgb[alpha == 255], axis=0, return_counts=True)
    colors = colors[np.argsort(-counts)][:len(DARK)]
    nearest = np.stack([((rgb - c) ** 2).sum(axis=2) for c in colors]).argmin(axis=0)

    (ASSETS / "images" / "logo").mkdir(exist_ok=True)
    dark = [[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in DARK]
    for name, palette in (("light", colors), ("dark", dark)):
        out = np.dstack([np.array(palette, dtype=np.uint8)[nearest], alpha])
        Image.fromarray(out, "RGBA").resize((SIZE, SIZE), Image.LANCZOS).save(
            ASSETS / "images" / "logo" / f"logo_{name}.png", optimize=True)
        print(name, ["#%02X%02X%02X" % tuple(int(v) for v in c) for c in palette])


if __name__ == "__main__":
    main()
