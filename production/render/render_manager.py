"""
render_manager — resumable, verifiable, frame-by-frame Blender rendering (cloud CPU or local GPU).

Each frame is rendered on its own, written atomically (temp file + rename), checked (a complete PNG with the
expected size) and recorded in a per-shot manifest. Re-running continues from the first unfinished frame, so
a lost cloud session, a driver crash or a closed laptop costs at most one frame. No keep-alive is needed.

Render (inside Blender; works with `blender -b` on Windows or the `bpy` module in the cloud):
    blender -b scenes/s01.blend --python production/render/render_manager.py -- render \
        --out blender/frames/s01 --kind beauty --device HIP --hiprt [--profile render_profiles.json --shot s01]
    python production/render/render_manager.py render --blend scenes/s01.blend --out ... --kind mist --mist
Status (plain Python, no Blender needed):
    python production/render/render_manager.py status <episode>/blender/frames
Verify and quarantine corrupt frames (plain Python):
    python production/render/render_manager.py verify <episode>/blender/frames

Manifest: <out>/<kind>/manifest.json
    {shot, kind, blend, frames: [first, last], settings: {...}, done: {frame: {ms, bytes}}, failed: {frame: error},
     started, updated, device}
Log:      <out>/<kind>/render.log (one line per frame and every error, with a timestamp)
"""
import os, sys, json, time, struct, argparse, traceback, zlib, datetime

# ---------------------------------------------------------------------------- PNG checks (no PIL) --
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def png_ok(path, size=None):
    """True if the file is a complete PNG (signature, IHDR, IEND) with the expected (w, h)."""
    try:
        n = os.path.getsize(path)
        if n < 67:
            return False
        with open(path, "rb") as fh:
            head = fh.read(33)
            fh.seek(-12, 2)
            tail = fh.read(12)
        if head[:8] != PNG_SIG or head[12:16] != b"IHDR" or tail[4:8] != b"IEND":
            return False
        w, h = struct.unpack(">II", head[16:24])
        if zlib.crc32(head[12:29]) & 0xFFFFFFFF != struct.unpack(">I", head[29:33])[0]:
            return False
        return size is None or (w, h) == tuple(size)
    except OSError:
        return False


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, indent=1)
    os.replace(tmp, path)


def log(dirpath, msg):
    with open(os.path.join(dirpath, "render.log"), "a") as fh:
        fh.write(f"{now()}  {msg}\n")
    print(msg, flush=True)


# ------------------------------------------------------------------------------- device setup --
def setup_device(bpy, device="CPU", hiprt=False, gpu_denoise=True, threads=0):
    """Select the Cycles compute device. AMD: device='HIP' (+ hiprt=True for hardware ray tracing)."""
    scn = bpy.context.scene
    if device.upper() == "CPU":
        scn.cycles.device = "CPU"
        scn.render.threads_mode = "FIXED" if threads else "AUTO"
        if threads:
            scn.render.threads = threads
        return "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = device.upper()
    if hasattr(prefs, "use_hiprt"):
        prefs.use_hiprt = bool(hiprt)
    prefs.get_devices()
    used = []
    for d in prefs.devices:
        d.use = d.type == device.upper()          # GPU only (the 5600X would slow a 7700 XT down)
        if d.use:
            used.append(d.name)
    if not used:
        raise RuntimeError(f"No {device} device found. Check the GPU driver and Blender's GPU support.")
    scn.cycles.device = "GPU"
    if hasattr(scn.cycles, "denoising_use_gpu"):
        scn.cycles.denoising_use_gpu = bool(gpu_denoise)
    return f"{device}{'+RT' if hiprt else ''}: " + ", ".join(used)


