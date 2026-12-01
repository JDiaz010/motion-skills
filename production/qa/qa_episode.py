"""
Episode QA for a preview or a final: prints a Markdown report and writes a timestamped contact sheet.
    python production/qa/qa_episode.py <episode_dir> <video.mp4> [contact_sheet.png]

Checks (docs/QUALITY_CHECKLIST.md): plate frame counts vs cut lengths, 0-byte placeholders, frame-rate
consistency (theme.ts / plate JSON / video), video stream format, full decode, audio peak and speech-to-bed
ratio (if public/bed.wav exists), VELA's face inside the safe area, and a 1-frame-per-second contact sheet.
"""
import os, sys, re, json, glob, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw

EP = os.path.abspath(sys.argv[1])
VIDEO = os.path.abspath(sys.argv[2])
SHEET = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(VIDEO), "contact_sheet.png")
SAFE = dict(top=210, bottom=1480, left=60, right=910)
rows = []


def ok(name, good, detail):
    rows.append(f"| {name} | {'PASS' if good else '**CHECK**'} | {detail} |")


def probe(args):
    return subprocess.run(["ffprobe", "-v", "error"] + args + [VIDEO], capture_output=True, text=True).stdout.strip()


# ---- frame rate and plates
theme = open(os.path.join(EP, "src", "theme.ts")).read()
fps_theme = int(re.search(r"export const FPS = (\d+)", theme).group(1))
plates = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(os.path.join(EP, "src", "data", "plates", "*.json"))}
fps_plates = {p["fps"] for p in plates.values()}
counts, missing = [], []
for name, p in sorted(plates.items()):
    exp = len(p["frames"])
    got = len(glob.glob(os.path.join(EP, "public", "blender", name, "*.png")))
    counts.append(f"{name} {got}/{exp}")
    if got != exp:
        missing.append(name)
ok("Plates complete (post-processed frames vs cut length)", not missing, "; ".join(counts) if missing else f"{len(plates)} shots, all complete")
zero = [p for p in glob.glob(os.path.join(EP, "blender", "frames", "*", "*", "*.png")) if os.path.getsize(p) == 0]
ok("No 0-byte placeholder frames", not zero, f"{len(zero)} found" if zero else "none")

# ---- video stream
v = probe(["-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,pix_fmt,color_range,codec_name,duration", "-of", "json"])
vs = json.loads(v)["streams"][0]
num, den = map(int, vs["r_frame_rate"].split("/"))
fps_video = num / den
ok("Frame rate consistent (theme / plates / video)", {fps_theme} == fps_plates and abs(fps_video - fps_theme) < 1e-3,
   f"theme {fps_theme}, plates {sorted(fps_plates)}, video {vs['r_frame_rate']}")
ok("Aspect ratio 9:16", int(vs["width"]) * 16 == int(vs["height"]) * 9, f"{vs['width']}×{vs['height']} {vs['codec_name']} {vs['pix_fmt']} range={vs.get('color_range')}")
nb = probe(["-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0"]).strip(",")
dur = float(vs.get("duration") or probe(["-show_entries", "format=duration", "-of", "csv=p=0"]))
ok("Frame count = duration × fps", abs(int(nb) - round(dur * fps_video)) <= 1, f"{nb} frames, {dur:.3f} s")
a = probe(["-select_streams", "a:0", "-show_entries", "stream=codec_name,sample_rate,channels,duration", "-of", "json"])
as_ = json.loads(a)["streams"]
ok("Audio stream present, in sync", bool(as_) and abs(float(as_[0]["duration"]) - dur) < 0.06,
   f"{as_[0]['codec_name']} {as_[0]['sample_rate']} Hz, {float(as_[0]['duration']):.3f} s" if as_ else "missing")
err = subprocess.run(["ffmpeg", "-v", "error", "-i", VIDEO, "-f", "null", "-"], capture_output=True, text=True).stderr.strip()
ok("Clean full decode", not err, err[:120] or "no errors")
vd = subprocess.run(["ffmpeg", "-i", VIDEO, "-af", "volumedetect", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
peak = float(re.search(r"max_volume: ([-\d.]+)", vd).group(1))
mean = float(re.search(r"mean_volume: ([-\d.]+)", vd).group(1))
ok("Mix peak below −1 dBFS (no clipping)", peak <= -1.0, f"peak {peak} dB, mean {mean} dB")

# ---- speech-to-bed
bed = os.path.join(EP, "public", "bed.wav")
if os.path.exists(bed):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audio"))
    import synth as S
    nar = S.load_audio(os.path.join(EP, "public", "narration.mp3"))
    with wave.open(bed) as w:
        b = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).mean(1) / 32767
    n = min(len(nar), len(b))
    env = S.voice_envelope(os.path.join(EP, "public", "narration.mp3"), n)
    sp = env[:n] > 0.6
    db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
    ratio = db(nar[:n][sp]) - db(b[:n][sp])
    ok("Narration ≥ 10 dB above the bed under speech", ratio >= 10, f"{ratio:.1f} dB")

# ---- faces in safe area
bad = []
for name, p in plates.items():
    out = [f["f"] for f in p["frames"] if f.get("face") and f["face"][2] > 0 and not
           (SAFE["left"] <= f["face"][0] <= SAFE["right"] and SAFE["top"] <= f["face"][1] <= SAFE["bottom"])]
    if out:
        bad.append(f"{name}: {len(out)} frames")
ok("VELA's face inside the safe area (plate data)", not bad, "; ".join(bad) or "all frames")

# ---- contact sheet, 1 fps
tmp = os.path.join(os.path.dirname(SHEET), "_cs")
os.makedirs(tmp, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", VIDEO, "-vf", "fps=1,scale=180:-1", os.path.join(tmp, "c_%03d.png")], check=True)
ims = sorted(glob.glob(os.path.join(tmp, "c_*.png")))
cols = 10
w, h = Image.open(ims[0]).size
sheet = Image.new("RGB", (cols * w, ((len(ims) + cols - 1) // cols) * (h + 18)), (10, 12, 18))
d = ImageDraw.Draw(sheet)
for i, p in enumerate(ims):
    x, y = (i % cols) * w, (i // cols) * (h + 18)
    sheet.paste(Image.open(p), (x, y + 18))
    d.text((x + 4, y + 3), f"{i:02d}s", fill=(227, 169, 71))
    os.remove(p)
sheet.save(SHEET)
os.rmdir(tmp)

print("| Check | Result | Detail |\n|---|---|---|")
print("\n".join(rows))
print(f"\nContact sheet: {SHEET}")
