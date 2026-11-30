"""
Low-res test renders of the rigged VELA asset (Stage 1 approval previews).

    python vela_preview.py <vela_base.blend> <outdir> [job ...]
    jobs: turn face gestures deform walk idle narrate   (default: all)
"""
import bpy, math, os, sys
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vela_rig as VR  # noqa: E402

R = math.radians
BLEND, OUT = sys.argv[1], sys.argv[2]
JOBS = sys.argv[3:] or ["turn", "face", "gestures", "deform", "walk", "idle", "narrate"]
os.makedirs(OUT, exist_ok=True)


def load():
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(BLEND))
    s = bpy.context.scene
    s.cycles.samples = 8
    s.render.line_thickness = 1.3
    arm = bpy.data.objects["VELA_Rig"]
    if arm.animation_data:
        arm.animation_data.action = None
    return s, arm


def cam(s, loc, rot, ortho, res):
    c = s.camera
    c.location, c.rotation_euler = loc, rot
    c.data.ortho_scale = ortho
    s.render.resolution_x, s.render.resolution_y = res


def still(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path, flush=True)


def plant(arm):
    VR.set_hips_drop(arm, 0.0)
    VR.set_hips_drop(arm, -VR.ground_offset(arm))


def use_action(arm, act):
    arm.animation_data_create()
    arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and act and len(act.slots):
        arm.animation_data.action_slot = act.slots[0]


def apply_action_frame(arm, name, frame=1):
    """Evaluate a single-frame library action onto the pose (then detach)."""
    use_action(arm, bpy.data.actions[name])
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    # bake evaluated values into the pose so several library actions can stack
    snap = {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.rotation_euler.copy())
            for pb in arm.pose.bones}
    face = arm.pose.bones["face"]
    props = {k: face[k] for k in VR.FACE_PROPS}
    ic = arm.pose.bones["index_ctrl"]
    iprops = {k: ic[k] for k in ("to_palm_L", "to_palm_R")}
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        l, q, e = snap[pb.name]
        pb.location, pb.rotation_quaternion, pb.rotation_euler = l, q, e
    for k, v in props.items():
        face[k] = v
    for k, v in iprops.items():
        ic[k] = v


def set_root_yaw(arm, deg):
    arm.pose.bones["root"].rotation_quaternion = VR.world_rot_to_local(
        arm, "root", Euler((0, 0, R(deg)), "ZYX").to_quaternion())


FRONT = ((0, -10, 0.9), (R(90), 0, 0))


# ---------------------------------------------------------------------------
def job_turn():
    s, arm = load()
    cam(s, *FRONT, 1.95, (300, 600))
    for name, yaw in (("front", 0), ("q34", 45), ("side", 90), ("back", 180)):
        VR.reset_pose(arm, VR.BODY_BONES + ["index_ctrl"])
        apply_action_frame(arm, "VELA_ref_Apose")
        set_root_yaw(arm, yaw)
        plant(arm)
        still(f"{OUT}/turn_{name}.png")


def job_face():
    s, arm = load()
    cam(s, (0, -10, VR.HC + 0.005), (R(90), 0, 0), 0.44, (220, 220))
    for o in bpy.data.objects:
        if o.name.startswith("INDEX"):
            o.hide_render = True
    face = arm.pose.bones["face"]
    for ex in ("neutral", "smile", "delight", "surprise", "skeptical", "thinking", "concern", "determined"):
        VR.reset_pose(arm)
        apply_action_frame(arm, f"VELA_expr_{ex}")
        still(f"{OUT}/face_expr_{ex}.png")
    VR.reset_pose(arm)
    apply_action_frame(arm, "VELA_expr_neutral")
    for m in VR.MOUTHS[:9]:
        face["mouth"] = VR.MOUTHS.index(m)
        still(f"{OUT}/face_vis_{m}.png")
    face["mouth"] = 0
    for nm, b in (("blink_half", 0.5), ("blink_closed", 1.0)):
        face["blink_L"] = face["blink_R"] = b
        still(f"{OUT}/face_{nm}.png")
    face["blink_L"] = face["blink_R"] = 0.0
    lk = arm.pose.bones["look"]
    for nm, v in (("look_left", (0.11, 0, 0)), ("look_right", (-0.11, 0, 0)), ("look_up", (0, 0, 0.1))):
        lk.location = VR.world_vec_to_local(arm, "look", v)
        still(f"{OUT}/face_{nm}.png")


GEST_ROT = {"welcome": 0, "look_there": 30, "explain": 20, "reveal_index": 25, "thinking": 25, "behold": 0}
GEST_EXPR = {"welcome": "smile", "look_there": "surprise", "explain": "talking",
             "reveal_index": "delight", "thinking": "thinking", "behold": "delight"}


def job_gestures():
    s, arm = load()
    cam(s, *FRONT, 1.95, (360, 480))
    s.camera.data.ortho_scale = 1.95
    for g in GEST_ROT:
        VR.reset_pose(arm)
        apply_action_frame(arm, f"VELA_gest_{g}")
        apply_action_frame(arm, f"VELA_expr_{GEST_EXPR[g]}")
        set_root_yaw(arm, GEST_ROT[g])
        plant(arm)
        still(f"{OUT}/gest_{g}.png")