def apply_profile(bpy, profile):
    """Per-shot overrides, e.g. {"samples": 16, "adaptive_threshold": 0.02, "resolution": [1080, 1920],
    "max_bounces": 6, "persistent_data": true, "engine": "CYCLES", "volume_step_rate": 2.0}."""
    scn = bpy.context.scene
    c = scn.cycles
    if "engine" in profile:
        scn.render.engine = profile["engine"]
    if "resolution" in profile:
        scn.render.resolution_x, scn.render.resolution_y = profile["resolution"]
        scn.render.resolution_percentage = 100
        scn.render.line_thickness = 0.8 * profile["resolution"][0] / 540
    for k, attr in (("samples", "samples"), ("adaptive_threshold", "adaptive_threshold"),
                    ("adaptive_min_samples", "adaptive_min_samples"), ("max_bounces", "max_bounces"),
                    ("diffuse_bounces", "diffuse_bounces"), ("glossy_bounces", "glossy_bounces"),
                    ("volume_step_rate", "volume_step_rate"), ("texture_limit", "texture_limit_render")):
        if k in profile:
            setattr(c, attr, profile[k])
    if "denoise" in profile:
        c.use_denoising = bool(profile["denoise"])
    if "persistent_data" in profile:
        scn.render.use_persistent_data = bool(profile["persistent_data"])
    if profile.get("eevee_samples") and scn.render.engine == "BLENDER_EEVEE":
        scn.eevee.taa_render_samples = profile["eevee_samples"]


# -------------------------------------------------------------------------------------- render --
def render_frames(bpy, out_dir, kind="beauty", frames=None, retries=2, mist_setup=None, settings=None, device_desc=""):
    """Render the open scene's frames into out_dir/kind/f_####.png, resumably. Returns (done, failed)."""
    scn = bpy.context.scene
    d = os.path.join(out_dir, kind)
    os.makedirs(d, exist_ok=True)
    f0, f1 = frames or (scn.frame_start, scn.frame_end)
    size = (int(scn.render.resolution_x * scn.render.resolution_percentage / 100),
            int(scn.render.resolution_y * scn.render.resolution_percentage / 100))
    mpath = os.path.join(d, "manifest.json")
    man = json.load(open(mpath)) if os.path.exists(mpath) else {}
    man.update({"shot": os.path.basename(os.path.normpath(out_dir)), "kind": kind, "blend": bpy.data.filepath,
                "frames": [f0, f1], "size": list(size), "settings": settings or {}, "device": device_desc,
                "started": man.get("started", now())})
    man.setdefault("done", {})
    man["failed"] = {}
    if kind == "mist" and mist_setup:
        mist_setup(scn)
    scn.render.image_settings.file_format = "PNG"
    scn.render.use_overwrite = True
    scn.render.use_placeholder = False
    todo = []
    for f in range(f0, f1 + 1):
        p = os.path.join(d, f"f_{f:04d}.png")
        if png_ok(p, size):
            man["done"].setdefault(str(f), {"bytes": os.path.getsize(p), "ms": None})
        else:
            if os.path.exists(p):                                  # partial / corrupt / wrong size: redo
                os.replace(p, p + ".bad")
                log(d, f"frame {f}: invalid existing file quarantined as .bad")
            man["done"].pop(str(f), None)
            todo.append(f)
    write_json(mpath, man)
    log(d, f"{man['shot']}/{kind}: {f1 - f0 + 1 - len(todo)} verified, {len(todo)} to render"
           + (f", resuming at {todo[0]}" if todo else "") + f" [{device_desc}]")
    for f in todo:
        p = os.path.join(d, f"f_{f:04d}.png")
        tmp = os.path.join(d, f"_tmp_{f:04d}.png")
        for attempt in range(retries + 1):
            t = time.time()
            try:
                scn.frame_set(f)
                scn.render.filepath = tmp
                bpy.ops.render.render(write_still=True)
                if not png_ok(tmp, size):
                    raise RuntimeError("written frame failed verification")
                os.replace(tmp, p)
                ms = int((time.time() - t) * 1000)
                man["done"][str(f)] = {"bytes": os.path.getsize(p), "ms": ms}
                man["failed"].pop(str(f), None)
                man["updated"] = now()
                write_json(mpath, man)
                log(d, f"frame {f} ok {ms} ms")
                break
            except Exception as e:                                  # noqa: BLE001 — log everything, keep going
                man["failed"][str(f)] = f"{type(e).__name__}: {e}"
                write_json(mpath, man)
                log(d, f"frame {f} attempt {attempt + 1} FAILED: {e}\n{traceback.format_exc()}")
    done = len(man["done"])
    log(d, f"{man['shot']}/{kind}: finished pass, {done}/{f1 - f0 + 1} done, {len(man['failed'])} failed")
    return done, man["failed"]


