"""
Shot-level tools for VELA (reusable across episodes).

  build_nla(arm, tracks)            stack library actions as NLA strips (bottom track first)
  bake_root_motion(arm, f0, f1)     derive root travel from the planted foot -> no foot sliding,
                                    natural speed changes on starts/stops/turns
  bake_secondary(arm, f0, f1)       spring-damper secondary on coat panels + satchel from body
                                    motion (walk, turn, stop); reads coat_ctrl secondary/stiffness
  follow_camera(cam, arm, ...)      smoothed follow cam for previews
  enable_cinematic_cloth(arm)       OPTIONAL full cloth sim on the Observer panels
All results are written as keys on the armature's active action (the shot layer).
"""
import math
import bpy
from mathutils import Vector, Quaternion, Matrix

import vela_rig as VR
import vela_observer as OBS

FPS = 24


def build_nla(arm, tracks, time_scale=1.0):
    """tracks: [[(action, start, repeat, blend_type, blend_in, blend_out), ...], ...] bottom first.
    time_scale: playback length factor for 24-fps-authored actions in another frame rate
    (30 fps episode -> 1.25 keeps the same real-time speed). Start frames are scene frames."""
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = None
    for t in list(ad.nla_tracks):
        ad.nla_tracks.remove(t)
    for i, strips in enumerate(tracks):
        tr = ad.nla_tracks.new()
        tr.name = f"layer_{i}"
        prev = None
        for spec in strips:
            name, start = spec[0], spec[1]
            repeat = spec[2] if len(spec) > 2 else 1
            blend = spec[3] if len(spec) > 3 else "REPLACE"
            bi = spec[4] if len(spec) > 4 else 0
            bo = spec[5] if len(spec) > 5 else 0
            act = bpy.data.actions[name]
            if prev is not None and prev.frame_end > start:      # trim the previous strip to fit
                prev.action_frame_end = prev.action_frame_start + (start - prev.frame_start) / (
                    max(1, prev.repeat) * prev.scale)
            st = tr.strips.new(f"{name}_{start}", int(start), act)
            if time_scale != 1.0:
                st.scale = time_scale
            prev = st
            if hasattr(st, "action_slot") and len(act.slots):
                st.action_slot = act.slots[0]
            st.repeat = repeat
            if time_scale != 1.0:
                st.scale = time_scale
            st.blend_type = blend
            st.extrapolation = "HOLD_FORWARD" if (i == 0 and spec is strips[-1]) else "NOTHING"
            st.blend_in, st.blend_out = bi, bo
    # fresh shot action on top for root travel / secondary bakes
    shot = bpy.data.actions.new("SHOT_layer")
    ad.action = shot
    return shot


