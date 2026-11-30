"""The UnKnown Archives: seal logo + three profile-picture options.

    python make_logo.py <plates_dir> <out_dir>
"""
import os, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
PL, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

SS = 4  # supersample
N = 1080
S = N * SS
C = S / 2

GOLD = (227, 169, 71)
GOLD_LT = (250, 220, 150)
GOLD_DK = (150, 100, 36)
CYAN = (79, 227, 214)
CYAN_LT = (190, 255, 248)
CYAN_DK = (24, 140, 140)
CREAM = (243, 231, 204)
INK = (14, 10, 24)
NIGHT = (24, 18, 40)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size))


def radial_bg(size, inner, outer, r_frac=0.75):
    w = size
    small = Image.new("RGB", (256, 256))
    px = small.load()
    for j in range(256):
        for i in range(256):
            d = min(1, math.hypot(i - 128, j - 128) / (128 * r_frac))
            px[i, j] = tuple(int(inner[k] + (outer[k] - inner[k]) * d ** 1.3) for k in range(3))
    return small.resize((w, w), Image.BICUBIC).convert("RGBA")


def circle_mask(size, r, cx=None, cy=None):
    cx = size / 2 if cx is None else cx
    cy = size / 2 if cy is None else cy
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    return m


def ring(d, r, w, fill):
    d.ellipse((C - r, C - r, C + r, C + r), outline=fill, width=int(w))


def octagon(cx, cy, r, rot=math.pi / 8):
    return [(cx + r * math.cos(rot + k * math.pi / 4), cy + r * math.sin(rot + k * math.pi / 4)) for k in range(8)]


