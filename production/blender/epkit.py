"""
epkit — shared Blender toolkit for Unknown Archive episodes with VELA (9:16; 30 fps by default,
set EP_FPS before importing, e.g. os.environ.setdefault("EP_FPS", "24") in the episode shots.py).

Every episode keeps only its cut list and shot functions in `<episode>/blender/shots.py`:

    import os, sys
    _DIR = os.path.dirname(os.path.abspath(__file__))     # not HERE: the star import rebinds HERE
    sys.path.insert(0, os.path.join(_DIR, "..", "..", "..", "production", "blender"))
    from epkit import *                       # helpers below + bpy/bmesh/math/Vector/...
    SHOTS = {"s01_name": (t0, t1), ...}       # narration seconds
    configure(_DIR, SHOTS)                    # episode dir = _DIR/..: public/narration.mp3, src/data/words.json
    def s01_name(): ...                       # build one shot, end with finish(name, arm, cam[, points])
    if __name__ == "__main__":
        main(globals())

Commands (from the episode folder):
    RES=360x640 python blender/shots.py build <shot|all>      (RES=1080x1920 for the final)
    python blender/shots.py render <shot|all> [beauty|mist|both]
Extracted unchanged from Archive 002 (`videos/archive-002-vela/blender/shots.py`), where it was proven.
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Euler, noise

KIT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(KIT, "..", ".."))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(ROOT, "characters", "vela"))
sys.path.insert(0, os.path.join(ROOT, "videos", "vela-poc-archive-002"))   # environment builders (approved PoC)
import vela_rig as VR  # noqa: E402
import vela_motion as VM  # noqa: E402
import vela_index as IDX  # noqa: E402
import vela_perform as PF  # noqa: E402
import vela_actions as VA  # noqa: E402
import build_archivist as BA  # noqa: E402
import build_poc as POC  # noqa: E402
import polish as PL  # noqa: E402

R = math.radians
FPS = int(os.environ.get("EP_FPS", "30"))
TS = FPS / 24                      # actions are authored at 24 fps
RES = tuple(int(x) for x in os.environ.get("RES", "360x640").split("x"))
lin, link, mesh_obj, mat_basic, glow_sprite = POC.lin, POC.link, POC.mesh_obj, POC.mat_basic, POC.glow_sprite

HERE = EP = AUDIO = None
WORDS, SHOTS = [], {}


def configure(blender_dir, shots, audio="public/narration.mp3", words="src/data/words.json"):
    """Bind the kit to one episode (its blender/ folder and cut list)."""
    global HERE, EP, AUDIO, WORDS, SHOTS
    HERE = os.path.abspath(blender_dir)
    EP = os.path.normpath(os.path.join(HERE, ".."))
    AUDIO = os.path.join(EP, audio)
    WORDS[:] = json.load(open(os.path.join(EP, words)))
    SHOTS.clear()
    SHOTS.update(shots)


def nframes(name):
    t0, t1 = SHOTS[name]
    return int(round((t1 - t0) * FPS))


# ------------------------------------------------------------------ helpers --
def open_asset():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "characters", "vela", "vela_v3.blend"))
    arm = bpy.data.objects["VELA_Rig"]
    VR.reset_pose(arm)
    arm.pose.bones["root"]["outfit"] = 1          # The Observer for the episode
    return bpy.context.scene, arm


def hide_character(arm):
    for o in bpy.data.objects:
        if o.parent == arm or o == arm:
            o.hide_render = True
            if o.animation_data:
                for d in o.animation_data.drivers:
                    if d.data_path == "hide_render":
                        d.mute = True


def mountains(seed=3, r0=140, r1=210, hmin=10, hmax=38, color="#0c1527"):
    """Two jagged low-poly ridge rings for depth and atmospheric perspective."""
    rnd = random.Random(seed)
    mat = mat_basic(f"poc_ridge_{seed}", color, 1.0)
    for k, (r, hm) in enumerate(((r0, hmax), (r1, hmax * 1.4))):
        bm = bmesh.new()
        n = 72
        base = [bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n) - 6, -2))
                for i in range(n)]
        top = []
        for i in range(n):
            a = 2 * math.pi * i / n
            rr = r + rnd.uniform(-8, 8)
            top.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a) - 6, rnd.uniform(hmin, hm))))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((base[i], base[j], top[j], top[i]))
        o = mesh_obj(f"POC_Ridge_{seed}_{k}", bm, [mat])
    return mat


def polish_lights(arm, cam, face_energy=55.0, index_energy=26.0):
    """Soft camera-side face light, stronger cyan Index rim, Index kept clear of the lens."""
    L = bpy.data.lights.new("Face_Soft", "SPOT")
    L.energy, L.color = face_energy * 1.35, lin("#f3e4cc")
    L.spot_size, L.spot_blend, L.shadow_soft_size = R(30), 0.95, 0.9
    o = bpy.data.objects.new("Face_Soft", L)
    link(o, "POC_Lights")
    o.parent = cam
    o.location = (0.45, 0.55, 0.0)
    c = o.constraints.new("TRACK_TO")
    c.target, c.subtarget, c.track_axis, c.up_axis = arm, "head", "TRACK_NEGATIVE_Z", "UP_Y"
    il = bpy.data.objects.get("Index_Light")
    if il:
        il.data.energy = index_energy
    ic = arm.pose.bones["index_ctrl"]
    lim = ic.constraints.new("LIMIT_DISTANCE")
    lim.name = "keep_off_lens"
    lim.target, lim.limit_mode, lim.distance = cam, "LIMITDIST_OUTSIDE", 1.4


def make_camera(lens=30):
    for o in [o for o in bpy.data.objects if o.type == "CAMERA"]:
        bpy.data.objects.remove(o)
    cd = bpy.data.cameras.new("EP_Cam")
    cd.lens, cd.sensor_fit, cd.sensor_height = lens, "VERTICAL", 24
    cd.clip_start, cd.clip_end = 0.05, 3000
    cam = bpy.data.objects.new("EP_Cam", cd)
    link(cam, "POC_Lights")
    bpy.context.scene.camera = cam
    tgt = bpy.data.objects.new("EP_CamTarget", None)
    link(tgt, "POC_Lights")
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    for o in bpy.data.objects:
        if o.name.endswith(("_Halo", "_Corona")):
            h = o.constraints.new("TRACK_TO")
            h.target, h.track_axis, h.up_axis = cam, "TRACK_Z", "UP_Y"
    return cam, tgt


def key_camera(cam, tgt, keys):
    """keys: [(frame, cam_pos, target_pos)] — smooth, no overshoot."""
    for f, p, t in keys:
        cam.location = Vector(p)
        cam.keyframe_insert("location", frame=f)
        tgt.location = Vector(t)
        tgt.keyframe_insert("location", frame=f)
    for o in (cam, tgt):
        for fc in VR.action_fcurves(o.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def root_pos(arm, f):
    bpy.context.scene.frame_set(f)
    return arm.matrix_world @ arm.pose.bones["root"].head


def head_pos(arm, f):
    bpy.context.scene.frame_set(f)
    return arm.matrix_world @ arm.pose.bones["head"].head


def body(arm, strips, yaw_keys, n, start_xy=(0, 0), secondary=True):
    VM.build_nla(arm, [strips], time_scale=TS)
    shot = arm.animation_data.action
    VM.set_root_yaw_keys(arm, yaw_keys)
    return shot


def perform(arm, shot_action, t0, t1, tones, looks, start_xy, n, gestures="none", arms_keys=None):
    words = [w for w in WORDS if w["t"] >= t0 - 0.25 and w["t"] < t1 + 0.1]
    ad = arm.animation_data
    if arms_keys:
        ad.action = None
        arms_keys()
        act = VR.finish_action(arm, "EP_arms")
        tr = ad.nla_tracks.new()
        st = tr.strips.new("EP_arms", int(act.frame_range[0]), act)
        if hasattr(st, "action_slot") and len(act.slots):
            st.action_slot = act.slots[0]
        st.blend_in, st.blend_out = 6, 8
    if words:
        names = PF.perform(arm, AUDIO, words, fps=FPS, start=-int(round(t0 * FPS)), tones=tones, looks=looks,
                           gestures=gestures, name="EP_perf")
        PF.add_tracks(arm, names)
    ad.action = shot_action
    VM.bake_root_motion(arm, 0, n, start=start_xy)
    VM.bake_secondary(arm, 0, n)


def present_arms(arm, t0, beats):
    """Open-hand presenting toward something ahead, small beats on given narration seconds."""
    def fn():
        REST = VA.REST
        PRES, PRES_B = ((-42, -14, 0), (-34, 0, 72)), ((-46, -14, 0), (-40, 0, 74))
        bones = [b for b in VR.BODY_BONES if b.split(".")[0] in ("upper_arm", "forearm", "hand", "fingers",
                                                                  "finger_index", "thumb")]
        def k(f, Rp, hands=("relaxed", "open")):
            p = BA.P(BA.arm("L", *REST["L"]), BA.arm("R", *Rp), hands=hands)
            VA.key_pose(arm, {kk: v for kk, v in p.items() if VR.JOINT2BONE.get(kk) in bones}, f, bones, plant=False)
        F = lambda t: int(round((t - t0) * FPS))
        a, b = beats[0], beats[-1]
        k(F(a - 0.55), REST["R"], ("relaxed", "relaxed"))
        k(F(a), PRES)
        for t in beats[1:-1]:
            k(F(t) - 4, PRES); k(F(t) + 3, PRES_B); k(F(t) + 12, PRES)
        k(F(b + 0.4), PRES)
        k(F(b + 1.0), REST["R"], ("relaxed", "relaxed"))
    return fn


def finish(name, arm, cam, extra_points=None):
    """Exclude environment from ink lines, set render, export face/labels screen data, save."""
    scn = bpy.context.scene
    PL.detail_moons()
    n0 = nframes(name)
    if arm and any(o.parent == arm and not o.hide_render for o in bpy.data.objects if o.type == "MESH"):
        PL.ground_vela(arm, n0)
        PL.add_rim(arm, cam)
    env = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(
        ("TIDE_", "SIM_", "POC_", "Sky", "CITY_", "SEA_", "BEACH_", "TURT_", "SPACE_", "ECL_", "MET_", "moon",
         "ENV_"))]
    IDX.exclude_from_outlines(env)
    scn.render.resolution_x, scn.render.resolution_y = RES
    scn.render.resolution_percentage = 100
    scn.render.fps = FPS
    n = nframes(name)
    scn.frame_start, scn.frame_end = 0, n - 1
    # preview: 10 samples; final: 16 samples + adaptive sampling + OIDN. Verified at 1080x1920:
    # 16 vs 32 samples differ by 0.18/255 mean (flat-shaded low-poly converges fast), at ~half the time.
    scn.cycles.samples = 10 if RES[0] < 600 else 16
    scn.cycles.use_adaptive_sampling = True
    scn.cycles.adaptive_threshold = 0.02
    scn.cycles.use_denoising = True
    scn.cycles.max_bounces, scn.cycles.diffuse_bounces, scn.cycles.glossy_bounces = 6, 2, 2
    scn.cycles.transparent_max_bounces = 12
    scn.render.film_transparent = False
    scn.render.line_thickness = 0.8 * RES[0] / 540
    scn.view_settings.view_transform = "Standard"
    scn.render.image_settings.file_format = "PNG"
    from bpy_extras.object_utils import world_to_camera_view
    data = []
    for f in range(n):
        scn.frame_set(f)
        def scr(p):
            v = world_to_camera_view(scn, cam, Vector(p))
            return [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), round(v.z, 2)]
        row = {"f": f}
        if arm and not arm.hide_render and any(o.parent == arm and not o.hide_render for o in bpy.data.objects):
            row["face"] = scr(arm.matrix_world @ arm.pose.bones["head"].head + Vector((0, 0, 0.08)))
        if extra_points:
            for k, fn in extra_points.items():
                row[k] = scr(fn())
            row["diagram"] = round(float(arm.pose.bones["index_ctrl"]["diagram"]), 3) if arm else 0
        data.append(row)
    os.makedirs(os.path.join(EP, "src", "data", "plates"), exist_ok=True)
    t0, t1 = SHOTS[name]
    json.dump({"shot": name, "t0": t0, "t1": t1, "fps": FPS, "frames": data},
              open(os.path.join(EP, "src", "data", "plates", f"{name}.json"), "w"))
    os.makedirs(os.path.join(HERE, "scenes"), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "scenes", f"{name}.blend"), compress=True)
    print("BUILT", name, n, "frames")


def night_env(arm):
    POC.build_world()
    POC.build_ground()
    PL.flatten_play_area()
    POC.build_sky_moons()
    mountains()
    PL.midground()
    POC.build_lights(arm)
    bpy.data.objects["Sim_Glow"].hide_render = True


# --------------------------------------------------------------------- shots --

def water(name, level_keys, size=120, y0=0.0, color="#1d4170", wave=0.07):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=90, y_segments=90, size=size)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, y0, 0))
    m = mat_basic(name + "_m", color, 0.22)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Metallic"].default_value = 0.3
    o = mesh_obj(name, bm, [m])
    wv = o.modifiers.new("Wave", "WAVE")
    wv.height, wv.width, wv.speed, wv.narrowness = wave, 1.6, 0.06, 1.2
    for f, z in level_keys:
        o.location.z = z
        o.keyframe_insert("location", index=2, frame=f)
    return o



def space_world():
    w = POC.build_world()
    nt = w.node_tree
    sep = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeSeparateXYZ")
    mr = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeMapRange" and abs(n.inputs["From Min"].default_value + 0.05) < 1e-4)
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -3.0, -2.0   # whole sphere = deep night
    hz = [n for n in nt.nodes if n.bl_idname == "ShaderNodeMapRange" and abs(n.inputs["From Min"].default_value - 0.02) < 1e-4][0]
    hz.inputs["From Min"].default_value, hz.inputs["From Max"].default_value = -2.0, -1.5   # stars everywhere
    return w


def space_scene(arm, n):
    space_world()
    hide_character(arm)
    pivot, earth, moons = POC.build_sim()
    for o in list(bpy.data.objects):
        if o.name.startswith(("POC_Dais", "POC_Column", "SIM_EarthHalo")):
            bpy.data.objects.remove(o)
    pivot.location = (0, 0, 0)
    pivot.rotation_euler = (R(62), 0, 0)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color = 3.0, lin("#fff4e2")
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (-Vector((-30, 6, 12))).to_track_quat("-Z", "Y").to_euler()
    link(so, "POC_Lights")
    amb = bpy.data.lights.new("Amb", "SUN")
    amb.energy, amb.color = 0.25, lin("#5470a8")
    ao = bpy.data.objects.new("Amb", amb)
    ao.rotation_euler = (R(20), R(-30), 0)
    link(ao, "POC_Lights")
    # unstable rings: wobble
    for rn in ("SIM_Moon_I_Ring", "SIM_Moon_II_Ring"):
        r = bpy.data.objects[rn]
        for f in range(0, n + 1, 10):
            k = 1 + 0.05 * math.sin(f * 0.21 + len(rn)) * min(1, f / 40)
            r.scale = (k, 2 - k, 1)
            r.keyframe_insert("scale", frame=f)
    return pivot, earth, moons



def mist_mode(scn):
    POC.mist_mode(scn)


def render(name, kind):
    """Resumable, verified, frame-by-frame render with a manifest (production/render/render_manager.py).
    Device: env EP_DEVICE (CPU default; HIP on an AMD GPU, EP_HIPRT=1 for hardware ray tracing)."""
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "scenes", f"{name}.blend"))
    sys.path.insert(0, os.path.join(ROOT, "production", "render"))
    import render_manager as RM
    dev = os.environ.get("EP_DEVICE", "CPU")
    desc = RM.setup_device(bpy, dev, os.environ.get("EP_HIPRT") == "1")
    RM.render_frames(bpy, os.path.join(HERE, "frames", name), kind, mist_setup=mist_mode if kind == "mist" else None,
                     device_desc=desc)
    print("RENDERED", name, kind, flush=True)



def still(name, frames):
    """Render chosen frames of a built shot (look development, representative stills)."""
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "scenes", f"{name}.blend"))
    scn = bpy.context.scene
    d = os.path.join(HERE, "frames", name, "stills")
    os.makedirs(d, exist_ok=True)
    for f in frames:
        scn.frame_set(f)
        scn.render.filepath = os.path.join(d, f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("STILL", scn.render.filepath, flush=True)


def main(g):
    """CLI: build/render shots defined in the calling module's globals `g`."""
    args = [a for a in sys.argv[1:] if not a.endswith(".py")]
    cmd, which = args[0], args[1]
    names = list(SHOTS) if which == "all" else which.split(",")
    for nm in names:
        if cmd == "build":
            g[nm]()
        elif cmd == "render":
            kinds = ["beauty", "mist"] if (len(args) < 3 or args[2] == "both") else [args[2]]
            for k in kinds:
                render(nm, k)
        elif cmd == "still":                     # still <shot> <f1,f2,...> -> frames/<shot>/stills/f_####.png
            still(nm, [int(x) for x in args[2].split(",")])
