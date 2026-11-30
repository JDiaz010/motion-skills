"""Add the title block to the rendered Archive plates.

    python compose_banners.py <plates_dir> <out_dir> [--guides]
"""
import os, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
PL, OUT = sys.argv[1], sys.argv[2]
GUIDES = "--guides" in sys.argv
os.makedirs(OUT, exist_ok=True)

GOLD = (227, 169, 71)
GOLD_LT = (246, 214, 150)
CYAN = (79, 227, 214)
CREAM = (243, 231, 204)
INK = (11, 8, 18)

TITLE = "THE ARCHIVE"
KICKER = "WITH VELA"
TAG = "Every story has a file."


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def tracked(draw, xy, text, f, fill, track=0, anchor="l"):
    """Draw text with letter-spacing; anchor l|c|r on x, y is the baseline-ish top."""
    widths = [draw.textlength(ch, font=f) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x, y = xy
    if anchor == "c":
        x -= total / 2
    elif anchor == "r":
        x -= total
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=f, fill=fill)
        x += w + track
    return total


def text_w(draw, text, f, track=0):
    return sum(draw.textlength(ch, font=f) for ch in text) + track * (len(text) - 1)


def diamond(draw, cx, cy, r, fill):
    draw.polygon([(cx, cy - r * 1.35), (cx + r, cy), (cx, cy + r * 1.35), (cx - r, cy)], fill=fill)


def scrim(size, box, strength=0.78, feather=260, side="l"):
    """Soft dark panel behind the text, fading out toward the character."""
    W, H = size
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.rectangle(box, fill=int(255 * strength))
    m = m.filter(ImageFilter.GaussianBlur(feather / 2))
    layer = Image.new("RGBA", size, INK + (0,))
    layer.putalpha(m)
    return layer


def title_block(img, x, y, size, align="l", max_w=None):
    """Kicker / TITLE / rule / tagline. size = title cap height-ish in px."""
    W, H = img.size
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)

    ft = font("cinzel-900.ttf", size)
    track_t = int(size * 0.06)
    tw = text_w(d, TITLE, ft, track_t)
    if max_w and tw > max_w:
        size = int(size * max_w / tw)
        ft = font("cinzel-900.ttf", size)
        track_t = int(size * 0.06)
        tw = text_w(d, TITLE, ft, track_t)
    fk = font("mont-600.ttf", int(size * 0.23))
    fg = font("garamond-500i.ttf", int(size * 0.4))
    track_k = int(size * 0.13)

    ax = {"l": x, "c": x, "r": x}[align]
    # kicker with sigil
    kw = text_w(d, KICKER, fk, track_k)
    ky = y
    kr = int(size * 0.075)
    if align == "l":
        diamond(d, ax + kr, ky + size * 0.135, kr, CYAN)
        diamond(gd, ax + kr, ky + size * 0.135, kr * 1.6, CYAN + (200,))
        tracked(d, (ax + kr * 2 + size * 0.12, ky), KICKER, fk, CYAN, track_k)
    else:
        total = kr * 2 + size * 0.12 + kw
        sx = ax - total / 2 if align == "c" else ax - total
        diamond(d, sx + kr, ky + size * 0.135, kr, CYAN)
        diamond(gd, sx + kr, ky + size * 0.135, kr * 1.6, CYAN + (200,))
        tracked(d, (sx + kr * 2 + size * 0.12, ky), KICKER, fk, CYAN, track_k)
    # title
    ty = ky + size * 0.42
    for dx, dy in ((0, int(size * 0.045)),):  # drop shadow
        tracked(d, (ax + dx, ty + dy), TITLE, ft, (20, 12, 24, 230), track_t, align)
    tracked(gd, (ax, ty), TITLE, ft, GOLD + (150,), track_t, align)
    tracked(d, (ax, ty), TITLE, ft, GOLD, track_t, align)
    # top highlight: re-draw the upper part of the letters lighter
    hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    tracked(ImageDraw.Draw(hl), (ax, ty), TITLE, ft, GOLD_LT, track_t, align)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rectangle((0, 0, W, ty + size * 0.62), fill=255)
    hl.putalpha(Image.composite(hl.getchannel("A"), Image.new("L", img.size, 0), mask))
    # rule
    ry = ty + size * 1.18
    rw = tw
    rx0 = {"l": ax, "c": ax - rw / 2, "r": ax - rw}[align]
    d.rectangle((rx0, ry, rx0 + rw, ry + max(2, size * 0.018)), fill=GOLD + (200,))
    diamond(d, rx0 + rw / 2, ry + 1, size * 0.04, GOLD)
    # tagline
    gy = ry + size * 0.2
    tracked(d, (ax if align != "c" else ax, gy), TAG, fg, CREAM, 0, align)

    glow = glow.filter(ImageFilter.GaussianBlur(size * 0.12))
    img.alpha_composite(glow)
    img.alpha_composite(over)
    img.alpha_composite(hl)
    return dict(x0=rx0, x1=rx0 + rw, y0=ky, y1=gy + size * 0.45)