def arc_text(img, text, f, radius, center_deg, fill, top=True, track=0.0):
    """Draw text along a circle. top=True reads clockwise over the top; False reads along the bottom."""
    d0 = ImageDraw.Draw(img)
    widths = [d0.textlength(ch, font=f) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    ang_total = total / radius
    a = math.radians(center_deg) - (ang_total / 2 if top else -ang_total / 2)
    asc, desc = f.getmetrics()
    for ch, w in zip(text, widths):
        step = (w + track) / radius
        mid = a + (w / 2) / radius * (1 if top else -1)
        tile = Image.new("RGBA", (int(w * 2 + 20), int((asc + desc) * 1.6)), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        td.text((tile.width / 2, tile.height / 2), ch, font=f, fill=fill, anchor="mm")
        if top:
            rot = -math.degrees(mid) - 90
        else:
            rot = -math.degrees(mid) + 90
        t = tile.rotate(rot, resample=Image.BICUBIC, expand=True)
        x = C + radius * math.cos(mid)
        y = C + radius * math.sin(mid)
        img.alpha_composite(t, (int(x - t.width / 2), int(y - t.height / 2)))
        a += step if top else -step


def shard(img, cx, cy, h, keyhole=True, glow=True):
    """The Index: a faceted cyan octahedron with a brass orbit ring and a keyhole cut through it."""
    w = h * 0.62
    top, bot = (cx, cy - h * 0.55), (cx, cy + h * 0.68)
    left, right = (cx - w / 2, cy - h * 0.02), (cx + w / 2, cy - h * 0.02)
    midf = (cx + w * 0.08, cy + h * 0.02)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if glow:
        g = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).polygon([top, right, bot, left], fill=CYAN + (230,))
        g = g.filter(ImageFilter.GaussianBlur(h * 0.16))
        img.alpha_composite(g)
        img.alpha_composite(g)
    # ring back half
    rw, rh = w * 1.25, h * 0.2
    ry = cy + h * 0.06
    bbox = (cx - rw, ry - rh, cx + rw, ry + rh)
    lw = max(2, int(h * 0.045))
    d.arc(bbox, 180, 360, fill=GOLD_DK, width=lw)
    # facets
    d.polygon([top, left, midf], fill=CYAN_LT)
    d.polygon([top, midf, right], fill=CYAN)
    d.polygon([left, bot, midf], fill=CYAN)
    d.polygon([midf, bot, right], fill=CYAN_DK)
    ol = (26, 20, 36)
    d.line([top, right, bot, left, top], fill=ol, width=lw, joint="curve")
    d.line([top, midf, bot], fill=ol + (150,), width=max(1, lw // 2))
    d.line([left, midf, right], fill=ol + (150,), width=max(1, lw // 2))
    if keyhole:
        kr = h * 0.085
        kx, ky = cx + w * 0.02, cy - h * 0.06
        d.ellipse((kx - kr, ky - kr, kx + kr, ky + kr), fill=INK)
        d.polygon([(kx - kr * 0.55, ky + kr * 0.4), (kx + kr * 0.55, ky + kr * 0.4),
                   (kx + kr * 0.95, ky + kr * 3.0), (kx - kr * 0.95, ky + kr * 3.0)], fill=INK)
    # ring front half
    d.arc(bbox, 0, 180, fill=GOLD, width=lw)
    img.alpha_composite(lay)


def diamond(d, cx, cy, r, fill):
    d.polygon([(cx, cy - r * 1.35), (cx + r, cy), (cx, cy + r * 1.35), (cx - r, cy)], fill=fill)


def seal(img, R, inner_fill=True, show_center=True, bottom_text="EVERY STORY HAS A FILE"):
    """Draw the full seal centered on a square image of size S. R = outer radius."""
    d = ImageDraw.Draw(img)
    band = R * 0.2
    # band background
    band_img = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(band_img)
    bd.ellipse((C - R, C - R, C + R, C + R), fill=(18, 13, 30, 255))
    bd.ellipse((C - R + band, C - R + band, C + R - band, C + R - band), fill=(0, 0, 0, 0))
    img.alpha_composite(band_img)
    if inner_fill:
        bg = radial_bg(int(2 * (R - band)), (44, 34, 74), (16, 12, 28))
        img.paste(bg, (int(C - R + band), int(C - R + band)), circle_mask(bg.width, bg.width / 2 - 1))
    # rings
    ring(d, R, R * 0.028, GOLD)
    ring(d, R - R * 0.05, R * 0.008, GOLD_DK)
    ring(d, R - band, R * 0.022, GOLD)
    ring(d, R - band - R * 0.04, R * 0.007, GOLD_DK)
    # text on the band
    ft = font("cinzel-900.ttf", band * 0.5)
    rt = R - band / 2 - band * 0.18
    arc_text(img, "THE UNKNOWN ARCHIVES", ft, rt, -90, GOLD_LT, top=True, track=band * 0.07)
    fb = font("mont-600.ttf", band * 0.27)
    arc_text(img, bottom_text, fb, R - band / 2 + band * 0.1, 90, CYAN, top=False, track=band * 0.12)
    # side diamonds between the two texts
    for deg in (180 - 34, 34):
        a = math.radians(deg)
        x, y = C + (R - band / 2) * math.cos(a), C + (R - band / 2) * math.sin(a)
        diamond(d, x, y, band * 0.09, GOLD)
    if show_center:
        ri = R - band
        # octagon frame (VELA's glasses)
        oct_r = ri * 0.74
        d.polygon(octagon(C, C, oct_r), outline=GOLD, width=int(R * 0.022))
        d.polygon(octagon(C, C, oct_r * 0.93), outline=GOLD_DK, width=int(R * 0.007))
        # tiny shelf lines inside octagon bottom like stacked files
        for k, yy in enumerate((0.46, 0.56)):
            y = C + oct_r * yy
            half = oct_r * (0.55 - 0.12 * k)
            d.line((C - half, y, C + half, y), fill=GOLD_DK, width=int(R * 0.008))
        # stars
        for (sx, sy, sr) in ((-0.42, -0.4, 0.02), (0.47, -0.3, 0.014), (0.38, 0.32, 0.016), (-0.5, 0.18, 0.012),
                             (-0.18, -0.6, 0.01), (0.2, -0.62, 0.012)):
            diamond(d, C + sx * ri, C + sy * ri, R * sr, CYAN_LT)
        shard(img, C, C - ri * 0.02, ri * 0.95)


def finish(img, path, circle=True):
    out = img.resize((N, N), Image.LANCZOS)
    out.save(path, optimize=True)
    print(path)


# ---------------------------------------------------------------- 1. the seal (logo only)
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
seal(img, S * 0.485)
finish(img, os.path.join(OUT, "UnKnownArchives_logo_transparent.png"))
bg = radial_bg(S, (34, 26, 56), (10, 8, 18), 0.9)
bg.alpha_composite(img)
finish(bg, os.path.join(OUT, "UnKnownArchives_pfp_A_seal.png"))


# ---------------------------------------------------------------- 2. VELA inside the seal ring
def portrait(name, scale=1.0, dy=0):
    p = Image.open(os.path.join(PL, f"plate_{name}_pf.png")).convert("RGBA")
    w = int(S * scale)
    p = p.resize((w, w), Image.LANCZOS)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 255))
    canvas.alpha_composite(p, (int((S - w) / 2), int((S - w) / 2 + dy)))
    return canvas


if os.path.exists(os.path.join(PL, "plate_stacks_pf.png")):
    R = S * 0.485
    band = R * 0.2
    img = radial_bg(S, (34, 26, 56), (10, 8, 18), 0.9)
    por = portrait("stacks", 1.0, 0)
    img.paste(por, (0, 0), circle_mask(S, R - band))
    # inner vignette so the face pops
    v = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    vm = Image.new("L", (S, S), 0)
    ImageDraw.Draw(vm).ellipse((C - R + band, C - R + band, C + R - band, C + R - band), fill=150)
    ImageDraw.Draw(vm).ellipse((C - R * 0.62, C - R * 0.7, C + R * 0.62, C + R * 0.55), fill=0)
    vm = vm.filter(ImageFilter.GaussianBlur(S * 0.05))
    v = Image.new("RGBA", (S, S), INK + (0,))
    v.putalpha(ImageChops.multiply(vm, circle_mask(S, R - band)))
    img.alpha_composite(v)
    seal(img, R, inner_fill=False, show_center=False, bottom_text="WITH VELA  ·  EVERY STORY HAS A FILE")
    finish(img, os.path.join(OUT, "UnKnownArchives_pfp_B_vela_seal.png"))

# ---------------------------------------------------------------- 3. VELA portrait + emblem badge
if os.path.exists(os.path.join(PL, "plate_reading_pf.png")):
    img = portrait("reading", 1.0, 0)
    d = ImageDraw.Draw(img)
    # bottom fade for the badge
    fade = Image.new("L", (S, S), 0)
    fd = ImageDraw.Draw(fade)
    for j in range(256):
        y0 = S * 0.58 + j * (S * 0.42 / 256)
        fd.rectangle((0, y0, S, y0 + S * 0.42 / 256 + 2), fill=int(min(235, j * 1.4)))
    lay = Image.new("RGBA", (S, S), INK + (0,))
    lay.putalpha(fade)
    img.alpha_composite(lay)
    # wordmark
    f1 = font("cinzel-900.ttf", S * 0.088)
    f0 = font("mont-600.ttf", S * 0.028)
    y = S * 0.775
    d = ImageDraw.Draw(img)
    gl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(gl).text((C, y), "UNKNOWN", font=f1, fill=GOLD + (160,), anchor="mm")
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(S * 0.012)))
    d = ImageDraw.Draw(img)
    d.text((C, y + S * 0.006), "UNKNOWN", font=f1, fill=(16, 10, 20), anchor="mm")
    d.text((C, y), "UNKNOWN", font=f1, fill=GOLD, anchor="mm")
    # "THE" above, "ARCHIVES" below, tracked
    def tracked_c(text, f, yy, fill, tr):
        ws = [d.textlength(ch, font=f) for ch in text]
        tot = sum(ws) + tr * (len(text) - 1)
        x = C - tot / 2
        for ch, w in zip(text, ws):
            d.text((x, yy), ch, font=f, fill=fill, anchor="lm")
            x += w + tr
        return tot
    tracked_c("THE", f0, y - S * 0.075, CYAN, S * 0.012)
    f2 = font("cinzel-900.ttf", S * 0.042)
    tw = tracked_c("ARCHIVES", f2, y + S * 0.075, CREAM, S * 0.02)
    ly = y + S * 0.042
    d.line((C - S * 0.2, ly, C + S * 0.2, ly), fill=GOLD, width=int(S * 0.003))
    diamond(d, C, ly, S * 0.007, CYAN)
    # octagonal frame around the whole circle-safe area (thin brass)
    d.polygon(octagon(C, C, S * 0.5 / math.cos(math.pi / 8) * 0.985), outline=GOLD, width=int(S * 0.006))
    finish(img, os.path.join(OUT, "UnKnownArchives_pfp_C_vela_wordmark.png"))
