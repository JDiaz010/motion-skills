"""
Stage 2 approval previews (low-res).

    python vela_preview2.py <vela_v2.blend> <outdir> [jobs...]
    jobs: coat_turn coat_extra walk idle narrate coat_walk coat_turnanim coat_sit index cloth
"""
import bpy, math, os, sys, json
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vela_rig as VR  # noqa: E402
import vela_motion as VM  # noqa: E402
import vela_actions as VA  # noqa: E402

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
    if arm.animation_data:
        arm.animation_data.action = None
    VR.reset_pose(arm)
    return s, arm


def cam(s, loc, rot, ortho, res):
    c = s.camera
    c.location, c.rotation_euler = Vector(loc), rot
    c.data.ortho_scale = ortho
    s.render.resolution_x, s.render.resolution_y = res


def still(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path, flush=True)


def anim(s, name, f0, f1, step=1):
    s.frame_start, s.frame_end, s.frame_step = f0, f1, step
    s.render.filepath = f"{OUT}/{name}/f_"
    bpy.ops.render.render(animation=True)
    print("ANIM", name, flush=True)


def stand(arm, yaw=0):
    VR.reset_pose(arm)
    VR.set_pose(arm, VA.idle_pose(0.0))
    VR.set_hips_drop(arm, 0.0)
    VR.set_hips_drop(arm, -VR.ground_offset(arm))
    arm.pose.bones["root"].rotation_quaternion = VR.world_rot_to_local(
        arm, "root", Euler((0, 0, R(yaw)), "ZYX").to_quaternion())


FRONT = ((0, -10, 0.92), (R(90), 0, 0))


def job_coat_turn():
    s, arm = load(outfit=1, samples=12)
    cam(s, *FRONT, 2.0, (380, 640))
    for name, yaw in (("front", 0), ("q34", 45), ("side", 90), ("q34back", 135), ("back", 180)):
        stand(arm, yaw)
        still(f"{OUT}/coat_{name}.png")


def job_coat_extra():
    s, arm = load(outfit=1, samples=12)
    cam(s, *FRONT, 2.0, (380, 640))
    cc = arm.pose.bones["coat_ctrl"]
    stand(arm, 30)
    cc["wind"], cc["wind_dir"] = 1.6, 20
    s.frame_set(12)
    still(f"{OUT}/coat_wind.png")
    cc["wind"] = 0.0
    for name in ("sit", "crouch"):
        VR.reset_pose(arm)
        act = {"sit": "VELA_sit_down", "crouch": "VELA_crouch_down"}[name]
        VM.build_nla(arm, [[(act, 0)]])
        s.frame_set(40)
        arm.pose.bones["index_ctrl"]["follow_body"] = 1.0
        for yaw in (30, 110):
            VM.set_root_yaw_keys(arm, [(0, yaw)])
            s.frame_set(40)
            box = seat(arm, yaw) if name == "sit" else None
            still(f"{OUT}/coat_{name}_{yaw}.png")
            if box:
                bpy.data.objects.remove(box)


def seat(arm, yaw):
    bpy.context.view_layer.update()
    z = (arm.matrix_world @ arm.pose.bones["thigh.L"].head).z - 0.1
    bpy.ops.mesh.primitive_cube_add(size=1)
    b = bpy.context.active_object
    b.data.materials.append(bpy.data.materials["leather_dk"])
    rear = Vector((0, 0.12, 0))
    rear.rotate(Euler((0, 0, R(yaw))))
    b.scale = (0.5, 0.42, z)
    b.location = (rear.x, rear.y, z / 2)
    b.rotation_euler = (0, 0, R(yaw))
    return b


def walk_shot(arm, outfit_cycles=2):
    VM.build_nla(arm, [[("VELA_walk", 0, outfit_cycles)]])
    st = VM.bake_root_motion(arm, 0, 24 * outfit_cycles)
    return st


