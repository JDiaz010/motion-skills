"""Assemble VELA's reference sheets from the renders made by build_archivist.py.

    python make_sheets.py <render_dir> <out_dir>
"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RD, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

PAPER = (237, 233, 225)
INK = (26, 20, 36)
MUTED = (110, 102, 122)
RULE = (200, 193, 182)
TEAL = (31, 93, 102)
MUSTARD = (226, 169, 59)
CYAN = (79, 227, 214)

FD = "/usr/share/fonts/opentype/inter/"


def font(name, size):
    return ImageFont.truetype(FD + name, size)


F_TITLE = font("InterDisplay-Bold.otf", 92)
F_SUB = font("Inter-Medium.otf", 34)
F_H = font("Inter-Bold.otf", 34)
F_LBL = font("Inter-SemiBold.otf", 30)
F_SM = font("Inter-Regular.otf", 25)
F_SMB = font("Inter-SemiBold.otf", 25)
F_XS = font("Inter-Medium.otf", 21)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PALETTE_ROWS = [
    ("Skin", "#B87A58"), ("Hair", "#2B1F35"), ("Streak", "#38B7B0"), ("Archive Cyan (glow)", "#4FE3D6"),
    ("Jacket teal", "#1F5D66"), ("Jacket shadow / placket", "#163F47"), ("Mustard (belt, cuffs, sigil)", "#E2A93B"),
    ("Cream turtleneck", "#EFE3CC"), ("Trousers", "#2E3142"), ("Boots", "#7B4A2C"),
    ("Leather satchel / strap", "#8A5232"), ("Brass (glasses, buckle)", "#C9A24B"), ("Line / eyes", "#1A1424"),
]


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def load(name):
    return Image.open(os.path.join(RD, name + ".png")).convert("RGBA")


def crop_alpha(im, pad=20):
    bb = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    l, t, r, b = bb
    return im.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad)))


def shadow(canvas, cx, y, w, h=None):
    h = h or max(10, w // 7)
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse((cx - w // 2, y - h // 2, cx + w // 2, y + h // 2), fill=(60, 40, 70, 70))
    lay = lay.filter(ImageFilter.GaussianBlur(6))
    canvas.alpha_composite(lay)


def header(canvas, d, code, title, sub):
    W = canvas.width
    d.rectangle((0, 0, W, 190), fill=INK)
    d.rectangle((0, 190, W, 200), fill=MUSTARD)
    # low-poly diamond mark
    d.polygon([(110, 40), (150, 95), (110, 150), (70, 95)], fill=CYAN)
    d.polygon([(110, 40), (150, 95), (110, 95)], fill=(56, 183, 176))
    d.text((190, 34), title, font=F_TITLE, fill=PAPER)
    tw = d.textlength(title, font=F_TITLE)
    d.text((190 + tw + 40, 78), sub, font=F_SUB, fill=(190, 184, 200))
    d.text((W - 80, 62), code, font=F_H, fill=MUSTARD, anchor="ra")
    d.text((W - 80, 112), "Visual guide for modelling + rigging in Blender — not a rigged asset",
           font=F_XS, fill=(170, 164, 180), anchor="ra")


def section(d, x, y, w, text, note=None):
    d.text((x, y), text.upper(), font=F_H, fill=TEAL)
    tw = d.textlength(text.upper(), font=F_H)
    if note:
        d.text((x + tw + 24, y + 7), note, font=F_SM, fill=MUTED)
    d.line((x, y + 52, x + w, y + 52), fill=RULE, width=3)


def dashed(d, x0, x1, y, fill, dash=14, gap=10, width=2):
    x = x0
    while x < x1:
        d.line((x, y, min(x + dash, x1), y), fill=fill, width=width)
        x += dash + gap


def para(d, x, y, lines, w, f=F_SM, fill=INK, lh=36):
    for ln in lines:
        bold = ln.startswith("**")
        if bold:
            ln = ln.strip("*")
        words, cur = ln.split(" "), ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if d.textlength(t, font=F_SMB if bold else f) > w:
                d.text((x, y), cur, font=F_SMB if bold else f, fill=fill)
                y += lh
                cur = wd
            else:
                cur = t
        d.text((x, y), cur, font=F_SMB if bold else f, fill=fill)
        y += lh
    return y


# ==========================================================================
# SHEET 1 — turnaround
# ==========================================================================
def sheet_turnaround():
    W, H = 5600, 2520
    c = Image.new("RGBA", (W, H), PAPER + (255,))
    d = ImageDraw.Draw(c)
    header(c, d, "REF 01 · TURNAROUND", "VELA — The Archivist", "Low-poly 2.5D documentary host")

    meta = json.load(open(os.path.join(RD, "turn_meta.json")))
    ppm, cz, (rw, rh) = meta["ppm"], meta["center_z"], meta["res"]
    views = [("front", "FRONT", "0°"), ("three_quarter", "THREE-QUARTER", "45°"), ("side", "SIDE", "90°"),
             ("three_quarter_back", "3/4 BACK", "135°"), ("back", "BACK", "180°")]
    X0, Y0, STEP = 230, 250, 790
    section(d, 80, Y0 - 20, 4040, "Turnaround", "orthographic · A-pose · same scale in every view")
    Y0 += 60

    def zpx(z):
        return Y0 + rh / 2 - (z - cz) * ppm

    front = load("turn_front")
    a = front.getchannel("A").crop((300, 0, 500, rh))
    top = a.point(lambda v: 255 if v > 8 else 0).getbbox()[1]
    top_z = cz + (rh / 2 - top) / ppm
    chin_z = 1.46
    head = top_z - chin_z
    n_heads = top_z / head
    gx0, gx1 = 150, 4120
    for i in range(0, int(n_heads) + 1):
        y = zpx(top_z - i * head)
        dashed(d, gx0, gx1, y, RULE)
        d.text((gx0 - 18, y), str(i) if i else "0", font=F_SMB, fill=MUTED, anchor="rm")
    y = zpx(0)
    d.line((gx0, y, gx1, y), fill=MUTED, width=3)
    d.text((gx0 - 18, zpx(top_z) - 40), "heads", font=F_XS, fill=MUTED, anchor="rm")
    for lbl, z in (("eye line", 1.585), ("shoulder", 1.36), ("belt", 1.0), ("hem", 0.775), ("knee", 0.47)):
        yy = zpx(z)
        dashed(d, gx0, gx1, yy, (214, 200, 170), dash=6, gap=8, width=2)
        d.text((gx1 + 10, yy), lbl, font=F_XS, fill=(160, 136, 90), anchor="lm")

    for i, (k, lbl, ang) in enumerate(views):
        im = load("turn_" + k)
        x = X0 + i * STEP
        shadow(c, x + rw // 2, int(zpx(0)) + 2, 300)
        c.alpha_composite(im, (x, Y0))
        d.text((x + rw // 2, Y0 + rh + 8), lbl, font=F_LBL, fill=INK, anchor="ma")
        d.text((x + rw // 2, Y0 + rh + 48), ang, font=F_SM, fill=MUTED, anchor="ma")
    d.text((gx1 - 4, zpx(top_z) - 44),
           f"Height ≈ {top_z:.2f} m (to top of bob)  ·  {n_heads:.1f} heads  ·  head = {head * 100:.0f} cm",
           font=F_SMB, fill=TEAL, anchor="rs")

    # ---- right column ----------------------------------------------------
    RX, RW = 4300, 1220
    y = 230
    section(d, RX, y, RW, "Details")
    y += 75
    for i, (nm, lbl) in enumerate((("detail_head34", "Head 3/4 — octagonal brass glasses,\nblunt notched bangs, cyan streak (her left)"),
                                   ("detail_headside", "Profile — bob sits behind the face\nplane so nose + glasses read"))):
        im = load(nm).resize((560, 560), Image.LANCZOS)
        x = RX + i * 620
        c.alpha_composite(im, (x, y))
        d.multiline_text((x + 10, y + 560), lbl, font=F_XS, fill=MUTED, spacing=6)
    y += 650
    for i, (nm, lbl) in enumerate((("detail_index", "THE INDEX — floating archive shard\nOctahedron + brass ring, emissive cyan.\nSeparate object; parent to root or hand."),
                                   ("detail_satchel", "Satchel — flap, brass clasp,\nglowing index card. Cross-body strap\nL shoulder → R hip, front and back."))):
        im = load(nm).resize((400, 400), Image.LANCZOS)
        x = RX + i * 620
        c.alpha_composite(im, (x + 60, y))
        d.multiline_text((x + 10, y + 405), lbl, font=F_XS, fill=MUTED, spacing=6)
    y += 520
    d.text((RX, y), "HAND SET (left hand, palm view) — mitten + separate index + thumb", font=F_SMB, fill=INK)
    y += 40
    for i, hk in enumerate(("relaxed", "open", "point", "fist")):
        im = crop_alpha(load("hand_" + hk), 10)
        s = 230 / im.height
        im = im.resize((int(im.width * s), 230), Image.LANCZOS)
        x = RX + 40 + i * 300
        c.alpha_composite(im, (x + 100 - im.width // 2, y))
        d.text((x + 100, y + 236), hk, font=F_XS, fill=MUTED, anchor="ma")
    y += 300
    d.text((RX, y), "PALETTE (sRGB)", font=F_SMB, fill=INK)
    y += 42
    for i, (nm, h) in enumerate(PALETTE_ROWS):
        col, row = i % 2, i // 2
        x, yy = RX + col * 620, y + row * 52
        d.rectangle((x, yy, x + 70, yy + 40), fill=hx(h), outline=INK, width=2)
        d.text((x + 86, yy + 6), nm, font=F_XS, fill=INK)
        d.text((x + 590, yy + 6), h, font=F_XS, fill=MUTED, anchor="ra")

    # ---- build notes -----------------------------------------------------
    by = 2080
    d.line((80, by - 20, W - 80, by - 20), fill=RULE, width=3)
    cols = [
        ("Silhouette keys", [
            "Chunky square-ended bob with blunt two-notch bangs; one cyan streak over her LEFT brow.",
            "Octagonal brass glasses (8-sided rims) — the face's signature shape.",
            "Hip-length teal field jacket, stand collar open to a cream V, mustard belt + cuffs.",
            "Diamond 'archive sigil' on the back; hexagon pin on the left chest.",
        ]),
        ("Low-poly build", [
            "Every limb is a lofted ring: 8 sides torso/legs, 6 sides arms + neck, 5 thumb.",
            "Head + hair: 8-point section with a wide flat face plane — features sit on it as decals.",
            "Flat shading only, no subdivision. Outline = Freestyle (silhouette, border, material edges).",
            "≈2.2k tris (before hair/collar solidify). Eyes, brows, mouth are swappable flat cards → easy expression rig.",
        ]),
        ("Rig map (joint → parts)", [
            "root › hips › spine › chest › neck › head.  chest › shoulder › elbow › wrist › fingers / index / thumb.",
            "hips › hip › knee › ankle.  Jacket splits at the belt: lower skirt on hips, upper on chest.",
            "Rigid (100%) weights per part are enough — joints are hidden by pads, cuffs, belt and boot tops.",
            "The Index shard is its own control: parent to root (follow) or to a palm (reveal).",
        ]),
    ]
    cw = (4180 - 80) // 3
    for i, (t, lines) in enumerate(cols):
        x = 80 + i * cw
        d.text((x, by), t.upper(), font=F_H, fill=TEAL)
        para(d, x, by + 56, ["• " + l for l in lines], cw - 70, lh=34)
    c.convert("RGB").save(os.path.join(OUT, "vela_ref01_turnaround.png"), optimize=True)


# ==========================================================================
# SHEET 2 — expressions, walk, gestures
# ==========================================================================
def sheet_performance():
    W, H = 5600, 3860
    c = Image.new("RGBA", (W, H), PAPER + (255,))
    d = ImageDraw.Draw(c)
    header(c, d, "REF 02 · PERFORMANCE", "VELA — The Archivist", "Expressions · walk · presenter gestures")

    # ---- expressions -----------------------------------------------------
    y = 230
    section(d, 80, y, W - 160, "Expressions",
            "face parts are flat cards on the face plane: swap eye / brow / mouth shapes, tilt the head")
    y += 80
    ex = [("neutral", "Neutral", "listening, default"), ("smile", "Warm smile", "welcome, intros"),
          ("delight", "Delight", "discovery payoff"), ("surprise", "Surprise", "“look at this!”"),
          ("skeptical", "Skeptical", "questioning a source"), ("thinking", "Thinking", "weighing evidence"),
          ("concern", "Concern", "sombre history"), ("determined", "Determined", "onward, call to action")]
    cell = (W - 160) // 8
    for i, (k, t, n) in enumerate(ex):
        im = load("expr_" + k).resize((600, 600), Image.LANCZOS)
        x = 80 + i * cell + (cell - 600) // 2
        d.rounded_rectangle((x + 20, y, x + 580, y + 600), 24, fill=(229, 224, 214))
        c.alpha_composite(im, (x, y))
        d.text((x + 300, y + 612), t, font=F_LBL, fill=INK, anchor="ma")
        d.text((x + 300, y + 652), n, font=F_SM, fill=MUTED, anchor="ma")

    S = 0.66  # common scale for all full-body poses

    def place_row(names, y_top, x0, x1, labels, ground_y):
        ims = [crop_alpha(load(n), 6) for n in names]
        ims = [im.resize((int(im.width * S), int(im.height * S)), Image.LANCZOS) for im in ims]
        total = sum(im.width for im in ims)
        gap = (x1 - x0 - total) / max(1, len(ims) - 1) if len(ims) > 1 else 0
        gap = min(gap, 280)
        x = x0 + (x1 - x0 - total - gap * (len(ims) - 1)) / 2
        centers = []
        for im, (t, n) in zip(ims, labels):
            cx = int(x + im.width / 2)
            shadow(c, cx, ground_y, int(0.36 * 820 * S))
            c.alpha_composite(im, (int(x), ground_y - im.height + 4))
            d.text((cx, ground_y + 22), t, font=F_LBL, fill=INK, anchor="ma")
            d.text((cx, ground_y + 62), n, font=F_SM, fill=MUTED, anchor="ma")
            centers.append(cx)
            x += im.width + gap
        return centers

    # ---- walk ------------------------------------------------------------
    y = 1050
    section(d, 80, y, W - 160, "Walk", "side view, one step = 12 frames @ 24 fps · her LEFT leg leads at frame 0")
    gy = y + 80 + 1190
    d.line((140, gy, 3900, gy), fill=RULE, width=3)
    walk = [("walk_contact", ("1 · Contact", "f0 — heel strike, arms opposite")),
            ("walk_down", ("2 · Down", "f3 — weight lands, lowest")),
            ("walk_passing", ("3 · Passing", "f6 — legs cross, swing knee high")),
            ("walk_up", ("4 · Up", "f9 — push off, highest")),
            ("walk_contact_b", ("5 · Contact", "f12 — opposite leg"))]
    place_row([w[0] for w in walk], y, 140, 3900, [w[1] for w in walk], gy)
    d.line((3980, y + 100, 3980, gy + 90), fill=RULE, width=3)
    place_row(["walk_walk_talk"], y, 4060, W - 100,
              [("Walk & talk (3/4)", "the documentary staple: stride + open hand")], gy)

    # ---- gestures --------------------------------------------------------
    y = 2500
    section(d, 80, y, W - 160, "Presenter gestures", "3/4 or front · the Index shard is her visual cue — it follows her hand on reveals")
    gy = y + 80 + 1150
    gest = [("gest_welcome", ("Welcome", "open palms — chapter open")),
            ("gest_look_there", ("Look there", "point + head turn into the world")),
            ("gest_explain", ("Explain", "framing an idea between hands")),
            ("gest_reveal_index", ("Reveal the Index", "shard rises over her palm")),
            ("gest_thinking", ("Thinking", "hand to chin, beat before reveal")),
            ("gest_behold", ("Behold", "arms open — the world appears"))]
    place_row([g[0] for g in gest], y, 120, W - 120, [g[1] for g in gest], gy)
    c.convert("RGB").save(os.path.join(OUT, "vela_ref02_performance.png"), optimize=True)


sheet_turnaround()
sheet_performance()
print("sheets written to", OUT)
