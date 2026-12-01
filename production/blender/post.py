"""Episode plates: depth haze + gentle bloom (Blender's compositor is unavailable headless).
    python production/blender/post.py <episode_dir> <shot|all>
        reads  <episode>/blender/frames/<shot>/{beauty,mist}/f_####.png
        writes <episode>/public/blender/<shot>/f_####.png
    Space shots (no ground haze) are listed in <episode>/blender/space_shots.txt (one name per line)."""
import os, sys, glob
import numpy as np
from PIL import Image, ImageFilter
HERE = None   # <episode>/blender, set in __main__
HAZE_NEAR = np.array([0x24, 0x40, 0x6b], np.float32) / 255
HAZE_FAR = np.array([0x13, 0x27, 0x4a], np.float32) / 255
SPACE = ()


def process(shot, i):
    src = os.path.join(HERE, "frames", shot, "beauty", f"f_{i:04d}.png")
    mp = os.path.join(HERE, "frames", shot, "mist", f"f_{i:04d}.png")
    out = os.path.join(HERE, "..", "public", "blender", shot)
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, f"f_{i:04d}.png")
    srcs = [src] + ([mp] if os.path.exists(mp) else [])
    if os.environ.get("POST_FORCE") != "1" and os.path.exists(dst) and os.path.getmtime(dst) >= max(map(os.path.getmtime, srcs)):
        return                                                         # up to date: resumable post
    img = np.asarray(Image.open(src).convert("RGB"), np.float32) / 255
    if os.path.exists(mp) and shot not in SPACE:
        m = np.asarray(Image.open(mp).convert("L"), np.float32) / 255
        ground = (m < 0.985).astype(np.float32)
        h = (np.clip(m, 0, 1) ** 1.45 * 0.6 * ground)[..., None]        # atmospheric perspective (near subjects keep contrast)
        rows = np.linspace(0, 1, img.shape[0])[:, None, None]
        img = img * (1 - h) + (HAZE_FAR * (1 - rows) + HAZE_NEAR * rows) * h
    lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    mask = np.clip((lum - 0.74) / 0.22, 0, 1)[..., None]               # only true highlights bloom
    bright = Image.fromarray((np.clip(img * mask, 0, 1) * 255).astype(np.uint8))
    r = max(2, img.shape[1] // 110)
    g1 = np.asarray(bright.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    g2 = np.asarray(bright.filter(ImageFilter.GaussianBlur(r * 3)), np.float32) / 255
    img = 1 - (1 - img) * (1 - np.clip(g1 * 0.28 + g2 * 0.32, 0, 1))
    tmp = dst + ".tmp.png"
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(tmp)
    os.replace(tmp, dst)                                               # atomic: never a half-written plate


if __name__ == "__main__":
    HERE = os.path.join(os.path.abspath(sys.argv[1]), "blender")
    sp = os.path.join(HERE, "space_shots.txt")
    SPACE = tuple(l.strip() for l in open(sp) if l.strip()) if os.path.exists(sp) else ()
    shots = sorted(os.listdir(os.path.join(HERE, "frames"))) if sys.argv[2] == "all" else sys.argv[2].split(",")
    for s in shots:
        n = len(glob.glob(os.path.join(HERE, "frames", s, "beauty", "f_*.png")))
        for i in range(n):
            process(s, i)
        print("post", s, n)