def job_walk():
    s, arm = load(outfit=0)
    st = walk_shot(arm, 2)
    report("walk", {"travel_per_24f_cycle_m": round(st["travel_m"] / 2, 3),
                    "foot_slip_on_ground_m": VM.measure_foot_slip(arm, 0, 48)})
    cam(s, (10, 0, 0.95), (R(90), 0, R(90)), 2.5, (480, 440))
    VM.follow_camera(s.camera, arm, 0, 48, (10, 0, 0.95))
    anim(s, "walk_side", 24, 47)


def job_idle():
    s, arm = load(outfit=0)
    VM.build_nla(arm, [[("VELA_idle_breathe", 0)]])
    VM.bake_root_motion(arm, 0, 191)
    report("idle", {"foot_slip_on_ground_m": VM.measure_foot_slip(arm, 0, 191)})
    cam(s, (0, -10, 0.95), (R(90), 0, 0), 2.0, (340, 440))
    arm.pose.bones["root"].rotation_quaternion = VR.world_rot_to_local(
        arm, "root", Euler((0, 0, R(20)), "ZYX").to_quaternion())
    VM.set_root_yaw_keys(arm, [(0, 20)])
    anim(s, "idle", 0, 191, 2)


def job_narrate():
    """walk -> stop -> present (conversational, look at object/camera) -> resume walking."""
    s, arm = load(outfit=0)
    VM.build_nla(arm, [
        [("VELA_walk_start", 0), ("VELA_walk", 12, 2), ("VELA_walk_stop", 60), ("VELA_idle_breathe", 80),
         ("VELA_walk_start", 272), ("VELA_walk", 284, 1)],   # resume on the idle loop boundary
        [("VELA_layer_talk_arms_R", 12, 1, "REPLACE", 6, 6),
         ("VELA_layer_talk_arms", 84, 1, "REPLACE", 10, 12)],
        [("VELA_layer_talk_head", 0, 1, "COMBINE", 0, 0)],
    ])
    VM.set_root_yaw_keys(arm, [(0, -30)])
    st = VM.bake_root_motion(arm, 0, 308)
    report("narrate", {"travel_m": round(st["travel_m"], 3),
                       "foot_slip_on_ground_m": VM.measure_foot_slip(arm, 0, 308)})
    # a low-poly "artifact" she turns to present (on her right)
    bpy.context.view_layer.update()
    scn = bpy.context.scene
    scn.frame_set(130)
    p = arm.matrix_world @ arm.pose.bones["root"].head
    right = Vector((-math.cos(R(-30)), -math.sin(R(-30)), 0))
    fwd = Vector((math.sin(R(-30)), -math.cos(R(-30)), 0))
    artifact(p + right * 0.75 + fwd * 0.35)
    cam(s, (0, -10, 0.95), (R(90), 0, 0), 2.3, (460, 440))
    VM.follow_camera(s.camera, arm, 0, 308, (0, -10, 0.95), smooth=18)
    anim(s, "walk_narrate", 0, 307, 2)


def artifact(at):
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.16, depth=0.9, location=(at.x, at.y, 0.45))
    ped = bpy.context.active_object
    ped.data.materials.append(bpy.data.materials["sole"])
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.09, radius2=0.04, depth=0.22,
                                    location=(at.x, at.y, 1.01))
    vase = bpy.context.active_object
    vase.data.materials.append(bpy.data.materials["brass"])
    return ped, vase


def job_coat_walk():
    s, arm = load(outfit=1)
    VM.build_nla(arm, [[("VELA_walk_start", 0), ("VELA_walk", 12, 3), ("VELA_walk_stop", 84),
                        ("VELA_idle_breathe", 104)]])
    VM.set_root_yaw_keys(arm, [(0, -40)])
    VM.bake_root_motion(arm, 0, 140)
    report("coat_walk_start_stop", {"foot_slip_on_ground_m": VM.measure_foot_slip(arm, 0, 140)})
    VM.bake_secondary(arm, 0, 140)
    cam(s, (0, -10, 0.95), (R(90), 0, 0), 2.3, (460, 440))
    VM.follow_camera(s.camera, arm, 0, 140, (0, -10, 0.95), smooth=14)
    anim(s, "coat_walk", 0, 139, 2)
    VR.reset_pose(arm)
    s2, arm = load(outfit=1)
    walk_shot(arm, 2)
    VM.bake_secondary(arm, 0, 48)
    cam(s2, (10, 0, 0.95), (R(90), 0, R(90)), 2.5, (480, 440))
    VM.follow_camera(s2.camera, arm, 0, 48, (10, 0, 0.95))
    anim(s2, "coat_walk_side", 24, 47)


