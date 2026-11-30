"""
Stage 3 test renders (low-res).

    python vela_preview3.py <vela_v3.blend> <outdir> [jobs...]
    jobs: run jog explore objects reactions holo walkto index transform
"""
import bpy, math, os, sys, json
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vela_rig as VR  # noqa: E402
import vela_motion as VM  # noqa: E402
import vela_index as IDX  # noqa: E402

R = math.radians
BLEND, OUT = sys.argv[1], sys.argv[2]
JOBS = sys.argv[3:]
os.makedirs(OUT, exist_ok=True)
REPORT = os.path.join(OUT, "report.json")


def report(key, val):
    d = json.load(open(REPORT)) if os.path.exists(REPORT) else {}
    d[key] = val
    json.dump(d, open(REPORT, "w"), indent=1)


def load(outfit=0, samples=8):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(BLEND))
    s = bpy.context.scene
    s.cycles.samples = samples
    s.render.line_thickness = 1.3
    s.render.fps = 24
    arm = bpy.data.objects["VELA_Rig"]
    arm.pose.bones["root"]["outfit"] = outfit
    VR.reset_pose(arm)
    return s, arm


def cam(s, loc, rot, ortho, res):
    c = s.camera
    c.location, c.rotation_euler = Vector(loc), rot
    c.data.ortho_scale = ortho
    s.render.resolution_x, s.render.resolution_y = res


def anim(s, name, f0, f1, step=1):
    s.frame_start, s.frame_end, s.frame_step = f0, f1, step
    s.render.filepath = f"{OUT}/{name}/f_"
    bpy.ops.render.render(animation=True)
    print("ANIM", name, flush=True)


def prop_box(at, size=(0.12, 0.12, 0.16), mat="brass"):
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=size[0] * 0.7, radius2=size[0] * 0.35, depth=size[2],
                                    location=(at[0], at[1], at[2] + size[2] / 2))
    o = bpy.context.active_object
    o.data.materials.append(bpy.data.materials[mat])
    return o


def pedestal(at, h=0.9):
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.17, depth=h, location=(at[0], at[1], h / 2))
    o = bpy.context.active_object
    o.data.materials.append(bpy.data.materials["sole"])
    return o


SIDE = ((10, 0, 0.95), (R(90), 0, R(90)))
FRONT = ((0, -10, 0.95), (R(90), 0, 0))


def locomotion(name, act, cycle, cycles=3):
    s, arm = load(outfit=1)
    VM.build_nla(arm, [[(act, 0, cycles)]])
    n = cycle * cycles
    st = VM.bake_root_motion(arm, 0, n)
    VM.bake_secondary(arm, 0, n)
    report(name, {"travel_per_cycle_m": round(st["travel_m"] / cycles, 3),
                  "speed_m_s": round(st["travel_m"] / (n / 24), 2),
                  "foot_slip_on_ground_m": VM.measure_foot_slip(arm, 0, n)})
    cam(s, *SIDE, 2.6, (480, 440))
    VM.follow_camera(s.camera, arm, 0, n, SIDE[0])
    anim(s, name, cycle, 2 * cycle - 1)


def job_run():
    locomotion("run", "VELA_run", 16)


def job_jog():
    locomotion("jog", "VELA_jog", 20)


def standing(name, acts, yaw=25, outfit=0, step=3, ortho=2.2, extra=None):
    s, arm = load(outfit=outfit)
    t, f = [], 0
    for a in acts:
        t.append((a, f))
        f += int(bpy.data.actions[a].frame_range[1] - bpy.data.actions[a].frame_range[0]) + 1
    VM.build_nla(arm, [t])
    VM.set_root_yaw_keys(arm, [(0, yaw)])
    VM.bake_root_motion(arm, 0, f)
    VM.bake_secondary(arm, 0, f)
    if extra:
        extra(s, arm, f)
    report(name, {"frames": f, "foot_slip_on_ground_m": VM.measure_foot_slip(arm, 0, f)})
    cam(s, *FRONT, ortho, (400, 440))
    anim(s, name, 0, f - 1, step)


