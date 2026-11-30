"""
Stage 3 action library (adds to vela_actions; Stage 1/2 actions are unchanged).

Locomotion   VELA_run (16f loop), VELA_jog (20f loop) — in place, flight handled by the root bake
Exploration  VELA_look_around (120f), VELA_look_up (40f, then holds), VELA_inspect (96f)
Objects      VELA_pick_hold_place (132f) — right-hand IK reach / grasp / lift / inspect / place
Reactions    VELA_react_discovery (40f), VELA_react_startle (32f)
Interfaces   VELA_holo_interact (120f) — tap, tap, swipe, two-hand pinch-open
All standing actions start and end in the shared stand pose (pinned stance) so they chain with
VELA_walk_stop / VELA_walk_start and each other without sliding.
"""
import math
import bpy
from mathutils import Vector

import build_archivist as BA
import vela_actions as VA


def V():
    import vela_rig
    return vela_rig


L, RR = "L", "R"


def stand(**over):
    p = dict(VA.STAND)
    p.update(over)
    return p


def with_arms(p, L_=None, R_=None, hands=None):
    q = dict(p)
    if L_:
        q.update(BA.arm("L", *L_))
    if R_:
        q.update(BA.arm("R", *R_))
    if hands:
        q.update(BA.hand_preset(hands[0], "L"))
        q.update(BA.hand_preset(hands[1], "R"))
    return q


# ------------------------------------------------------------- run / jog --
RUN_KEYS = [  # phase (0..0.5 of a cycle; second half mirrored), legs (hip, knee, ankle) L / R
    (0.000, (-30, 18, 8), (24, 62, 26)),       # contact (L)
    (0.125, (-16, 40, -8), (8, 96, 22)),       # down / absorb
    (0.250, (12, 18, 24), (-40, 86, -4)),      # push off
    (0.375, (26, 72, 20), (-42, 42, 0)),       # flight
]


def run_pose(phase, k=1.0):
    """k = 1 run, ~0.7 jog."""
    half = phase % 0.5
    mirror = phase % 1.0 >= 0.5
    keys = RUN_KEYS + [(0.5, RUN_KEYS[0][2], RUN_KEYS[0][1])]
    for (a, l0, r0), (b, l1, r1) in zip(keys, keys[1:]):
        if a <= half <= b:
            t = (half - a) / (b - a)
            lg = tuple(x + (y - x) * t for x, y in zip(l0, l1))
            rg = tuple(x + (y - x) * t for x, y in zip(r0, r1))
            break
    if mirror:
        lg, rg = rg, lg
    ph = 2 * math.pi * phase
    p = {}
    for s, (h, kn, an) in ((L, lg), (RR, rg)):
        p.update(BA.leg(s, (h * k, -2, 0), kn * (0.55 + 0.45 * k), an * k))
    swing = 34 * k
    p.update(BA.arm("L", (swing * math.cos(ph), -8, 0), (-70 - 18 * k, 0, 20)))
    p.update(BA.arm("R", (-swing * math.cos(ph), -8, 0), (-70 - 18 * k, 0, 20)))
    p.update(BA.hand_preset("relaxed", "L"))
    p.update(BA.hand_preset("relaxed", "R"))
    hy = -8 * k * math.cos(ph)
    p["hips"] = (0, 0, hy)
    for s in ("L", "R"):
        x, y, z = p[f"hip_{s}"]
        p[f"hip_{s}"] = (x, y, z - hy)
    p["spine"] = (5 + 5 * k, 0, 0)
    cw = 6 * k * math.cos(ph)
    p["chest"] = (2, 0, cw - hy)
    p["neck"] = (-4 - 3 * k, 0, -cw)
    p["head"] = (-3, 0, 0)
    return p


