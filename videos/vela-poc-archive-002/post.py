"""Atmosphere pass: depth haze (from the mist render) + bloom, beauty -> overlay/public/frames.

    python post.py [f0 f1]
(Blender's GPU compositor isn't available headless here, so haze/bloom are done in numpy/PIL.)
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, MIST = os.path.join(HERE, "frames", "beauty"), os.path.join(HERE, "frames", "mist")
OUT = os.path.join(HERE, "overlay", "public", "frames")
os.makedirs(OUT, exist_ok=True)
HAZE_NEAR = np.array([0x24, 0x40, 0x6b], np.float32) / 255     # archive "horizon"
HAZE_FAR = np.array([0x13, 0x27, 0x4a], np.float32) / 255      # archive "night2"


def process(i):
    b = os.path.join(SRC, f"f_{i:04d}.png")
    if not os.path.exists(b):
        return False
    img = np.asarray(Image.open(b).convert("RGB"), np.float32) / 255
    mp = os.path.join(MIST, f"f_{i:04d}.png")
    if os.path.exists(mp):
        m = np.asarray(Image.open(mp).convert("L"), np.float32) / 255
        ground = (m < 0.985).astype(np.float32)                   # sky already carries its own gradient
        h = (np.clip(m, 0, 1) ** 1.35 * 0.62 * ground)[..., None]
        rows = np.linspace(0, 1, img.shape[0])[:, None, None]
        col = HAZE_FAR * (1 - rows) + HAZE_NEAR * rows
        img = img * (1 - h) + col * h
    # bloom: bright, saturated emitters only
    lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    mask = np.clip((lum - 0.62) / 0.3, 0, 1)[..., None]
    bright = Image.fromarray((np.clip(img * mask, 0, 1) * 255).astype(np.uint8))
    g1 = np.asarray(bright.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    g2 = np.asarray(bright.filter(ImageFilter.GaussianBlur(16)), np.float32) / 255
    img = 1 - (1 - img) * (1 - np.clip(g1 * 0.45 + g2 * 0.55, 0, 1))      # screen blend
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, f"f_{i:04d}.png"))
    return True


if __name__ == "__main__":
    f0, f1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 351)
    n = sum(process(i) for i in range(f0, f1 + 1))
    print("post-processed", n, "frames")