DEFORM = {
    "crouch": dict(hip_L=(-100, -8, 0), hip_R=(-100, -8, 0), knee_L=(130, 0, 0), knee_R=(130, 0, 0),
                   ankle_L=(-30, 0, 0), ankle_R=(-30, 0, 0), spine=(24, 0, 0), chest=(10, 0, 0), head=(-26, 0, 0),
                   shoulder_L=(-55, -10, 0), shoulder_R=(-55, 10, 0), elbow_L=(-35, 0, 0), elbow_R=(-35, 0, 0)),
    "sit": dict(hip_L=(-88, -6, 0), hip_R=(-88, 6, 0), knee_L=(88, 0, 0), knee_R=(88, 0, 0),
                shoulder_L=(-30, -4, 0), shoulder_R=(-30, 4, 0), elbow_L=(-48, 0, 0), elbow_R=(-48, 0, 0),
                spine=(4, 0, 0)),
    "arms_up": dict(shoulder_L=(-165, -10, 0), shoulder_R=(-165, 10, 0), elbow_L=(-20, 0, 0),
                    elbow_R=(-20, 0, 0), chest=(-6, 0, 0), head=(-10, 0, 0)),
    "twist_bend": dict(spine=(18, 8, 22), chest=(10, 6, 20), neck=(0, 0, 10), head=(-6, 0, 12),
                       shoulder_L=(-40, -20, 0), shoulder_R=(20, 10, 0), elbow_L=(-60, 0, 0), elbow_R=(-20, 0, 0),
                       hip_L=(-20, -4, 0), knee_L=(30, 0, 0), ankle_L=(-10, 0, 0), hip_R=(10, 0, 0)),
}


def job_deform():
    s, arm = load()
    cam(s, *FRONT, 1.95, (300, 480))
    s.camera.data.ortho_scale = 1.95
    box = None
    for name, p in DEFORM.items():
        for yaw in (30, 110):
            VR.reset_pose(arm)
            VR.set_pose(arm, p)
            set_root_yaw(arm, yaw)
            plant(arm)
            if name == "sit":
                bpy.context.view_layer.update()
                seat = (arm.matrix_world @ arm.pose.bones["thigh.L"].head).z - 0.09
                if box is None:
                    bpy.ops.mesh.primitive_cube_add(size=1)
                    box = bpy.context.active_object
                    box.data.materials.append(bpy.data.materials["leather_dk"])
                rear = Vector((0, 0.08, 0))
                rear.rotate(Euler((0, 0, R(yaw))))
                box.scale = (0.5, 0.42, seat)
                box.location = (rear.x, rear.y, seat / 2)
                box.rotation_euler = (0, 0, R(yaw))
                box.hide_render = False
            elif box:
                box.hide_render = True
            still(f"{OUT}/deform_{name}_{yaw}.png")


def nla(arm, tracks):
    ad = arm.animation_data
    ad.action = None
    for t in list(ad.nla_tracks):
        ad.nla_tracks.remove(t)
    for name, start, repeat in tracks:
        act = bpy.data.actions[name]
        tr = ad.nla_tracks.new()
        tr.name = name
        st = tr.strips.new(name, start, act)
        if hasattr(st, "action_slot") and len(act.slots):
            st.action_slot = act.slots[0]
        st.repeat = repeat
        st.extrapolation = "NOTHING"


def travel(arm, yaw, speed, f0, f1, camobj=None, cam_off=None):
    """Per-shot root travel along her facing direction (the active action)."""
    rt = arm.pose.bones["root"]
    rt.rotation_quaternion = VR.world_rot_to_local(arm, "root", Euler((0, 0, R(yaw)), "ZYX").to_quaternion())
    fwd = Vector((math.sin(R(yaw)), -math.cos(R(yaw)), 0))
    for f in (f0, f1):
        d = fwd * speed * (f - f0)
        rt.location = VR.world_vec_to_local(arm, "root", d)
        rt.keyframe_insert("location", frame=f)
        rt.keyframe_insert("rotation_quaternion", frame=f)
        if camobj is not None:
            camobj.location = Vector(cam_off) + d
            camobj.keyframe_insert("location", frame=f)
    for fc in VR.action_fcurves(arm.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    if camobj is not None and camobj.animation_data:
        for fc in VR.action_fcurves(camobj.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def anim(s, name, f0, f1, step=1):
    s.frame_start, s.frame_end, s.frame_step = f0, f1, step
    s.render.filepath = f"{OUT}/{name}/f_"
    s.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(animation=True)
    print("ANIM", name, flush=True)


def job_walk():
    s, arm = load()
    act = bpy.data.actions["VELA_walk"]
    speed = act["stride_m_per_24f"] / 24
    VR.reset_pose(arm)
    nla(arm, [("VELA_walk", 0, 2)])
    cam(s, (10, 0, 0.95), (R(90), 0, R(90)), 2.5, (480, 440))
    travel(arm, 0, speed, 0, 48, s.camera, (10, 0, 0.95))
    s.render.fps = 24
    anim(s, "walk_side", 0, 23)


def job_idle():
    s, arm = load()
    VR.reset_pose(arm)
    use_action(arm, bpy.data.actions["VELA_idle_breathe"])
    cam(s, (0, -10, 0.95), (R(90), 0, 0), 2.0, (340, 440))
    set_root_yaw(arm, 20)
    anim(s, "idle", 0, 95, 2)


def job_narrate():
    s, arm = load()
    act = bpy.data.actions["VELA_walk"]
    speed = act["stride_m_per_24f"] / 24
    VR.reset_pose(arm)
    nla(arm, [("VELA_walk", 0, 2), ("VELA_layer_narrate", 0, 1)])
    arm.pose.bones["face"]["eyes_L"] = arm.pose.bones["face"]["eyes_R"] = 0
    cam(s, (0, -10, 0.95), (R(90), 0, 0), 2.0, (420, 440))
    travel(arm, -35, speed, 0, 48, s.camera, (0, -10, 0.95))
    anim(s, "walk_narrate", 0, 47)


if __name__ == "__main__":
    for j in JOBS:
        globals()["job_" + j]()