def key_cycle(arm, name, length, k):
    vr = V()
    body = vr.BODY_BONES
    steps = 8
    frames = [round(length * i / steps) for i in range(steps + 1)]
    grounded = {}
    for i, f in enumerate(frames):
        ph = i / steps
        VA.key_pose(arm, run_pose(ph, k), f, body, plant=False)
        vr.reset_pose(arm, body)
        vr.set_pose(arm, run_pose(ph, k))
        vr.set_hips_drop(arm, 0.0)
        grounded[f] = -vr.ground_offset(arm)
    # hips height: grounded on support frames, a small rise in flight (phase .375 / .875)
    flight = {frames[3], frames[7]} if k > 0.85 else set()
    for i, f in enumerate(frames):
        dz = grounded[f]
        if f in flight:
            dz = 0.5 * (grounded[frames[i - 1]] + grounded[frames[i + 1]]) + 0.035
        pb = arm.pose.bones["hips"]
        pb.location = vr.world_vec_to_local(arm, "hips", (0, 0, dz))
        pb.keyframe_insert("location", frame=f, group="hips")
    vr.finish_action(arm, name, cyclic=True)


# ------------------------------------------------------- hand IK + props --
def add_bones(eb, rest):
    """IK targets, poles and prop sockets (call in armature edit mode)."""
    for s, sx in ((L, 1), (RR, -1)):
        w = rest[f"wrist_{s}"]
        t = eb.new(f"hand_ik.{s}")
        t.head, t.tail, t.parent, t.use_deform = w, w + Vector((0, 0, -0.08)), eb["root"], False
        p = eb.new(f"elbow_pole.{s}")
        ph = Vector((0.45 * sx, 0.45, 1.05))
        p.head, p.tail, p.parent, p.use_deform = ph, ph + Vector((0, 0, 0.06)), eb["root"], False
        sk = eb.new(f"prop.{s}")
        sh = w + Vector((-0.012 * sx, -0.004, -0.06))
        sk.head, sk.tail, sk.parent, sk.use_deform = sh, sh + Vector((0, 0, -0.05)), eb[f"hand.{s}"], False


def setup_ik(arm, add_prop, drv_var):
    pb = arm.pose.bones
    for s in (L, RR):
        t = pb[f"hand_ik.{s}"]
        add_prop(t, "ik", 0.0, 0.0, 1.0, "0 = FK arm, 1 = hand reaches hand_ik target")
        c = pb[f"forearm.{s}"].constraints.new("IK")
        c.target, c.subtarget = arm, f"hand_ik.{s}"
        c.pole_target, c.pole_subtarget = arm, f"elbow_pole.{s}"
        c.pole_angle = math.radians(-90 if s == L else -90)
        c.chain_count = 2
        fc = c.driver_add("influence")
        drv_var(fc.driver, "v", arm, f'pose.bones["hand_ik.{s}"]["ik"]')
        fc.driver.expression = "v"


def key_ik(arm, s, f, world_pos, ik):
    vr = V()
    rest = arm.data.bones[f"hand_ik.{s}"].head_local
    pb = arm.pose.bones[f"hand_ik.{s}"]
    pb.location = vr.world_vec_to_local(arm, f"hand_ik.{s}", Vector(world_pos) - rest)
    pb.keyframe_insert("location", frame=f, group="ik")
    pb["ik"] = ik
    pb.keyframe_insert('["ik"]', frame=f, group="ik")


