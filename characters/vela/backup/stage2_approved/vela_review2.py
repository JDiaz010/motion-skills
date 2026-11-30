"""Compose the Stage 2 review sheet + GIFs from vela_preview2.py output.

    python vela_review2.py <preview_dir> <out_dir>
"""
import glob, json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
FD = "/usr/share/fonts/opentype/inter/"
FH = ImageFont.truetype(FD + "Inter-Bold.otf", 30)
FS = ImageFont.truetype(FD + "Inter-Medium.otf", 19)
FB = ImageFont.truetype(FD + "Inter-SemiBold.otf", 21)
FT = ImageFont.truetype(FD + "InterDisplay-Bold.otf", 46)
PAPER, INK, MUTED, TEAL, RULE = (237, 233, 225), (26, 20, 36), (110, 102, 122), (31, 93, 102), (200, 193, 182)

# ---- GIFs (paper background, looped)
GIFS = {"walk_side": 24, "idle": 12, "walk_narrate": 12, "coat_walk": 12, "coat_walk_side": 24,
        "coat_turn": 12, "coat_sit": 12, "index": 8}
for name, fps in GIFS.items():
    frames = sorted(glob.glob(f"{SRC}/{name}/f_*.png"))
    if not frames:
        continue
    tmp = f"{SRC}/{name}_bg"
    os.makedirs(tmp, exist_ok=True)
    for k, f in enumerate(frames):
        i = Image.open(f)
        c = Image.new("RGB", i.size, PAPER)
        c.paste(i, (0, 0), i)
        c.save(f"{tmp}/{k:04d}.png")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", f"{tmp}/%04d.png",
                    "-vf", "split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none",
                    "-loop", "0", f"{OUT}/vela_s2_{name}.gif"], check=True)

# ---- review sheet
W, H = 2800, 3060
c = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(c)
d.rectangle((0, 0, W, 110), fill=INK)
d.rectangle((0, 110, W, 116), fill=(226, 169, 59))
d.text((40, 28), "VELA — Stage 2 review: The Observer coat · refined motion · Index interactions", font=FT,
       fill=PAPER)
d.text((W - 40, 48), "low-res previews for approval", font=FS, fill=(190, 184, 200), anchor="ra")


def sec(y, t, n=""):
    d.text((40, y), t.upper(), font=FH, fill=TEAL)
    d.text((40 + d.textlength(t.upper(), font=FH) + 20, y + 8), n, font=FS, fill=MUTED)
    d.line((40, y + 44, W - 40, y + 44), fill=RULE, width=2)


def put(path, x, y, size=None, lbl=None, crop=None):
    i = Image.open(path)
    if crop:
        i = i.crop(crop)
    if size:
        i = i.resize(size)
    c.paste(i, (x, y), i if i.mode == "RGBA" else None)
    if lbl:
        d.text((x + i.width // 2, y + i.height + 4), lbl, font=FS, fill=INK, anchor="ma")


def strip(name, y, n, step, start=0, w=300, h=287, labels=None):
    fs = sorted(glob.glob(f"{SRC}/{name}/f_*.png"))[start::step][:n]
    for k, f in enumerate(fs):
        put(f, 40 + k * w, y, (w, h), labels[k] if labels else None)


y = 140
sec(y, "The Observer — coat turnaround", "relaxed stance · same rig, same face, same palette + charcoal / deep teal / gold / cyan")
for k, (n, l) in enumerate((("front", "front"), ("q34", "3/4"), ("side", "side"), ("q34back", "3/4 back"),
                             ("back", "back"))):
    put(f"{SRC}/coat_{n}.png", 40 + k * 330, y + 60, (300, 505), l)
x0 = 1720
d.text((x0, y + 60), "Wind (live control) · sit · crouch — panel follow + flex drape", font=FS, fill=MUTED)
for k, (n, l) in enumerate((("wind", "wind 1.6"), ("sit_30", "sit"), ("sit_110", "sit side"),
                             ("crouch_30", "crouch"), ("crouch_110", "crouch side"))):
    put(f"{SRC}/coat_{n}.png", x0 + k * 205, y + 100, (205, 345), l)

y = 760
sec(y, "Coat in motion", "start → walk → stop (3/4) · walk (side) · turn in place ×2 · sit down — baked secondary + thigh follow")
strip("coat_walk", y + 60, 9, 8, 0, 300, 287)
strip("coat_walk_side", y + 360, 6, 2, 0, 300, 275)
strip("coat_turn", y + 650, 9, 6, 0, 300, 314)

y = 1800
sec(y, "Refined Archivist motion", "relaxed walk · walk → stop → present (look at object / camera) → resume · idle")
strip("walk_side", y + 60, 8, 3, 0, 300, 275, [f"f{k*3}" for k in range(8)])
strip("walk_narrate", y + 380, 9, 14, 0, 300, 287)

y = 2510
sec(y, "Sit test + Index interactions", "sit down with Index riding the chest · Index scans the artifact, pulses, then projects a hologram")
strip("coat_sit", y + 60, 4, 10, 0, 300, 314)
fs = sorted(glob.glob(f"{SRC}/index/f_*.png"))
for k, f in enumerate(fs[6::12][:6]):
    put(f, 1240 + k * 250, y + 60, (250, 220))

# metrics
rep = json.load(open(f"{SRC}/report.json"))
mx = 40
d.text((mx, H - 60), "Measured: " + " · ".join([
    f"walk travel {rep['walk']['travel_per_24f_cycle_m']} m/cycle (Stage 1: 1.225 m, −{(1 - rep['walk']['travel_per_24f_cycle_m'] / 1.225) * 100:.1f}%)",
    "foot slip on ground: " + ", ".join(f"{k.replace('_', ' ')} {max(v['foot_slip_on_ground_m'].values()) * 100:.1f} cm"
                                       for k, v in rep.items() if isinstance(v, dict) and 'foot_slip_on_ground_m' in v),
]), font=FB, fill=INK)
c.save(f"{OUT}/vela_stage2_review.png", optimize=True)
print("review written")
