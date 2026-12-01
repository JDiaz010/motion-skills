"""Compose the Archive 002 cover from the Blender plate: night sky, stars, moon glows, chrome and title.
    python cover/compose.py   (after cover.py at RES=1080x1920)
    -> cover/archive002_cover_1080x1920.png  (9:16, TikTok / Shorts cover)
       cover/archive002_cover_1080x1440.png  (3:4 centre crop: how profile grids show it)
Branding follows docs/SERIES_BIBLE.md: night palette, gold #e3a947, cream #f3e7cc, Cinzel + Montserrat, safe areas.
"""
import os, json, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.join(HERE, "..")
R = os.path.join(HERE, "render")
W, H = 1080, 1920
SAFE = dict(top=210, bottom=1480, left=60, right=910)          # TikTok ∩ Shorts (SERIES_BIBLE)
hexrgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
NIGHT0, NIGHT1, NIGHT2, HORIZON = (hexrgb(h) for h in ("#04070f", "#0a1428", "#13274a", "#24406b"))
GOLD, CREAM = "#e3a947", "#f3e7cc"


def font(name, size):
    ttf = os.path.join(R, "fonts", name + ".ttf")
    if not os.path.exists(ttf):
        os.makedirs(os.path.dirname(ttf), exist_ok=True)
        f = TTFont(os.path.join(EP, "public", "fonts", name + ".woff2")); f.flavor = None; f.save(ttf)
    return ImageFont.truetype(ttf, size)