def job_explore():
    standing("explore", ["VELA_look_around", "VELA_look_up", "VELA_idle_breathe"], yaw=20, outfit=1)


def job_reactions():
    standing("reactions", ["VELA_react_discovery", "VELA_react_startle", "VELA_inspect"], yaw=30)


def job_holo():
    def extra(s, arm, f):
        VM.key_index(arm, 0, holo=0.0)
        VM.key_index(arm, 10, holo=1.0)
        ic = arm.pose.bones["index_ctrl"]
        for fr, off in ((0, (0, 0, 0)), (10, (0.08, -0.42, -0.12))):
            ic.location = VR.world_vec_to_local(arm, "index_ctrl", off)
            ic.keyframe_insert("location", frame=fr)
    standing("holo", ["VELA_holo_interact"], yaw=-20, outfit=1, step=2, extra=extra)


def job_objects():
    s, arm = load(outfit=0)
    VM.build_nla(arm, [[("VELA_pick_hold_place", 0)]])
    VM.set_root_yaw_keys(arm, [(0, 30)])
    VM.bake_root_motion(arm, 0, 132)
    act = bpy.data.actions["VELA_pick_hold_place"]
    s.frame_set(0)
    M = arm.matrix_world @ arm.pose.bones["root"].matrix
    obj_w = M @ Vector(act["object_rest_root_space"])
    pedestal((obj_w.x, obj_w.y), h=obj_w.z)
    o = prop_box((obj_w.x, obj_w.y, obj_w.z))
    VM.attach_prop(o, arm, "prop.R", act["grab_frame"], act["release_frame"], 0, 132)
    s.frame_set(64)
    hand = arm.matrix_world @ arm.pose.bones["hand.R"].tail
    report("objects", {"hand_at_hold_world": [round(x, 3) for x in hand],
                       "foot_slip_on_ground_m": VM.measure_foot_slip(arm, 0, 132)})
    cam(s, *FRONT, 2.2, (400, 440))
    anim(s, "objects", 0, 131, 3)


def job_walkto():
    """Walk toward an environmental target marked by the Index waypoint, stop, inspect it."""
    s, arm = load(outfit=1)
    target = (1.6, -2.6)
    strips, yaw, fend, start_xy = VM.walk_to(0, (0, 0), target, stop_short=0.75)
    strips.append(("VELA_inspect", fend))
    VM.build_nla(arm, [strips])
    VM.set_root_yaw_keys(arm, [(0, yaw)])
    VM.bake_root_motion(arm, 0, fend + 96, start=start_xy)
    VM.bake_secondary(arm, 0, fend + 96)
    s.frame_set(fend)
    p = arm.matrix_world @ arm.pose.bones["root"].head
    report("walkto", {"target": target, "stopped_at": [round(p.x, 2), round(p.y, 2)],
                      "dist_to_target_m": round(math.hypot(p.x - target[0], p.y - target[1]), 2),
                      "foot_slip_on_ground_m": VM.measure_foot_slip(arm, 0, fend + 96)})
    wp = arm.pose.bones["index_waypoint"]
    rest = arm.data.bones["index_waypoint"].head_local
    wp.location = VR.world_vec_to_local(arm, "index_waypoint", Vector((target[0], target[1], 0)) - rest)
    wp.keyframe_insert("location", frame=0)
    VM.key_index(arm, 0, waypoint=1.0)
    VM.key_index(arm, fend - 6, waypoint=1.0)
    VM.key_index(arm, fend + 4, waypoint=0.0)
    VM.index_fly_to(arm, 6, 40, (target[0] - 0.2, target[1] - 0.3, 1.5))
    pedestal(target, 0.9)
    prop_box((target[0], target[1], 0.9))
    cam(s, (target[0] / 2 + 0.3, -10, 0.95), (R(90), 0, 0), 4.4, (480, 440))
    anim(s, "walkto", 0, fend + 95, 4)