def job_coat_turnanim():
    s, arm = load(outfit=1)
    VM.build_nla(arm, [[("VELA_idle_breathe", 0), ("VELA_turn_step_L", 12), ("VELA_idle_breathe", 36),
                        ("VELA_turn_step_L", 52), ("VELA_idle_breathe", 76)]])
    VM.set_root_yaw_keys(arm, [(0, 0), (12, 0), (30, 95), (52, 95), (70, 190), (110, 190)])
    VM.bake_root_motion(arm, 0, 110)
    VM.bake_secondary(arm, 0, 110)
    cam(s, (0, -10, 0.95), (R(90), 0, 0), 2.1, (420, 440))
    anim(s, "coat_turn", 0, 109, 2)


def job_coat_sit():
    s, arm = load(outfit=1)
    VM.build_nla(arm, [[("VELA_idle_breathe", 0), ("VELA_sit_down", 16)]])
    VM.set_root_yaw_keys(arm, [(0, 55)])
    ic = arm.pose.bones["index_ctrl"]
    for f, v in ((0, 0.0), (16, 0.0), (40, 1.0)):
        ic["follow_body"] = v
        ic.keyframe_insert('["follow_body"]', frame=f)
    VM.bake_root_motion(arm, 0, 75)
    VM.bake_secondary(arm, 0, 75)
    s.frame_set(75)
    seat(arm, 55)
    cam(s, (0, -10, 0.85), (R(90), 0, 0), 2.1, (420, 440))
    anim(s, "coat_sit", 0, 75, 2)


def job_index():
    s, arm = load(outfit=1)
    VM.build_nla(arm, [[("VELA_idle_breathe", 0)],
                       [("VELA_layer_talk_head", 0, 1, "COMBINE")],
                       [("VELA_index_scan", 10), ("VELA_index_holo", 112)]])
    VM.set_root_yaw_keys(arm, [(0, 25)])
    VM.bake_root_motion(arm, 0, 215)
    VM.bake_secondary(arm, 0, 215)
    bpy.context.view_layer.update()
    t = arm.matrix_world @ arm.pose.bones["index_target"].head
    artifact(Vector((t.x, t.y, 0)))
    cam(s, (-0.25, -10, 1.0), (R(90), 0, 0), 2.6, (500, 440))
    anim(s, "index", 0, 215, 3)


def job_cloth():
    """Smoke test only: the optional cinematic cloth path must bake without errors."""
    s, arm = load(outfit=1)
    walk_shot(arm, 1)
    VM.enable_cinematic_cloth(arm)
    s.frame_start, s.frame_end = 0, 24
    cl = bpy.data.objects["OBS_CoatPanels"].modifiers["Cloth"]
    cl.point_cache.frame_start, cl.point_cache.frame_end = 0, 24
    for f in range(0, 25):
        s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.objects["OBS_CoatPanels"].evaluated_get(dg).to_mesh()
    report("cloth_smoke", {"frames": 25, "verts": len(me.vertices), "ok": True})
    cam(s, (10, 0, 0.95), (R(90), 0, R(90)), 2.5, (360, 330))
    VM.follow_camera(s.camera, arm, 0, 24, (10, 0, 0.95))
    s.frame_set(20)
    still(f"{OUT}/cloth_smoke_f20.png")


for j in JOBS:
    globals()["job_" + j]()
