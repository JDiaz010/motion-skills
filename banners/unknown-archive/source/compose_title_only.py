"""Title-only banners: "THE UNKNOWN ARCHIVE" on the dense Index Vault plates.

    python compose_title_only.py <plates_dir> <out_dir>
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "cinzel-900.ttf")
PL, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

GOLD = (227, 169, 71)
GOLD_LT = (250, 220, 150)
CYAN = (79, 227, 214)
INK = (11, 8, 18)
LINES = ("THE UNKNOWN", "ARCHIVE")


def tracked_w(d, text, f, tr):
    return sum(d.textlength(ch, font=f) for ch in text) + tr * (len(text) - 1)


def draw_tracked(d, x, y, text, f, fill, tr):
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill, anchor="ls")
        x += d.textlength(ch, font=f) + tr


def fit(d, text, width, track_k):
    size = 200
    for _ in range(4):
        f = ImageFont.truetype(FONT, size)
        w = tracked_w(d, text, f, size * track_k)
        size = int(size * width / w)
    f = ImageFont.truetype(FONT, size)
    return f, size


def diamond(d, cx, cy, r, fill):
    d.polygon([(cx, cy - r * 1.35), (cx + r, cy), (cx, cy + r * 1.35), (cx - r, cy)], fill=fill)


def title(img, cx, top, width):
    """Two justified lines, centred on cx. Returns the block's bounding box."""
    W, H = img.size
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d, gd = ImageDraw.Draw(over), ImageDraw.Draw(glow)
    f1, s1 = fit(d, LINES[0], width, 0.08)
    f2, s2 = fit(d, LINES[1], width, 0.06)
    y1 = top + s1 * 0.72
    rule_y = y1 + s1 * 0.32
    y2 = rule_y + s2 * 0.32 + s2 * 0.72
    x0 = cx - width / 2
    shadow = (18, 10, 22, 235)
    for (text, f, s, y, tk) in ((LINES[0], f1, s1, y1, 0.08), (LINES[1], f2, s2, y2, 0.06)):
        draw_tracked(d, x0, y + s * 0.045, text, f, shadow, s * tk)
        draw_tracked(gd, x0, y, text, f, GOLD + (170,), s * tk)
        draw_tracked(d, x0, y, text, f, GOLD, s * tk)
        # lighter top half of the letters
        hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw_tracked(ImageDraw.Draw(hl), x0, y, text, f, GOLD_LT, s * tk)
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).rectangle((0, 0, W, y - s * 0.36), fill=255)
        hl.putalpha(Image.composite(hl.getchannel("A"), Image.new("L", img.size, 0), m))
        over.alpha_composite(hl)
    # ornament rule between the lines (no words)
    lw = max(2, int(s1 * 0.035))
    d.rectangle((x0, rule_y - lw / 2, cx - s1 * 0.25, rule_y + lw / 2), fill=GOLD)
    d.rectangle((cx + s1 * 0.25, rule_y - lw / 2, x0 + width, rule_y + lw / 2), fill=GOLD)
    diamond(d, cx, rule_y, s1 * 0.11, CYAN)
    diamond(gd, cx, rule_y, s1 * 0.2, CYAN + (220,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(s1 * 0.18)))
    img.alpha_composite(over)
    return (x0, top, x0 + width, y2 + s2 * 0.1)


def scrim(size, box, strength, feather):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rectangle(box, fill=int(255 * strength))
    m = m.filter(ImageFilter.GaussianBlur(feather / 2))
    layer = Image.new("RGBA", size, INK + (0,))
    layer.putalpha(m)
    return layer


def vignette(img, k):
    W, H = img.size
    m = Image.new("L", (W // 8, H // 8), 0)
    px = m.load()
    for j in range(m.height):
        for i in range(m.width):
            u, v = (i / m.width - 0.5) * 2, (j / m.height - 0.5) * 2
            px[i, j] = int(255 * min(1, max(0, (u * u * 0.6 + v * v * 0.8) - 0.35)) * k)
    layer = Image.new("RGBA", (W, H), INK + (0,))
    layer.putalpha(m.resize((W, H), Image.BICUBIC))
    img.alpha_composite(layer)


yt = os.path.join(PL, "plate_vault_yt.png")
if os.path.exists(yt):
    img = Image.open(yt).convert("RGBA").resize((2560, 1440), Image.LANCZOS)
    vignette(img, 0.5)
    img.alpha_composite(scrim(img.size, (1150, 470, 2560, 970), 0.62, 320))
    title(img, 1660, 548, 780)
    p = os.path.join(OUT, "UnknownArchive_vault_YouTube_2560x1440.png")
    img.convert("RGB").save(p, optimize=True)
    print(p)

tt = os.path.join(PL, "plate_vault_tt.png")
if os.path.exists(tt):
    img = Image.open(tt).convert("RGBA").resize((1080, 1920), Image.LANCZOS)
    vignette(img, 0.45)
    img.alpha_composite(scrim(img.size, (-200, -200, 1280, 600), 0.66, 340))
    title(img, 500, 250, 800)
    p = os.path.join(OUT, "UnknownArchive_vault_TikTok_1080x1920.png")
    img.convert("RGB").save(p, optimize=True)
    print(p)
