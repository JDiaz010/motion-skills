"""
benchmark — time and quality of render settings on representative frames (cloud CPU or local GPU).

    blender -b --python production/render/benchmark.py -- --episode videos/archive-003-before-santa \
        --shots s01_village:60,s04_myra_walk:50,s10_book:40 --res 1080x1920 \
        --variants ref_cpu64,cpu16,cpu8,hip16,hiprt16,hiprt8,eevee --out bench_out
    (cloud: python production/render/benchmark.py -- ... with the bpy module)

Each variant renders the same frames; results go to <out>/results.csv with seconds per frame and image
quality against the reference variant (the first one): PSNR (dB, higher is better; > 40 is visually identical
for these flat-shaded scenes) and mean absolute error in 8-bit levels. Variants are defined in VARIANTS below.
"""
import os, sys, time, json, csv, argparse

VARIANTS = {
    # name: (device, hiprt, settings)
    "ref_cpu64": ("CPU", False, {"samples": 64, "adaptive": False, "denoise": True}),
    "cpu32": ("CPU", False, {"samples": 32, "adaptive": True, "threshold": 0.02, "denoise": True}),
    "cpu16": ("CPU", False, {"samples": 16, "adaptive": True, "threshold": 0.02, "denoise": True}),
    "cpu8": ("CPU", False, {"samples": 8, "adaptive": True, "threshold": 0.03, "denoise": True}),
    "cpu16_nofs": ("CPU", False, {"samples": 16, "adaptive": True, "threshold": 0.02, "denoise": True, "freestyle": False}),
    "cpu16_b3": ("CPU", False, {"samples": 16, "adaptive": True, "threshold": 0.02, "denoise": True, "bounces": 3}),
    "ref_hip64": ("HIP", True, {"samples": 64, "adaptive": False, "denoise": True}),
    "hip16": ("HIP", False, {"samples": 16, "adaptive": True, "threshold": 0.02, "denoise": True}),
    "hiprt16": ("HIP", True, {"samples": 16, "adaptive": True, "threshold": 0.02, "denoise": True}),
    "hiprt32": ("HIP", True, {"samples": 32, "adaptive": True, "threshold": 0.01, "denoise": True}),
    "hiprt8": ("HIP", True, {"samples": 8, "adaptive": True, "threshold": 0.03, "denoise": True}),
    "eevee": ("EEVEE", False, {"eevee_samples": 32}),
    "eevee64": ("EEVEE", False, {"eevee_samples": 64}),
}


def configure(bpy, name, res):
    dev, hiprt, s = VARIANTS[name]
    scn = bpy.context.scene
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.resolution_percentage = 100
    scn.render.line_thickness = 0.8 * res[0] / 540
    scn.render.use_freestyle = s.get("freestyle", True)
    scn.render.use_persistent_data = True
    if dev == "EEVEE":
        import ctypes.util
        if sys.platform.startswith("linux") and not ctypes.util.find_library("EGL"):
            raise RuntimeError("EEVEE needs a GPU/EGL context (not available on this machine)")
        scn.render.engine = "BLENDER_EEVEE"
        scn.eevee.taa_render_samples = s["eevee_samples"]
        for attr, val in (("use_shadows", True), ("use_raytracing", True), ("use_volumetric_shadows", True)):
            if hasattr(scn.eevee, attr):
                setattr(scn.eevee, attr, val)
        return "EEVEE (GPU)"
    scn.render.engine = "CYCLES"
    c = scn.cycles
    c.samples = s["samples"]
    c.use_adaptive_sampling = s.get("adaptive", True)
    c.adaptive_threshold = s.get("threshold", 0.02)
    c.use_denoising = s.get("denoise", True)
    if "bounces" in s:
        c.max_bounces = s["bounces"]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import render_manager as RM
    return RM.setup_device(bpy, dev, hiprt)


def write_csv(out, rows):
    with open(os.path.join(out, "results.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["shot", "frame", "variant", "device", "seconds", "psnr_db", "mean_abs_8bit"])
        w.writeheader()
        w.writerows(rows)


def load_png(bpy, path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    a = np.array(img.pixels[:], dtype=np.float32).reshape(img.size[1], img.size[0], 4)[..., :3]
    bpy.data.images.remove(img)
    return a


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--shots", required=True, help="shot:frame,shot:frame")
    ap.add_argument("--res", default="1080x1920")
    ap.add_argument("--variants", default="ref_cpu64,cpu16,cpu8")
    ap.add_argument("--out", default="bench_out")
    a = ap.parse_args(argv)
    import bpy, numpy as np
    res = tuple(int(x) for x in a.res.split("x"))
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    rows, ref_name = [], a.variants.split(",")[0]
    for sf in a.shots.split(","):
        shot, frame = sf.split(":")
        for v in a.variants.split(","):
            if v not in VARIANTS:
                print("unknown variant", v); continue
            bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.abspath(a.episode), "blender", "scenes", f"{shot}.blend"))
            try:
                desc = configure(bpy, v, res)
            except Exception as e:                                     # e.g. no HIP device in the cloud
                rows.append({"shot": shot, "frame": frame, "variant": v, "device": f"unavailable: {e}"}); continue
            scn = bpy.context.scene
            scn.frame_set(int(frame))
            p = os.path.join(out, f"{shot}_{frame}_{v}.png")
            scn.render.filepath = p
            try:
                if VARIANTS[v][0] != "CPU":
                    bpy.ops.render.render(write_still=True)           # GPU warm-up (kernel compile, shaders)
                t = time.time()
                bpy.ops.render.render(write_still=True)
                sec = time.time() - t
                if not os.path.exists(p):
                    raise RuntimeError("no image written")
            except Exception as e:                                     # e.g. EEVEE without a GPU (cloud)
                rows.append({"shot": shot, "frame": frame, "variant": v, "device": f"unavailable: {e}"}); continue
            rows.append({"shot": shot, "frame": frame, "variant": v, "device": desc, "seconds": round(sec, 2)})
            print(f"BENCH {shot}:{frame} {v:12} {sec:7.2f} s  [{desc}]", flush=True)
            write_csv(out, rows)                                       # incremental: a hard crash loses nothing
    for r in rows:                                                     # quality vs the reference variant
        refp = os.path.join(out, f"{r['shot']}_{r['frame']}_{ref_name}.png")
        p = os.path.join(out, f"{r['shot']}_{r['frame']}_{r['variant']}.png")
        if "seconds" in r and os.path.exists(refp) and os.path.exists(p):
            A, B = load_png(bpy, refp), load_png(bpy, p)
            mse = float(((A - B) ** 2).mean())
            r["psnr_db"] = round(10 * np.log10(1.0 / max(mse, 1e-12)), 1)
            r["mean_abs_8bit"] = round(float(np.abs(A - B).mean()) * 255, 2)
    write_csv(out, rows)
    print("RESULTS", os.path.join(out, "results.csv"))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