# ------------------------------------------------------------- build all --
def build(arm):
    vr = V()
    body = vr.BODY_BONES
    S = VA.STAND
    kp = lambda p, f, pin=True: VA.key_pose(arm, p, f, body, pin=pin)

    key_cycle(arm, "VELA_run", 16, 1.0)
    key_cycle(arm, "VELA_jog", 20, 0.68)

    # look around: eyes lead, head + chest follow, a little weight shift
    for f, p in ((0, S), (14, stand(head=(0, 0, 30), neck=(0, 0, 8), chest=(0, 0, 8))),
                 (40, stand(head=(-4, 0, 34), neck=(0, 0, 9), chest=(0, 0, 9))),
                 (58, stand(head=(0, 0, -30), neck=(0, 0, -8), chest=(0, 0, -8), hips=(0, -1.5, 0))),
                 (80, stand(head=(-5, 0, -34), neck=(0, 0, -9), chest=(0, 0, -9), hips=(0, -1.5, 0))),
                 (96, stand(head=(-14, 0, 0), neck=(-4, 0, 0))), (120, S)):
        kp(p, f)
    lk = arm.pose.bones["look"]
    for f, x, z in ((0, 0, 0), (10, 0.1, 0), (38, 0.1, 0.02), (54, -0.1, 0), (78, -0.1, 0.02), (92, 0, 0.08),
                    (114, 0, 0), (120, 0, 0)):
        lk.location = vr.world_vec_to_local(arm, "look", (x, 0, z))
        lk.keyframe_insert("location", frame=f, group="face")
    vr.finish_action(arm, "VELA_look_around")

    # look up at something vast (holds on the last key)
    up = stand(head=(-30, 0, 0), neck=(-12, 0, 0), chest=(-6, 0, 0), spine=(-3, 0, 0))
    up = with_arms(up, ((4, -8, 0), (-6, 0, 0)), ((4, -8, 0), (-8, 0, 0)))
    for f, p in ((0, S), (16, VA.lerp_pose(S, up, 0.85)), (40, up)):
        kp(p, f)
    for f, z in ((0, 0), (10, 0.1), (40, 0.1)):
        lk.location = vr.world_vec_to_local(arm, "look", (0, 0, z))
        lk.keyframe_insert("location", frame=f, group="face")
    vr.finish_action(arm, "VELA_look_up")

    # inspect an artifact in front of her (lean in, head tilts, pointing at a detail)
    lean = stand(spine=(12, 0, 0), chest=(8, 0, 0), head=(18, 6, 0))
    for f, p in ((0, S), (18, lean),
                 (34, with_arms(stand(spine=(14, 0, 0), chest=(8, 0, 0), head=(20, -6, 4)), None,
                                ((-38, -6, 10), (-40, 0, 40)), ("relaxed", "point"))),
                 (56, with_arms(stand(spine=(14, 0, 0), chest=(8, 0, 0), head=(16, 8, -4)), None,
                                ((-34, -4, 6), (-46, 0, 40)), ("relaxed", "point"))),
                 (72, with_arms(lean, None, ((-30, 10, 40), (-130, 0, 20)), ("relaxed", "chin"))),
                 (96, S)):
        kp(p, f)
    for f, z in ((0, 0), (12, -0.06), (90, -0.06), (96, 0)):
        lk.location = vr.world_vec_to_local(arm, "look", (0, 0, z))
        lk.keyframe_insert("location", frame=f, group="face")
    vr.finish_action(arm, "VELA_inspect")

    # pick up, hold, inspect, place (right hand IK; object rests at OBJ in root space)
    OBJ = Vector((-0.24, -0.40, 0.98))
    grab = OBJ + Vector((0.0, 0.07, 0.07))
    hold = Vector((-0.10, -0.32, 1.27))
    rest_w = arm.data.bones["hand_ik.R"].head_local
    for f, p in ((0, S), (20, stand(spine=(10, 0, 0), chest=(6, 0, -6), head=(16, 0, -10))),
                 (30, stand(spine=(12, 0, 0), chest=(6, 0, -6), head=(18, 0, -10))),
                 (52, stand(spine=(2, 0, 0), chest=(0, 0, -4), head=(12, 6, -6))),
                 (74, stand(spine=(2, 0, 0), chest=(0, 0, -4), head=(10, -6, -4))),
                 (96, stand(spine=(12, 0, 0), chest=(6, 0, -6), head=(18, 0, -10))),
                 (104, stand(spine=(11, 0, 0), chest=(6, 0, -6), head=(16, 0, -10))), (132, S)):
        kp(p, f)
    for f, pos, ik in ((0, rest_w, 0.0), (8, rest_w + Vector((0, -0.05, 0.05)), 0.0), (14, rest_w + Vector((0, -0.08, 0.08)), 1.0),
                       (26, grab + Vector((0, 0, 0.05)), 1.0), (31, grab, 1.0), (52, hold, 1.0),
                       (74, hold + Vector((0.02, 0, 0.02)), 1.0), (92, grab + Vector((0, 0, 0.05)), 1.0),
                       (97, grab, 1.0), (110, rest_w + Vector((0, -0.08, 0.08)), 1.0), (122, rest_w, 0.0)):
        key_ik(arm, RR, f, pos, ik)
    fing = arm.pose.bones["fingers.R"], arm.pose.bones["finger_index.R"], arm.pose.bones["thumb.R"]
    for f, kind in ((0, "relaxed"), (22, "open"), (32, "cup"), (96, "cup"), (100, "open"), (122, "relaxed")):
        hp = BA.hand_preset(kind, RR)
        VA.key_pose(arm, hp, f, [vr.JOINT2BONE[j] for j in hp], plant=False)
    act = vr.finish_action(arm, "VELA_pick_hold_place")
    act["object_rest_root_space"] = tuple(OBJ)
    act["grab_frame"], act["release_frame"] = 31, 97
    act["note"] = "Use vela_motion.attach_prop(obj, arm, 'prop.R', grab, release) to carry the object."

    # reactions
    disc = with_arms(stand(chest=(-5, 0, 0), head=(-6, 4, 0), spine=(-2, 0, 0)), ((-12, -10, 0), (-40, 0, 60)),
                     ((-12, -10, 0), (-40, 0, 60)), ("open", "open"))
    for f, p in ((0, S), (8, VA.lerp_pose(S, disc, 0.7)), (14, disc), (28, VA.lerp_pose(S, disc, 0.5)), (40, S)):
        kp(p, f)
    vr.finish_action(arm, "VELA_react_discovery")
    star = with_arms(stand(chest=(-6, 0, 0), head=(-8, 0, 0), spine=(-4, 0, 0), hips=(0, 0, 0)),
                     ((-16, -22, 0), (-55, 0, 30)), ((-16, -22, 0), (-55, 0, 30)), ("spread", "spread"))
    for f, p in ((0, S), (3, VA.lerp_pose(S, star, 0.8)), (6, star), (16, VA.lerp_pose(S, star, 0.7)), (32, S)):
        kp(p, f)
    vr.finish_action(arm, "VELA_react_startle")

    # holographic interface: tap, tap, swipe, two-hand pinch-open
    tap0, tap1 = ((-68, -22, 0), (-38, 0, 0)), ((-76, -22, 0), (-28, 0, 0))
    sw0, sw1 = ((-70, -26, 30), (-34, 0, 70)), ((-70, -14, -20), (-34, 0, 70))
    pin0L, pin0R = ((-62, -6, 10), (-50, 0, 40)), ((-62, -6, 10), (-50, 0, 40))
    pin1L, pin1R = ((-62, -26, 10), (-40, 0, 40)), ((-62, -26, 10), (-40, 0, 40))
    seq = [(0, None, None, ("relaxed", "relaxed")), (14, None, tap0, ("relaxed", "point")),
           (20, None, tap1, ("relaxed", "point")), (26, None, tap0, ("relaxed", "point")),
           (34, None, tap1, ("relaxed", "point")), (40, None, tap0, ("relaxed", "point")),
           (52, None, sw0, ("relaxed", "open")), (66, None, sw1, ("relaxed", "open")),
           (80, pin0L, pin0R, ("cup", "cup")), (94, pin1L, pin1R, ("spread", "spread")),
           (104, pin1L, pin1R, ("spread", "spread")), (120, None, None, ("relaxed", "relaxed"))]
    for f, Lp, Rp, hands in seq:
        kp(with_arms(stand(head=(-4, 0, -6)), Lp or VA.REST["L"], Rp or VA.REST["R"], hands), f)
    vr.finish_action(arm, "VELA_holo_interact")
    vr.reset_pose(arm)