# -------------------------------------------------------------------------------- status/verify --
def scan(frames_root, quarantine=False):
    rows = []
    for shot in sorted(os.listdir(frames_root)):
        for kind in ("beauty", "mist"):
            d = os.path.join(frames_root, shot, kind)
            mpath = os.path.join(d, "manifest.json")
            if not os.path.isdir(d):
                continue
            man = json.load(open(mpath)) if os.path.exists(mpath) else {}
            f0, f1 = man.get("frames", [0, -1])
            size = man.get("size")
            pngs = sorted(x for x in os.listdir(d) if x.startswith("f_") and x.endswith(".png"))
            if f1 < f0 and pngs:                                   # no manifest: infer the range from files
                f0, f1 = int(pngs[0][2:6]), int(pngs[-1][2:6])
            bad, missing = [], []
            for f in range(f0, f1 + 1):
                p = os.path.join(d, f"f_{f:04d}.png")
                if not os.path.exists(p):
                    missing.append(f)
                elif not png_ok(p, size):
                    bad.append(f)
                    if quarantine:
                        os.replace(p, p + ".bad")
            ms = [v["ms"] for v in man.get("done", {}).values() if v.get("ms")]
            rows.append((shot, kind, f1 - f0 + 1, len(missing), len(bad), (missing + bad + [None])[0],
                         (sum(ms) / len(ms) / 1000) if ms else None, len(man.get("failed", {}))))
    print(f"{'shot':18} {'kind':6} {'total':>5} {'miss':>5} {'bad':>4} {'next':>5} {'s/frame':>8} {'failed':>6}")
    for r in rows:
        print(f"{r[0]:18} {r[1]:6} {r[2]:5} {r[3]:5} {r[4]:4} {str(r[5] if r[5] is not None else '-'):>5} "
              f"{(f'{r[6]:.1f}' if r[6] else '-'):>8} {r[7]:6}")
    return rows


# ------------------------------------------------------------------------------------------ CLI --
def main(argv):
    ap = argparse.ArgumentParser(prog="render_manager")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("--blend", help="open this .blend first (when run as a module, not via blender -b file)")
    r.add_argument("--out", required=True, help="shot output dir, e.g. <episode>/blender/frames/s01_village")
    r.add_argument("--kind", default="beauty", choices=("beauty", "mist"))
    r.add_argument("--frames", help="first-last (default: scene range)")
    r.add_argument("--device", default="CPU", help="CPU | HIP | CUDA | OPTIX | ONEAPI | METAL")
    r.add_argument("--hiprt", action="store_true", help="AMD hardware ray tracing (RDNA2+, Blender 5.1 default)")
    r.add_argument("--no-gpu-denoise", action="store_true")
    r.add_argument("--profile", help="JSON file of per-shot render profiles")
    r.add_argument("--shot", help="profile key (default: the out dir name)")
    r.add_argument("--retries", type=int, default=2)
    r.add_argument("--mist", action="store_true", help="apply the episode mist (depth) override for kind=mist")
    s = sub.add_parser("status")
    s.add_argument("frames_root")
    v = sub.add_parser("verify")
    v.add_argument("frames_root")
    a = ap.parse_args(argv)
    if a.cmd == "status":
        scan(a.frames_root)
        return 0
    if a.cmd == "verify":
        scan(a.frames_root, quarantine=True)
        return 0
    import bpy
    if a.blend:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
    prof = {}
    if a.profile:
        allp = json.load(open(a.profile))
        prof = dict(allp.get("default", {}))
        prof.update(allp.get(a.shot or os.path.basename(os.path.normpath(a.out)), {}))
        apply_profile(bpy, prof)
    desc = setup_device(bpy, a.device, a.hiprt, not a.no_gpu_denoise)
    mist = None
    if a.kind == "mist" and a.mist:
        here = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, os.path.normpath(os.path.join(here, "..", "..", "videos", "vela-poc-archive-002")))
        import build_poc
        mist = build_poc.mist_mode
    frames = tuple(int(x) for x in a.frames.split("-")) if a.frames else None
    done, failed = render_frames(bpy, a.out, a.kind, frames, a.retries, mist, prof, desc)
    return 1 if failed else 0


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    sys.exit(main(args))