def vignette(img, k=0.45):
    W, H = img.size
    m = Image.new("L", (W // 8, H // 8), 0)
    px = m.load()
    for j in range(m.height):
        for i in range(m.width):
            u, v = (i / m.width - 0.5) * 2, (j / m.height - 0.5) * 2
            px[i, j] = int(255 * min(1, max(0, (u * u * 0.6 + v * v * 0.8) - 0.35)) * k)
    m = m.resize((W, H), Image.BICUBIC)
    layer = Image.new("RGBA", (W, H), INK + (0,))
    layer.putalpha(m)
    img.alpha_composite(layer)


def guides_yt(img):
    d = ImageDraw.Draw(img)
    d.rectangle((507, 508, 2053, 931), outline=(255, 0, 80, 255), width=3)  # all devices
    d.rectangle((0, 508, 2559, 931), outline=(255, 200, 0, 200), width=2)  # desktop max
    d.rectangle((384, 0, 2175, 1439), outline=(0, 160, 255, 200), width=2)  # tablet


def guides_tt(img):
    d = ImageDraw.Draw(img)
    d.rectangle((60, 160, 1080 - 150, 1920 - 420), outline=(255, 0, 80, 255), width=3)


# layout per set: yt text anchor (x, y, align, side of scrim)
YT = {
    "stacks": dict(x=1215, y=560, align="l", scrim=(1080, 420, 2560, 1020)),
    "reading": dict(x=560, y=560, align="l", scrim=(0, 420, 1420, 1020)),
    "vault": dict(x=1290, y=560, align="l", scrim=(1080, 420, 2560, 1020)),
}


def compose_yt(name):
    src = os.path.join(PL, f"plate_{name}_yt.png")
    img = Image.open(src).convert("RGBA").resize((2560, 1440), Image.LANCZOS)
    vignette(img, 0.5)
    L = YT[name]
    img.alpha_composite(scrim(img.size, L["scrim"], 0.7, 300))
    title_block(img, L["x"], L["y"], 150, L["align"], max_w=830)
    if GUIDES:
        guides_yt(img)
    out = os.path.join(OUT, f"VELA_Archive_{name}_YouTube_2560x1440{'_guides' if GUIDES else ''}.png")
    img.convert("RGB").save(out, optimize=True)
    print(out)


def compose_tt(name):
    src = os.path.join(PL, f"plate_{name}_tt.png")
    img = Image.open(src).convert("RGBA").resize((1080, 1920), Image.LANCZOS)
    vignette(img, 0.45)
    img.alpha_composite(scrim(img.size, (-200, -200, 1280, 560), 0.72, 340))
    title_block(img, 540 - 45, 250, 128, "c", max_w=820)
    if GUIDES:
        guides_tt(img)
    out = os.path.join(OUT, f"VELA_Archive_{name}_TikTok_1080x1920{'_guides' if GUIDES else ''}.png")
    img.convert("RGB").save(out, optimize=True)
    print(out)


for n in ("stacks", "reading", "vault"):
    for fn, fmt in ((compose_yt, "yt"), (compose_tt, "tt")):
        if os.path.exists(os.path.join(PL, f"plate_{n}_{fmt}.png")):
            fn(n)