def _keyframe_linear(obj):
    if obj.animation_data and obj.animation_data.action:
        for fc in VR.action_fcurves(obj.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def set_root_yaw_keys(arm, keys):
    """keys: [(frame, yaw_deg)] with smooth easing between them."""
    rt = arm.pose.bones["root"]
    from mathutils import Euler
    for f, yaw in keys:
        rt.rotation_quaternion = VR.world_rot_to_local(arm, "root", Euler((0, 0, math.radians(yaw)), "ZYX").to_quaternion())
        rt.keyframe_insert("rotation_quaternion", frame=f, group="root")


def bake_root_motion(arm, f0, f1, start=(0, 0), hyst=0.012, flight=0.03):
    scn = bpy.context.scene
    pb = arm.pose.bones
    rt = pb["root"]
    rt.location = (0, 0, 0)
    rel, rot, low = {}, {}, {}
    for f in range(f0, f1 + 1):
        scn.frame_set(f)
        M = rt.matrix
        Mi = M.inverted()
        rel[f] = {s: Mi @ pb[f"foot.{s}"].head for s in ("L", "R")}
        rot[f] = M.to_3x3()
        low[f] = {s: rel[f][s].z for s in ("L", "R")}
    planted = "L" if low[f0]["L"] <= low[f0]["R"] else "R"
    ground = min(min(v.values()) for v in low.values())
    vel = Vector((0, 0, 0))
    T = Vector((start[0], start[1], 0))
    stats = {"double_support_drift_max": 0.0}
    plant_hist = {}
    for f in range(f0, f1 + 1):
        if f > f0:
            other = "R" if planted == "L" else "L"
            if min(low[f].values()) > ground + flight:          # both feet off the ground: ballistic
                T = T + vel
            else:
                if low[f][other] < low[f][planted] - hyst:
                    planted = other
                step = rot[f - 1] @ rel[f - 1][planted] - rot[f] @ rel[f][planted]
                step.z = 0.0
                vel = step
                T = T + step
            T.z = 0.0
            # drift of the non-planted foot while both are on the ground
            if abs(low[f][other] - low[f][planted]) < 0.01:
                prev = rot[f - 1] @ rel[f - 1][other]
                cur = rot[f] @ rel[f][other]
                d = ((T + cur) - (Tprev + prev)).xy.length
                stats["double_support_drift_max"] = max(stats["double_support_drift_max"], d)
        Tprev = T.copy()
        plant_hist[f] = planted
        rt.location = VR.world_vec_to_local(arm, "root", T)
        rt.keyframe_insert("location", frame=f, group="root")
    stats["travel_m"] = (T - Vector((start[0], start[1], 0))).length
    stats["planted"] = plant_hist
    return stats


def measure_foot_slip(arm, f0, f1, ground_tol=0.012, min_run=3):
    """Max horizontal drift of each foot while it is on the ground (ankle within tol of its lowest)."""
    scn = bpy.context.scene
    pos = {"L": {}, "R": {}}
    for f in range(f0, f1 + 1):
        scn.frame_set(f)
        for s in ("L", "R"):
            pos[s][f] = arm.matrix_world @ arm.pose.bones[f"foot.{s}"].head
    out = {}
    for s in ("L", "R"):
        zmin = min(p.z for p in pos[s].values())
        runs, cur = [], []
        for f in range(f0, f1 + 1):
            if pos[s][f].z <= zmin + ground_tol:
                cur.append(f)
            elif cur:
                runs.append(cur); cur = []
        if cur:
            runs.append(cur)
        slips = [max((pos[s][g] - pos[s][r[0]]).xy.length for g in r) for r in runs if len(r) >= min_run]
        out[s] = round(max(slips), 4) if slips else 0.0
    return out


def _hips_delta(arm, pb):
    rest = arm.data.bones["hips"].matrix_local.to_3x3()
    return (arm.matrix_world.to_3x3() @ pb["hips"].matrix.to_3x3() @ rest.inverted()).normalized()


def bake_secondary(arm, f0, f1):
    scn = bpy.context.scene
    pb = arm.pose.bones
    cc = pb["coat_ctrl"]
    amt, stiff = float(cc["secondary"]), float(cc["stiffness"])
    items = {code: (f"coat_{code}.01", f"coat_{code}.02") for code in OBS.PANELS}
    items["satchel"] = ("satchel", None)
    if "cape_FL" in pb:
        for code in ("FL", "BL", "BR", "FR"):
            items[f"cape_{code}"] = (f"cape_{code}", None)
    for b1, b2 in items.values():
        for b in (b1, b2):
            if b:
                pb[b].rotation_quaternion = (1, 0, 0, 0)
    # pass 1: sample anchors + hips frame
    P, H, FW = {}, {}, {}
    for f in range(f0 - 1, f1 + 2):
        scn.frame_set(max(f0, min(f1, f)))
        Hd = _hips_delta(arm, pb)
        H[f] = Hd
        FW[f] = (Hd @ Vector((0, -1, 0))).xy.normalized()
        P[f] = {k: arm.matrix_world @ pb[b1].head for k, (b1, _) in items.items()}
    # pass 2: integrate springs
    dt = 1.0 / scn.render.fps
    sub = 4
    out = {k: {} for k in items}
    for k, (b1, b2) in items.items():
        is_sat = k == "satchel" or k.startswith("cape_")
        is_cape = k.startswith("cape_")
        w0 = 2 * math.pi * (2.6 if is_cape else 1.9 if is_sat else 1.35) * math.sqrt(stiff)
        w1 = 2 * math.pi * 2.1 * math.sqrt(stiff)
        z0, z1 = (0.22, 0.3) if not is_sat else (0.18, 0.3)
        KA = (0.030 if not is_sat else 0.018 if is_cape else 0.045) * amt
        KV = (0.13 if not is_sat else 0.045 if is_cape else 0.05) * amt
        KW = 0.035 * amt
        if is_cape:
            th = math.radians({"FL": 45, "BL": 135, "BR": 225, "FR": 315}[k[5:]])
            radial = Vector((math.sin(th), -math.cos(th)))
        if not is_sat:
            a0, a1 = OBS.PANELS[k]
            th = math.radians((a0 + a1) / 2)
            radial = Vector((math.sin(th), -math.cos(th)))
        th1 = Vector((0.0, 0.0)); v1 = Vector((0.0, 0.0))
        th2 = Vector((0.0, 0.0)); v2 = Vector((0.0, 0.0))
        for f in range(f0, f1 + 1):
            vel = (P[f + 1][k] - P[f - 1][k]) / (2 * dt)
            acc = (P[f + 1][k] - 2 * P[f][k] + P[f - 1][k]) / (dt * dt)
            Hi = H[f].inverted()
            vl, al = (Hi @ vel).xy, (Hi @ acc).xy
            a_prev, a_next = FW[f - 1], FW[f + 1]
            yaw_rate = math.atan2(a_prev.x * a_next.y - a_prev.y * a_next.x, a_prev.dot(a_next)) / (2 * dt)
            D = -al * KA - vl * KV
            if is_cape:
                D += radial * KW * 0.5 * yaw_rate * yaw_rate
                D.y = min(D.y, 0.12) if k[5] == "F" else D.y      # front edge can't swing into the chest
            if not is_sat:
                D += radial * KW * yaw_rate * yaw_rate
            tgt = Vector((max(-0.6, min(0.6, D.x)), max(-0.9, min(0.9, D.y))))
            for _ in range(sub):
                h = dt / sub
                acc1 = (tgt - th1) * w0 * w0 - v1 * 2 * z0 * w0
                v1 += acc1 * h; th1 += v1 * h
                acc2 = (th1 * 1.0 - th2) * w1 * w1 - v2 * 2 * z1 * w1
                v2 += acc2 * h; th2 += v2 * h
            a = th1.copy()
            b = (th2 - th1) * 1.1 + th1 * 0.35
            if not is_sat:
                # legs block inward/backward motion of the front & inner edges -> limit it
                front = k.startswith("F")
                left = OBS.PANEL_SIDE[k] == "L"
                for vec in (a, b):
                    if front:
                        vec.y = min(vec.y, 0.07)
                    vec.x = max(vec.x, -0.05) if left else min(vec.x, 0.05)
            out[k][f] = (a, b)
    # pass 3: key (rotation about hips-aligned X for back/forward, Y for side)
    for k, (b1, b2) in items.items():
        for f, (a, b) in out[k].items():
            for bn, ang in ((b1, a), (b2, b)):
                if not bn:
                    continue
                q = Quaternion((1, 0, 0), ang.y) @ Quaternion((0, 1, 0), -ang.x)
                pb[bn].rotation_quaternion = VR.world_rot_to_local(arm, bn, q)
                pb[bn].keyframe_insert("rotation_quaternion", frame=f, group="secondary")


def follow_camera(cam, arm, f0, f1, offset, smooth=10):
    scn = bpy.context.scene
    pts = {}
    for f in range(f0, f1 + 1):
        scn.frame_set(f)
        pts[f] = arm.matrix_world @ arm.pose.bones["root"].head
    for f in range(f0, f1 + 1):
        win = [pts[g] for g in range(max(f0, f - smooth), min(f1, f + smooth) + 1)]
        c = sum(win, Vector()) / len(win)
        cam.location = Vector(offset) + Vector((c.x, c.y, 0))
        cam.keyframe_insert("location", frame=f)
    _keyframe_linear(cam)


def enable_cinematic_cloth(arm, quality=6):
    """Optional: true cloth on the Observer panels (pins the hinge row). Off by default."""
    ob = bpy.data.objects["OBS_CoatPanels"]
    vg = ob.vertex_groups.get("coat_pin") or ob.vertex_groups.new(name="coat_pin")
    for v in ob.data.vertices:
        z = v.co.z
        w = 1.0 if z > OBS.HINGE_Z - 0.03 else (0.35 if z > OBS.MID_Z - 0.03 else 0.0)
        if w:
            vg.add([v.index], w, "REPLACE")
    cl = ob.modifiers.get("Cloth") or ob.modifiers.new("Cloth", "CLOTH")
    cl.settings.quality = quality
    cl.settings.mass = 0.4
    cl.settings.vertex_group_mass = "coat_pin"
    cl.settings.pin_stiffness = 1.0
    cl.collision_settings.use_self_collision = False
    for n in ("ARC_Trousers", "ARC_Boots", "VELA_Body"):
        o = bpy.data.objects[n]
        if not any(m.type == "COLLISION" for m in o.modifiers):
            o.modifiers.new("Collision", "COLLISION")
    return cl


# ------------------------------------------------------------------ Stage 3 helpers --
WALK_TRAVEL_PER_CYCLE = 1.132   # measured (Stage 2 review)


WALK_START_STOP_TRAVEL = 0.53  # measured: walk_start + walk_stop together


def walk_to(start_frame, from_xy, to_xy, stop_short=0.55, fps_scale=1.0):
    """Plan a walk toward an environmental target.
    Walks come in whole cycles (1.132 m), so the planner picks the cycle count and returns the
    exact start mark that lands her `stop_short` metres from the target:
        strips, yaw, end_frame, start_xy = walk_to(...)
        bake_root_motion(arm, f0, f1, start=start_xy)
    (pass the returned start_xy; if the start position is fixed, she lands within ~0.56 m)."""
    dx, dy = to_xy[0] - from_xy[0], to_xy[1] - from_xy[1]
    d = math.hypot(dx, dy)
    yaw = math.degrees(math.atan2(dx, -dy))           # facing -Y at yaw 0
    need = d - stop_short
    n = max(0, int(round((need - WALK_START_STOP_TRAVEL) / WALK_TRAVEL_PER_CYCLE)))
    travel = WALK_START_STOP_TRAVEL + n * WALK_TRAVEL_PER_CYCLE
    ux, uy = dx / d, dy / d
    start_xy = (to_xy[0] - ux * (travel + stop_short), to_xy[1] - uy * (travel + stop_short))
    f = start_frame
    strips = [("VELA_walk_start", f)]
    f += 12
    if n:
        strips.append(("VELA_walk", f, n))
        f += 24 * n
    strips.append(("VELA_walk_stop", f))
    return strips, yaw, f + 20, start_xy


def attach_prop(obj, arm, socket, grab, release, f0, f1):
    """Bake an object into the hand between grab and release frames (deterministic, no Child-Of pops)."""
    scn = bpy.context.scene
    scn.frame_set(grab)
    S0 = arm.matrix_world @ arm.pose.bones[socket].matrix
    offset = S0.inverted() @ obj.matrix_world
    rest = obj.matrix_world.copy()
    mats = {}
    for f in range(f0, f1 + 1):
        scn.frame_set(f)
        if f < grab:
            mats[f] = rest
        elif f <= release:
            mats[f] = arm.matrix_world @ arm.pose.bones[socket].matrix @ offset
        else:
            mats[f] = mats[release]
    obj.rotation_mode = "QUATERNION"
    for f, M in mats.items():
        loc, rot, sc = M.decompose()
        obj.location, obj.rotation_quaternion = loc, rot
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_quaternion", frame=f)


def key_index(arm, frame, **props):
    ic = arm.pose.bones["index_ctrl"]
    for k, v in props.items():
        ic[k] = v
        ic.keyframe_insert(f'["{k}"]', frame=frame, group="index")


def index_fly_to(arm, f0, f1, world_point, arc=0.25):
    """Navigation: move the Index from where it is at f0 to a world point at f1 with a gentle arc."""
    import vela_rig as VR
    scn = bpy.context.scene
    ic = arm.pose.bones["index_ctrl"]
    scn.frame_set(f0)
    rest = arm.data.bones["index_ctrl"].head_local
    root_m = (arm.matrix_world @ arm.pose.bones["root"].matrix)
    start_local = ic.location.copy()
    target_root = root_m.inverted() @ Vector(world_point)
    end_local = VR.world_vec_to_local(arm, "index_ctrl", target_root - rest)
    mid = (start_local + end_local) / 2 + VR.world_vec_to_local(arm, "index_ctrl", (0, 0, arc))
    for f, v in ((f0, start_local), ((f0 + f1) // 2, mid), (f1, end_local)):
        ic.location = v
        ic.keyframe_insert("location", frame=f, group="index")


def outfit_transform(arm, f0, to_outfit, dur=30):
    """Reusable transformation: Index pulse + insignia flare + ring sweep; outfit swaps at the bright peak."""
    root = arm.pose.bones["root"]
    for f, v in ((f0, 0.0), (f0 + dur, 1.0)):
        key_index(arm, f, transform=v)
    for f, v in ((f0 - 6, 0.0), (f0 + 4, 1.0), (f0 + dur // 2, 0.7), (f0 + dur + 6, 0.0)):
        key_index(arm, f, pulse=min(1.0, v), insignia=v)
    root["outfit"] = 1 - to_outfit
    root.keyframe_insert('["outfit"]', frame=f0 + dur // 2 - 1)
    root["outfit"] = to_outfit
    root.keyframe_insert('["outfit"]', frame=f0 + dur // 2)
    fc = None
    ad = arm.animation_data
    for f in action_fcurves_of(ad.action):
        if f.data_path.endswith('["outfit"]'):
            for kp in f.keyframe_points:
                kp.interpolation = "CONSTANT"


def action_fcurves_of(act):
    import vela_rig as VR
    return VR.action_fcurves(act) if act else []