def job_index():
    """Identify an object, show a bound hologram diagram, then a holographic scene transition."""
    s, arm = load(outfit=1)
    VM.build_nla(arm, [[("VELA_idle_breathe", 0)], [("VELA_index_scan", 6)]])
    VM.set_root_yaw_keys(arm, [(0, 25)])
    VM.bake_root_motion(arm, 0, 150)
    s.frame_set(0)
    t = arm.matrix_world @ arm.pose.bones["index_target"].head
    pedestal((t.x, t.y), 0.9)
    prop_box((t.x, t.y, 0.9))
    IDX.set_idcard("Bronze Astrolabe", "c. 150 BCE · Alexandria", HERE)
    for f, v in ((0, 0.0), (34, 0.0), (44, 1.0), (84, 1.0), (92, 0.0)):
        VM.key_index(arm, f, identify=v)
    # a bound hologram diagram: orbit rings floating beside her
    mat = IDX.holo_material("holo_orbits", strength=3.0)
    for r in (0.22, 0.36):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.006, major_segments=16, minor_segments=4,
                                         location=(t.x + 0.55, t.y + 0.2, 1.55))
        o = bpy.context.active_object
        o.data.materials.append(mat)
        o.rotation_euler = (R(70), 0, 0)
        IDX.bind_to_index(o, arm, "diagram")
    for f, v in ((0, 0.0), (90, 0.0), (100, 1.0), (124, 1.0)):
        VM.key_index(arm, f, diagram=v)
    for f, v in ((120, 0.0), (148, 1.0)):
        VM.key_index(arm, f, transition=v)
    cam(s, (t.x / 2 + 0.25, -10, 1.0), (R(90), 0, 0), 2.8, (440, 440))
    anim(s, "index", 0, 149, 3)


def job_transform():
    s, arm = load(outfit=0)
    VM.build_nla(arm, [[("VELA_idle_breathe", 0)]])
    VM.set_root_yaw_keys(arm, [(0, 15)])
    VM.bake_root_motion(arm, 0, 60)
    VM.outfit_transform(arm, 12, 1, dur=30)
    cam(s, *FRONT, 2.2, (360, 440))
    anim(s, "transform", 0, 59, 2)


def job_lipsync():
    """Head close-up: audio-driven lip sync + tone performance on the Archive 002 narration."""
    import vela_perform as PF
    poc = os.path.join(HERE, "..", "..", "videos", "vela-poc-archive-002", "assets")
    audio, words = os.path.join(poc, "narration_poc.wav"), json.load(open(os.path.join(poc, "words_poc.json")))
    s, arm = load(outfit=1, samples=8)
    VM.build_nla(arm, [[("VELA_idle_breathe", 0), ("VELA_idle_breathe", 192)]])
    shot = arm.animation_data.action
    tones = [(0.0, 5.22, "curious"), (5.22, 9.84, "cautious"), (9.84, 99, "analytical")]
    looks = [(0.0, 3.85, "camera"), (3.85, 5.35, "up_left"), (5.35, 7.9, "camera"), (7.9, 9.6, "left"),
             (9.6, 99, "camera")]
    names = PF.perform(arm, audio, words, fps=24, tones=tones, looks=looks, gestures="none", name="LS")
    PF.add_tracks(arm, names)
    arm.animation_data.action = shot
    VM.set_root_yaw_keys(arm, [(0, 0)])
    VM.bake_root_motion(arm, 0, 351)
    for o in bpy.data.objects:
        if o.name.startswith("INDEX"):
            o.hide_render = True
    cam(s, (0, -10, VR.HC - 0.02), (R(90), 0, 0), 0.62, (360, 360))
    s.render.line_thickness = 1.6
    anim(s, "lipsync", 0, 351)


for j in JOBS:
    globals()["job_" + j]()
