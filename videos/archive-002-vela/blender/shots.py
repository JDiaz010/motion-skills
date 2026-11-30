"""
Archive 002 × VELA — Blender shots (30 fps, timed to the original narration).

    python shots.py build  <shot|all>    -> scenes/<shot>.blend + ../src/data/plates/<shot>.json
    python shots.py render <shot|all> [beauty|mist|both]
    python shots.py post   <shot|all>    -> ../public/blender/<shot>/f_####.png  (haze + gentle bloom)
    RES=360x640 (preview, default) or RES=1080x1920 (final)

Every shot is cut to exact narration seconds (t0, t1). Character actions were authored at 24 fps and
play through NLA at x1.25 so motion keeps its real-time speed at 30 fps. Lip sync, blinks, eyes, head and
face come from vela_perform on the episode's own narration audio and word timings.
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(EP, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "characters", "vela"))
sys.path.insert(0, os.path.join(ROOT, "videos", "vela-poc-archive-002"))
import vela_rig as VR  # noqa: E402
import vela_motion as VM  # noqa: E402
import vela_index as IDX  # noqa: E402
import vela_perform as PF  # noqa: E402
import vela_actions as VA  # noqa: E402
import build_archivist as BA  # noqa: E402
import build_poc as POC  # noqa: E402
import polish as PL  # noqa: E402   (cinematic polish pass)

R = math.radians
FPS = 30
TS = 30 / 24
AUDIO = os.path.join(EP, "public", "narration.mp3")
WORDS = json.load(open(os.path.join(EP, "src", "data", "words.json")))
RES = tuple(int(x) for x in os.environ.get("RES", "360x640").split("x"))
lin, link, mesh_obj, mat_basic, glow_sprite = POC.lin, POC.link, POC.mesh_obj, POC.mat_basic, POC.glow_sprite

SHOTS = {  # name: (t0, t1)  — narration seconds
    "s02_beautiful": (5.40, 9.84),
    "s03_gravity": (9.84, 14.16),
    "s05_flood": (21.00, 25.32),
    "s07_eclipse": (26.96, 29.33),
    "s08_turtles": (29.33, 32.28),
    "s09_danger": (32.28, 35.80),
    "s10a_escape": (35.80, 40.30),
    "s10b_collide": (40.30, 42.52),
    "s11_stable": (42.52, 46.92),
    "s12_disaster": (46.92, 50.08),
    "s13_question": (50.08, 52.40),
}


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
        ("TIDE_", "SIM_", "POC_", "Sky", "CITY_", "SEA_", "BEACH_", "TURT_", "SPACE_", "ECL_", "MET_", "moon"))]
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
def s02_beautiful():
    name = "s02_beautiful"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    night_env(arm)
    cam, tgt = make_camera(32)
    polish_lights(arm, cam)
    shot = body(arm, [("VELA_walk", 0, 2), ("VELA_walk_stop", 60), ("VELA_idle_breathe", 85)], [(0, 0)], n)
    perform(arm, shot, t0, t1, [(0, 7.2, "curious"), (7.2, 99, "cautious")],
            [(0, 6.0, "camera"), (6.0, 7.15, "up_left"), (7.15, 99, "camera")], (1.0, -1.0), n)
    keys = []
    for f in (0, 50, 95, n - 1):
        p = root_pos(arm, f)
        push = min(1.0, f / (n - 1))
        keys.append((f, p + Vector((0.85 - 0.15 * push, -2.55 + 0.45 * push, 1.05)), p + Vector((0, 0, 1.52))))
    key_camera(cam, tgt, keys)
    finish(name, arm, cam)


def s03_gravity():
    """Presenter frame: VELA faces camera; the planetary simulation floats above/behind her shoulder."""
    name = "s03_gravity"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    night_env(arm)
    bpy.data.objects["Sim_Glow"].hide_render = False
    pivot, earth, moons = POC.build_sim()
    POC.build_tide_viz(arm, pivot, moons)
    LIFT = Vector((0, 0, 0.62))
    SIMc = POC.SIM + LIFT
    pivot.location = SIMc
    bpy.data.objects["TIDE_Axis"].location = SIMc
    for o in bpy.data.objects:
        if o.name.startswith("SIM_EarthHalo"):
            o.location += LIFT
        if o.name == "poc_cloud" or o.name.startswith("SIM_Clouds"):
            o.data.materials[0] = mat_basic("poc_cloud_soft", "#b9c6da", 1.0)
    hold = bpy.data.objects["SIM_Moon_I_Orbit"]
    hold.animation_data_clear()
    hold.rotation_euler[2] = 0.35
    hold.keyframe_insert("rotation_euler", index=2, frame=0)
    hold.rotation_euler[2] = 0.62
    hold.keyframe_insert("rotation_euler", index=2, frame=n)
    # she stands in front of the simulation, facing the camera
    yaw = -150.0
    face = Vector((math.sin(R(yaw)), -math.cos(R(yaw)), 0))
    right = Vector((-math.cos(R(yaw)), -math.sin(R(yaw)), 0))
    P = SIMc.copy(); P.z = 0
    P = P + face * 1.45 + right * 0.55
    cam, tgt = make_camera(30)
    polish_lights(arm, cam, face_energy=50)
    shot = body(arm, [("VELA_idle_breathe", 0)], [(0, yaw)], n)

    def arms():
        REST = VA.REST
        PRES, PRES_B = ((-28, -46, 0), (-26, 0, 70)), ((-32, -50, 0), (-30, 0, 72))
        bones = [b for b in VR.BODY_BONES if b.split(".")[0] in ("upper_arm", "forearm", "hand", "fingers",
                                                                  "finger_index", "thumb")]
        def k(f, Rp, hands=("relaxed", "open")):
            p = BA.P(BA.arm("L", *REST["L"]), BA.arm("R", *Rp), hands=hands)
            VA.key_pose(arm, {kk: v for kk, v in p.items() if VR.JOINT2BONE.get(kk) in bones}, f, bones, plant=False)
        F = lambda t: int(round((t - t0) * FPS))
        k(F(9.9), REST["R"], ("relaxed", "relaxed"))
        k(F(10.4), PRES); k(F(11.0), PRES_B); k(F(11.5), PRES)
        k(F(12.1), PRES_B); k(F(12.7), PRES); k(F(13.5), PRES_B); k(F(14.1), PRES)
    perform(arm, shot, t0, t1, [(0, 99, "analytical")],
            [(0, 10.3, "camera"), (10.3, 11.3, "up_right"), (11.3, 12.8, "camera"), (12.8, 13.6, "up_right"),
             (13.6, 99, "camera")], (P.x, P.y), n, arms_keys=arms)
    F = lambda t: int(round((t - t0) * FPS))
    scn.frame_set(0)
    root_m = arm.matrix_world @ arm.pose.bones["root"].matrix
    tb = arm.pose.bones["index_target"]
    tb.location = VR.world_vec_to_local(arm, "index_target", root_m.inverted() @ SIMc -
                                        arm.data.bones["index_target"].head_local)
    tb.keyframe_insert("location", frame=0)
    hover = SIMc + face * 0.95 + right * 0.15 + Vector((0, 0, -0.05))
    VM.index_fly_to(arm, F(10.0), F(11.0), hover, arc=0.25)
    VM.key_index(arm, 0, scan=0.0, diagram=0.0, insignia=0.0, pulse=0.0)
    VM.key_index(arm, F(10.95), scan=0.0, pulse=0.0, insignia=0.0)
    VM.key_index(arm, F(11.1), pulse=1.0, insignia=0.8)
    VM.key_index(arm, F(11.25), scan=1.0)
    VM.key_index(arm, F(11.6), pulse=0.0, insignia=0.35, diagram=0.0)
    VM.key_index(arm, F(12.1), diagram=1.0)
    VM.key_index(arm, F(13.4), scan=1.0)
    VM.key_index(arm, F(13.9), scan=0.3)
    for o in ("INDEX_ScanRing", "INDEX_Holo", "INDEX_HoloFrame", "INDEX_IDCard", "INDEX_Waypoint"):
        ob = bpy.data.objects[o]
        ob.hide_render = True
        if ob.animation_data:
            for dr in ob.animation_data.drivers:
                if dr.data_path == "hide_render":
                    dr.mute = True
    for m in bpy.data.materials:
        if m.name.startswith("tide_shell") and m.node_tree and m.node_tree.animation_data:
            for d in m.node_tree.animation_data.drivers:
                d.driver.expression = "0.1*v"
    h = head_pos(arm, 0)
    mid = h.lerp(SIMc, 0.45)
    c0 = P + face * 3.25 + right * 0.15 + Vector((0, 0, 1.25))
    c1 = P + face * 2.95 + right * 0.12 + Vector((0, 0, 1.3))
    key_camera(cam, tgt, [(0, c0, mid + Vector((0, 0, -0.05))), (n - 1, c1, mid)])
    axis = bpy.data.objects["TIDE_Axis"]
    pts = {"moon": lambda: moons["SIM_Moon_I"].matrix_world.translation,
           "moon2": lambda: moons["SIM_Moon_II"].matrix_world.translation,
           "earth": lambda: SIMc,
           "bulge1": lambda: SIMc + (axis.matrix_world.to_3x3() @ Vector((1, 0, 0))) * POC.EARTH_R * 1.3,
           "bulge2": lambda: SIMc - (axis.matrix_world.to_3x3() @ Vector((1, 0, 0))) * POC.EARTH_R * 1.3}
    finish(name, arm, cam, pts)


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


def s05_flood():
    name = "s05_flood"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    POC.build_world()
    POC.build_sky_moons()
    mountains(seed=5, r0=170, r1=240, hmax=26)
    POC.build_lights(arm)
    bpy.data.objects["Sim_Glow"].hide_render = True
    rnd = random.Random(21)
    wall = mat_basic("city_wall", "#141c2c", 1.0)
    wall2 = mat_basic("city_wall2", "#1b2438", 1.0)
    win = mat_basic("city_win", "#e9b765", 0.6, 1.4, "#f0b860")
    ground = mat_basic("city_ground", "#10182a", 1.0)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=40)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 34, 0.0))
    mesh_obj("CITY_Ground", bm, [ground])
    for i in range(-6, 7):
        for j in range(0, 9):
            if rnd.random() < 0.18:
                continue
            cx, cy = i * 3.4 + rnd.uniform(-0.4, 0.4), 16 + j * 3.6 + rnd.uniform(-0.4, 0.4)
            w, dpt, h = rnd.uniform(1.6, 2.6), rnd.uniform(1.6, 2.6), rnd.uniform(1.5, 7.5) * (1 + j * 0.08)
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1)
            for v in bm.verts:
                v.co = Vector((cx + v.co.x * w, cy + v.co.y * dpt, (v.co.z + 0.5) * h))
            # lit windows on the street-facing side
            for fl in range(int(h / 0.9)):
                for c in range(int(w / 0.55)):
                    if rnd.random() < 0.35:
                        x = cx - w / 2 + 0.3 + c * 0.55
                        z = 0.5 + fl * 0.9
                        y = cy - dpt / 2 - 0.01
                        vs = [bm.verts.new(p) for p in ((x, y, z), (x + 0.22, y, z), (x + 0.22, y, z + 0.34), (x, y, z + 0.34))]
                        f = bm.faces.new(vs)
                        f.material_index = 2
            o = mesh_obj(f"CITY_B_{i}_{j}", bm, [wall if rnd.random() < 0.5 else wall2, wall, win])
    # foreground bluff VELA stands on
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 3.2, v.co.y * 2.6, min(v.co.z * 1.4 - 0.2, 1.06)))   # flat plateau: both feet level
    bmesh.ops.translate(bm, verts=bm.verts, vec=(1.8, 2.2, 0))
    mesh_obj("CITY_Bluff", bm, [mat_basic("city_rock", "#1a2438", 1.0)])
    # waterfront: seawall with today's high-tide mark, promenade lamps
    concrete = mat_basic("city_wall_sea", "#2a3347", 1.0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * 48, 13.3 + v.co.y * 0.6, -0.42 + (v.co.z + 0.5) * 0.77))
    mesh_obj("CITY_Seawall", bm, [concrete])
    goldm = mat_basic("city_tide_mark", "#e3a947", 0.6, 1.2, "#e3a947")
    bm = bmesh.new()
    for k in range(-24, 24):
        x = k * 1.0
        vs = [bm.verts.new(q) for q in ((x, 12.99, 0.02), (x + 0.55, 12.99, 0.02), (x + 0.55, 12.99, 0.06), (x, 12.99, 0.06))]
        bm.faces.new(vs)
    mesh_obj("CITY_TideMark", bm, [goldm])
    lamp = mat_basic("city_lamp", "#ffd391", 0.5, 7.0, "#ffd391")
    post = mat_basic("city_post", "#0d1320", 1.0)
    for k in range(-5, 6):
        x = k * 4.0 + 1.0
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((x + v.co.x * 0.08, 14.1 + v.co.y * 0.08, (v.co.z + 0.5) * 2.3))
        mesh_obj(f"CITY_Post_{k}", bm, [post])
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((x + v.co.x * 0.22, 14.1 + v.co.y * 0.22, 2.35 + v.co.z * 0.16))
        mesh_obj(f"CITY_Lamp_{k}", bm, [lamp])
    # the flood: below today's high-tide mark -> over it on "flooding" -> over the seawall into the streets
    F = lambda t: int(round((t - t0) * FPS))
    water("SEA_Water", [(0, -0.42), (F(21.6), -0.36), (F(22.4), 0.06), (F(23.8), 0.38), (n, 0.5)], size=140, y0=40)
    arm.location = (0, 0, 1.18)
    cam, tgt = make_camera(26)
    polish_lights(arm, cam, face_energy=30)
    shot = body(arm, [("VELA_look_around", 0), ("VELA_idle_breathe", 150)], [(0, 175)], n)
    perform(arm, shot, t0, t1, [(0, 99, "cautious")],
            [(0, 23.2, (0.0, -0.03)), (23.2, 99, "left")], (1.8, 2.6), n)
    p = root_pos(arm, 0)
    key_camera(cam, tgt, [(0, p + Vector((1.5, -3.3, 2.15)), Vector((-0.5, 15.5, 0.6))),
                          (n - 1, p + Vector((1.3, -2.9, 2.0)), Vector((-0.5, 15.5, 0.5)))])
    finish(name, arm, cam, {"tideline": lambda: Vector((-3.0, 12.99, 0.04)),
                            "seawall": lambda: Vector((-3.0, 12.99, 0.35))})


def s07_eclipse():
    name = "s07_eclipse"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    space_world()
    hide_character(arm)
    sun_m = mat_basic("ECL_sun_m", "#fff1d6", 0.5, 12.0)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    sun = mesh_obj("ECL_Sun", bm, [sun_m])
    sun.location = (0, 30, 6)
    halo = glow_sprite("ECL_Corona", 3.1, "#ffe7b8", 0.9)
    halo.location = (0, 31.5, 6)
    moon = POC.faceted_sphere("ECL_MoonII", 1.08, 2, lambda nn: "#2a3550")
    for f, x in ((0, -3.2), (int(n * 0.62), -0.05), (n, 0.05)):
        moon.location = (x, 22, 6 + x * 0.1)
        moon.keyframe_insert("location", frame=f)
    for f, s in ((0, 1.0), (int(n * 0.5), 1.0), (int(n * 0.66), 1.6), (n, 1.75)):
        halo.scale = (s, s, s)
        halo.keyframe_insert("scale", frame=f)
    for f, e in ((0, 12.0), (int(n * 0.6), 9.0), (int(n * 0.68), 3.0), (n, 3.0)):
        sun_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = e
        sun_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    cam, tgt = make_camera(55)
    key_camera(cam, tgt, [(0, (0, 4, 4.6), (0, 26, 6)), (n - 1, (0, 6.5, 4.8), (0, 26, 6))])
    finish(name, None, cam)


def turtle(seed):
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.055, v.co.y * 0.07, v.co.z * 0.025 + 0.025))
    head = bmesh.ops.create_icosphere(bm, subdivisions=0, radius=0.018)["verts"]
    for v in head:
        v.co += Vector((0, -0.08, 0.025))
    for sx, sy in ((1, -1), (-1, -1), (1, 1), (-1, 1)):
        fl = bmesh.ops.create_cube(bm, size=1)["verts"]
        for v in fl:
            v.co = Vector((v.co.x * 0.05 + sx * 0.06, v.co.y * 0.022 + sy * 0.04, v.co.z * 0.008 + 0.012))
    return bm


def s08_turtles():
    name = "s08_turtles"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    POC.build_world()
    POC.build_sky_moons()
    mountains(seed=8, r0=200, r1=260, hmax=18)
    POC.build_lights(arm)
    bpy.data.objects["Sim_Glow"].hide_render = True
    from mathutils import noise
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=60, y_segments=60, size=30)
    for v in bm.verts:
        v.co.z = -0.03 * v.co.y + noise.noise(Vector((v.co.x * 0.3, v.co.y * 0.3, 2))) * 0.05
    mesh_obj("BEACH_Sand", bm, [mat_basic("beach_sand", "#6e675b", 1.0)])
    water("SEA_Shore", [(0, -0.25), (n, -0.23)], size=120, y0=66, color="#1d4170", wave=0.05)
    shell = mat_basic("turt_shell", "#6f7f45", 0.7)
    rnd = random.Random(4)
    for k in range(9):
        o = mesh_obj(f"TURT_{k}", turtle(k), [shell])
        o.scale = (2.7, 2.7, 2.7)
        x0, y0 = rnd.uniform(-0.9, 0.7), rnd.uniform(-1.4, -0.5)
        sp = rnd.uniform(0.22, 0.32)
        for f in range(0, n + 1, 6):
            xx, yy = x0 + 0.03 * math.sin(f * 0.4 + k), y0 + sp * f / FPS
            zz = -0.03 * yy + noise.noise(Vector((xx * 0.3, yy * 0.3, 2))) * 0.05      # same field as the sand
            o.location = (xx, yy, zz - 0.004)
            o.rotation_euler = (0, 0, R(180 + 12 * math.sin(f * 0.5 + k)))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    cam, tgt = make_camera(24)
    polish_lights(arm, cam, face_energy=35)
    shot = body(arm, [("VELA_crouch_down", 0)], [(0, -15)], n)
    ic = arm.pose.bones["index_ctrl"]
    VM.key_index(arm, 0, follow_body=1.0)
    perform(arm, shot, t0, t1, [(0, 99, "curious")], [(0, 99, "down")], (0.55, 0.55), n)
    key_camera(cam, tgt, [(0, (-0.25, -2.55, 0.34), (0.25, 0.6, 0.42)), (n - 1, (-0.2, -2.25, 0.32), (0.25, 0.6, 0.42))])
    finish(name, arm, cam)


def s09_danger():
    name = "s09_danger"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    night_env(arm)
    cam, tgt = make_camera(38)
    polish_lights(arm, cam)
    shot = body(arm, [("VELA_idle_breathe", 0), ("VELA_look_up", 14), ("VELA_idle_breathe", 62)], [(0, 8)], n)
    perform(arm, shot, t0, t1, [(0, 99, "cautious")],
            [(0, 32.7, "camera"), (32.7, 34.4, "up"), (34.4, 99, "camera")], (0.6, -3.0), n)
    # holographic scene transition carries us into space
    F = lambda t: int(round((t - t0) * FPS))
    VM.key_index(arm, 0, transition=0.0)
    VM.key_index(arm, F(35.05), transition=0.0, pulse=0.0)
    VM.key_index(arm, F(35.15), pulse=1.0)
    VM.key_index(arm, n - 1, transition=1.0, pulse=0.3)
    h = head_pos(arm, 0)
    key_camera(cam, tgt, [(0, h + Vector((0.55, -2.8, -0.35)), h + Vector((0, 0, -0.25))),
                          (n - 1, h + Vector((0.3, -1.35, -0.12)), h + Vector((0, 0, -0.05)))])
    finish(name, arm, cam)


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


def s10a_escape():
    name = "s10a_escape"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    pivot, earth, moons = space_scene(arm, n)
    h2 = bpy.data.objects["SIM_Moon_II_Orbit"]
    m2 = moons["SIM_Moon_II"]
    h2.animation_data_clear()
    F = lambda t: int(round((t - t0) * FPS))
    a = 0.6
    for f in range(0, n + 1, 3):
        t = t0 + f / FPS
        esc = max(0.0, (t - 37.7) / (40.3 - 37.7))
        r = POC.M2_ORB * (1 + 0.06 * math.sin(f * 0.25)) + 7.0 * esc ** 2.2
        a += (0.030 / (1 + 3 * esc))
        h2.rotation_euler = (0, 0, a)
        m2.location = (r, 0, 0)
        h2.keyframe_insert("rotation_euler", index=2, frame=f)
        m2.keyframe_insert("location", index=0, frame=f)
    # escape trail (crimson dashes) appears as it leaves
    cam, tgt = make_camera(22)
    key_camera(cam, tgt, [(0, (0.2, -6.4, 2.9), (0, 0, 0.1)), (n - 1, (0.4, -7.4, 3.6), (0, 0.6, 0.4))])
    pts = {"moon": lambda: moons["SIM_Moon_I"].matrix_world.translation,
           "moon2": lambda: m2.matrix_world.translation, "earth": lambda: Vector((0, 0, 0))}
    finish(name, arm, cam, pts)


def s10b_collide():
    name = "s10b_collide"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    pivot, earth, moons = space_scene(arm, n)
    h1, h2 = bpy.data.objects["SIM_Moon_I_Orbit"], bpy.data.objects["SIM_Moon_II_Orbit"]
    m1, m2 = moons["SIM_Moon_I"], moons["SIM_Moon_II"]
    for h in (h1, h2):
        h.animation_data_clear()
    hit = int(round((41.95 - t0) * FPS))
    for f in range(0, n + 1, 2):
        u = min(1.0, f / hit)
        h1.rotation_euler = (0, 0, 1.2 + 0.25 * u)
        h2.rotation_euler = (0, 0, 0.2 + 1.25 * u)
        m2.location = (POC.M2_ORB + (POC.M1_ORB - POC.M2_ORB) * u ** 1.5, 0, 0)
        h1.keyframe_insert("rotation_euler", index=2, frame=f)
        h2.keyframe_insert("rotation_euler", index=2, frame=f)
        m2.keyframe_insert("location", index=0, frame=f)
    for m in (m1, m2):
        m.hide_render = False
        m.keyframe_insert("hide_render", frame=hit - 1)
        m.hide_render = True
        m.keyframe_insert("hide_render", frame=hit + 1)
    flash = glow_sprite("SPACE_Flash", 1.0, "#e0503c", 6.0)
    flash.parent = h1
    flash.location = (POC.M1_ORB, 0, 0)
    for f, s in ((0, 0.001), (hit, 0.001), (hit + 3, 1.4), (n, 0.9)):
        flash.scale = (s, s, s)
        flash.keyframe_insert("scale", frame=f)
    rnd = random.Random(9)
    deb = mat_basic("SPACE_debris_m", "#b8322a", 0.8, 2.0, "#e0503c")
    for k in range(16):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=0, radius=rnd.uniform(0.03, 0.07))
        o = mesh_obj(f"SPACE_Debris_{k}", bm, [deb])
        o.parent = h1
        dv = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.4, 0.4))).normalized()
        for f in (hit, n):
            o.location = Vector((POC.M1_ORB, 0, 0)) + dv * (0.0 if f == hit else rnd.uniform(0.6, 1.4))
            o.keyframe_insert("location", frame=f)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=hit)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=hit + 1)
    cam, tgt = make_camera(22)
    key_camera(cam, tgt, [(0, (0.4, -7.4, 3.6), (0, 0.6, 0.4)), (n - 1, (0.6, -6.6, 3.2), (0.3, 0.8, 0.5))])
    finish(name, arm, cam, {"moon": lambda: m1.matrix_world.translation, "earth": lambda: Vector((0, 0, 0))})


def s11_stable():
    name = "s11_stable"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    night_env(arm)
    cam, tgt = make_camera(24)
    polish_lights(arm, cam, face_energy=40)
    shot = body(arm, [("VELA_walk", 0, 4), ("VELA_walk_stop", 120)], [(0, 95)], n)
    perform(arm, shot, t0, t1, [(0, 99, "expressive")], [(0, 44.6, "up_right"), (44.6, 99, "up")],
            (-2.0, -5.0), n)
    # track her across the ridge (she stays inside the 9:16 safe area) while craning gently up to the moons
    keys = []
    for f in (0, n // 3, 2 * n // 3, n - 1):
        u = f / (n - 1)
        p = root_pos(arm, f)
        keys.append((f, p + Vector((-0.2, -6.4, 0.6 + 0.7 * u)), p + Vector((0.9, 6.0, 1.9 + 3.0 * u))))
    key_camera(cam, tgt, keys)
    finish(name, arm, cam)


def s12_disaster():
    name = "s12_disaster"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    night_env(arm)
    rnd = random.Random(12)
    mm = mat_basic("MET_m", "#e0503c", 0.8, 6.0, "#e0503c")
    for k in range(7):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.0, radius2=0.5, depth=9.0)
        o = mesh_obj(f"MET_{k}", bm, [mm])
        d = Vector((rnd.uniform(-0.5, 0.2), rnd.uniform(-0.2, 0.2), -1)).normalized()
        start = Vector((rnd.uniform(-40, 40), rnd.uniform(-120, -60), rnd.uniform(40, 70)))
        o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()   # bright head leads
        f0 = int(n * rnd.uniform(0.15, 0.6))
        for f, s in ((0, 0.0), (f0, 0.0), (min(n, f0 + 30), 1.0)):
            o.location = start + d * 60 * s
            o.keyframe_insert("location", frame=f)
    red = bpy.data.lights.new("Crimson", "SUN")
    red.color, red.energy = lin("#e0503c"), 0.0
    ro = bpy.data.objects.new("Crimson", red)
    ro.rotation_euler = (R(-60), 0, 0)
    link(ro, "POC_Lights")
    for f, e in ((0, 0.0), (int(n * 0.35), 0.25), (n, 0.7)):
        red.energy = e
        red.keyframe_insert("energy", frame=f)
    cam, tgt = make_camera(26)
    polish_lights(arm, cam, face_energy=40)
    shot = body(arm, [("VELA_look_up", 0), ("VELA_react_startle", 58)], [(0, -20)], n)
    perform(arm, shot, t0, t1, [(0, 99, "cautious")], [(0, 99, "up")], (0.4, -4.0), n)
    h = head_pos(arm, 0)
    key_camera(cam, tgt, [(0, h + Vector((0.75, 3.1, -0.45)), h + Vector((-0.7, -12, 3.4))),
                          (n - 1, h + Vector((0.68, 2.85, -0.42)), h + Vector((-0.7, -12, 3.9)))])
    finish(name, arm, cam)


def s13_question():
    name = "s13_question"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    night_env(arm)
    cam, tgt = make_camera(50)
    polish_lights(arm, cam, face_energy=50)
    shot = body(arm, [("VELA_idle_breathe", 0)], [(0, 0)], n)
    perform(arm, shot, t0, t1, [(0, 99, "expressive")], [(0, 99, "camera")], (0.5, -3.0), n)
    face = arm.pose.bones["face"]
    for f, m in ((0, 0), (n - 14, 0)):
        pass
    h = head_pos(arm, 0)
    key_camera(cam, tgt, [(0, h + Vector((0.18, -1.55, -0.28)), h + Vector((0, 0, 0.06))),
                          (n - 1, h + Vector((0.14, -1.3, -0.24)), h + Vector((0, 0, 0.06)))])
    finish(name, arm, cam)


BUILDERS = {k: globals()[k] for k in SHOTS}


def mist_mode(scn):
    POC.mist_mode(scn)


def render(name, kind):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "scenes", f"{name}.blend"))
    scn = bpy.context.scene
    if kind == "mist":
        mist_mode(scn)
    scn.render.filepath = os.path.join(HERE, "frames", name, kind, "f_")
    scn.render.use_overwrite = False        # resumable: frames already on disk are skipped
    scn.render.use_placeholder = True
    bpy.ops.render.render(animation=True)
    print("RENDERED", name, kind, flush=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.endswith("shots.py")]
    cmd, which = args[0], args[1]
    names = list(SHOTS) if which == "all" else which.split(",")
    for nm in names:
        if cmd == "build":
            BUILDERS[nm]()
        elif cmd == "render":
            kinds = ["beauty", "mist"] if (len(args) < 3 or args[2] == "both") else [args[2]]
            for k in kinds:
                render(nm, k)
