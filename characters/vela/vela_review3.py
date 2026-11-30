"""Stage 3 review sheet + GIFs from vela_preview3.py output.   python vela_review3.py <dir> <out>"""
import glob, json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
FD = "/usr/share/fonts/opentype/inter/"
FH, FS, FT = (ImageFont.truetype(FD + "Inter-Bold.otf", 28), ImageFont.truetype(FD + "Inter-Medium.otf", 19),
              ImageFont.truetype(FD + "InterDisplay-Bold.otf", 44))
PAPER, INK, MUTED, TEAL, RULE = (237, 233, 225), (26, 20, 36), (110, 102, 122), (31, 93, 102), (200, 193, 182)
ROWS = [("run", "Run (16f) · flight phase, coat flare", 2, 10), ("jog", "Jog (20f)", 2, 10),
        ("objects", "Pick up · hold · inspect · place (hand IK + baked prop)", 5, 10),
        ("walkto", "Walk to a target (Index waypoint) → stop → inspect", 3, 10),
        ("explore", "Look around → look up (vast structure / sky) → idle", 13, 10),
        ("reactions", "Discovery · startle · inspect artifact", 4, 10),
        ("holo", "Holographic interface: tap, tap, swipe, pinch-open", 4, 10),
        ("index", "Index: scan → identify (ID card) → diagram → holographic scene transition", 6, 10),
        ("transform", "Outfit transformation (Archivist → Observer), insignia flare", 3, 10)]
W, RH = 2200, 270
c = Image.new("RGB", (W, 130 + RH * len(ROWS) + 60), PAPER)
d = ImageDraw.Draw(c)
d.rectangle((0, 0, W, 100), fill=INK); d.rectangle((0, 100, W, 105), fill=(226, 169, 59))
d.text((36, 24), "VELA — Stage 3 review: exploration & interaction library · Index expansion", font=FT, fill=PAPER)
for r, (name, label, step, n) in enumerate(ROWS):
    y = 125 + r * RH
    d.text((36, y), label.upper(), font=FS, fill=TEAL)
    fs = sorted(glob.glob(f"{SRC}/{name}/f_*.png"))[::step][:n]
    for k, f in enumerate(fs):
        i = Image.open(f)
        i = i.resize((int(i.width * 220 / i.height), 220))
        c.paste(i, (36 + k * 214, y + 28), i)
rep = json.load(open(f"{SRC}/report.json"))
line = " · ".join(f"{k}: slip {max(v['foot_slip_on_ground_m'].values()) * 1000:.1f} mm" for k, v in rep.items()
                  if isinstance(v, dict) and "foot_slip_on_ground_m" in v)
d.text((36, c.height - 44), f"Measured foot slip on the ground — {line}", font=FS, fill=INK)
c.save(f"{OUT}/vela_stage3_review.png", optimize=True)
for name, fps in (("run", 24), ("objects", 8), ("walkto", 6), ("index", 8), ("transform", 12), ("holo", 12),
                  ("reactions", 8), ("explore", 2)):
    frames = sorted(glob.glob(f"{SRC}/{name}/f_*.png"))
    if not frames:
        continue
    tmp = f"{SRC}/{name}_bg"; os.makedirs(tmp, exist_ok=True)
    for k, f in enumerate(frames):
        i = Image.open(f); b = Image.new("RGB", i.size, PAPER); b.paste(i, (0, 0), i); b.save(f"{tmp}/{k:04d}.png")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", f"{tmp}/%04d.png", "-vf",
                    "split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none", "-loop", "0",
                    f"{OUT}/vela_s3_{name}.gif"], check=True)
print("ok")