def sky(img, raw, mist, pts):
    h, w = mist.shape
    lum = raw @ np.array([0.2126, 0.7152, 0.0722], np.float32)     # mask from the raw render (bloom would leak into it)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    disc = np.zeros((h, w), bool)
    for k in ("SkyMoon_I", "SkyMoon_II"):
        disc |= np.hypot(xx - pts[k][0] * w, yy - pts[k][1] * h) < pts[k][2] * w * 1.12
    # sky = unlit world (mist 0, black); the moons' unlit facets also take the sky, so they read as gibbous moons
    skym = (((mist < 0.004) & (lum < 0.03)) | (disc & (lum < 0.07))).astype(np.float32)
    skym = np.asarray(Image.fromarray((skym * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255
    # horizon line = lowest sky row in the middle of the frame
    rows = np.linspace(0, 1, h)[:, None, None]
    stops = [(0.0, NIGHT0), (0.25, NIGHT1), (0.42, NIGHT2), (0.56, HORIZON), (1.0, HORIZON)]
    xs = [a for a, _ in stops]
    grad = np.stack([np.interp(rows[:, 0, 0], xs, [c[i] for _, c in stops]) for i in range(3)], -1)[:, None, :].astype(np.float32)
    grad = np.broadcast_to(grad, img.shape).copy()
    # stars: small, sparse, a few brighter four-point ones; none near the moons or the title
    rnd = random.Random(7)
    star = np.zeros((h, w), np.float32)
    for _ in range(260):
        x, y = rnd.uniform(0, w), rnd.uniform(0.02, 0.58) * h
        if any(np.hypot(x - p[0] * w, y - p[1] * h) < p[2] * w * 2.0 for p in (pts["SkyMoon_I"], pts["SkyMoon_II"])):
            continue
        b = rnd.random() ** 2.2 * 0.9 + 0.12
        star[int(y), int(x)] = max(star[int(y), int(x)], b)
        if b > 0.75:
            for d in (1, 2):
                for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                    yy, xx = int(y) + dy, int(x) + dx
                    if 0 <= yy < h and 0 <= xx < w:
                        star[yy, xx] = max(star[yy, xx], b * (0.55 if d == 1 else 0.22))
    star = np.asarray(Image.fromarray((star * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255 * 1.6
    grad = 1 - (1 - grad) * (1 - np.clip(star[..., None] * hexrgb(CREAM), 0, 1))
    # moon glows: soft, colour-matched, screen-blended under the moon discs
    glow = np.zeros_like(img)
    for k, col, s in (("SkyMoon_I", "#efe6cf", 0.95), ("SkyMoon_II", "#a9bfdc", 0.8)):
        cx, cy, r = pts[k][0] * w, pts[k][1] * h, pts[k][2] * w
        d = np.hypot(xx - cx, yy - cy) / r
        g = np.exp(-np.clip(d - 1, 0, None) ** 2 / 0.35) * 0.45 + np.exp(-np.clip(d - 1, 0, None) / 1.6) * 0.3
        glow += (g * s)[..., None] * hexrgb(col)
    grad = 1 - (1 - grad) * (1 - np.clip(glow, 0, 1))
    out = 1 - (1 - grad) * (1 - img)                           # screen: moons (bright) stay, black sky takes the gradient
    return img * (1 - skym) + out * skym, glow, disc


def main():
    img = np.asarray(Image.open(os.path.join(R, "public", "blender", "cover", "f_0000.png")).convert("RGB"), np.float32) / 255
    mist = np.asarray(Image.open(os.path.join(R, "blender", "frames", "cover", "mist", "f_0000.png")).convert("L"), np.float32) / 255
    pts = json.load(open(os.path.join(R, "points.json")))
    raw = np.asarray(Image.open(os.path.join(R, "blender", "frames", "cover", "beauty", "f_0000.png")).convert("RGB"), np.float32) / 255
    img, glow, disc = sky(img, raw, mist, pts)
    # far ridges (beyond the 40 m mist range): night-blue atmospheric silhouettes against the lighter horizon
    lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    far = ((mist >= 0.985) & (lum < 0.2) & ~disc).astype(np.float32)
    far = np.asarray(Image.fromarray((far * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)), np.float32)[..., None] / 255
    img = img * (1 - far * 0.62) + (NIGHT2 * 0.85 + img * 0.6) * far * 0.62
    img = 1 - (1 - img) * (1 - np.clip(glow * 0.3 * far, 0, 1))      # moonlight spills over the ridge tops
    # vignette + grain (as in the film chrome)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = np.clip(1 - 0.55 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.48) / (H * 0.62)) ** 2), 0, 1)[..., None]
    img = img * (0.55 + 0.45 * v)
    # top darkening for the title
    top = np.clip(1 - yy / (H * 0.32), 0, 1)[..., None] ** 1.6
    img = img * (1 - 0.45 * top)
    gp = os.path.join(EP, "public", "grain.png")
    if os.path.exists(gp):
        g = np.asarray(Image.open(gp).convert("L").resize((W, H)), np.float32)[..., None] / 255
        img = np.clip(img + (g - g.mean()) * 0.05, 0, 1)
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert("RGBA")

    # ---- type (inside the safe area, centred on the safe column so it also survives the right-hand rail) ----
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx = (SAFE["left"] + SAFE["right"]) / 2 + 25                # a touch right of the safe centre: balanced on the grid too

    def spaced(text, f, tracking):
        ws = [d.textlength(ch, font=f) for ch in text]
        return sum(ws) + tracking * (len(text) - 1), ws

    def draw_spaced(y, text, f, fill, tracking, shadow=True):
        total, ws = spaced(text, f, tracking)
        x = cx - total / 2
        for ch, wch in zip(text, ws):
            if shadow:
                d.text((x, y + 3), ch, font=f, fill=(0, 0, 0, 150))
            d.text((x, y), ch, font=f, fill=fill)
            x += wch + tracking
        return total

    y = 260
    draw_spaced(y, "THE UNKNOWN ARCHIVE · ARCHIVE 002", font("mont-600", 29), GOLD, 4.5)
    # rule
    d.line([(cx - 60, y + 58), (cx + 60, y + 58)], fill=GOLD, width=2)
    d.polygon([(cx, y + 50), (cx + 8, y + 58), (cx, y + 66), (cx - 8, y + 58)], fill=GOLD)
    title = ("THE SECOND", "MOON")
    maxw = 2 * (SAFE["right"] - cx) - 10
    size = 104
    while spaced(title[0], font("cinzel-900", size), 6)[0] > maxw:
        size -= 2
    f1 = font("cinzel-900", size)
    y1 = y + 84
    draw_spaced(y1, title[0], f1, CREAM, 6)
    f2 = font("cinzel-900", int(size * 1.36))
    draw_spaced(y1 + size * 1.04, title[1], f2, GOLD, 14)
    hook_y = y1 + size * 1.04 + size * 1.36 * 1.08
    draw_spaced(hook_y, "What if Earth had two moons?", font("garamond-500i", 46), CREAM, 0.5)
    # soft shadow under the type
    sh = lay.split()[3].filter(ImageFilter.GaussianBlur(14))
    shadow = Image.new("RGBA", (W, H), (2, 4, 10, 0)); shadow.putalpha(sh.point(lambda a: int(a * 0.55)))
    im = Image.alpha_composite(im, shadow)
    im = Image.alpha_composite(im, lay)
    # gold hairline frame (film chrome)
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(fr).rounded_rectangle([22, 22, W - 23, H - 23], radius=26, outline=(227, 169, 71, 95), width=2)
    im = Image.alpha_composite(im, fr).convert("RGB")

    out = os.path.join(HERE, "archive002_cover_1080x1920.png")
    im.save(out, optimize=True)
    im.crop((0, 240, W, 1680)).save(os.path.join(HERE, "archive002_cover_1080x1440.png"), optimize=True)
    print("COVER", out, "title size", size, "hook y", int(hook_y))


if __name__ == "__main__":
    main()
