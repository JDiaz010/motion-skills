"""
VELA action library — Stage 2 (refined Stage 1 motion + new locomotion/interaction).

Layering contract (so everything combines):
  base   (REPLACE) body:   idle, walk, walk_start/stop, turn, sit, crouch, sheet gestures
  arms   (REPLACE) arms:   talk_arms (standing), talk_arms_R (while walking)
  head   (COMBINE) neck/head deltas + eyes/blink/brows/mouth: talk_head
  face   (REPLACE) face:   expressions;  lip sync keys `mouth` only
  index  (REPLACE) index_ctrl: index_scan, index_holo, index_react, index_to_palm_L
Root travel is NOT in any action: vela_motion.bake_root_motion() derives it per shot
from the planted foot (no foot sliding, natural weight transfer).
"""
import math
import bpy
from mathutils import Vector, Quaternion

import build_archivist as BA

TAU = 2 * math.pi


def V():  # late import to avoid a cycle
    import vela_rig
    return vela_rig


# ----------------------------------------------------------------- utils --
def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def lerp_pose(a, b, t):
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k, (0, 0, 0)), b.get(k, (0, 0, 0))
        if isinstance(va, tuple) and isinstance(vb, tuple):
            out[k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
    return out


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


STANCE_DELTA = None   # R ankle - L ankle (xy) in the standing pose; set in build_actions


def _ankles(arm, pose, body):
    vr = V()
    vr.reset_pose(arm, body)
    vr.set_pose(arm, pose)
    bpy.context.view_layer.update()
    pb = arm.pose.bones
    return pb["foot.L"].head.copy(), pb["foot.R"].head.copy()


def pin_stance(arm, pose, body, iters=4, eps=0.6):
    """Adjust the right thigh (X/Y) + ankle so the feet keep the standing stance relative to each
    other. Weight shifts then move the hips over the feet instead of sliding a foot."""
    p = dict(pose)
    for _ in range(iters):
        L, Rr = _ankles(arm, p, body)
        err = STANCE_DELTA - (Rr - L).xy
        if err.length < 0.0005:
            break
        J = []
        for ax in (0, 1):
            q = dict(p)
            h = list(q.get("hip_R", (0, 0, 0)))
            h[ax] += eps
            q["hip_R"] = tuple(h)
            L2, R2 = _ankles(arm, q, body)
            J.append(((R2 - L2).xy - (Rr - L).xy) / eps)
        det = J[0].x * J[1].y - J[1].x * J[0].y
        if abs(det) < 1e-9:
            break
        dx = (err.x * J[1].y - J[1].x * err.y) / det
        dy = (J[0].x * err.y - err.x * J[0].y) / det
        hx, hy, hz = p.get("hip_R", (0, 0, 0))
        p["hip_R"] = (hx + dx, hy + dy, hz)
        ax_, ay, az = p.get("ankle_R", (0, 0, 0))
        p["ankle_R"] = (ax_ - dx, ay, az)
    return p


def key_pose(arm, pose, frame, bones, plant=True, pin=False):
    vr = V()
    if pin:
        pose = pin_stance(arm, pose, bones)
    vr.reset_pose(arm, bones)
    vr.set_pose(arm, pose)
    if plant:
        vr.set_hips_drop(arm, 0.0)
        vr.set_hips_drop(arm, -vr.ground_offset(arm))
    vr.key_bones(arm, bones, frame, loc=plant)


# ------------------------------------------------------------- the walk --
STRIDE_SCALE = 0.90        # ~7-8% shorter travel than Stage 1 (measured), relaxed presenter walk
ARM_SWING = 0.85


def _base_walk(f):
    W = BA.WALK
    mir = V().mirror_pose
    table = {0: W["contact"], 3: W["down"], 6: W["passing"], 9: W["up"],
             12: mir(W["contact"]), 15: mir(W["down"]), 18: mir(W["passing"]), 21: mir(W["up"])}
    return dict(table[f % 24])


def walk_pose(f):
    p = _base_walk(f)
    ph = TAU * (f % 24) / 24
    for s in ("L", "R"):
        x, y, z = p.get(f"hip_{s}", (0, 0, 0))
        p[f"hip_{s}"] = (x * STRIDE_SCALE, y, z)
        x, y, z = p.get(f"shoulder_{s}", (0, 0, 0))
        p[f"shoulder_{s}"] = (x * ARM_SWING, y, z)
    hips_yaw = -5.0 * math.cos(ph)            # left hip forward at f0
    hips_roll = -2.5 * math.sin(ph)           # pelvis drops on the swing side at passing
    chest_world = 4.0 * math.cos(ph)          # shoulders counter-rotate
    p["hips"] = (0, hips_roll, hips_yaw)
    for s in ("L", "R"):                      # keep the legs tracking straight
        p[f"hip_{s}"] = add(p[f"hip_{s}"], (0, -hips_roll, -hips_yaw))
    sx = p.get("spine", (0, 0, 0))[0]
    p["spine"] = (sx, 0, 0)
    p["chest"] = (p.get("chest", (0, 0, 0))[0], 0, chest_world - hips_yaw)
    p["neck"] = (0, -hips_roll, -chest_world)  # stable head: cancel torso yaw/roll
    p["head"] = (-2.0, 0, 0)
    return p


def idle_pose(t):
    """t in [0,1) over the 192f idle; weight R -> L -> R, 2 breaths, a posture settle."""
    f = t * 192
    w = smooth((f - 70) / 22) - smooth((f - 158) / 22)    # 0 = weight on R, 1 = on L
    breath = math.sin(t * TAU * 2)
    sway = math.sin(t * TAU)
    R_ = {"hip_R": (0, -3, 0), "hip_L": (-4, -5, 6), "knee_L": (6, 0, 0), "ankle_L": (-2, 0, 0),
          "hips": (0, 2.5, 0), "spine": (0, -1.5, 0)}
    L_ = {"hip_L": (0, -3, 0), "hip_R": (-4, -5, -6), "knee_R": (6, 0, 0), "ankle_R": (-2, 0, 0),
          "hips": (0, -2.5, 0), "spine": (0, 1.5, 0)}
    p = lerp_pose(R_, L_, w)
    settle = math.exp(-((f - 112) / 9) ** 2)               # small shoulder roll / posture adjust
    p["chest"] = (-1.5 * breath - 2.0 * settle, -1.0 + 2 * w, 0.6 * sway)
    p["neck"] = (0.8 * breath, 0, 0)
    p["head"] = (-0.5 * breath + 1.5 * settle, 1.5 - 3 * w, 2.5 * sway)
    for s in ("L", "R"):
        p.update(BA.arm(s, (0, -6 - 1.2 * breath + 3 * settle, 0), (-8 - (2 if s == "R" else 0), 0, 0)))
    p.update(BA.hand_preset("relaxed", "L"))
    p.update(BA.hand_preset("relaxed", "R"))
    return p


STAND = None   # filled in build (idle frame 0)


# ---------------------------------------------------------- talk layers --
REST = {"L": ((0, -6, 0), (-8, 0, 0)), "R": ((0, -6, 0), (-10, 0, 0))}
SMALL = ((-16, -10, 0), (-50, 0, 70))
BEAT = ((-18, -10, 0), (-58, 0, 75))
FRAME = ((-20, -6, 25), (-60, 0, 40))
FRAME_B = ((-22, -6, 25), (-66, 0, 40))
INDICATE = ((-30, -30, 0), (-24, 0, 60))
LOW = ((-8, -8, 0), (-25, 0, 40))

TALK_ARMS = [  # frame, L, R, (hand L, hand R)
    (0, REST["L"], REST["R"], ("relaxed", "relaxed")),
    (20, REST["L"], REST["R"], ("relaxed", "relaxed")),
    (30, REST["L"], SMALL, ("relaxed", "open")),
    (36, REST["L"], BEAT, ("relaxed", "open")),
    (43, REST["L"], SMALL, ("relaxed", "open")),
    (51, REST["L"], BEAT, ("relaxed", "open")),
    (60, REST["L"], LOW, ("relaxed", "relaxed")),
    (68, REST["L"], REST["R"], ("relaxed", "relaxed")),
    (82, REST["L"], REST["R"], ("relaxed", "relaxed")),          # pause
    (90, FRAME, FRAME, ("open", "open")),
    (97, FRAME_B, FRAME_B, ("open", "open")),
    (105, FRAME, FRAME, ("open", "open")),
    (112, ((-6, -6, 0), (-20, 0, 0)), INDICATE, ("relaxed", "open")),  # present toward object
    (146, ((-6, -6, 0), (-20, 0, 0)), ((-31, -31, 0), (-26, 0, 60)), ("relaxed", "open")),
    (156, REST["L"], SMALL, ("relaxed", "open")),
    (166, REST["L"], REST["R"], ("relaxed", "relaxed")),
    (178, SMALL, REST["R"], ("open", "relaxed")),
    (185, BEAT, REST["R"], ("open", "relaxed")),
    (193, SMALL, REST["R"], ("open", "relaxed")),
    (204, REST["L"], REST["R"], ("relaxed", "relaxed")),
    (240, REST["L"], REST["R"], ("relaxed", "relaxed")),
]
TALK_ARMS_R = [  # while walking: right hand only, 96f loop with pauses
    (0, REST["R"], "relaxed"), (14, REST["R"], "relaxed"), (24, ((-26, -14, -18), (-62, 0, 80)), "open"),
    (31, ((-28, -14, -18), (-70, 0, 82)), "open"), (38, ((-26, -14, -18), (-62, 0, 80)), "open"),
    (48, LOW, "relaxed"), (58, REST["R"], "relaxed"), (70, REST["R"], "relaxed"),
    (78, ((-20, -12, -10), (-50, 0, 70)), "open"), (86, LOW, "relaxed"), (96, REST["R"], "relaxed"),
]
PHRASES = [(6, 58), (86, 112), (124, 160), (174, 226)]
TALK_HEAD = {  # frame: (neck XYZ, head XYZ) deltas (COMBINE)
    0: ((0, 0, 0), (0, 0, 0)), 30: ((0, 0, 0), (0, 0, 0)), 36: ((0, 0, 0), (3, 0, 0)), 42: ((0, 0, 0), (0, 0, 0)),
    90: ((0, 0, 0), (0, 3, 0)), 97: ((0, 0, 0), (2.5, 3, 0)), 106: ((0, 0, 0), (0, 2, 0)),
    114: ((0, 0, -7), (1, 0, -22)), 146: ((0, 0, -7), (1, 0, -22)), 158: ((0, 0, 0), (0, 0, 0)),
    184: ((0, 0, 0), (2.5, -2, 0)), 192: ((0, 0, 0), (0, 0, 0)), 240: ((0, 0, 0), (0, 0, 0)),
}
LOOK = [(0, (0, 0, 0)), (108, (0, 0, 0)), (111, (-0.1, 0, 0)), (150, (-0.1, 0, 0)), (155, (0, 0, 0)),
        (210, (0, 0, 0)), (214, (0.05, 0, 0.03)), (222, (0, 0, 0)), (240, (0, 0, 0))]
BLINKS = [44, 113, 157, 206]
VISEMES = ["C_open", "B_teeth", "E_round", "D_wide", "B_teeth", "A_mbp", "C_open", "F_pucker", "B_teeth",
           "H_l", "C_open", "G_fv", "D_wide", "B_teeth", "E_round", "A_mbp"]


def _key_mouth(arm, frames_on, length, step_seed=0):
    vr = V()
    face = arm.pose.bones["face"]
    M = vr.MOUTHS
    face["mouth"] = M.index("X_rest")
    face.keyframe_insert('["mouth"]', frame=0, group="face")
    k = step_seed
    for a, b in frames_on:
        f = a
        while f < b:
            face["mouth"] = M.index(VISEMES[k % len(VISEMES)])
            face.keyframe_insert('["mouth"]', frame=f, group="face")
            f += 3 + (k * 7) % 3          # 3-5 frames per mouth shape, non-repeating rhythm
            k += 1
        face["mouth"] = M.index("X_rest")
        face.keyframe_insert('["mouth"]', frame=b, group="face")
    face.keyframe_insert('["mouth"]', frame=length, group="face")


def _key_blinks(arm, frames, length):
    face = arm.pose.bones["face"]
    for s in ("L", "R"):
        face[f"blink_{s}"] = 0.0
        face.keyframe_insert(f'["blink_{s}"]', frame=0, group="face")
        for f in frames:
            for df, v in ((-1, 0.0), (1, 1.0), (3, 0.15), (4, 0.0)):
                face[f"blink_{s}"] = v
                face.keyframe_insert(f'["blink_{s}"]', frame=f + df, group="face")
        face[f"blink_{s}"] = 0.0
        face.keyframe_insert(f'["blink_{s}"]', frame=length, group="face")


def _key_look(arm, keys):
    vr = V()
    lk = arm.pose.bones["look"]
    for f, v in keys:
        lk.location = vr.world_vec_to_local(arm, "look", v)
        lk.keyframe_insert("location", frame=f, group="face")


# ---------------------------------------------------------- build all --
def build_actions(arm):
    global STAND, STANCE_DELTA
    vr = V()
    arm.animation_data_create()
    body = vr.BODY_BONES
    STAND = idle_pose(0.0)
    L, Rr = _ankles(arm, STAND, body)
    STANCE_DELTA = (Rr - L).xy

    # ---- unchanged Stage 1 library (approved): A-pose, expressions, sheet gestures, hand poses
    vr.reset_pose(arm)
    vr.set_pose(arm, BA.A_POSE)
    vr.key_bones(arm, body, 1, loc=True)
    vr.finish_action(arm, "VELA_ref_Apose")
    for name in ("neutral", "smile", "delight", "surprise", "skeptical", "thinking", "concern", "determined",
                 "talking"):
        vr.set_expression(arm, name)
        vr.key_face(arm, 1)
        vr.finish_action(arm, f"VELA_expr_{name}")
    vr.set_expression(arm, "neutral")
    for name, p in BA.GESTURES.items():
        key_pose(arm, p, 1, body)
        ic = arm.pose.bones["index_ctrl"]
        ic["to_palm_L"] = 1.0 if p.get("shard_on") == "L" else 0.0
        ic.keyframe_insert('["to_palm_L"]', frame=1, group="index")
        vr.finish_action(arm, f"VELA_gest_{name}")
    ic["to_palm_L"] = 0.0
    for hk in ("relaxed", "open", "spread", "cup", "point", "fist", "chin"):
        for s in ("L", "R"):
            hp = BA.hand_preset(hk, s)
            hb = [vr.JOINT2BONE[j] for j in hp]
            key_pose(arm, hp, 1, hb, plant=False)
            vr.finish_action(arm, f"VELA_hand_{hk}.{s}")

    # ---- idle (192f loop): breathing, weight shift, posture settle, irregular blinks, glances
    for f in range(0, 193, 8):
        key_pose(arm, idle_pose(f / 192), f, body, pin=True)
    _key_blinks(arm, [22, 71, 118, 124, 170], 192)
    _key_look(arm, [(0, (0, 0, 0)), (46, (0, 0, 0)), (50, (0.09, 0, 0.01)), (62, (0.09, 0, 0.01)),
                    (66, (0, 0, 0)), (138, (0, 0, 0)), (142, (-0.07, 0, -0.04)), (152, (-0.07, 0, -0.04)),
                    (156, (0, 0, 0)), (192, (0, 0, 0))])
    vr.finish_action(arm, "VELA_idle_breathe", cyclic=True)

    # ---- walk (24f, in place; hips carry the bob, root travel is baked per shot)
    for f in range(0, 25, 3):
        key_pose(arm, walk_pose(f), f, body)
    act = vr.finish_action(arm, "VELA_walk", cyclic=True)
    act["note"] = "In place. Use vela_motion.bake_root_motion() for travel (foot-locked)."

    # ---- transitions
    stop = [(0, walk_pose(0)), (3, walk_pose(3)),
            (7, lerp_pose(walk_pose(6), STAND, 0.3) | {"hip_R": (-12, -2, 0), "knee_R": (34, 0, 0),
                                                       "ankle_R": (-8, 0, 0)}),
            (11, lerp_pose(STAND, walk_pose(0), 0.12) | {"hip_R": (-3, -3, 0), "knee_R": (4, 0, 0)}),
            (15, lerp_pose(STAND, {"knee_L": (8, 0, 0), "knee_R": (8, 0, 0), "ankle_L": (-4, 0, 0),
                                   "ankle_R": (-4, 0, 0), "spine": (-2, 0, 0)}, 0.6)),
            (20, STAND)]
    for f, p in stop:
        key_pose(arm, p, f, body, pin=f >= 11)
    vr.finish_action(arm, "VELA_walk_stop")
    start = [(0, STAND), (4, lerp_pose(STAND, {"hips": (0, 3.5, 0), "hip_L": (0, -3, 0), "hip_R": (0, -1, 0),
                                               "chest": (0, -1, 0)}, 1.0)),
             (7, lerp_pose(STAND, walk_pose(18), 0.8)), (10, walk_pose(21)), (12, walk_pose(0))]
    for f, p in start:
        key_pose(arm, p, f, body, pin=f <= 4)
    vr.finish_action(arm, "VELA_walk_start")

    # ---- turn in place toward her left (shot rotates the root; feet step, head leads)
    lift = lambda s: {f"hip_{s}": (-16, 0, 0), f"knee_{s}": (30, 0, 0), f"ankle_{s}": (-10, 0, 0)}
    turn = [(0, STAND), (3, STAND | {"head": (0, 0, 14), "neck": (0, 0, 4)}),
            (6, STAND | lift("L") | {"head": (0, 0, 16), "neck": (0, 0, 5), "chest": (0, 0, 6)}),
            (10, STAND | {"head": (0, 0, 10), "chest": (0, 0, 6)}),
            (14, STAND | lift("R") | {"head": (0, 0, 4), "chest": (0, 0, 3)}),
            (18, STAND | {"knee_L": (5, 0, 0), "knee_R": (5, 0, 0)}), (24, STAND)]
    for f, p in turn:
        key_pose(arm, p, f, body)
    vr.finish_action(arm, "VELA_turn_step_L")

    # ---- sit down / crouch
    SIT = BA.P(BA.leg("L", (-88, -6, 0), 88, 0), BA.leg("R", (-88, -6, 0), 88, 0),
               BA.arm("L", (-30, -4, 0), (-48, 0, 0)), BA.arm("R", (-30, -4, 0), (-48, 0, 0)),
               spine=(4, 0, 0), head=(-3, 0, 0))
    sit = [(0, STAND), (8, lerp_pose(STAND, SIT, 0.3) | {"spine": (16, 0, 0)}),
           (16, lerp_pose(STAND, SIT, 0.7) | {"spine": (20, 0, 0)}), (24, SIT | {"spine": (9, 0, 0)}),
           (30, SIT)]
    for f, p in sit:
        key_pose(arm, p, f, body)
    vr.finish_action(arm, "VELA_sit_down")
    CROUCH = BA.P(BA.leg("L", (-100, -8, 0), 130, -30), BA.leg("R", (-100, -8, 0), 130, -30),
                  BA.arm("L", (-55, -10, 0), (-35, 0, 0)), BA.arm("R", (-55, -10, 0), (-35, 0, 0)),
                  spine=(24, 0, 0), chest=(10, 0, 0), head=(-26, 0, 0))
    for f, p in ((0, STAND), (10, lerp_pose(STAND, CROUCH, 0.6)), (18, CROUCH)):
        key_pose(arm, p, f, body)
    vr.finish_action(arm, "VELA_crouch_down")

    # ---- conversational layers
    arm_bones = [b for b in body if b.split(".")[0] in ("upper_arm", "forearm", "hand", "fingers",
                                                         "finger_index", "thumb")]
    for f, L, Rr, hands in TALK_ARMS:
        p = BA.P(BA.arm("L", *L), BA.arm("R", *Rr), hands=hands)
        key_pose(arm, {k: v for k, v in p.items() if vr.JOINT2BONE.get(k) in arm_bones}, f, arm_bones,
                 plant=False)
    vr.finish_action(arm, "VELA_layer_talk_arms")
    r_bones = [b for b in arm_bones if b.endswith(".R")]
    for f, Rr, hand in TALK_ARMS_R:
        p = BA.P(BA.arm("R", *Rr), hands=("relaxed", hand))
        key_pose(arm, {k: v for k, v in p.items() if vr.JOINT2BONE.get(k) in r_bones}, f, r_bones, plant=False)
    vr.finish_action(arm, "VELA_layer_talk_arms_R", cyclic=True)
    for f, (nk, hd) in TALK_HEAD.items():
        key_pose(arm, {"neck": nk, "head": hd}, f, ["neck", "head"], plant=False)
    _key_look(arm, LOOK)
    _key_blinks(arm, BLINKS, 240)
    _key_mouth(arm, PHRASES, 240)
    br = [(0, 0), (32, 0), (35, 0.005), (42, 0), (94, 0), (97, 0.004), (104, 0), (240, 0)]
    for bn in ("brow.L", "brow.R"):
        pb = arm.pose.bones[bn]
        for f, z in br:
            pb.location = vr.world_vec_to_local(arm, bn, (0, 0, z))
            pb.keyframe_insert("location", frame=f, group="face")
    vr.finish_action(arm, "VELA_layer_talk_head")

    # ---- Index interactions (index_ctrl only; move index_target per shot)
    ic = arm.pose.bones["index_ctrl"]
    shard = Vector((-0.37, 0.07, 1.62))
    tgt = Vector((-0.78, -0.55, 0.95))
    def ikey(f, offset=(0, 0, 0), **props):
        ic.location = vr.world_vec_to_local(arm, "index_ctrl", offset)
        ic.keyframe_insert("location", frame=f, group="index")
        for k, v in props.items():
            ic[k] = v
            ic.keyframe_insert(f'["{k}"]', frame=f, group="index")
    over = tuple(tgt + Vector((0, 0, 0.42)) - shard)
    for f, off, pr in ((0, (0, 0, 0), dict(scan=0.0, pulse=0.0)), (18, over, dict(scan=0.0, pulse=0.0)),
                       (24, over, dict(scan=1.0, pulse=0.0)), (28, over, dict(scan=1.0, pulse=1.0)),
                       (36, over, dict(scan=1.0, pulse=0.0)), (70, over, dict(scan=1.0, pulse=0.0)),
                       (76, over, dict(scan=0.0, pulse=0.0)), (96, (0, 0, 0), dict(scan=0.0, pulse=0.0))):
        ikey(f, off, **pr)
    vr.finish_action(arm, "VELA_index_scan")
    fwd = (-0.24, -0.30, -0.10)   # out to her right, at eye level, clear of her face
    for f, off, h in ((0, (0, 0, 0), 0.0), (10, fwd, 0.0), (20, fwd, 1.0), (80, fwd, 1.0), (90, fwd, 0.0),
                      (100, (0, 0, 0), 0.0)):
        ikey(f, off, holo=h)
    vr.finish_action(arm, "VELA_index_holo")
    for f, p in ((0, 0.0), (3, 1.0), (8, 0.35), (12, 0.8), (24, 0.0)):
        ikey(f, (0, 0, 0), pulse=p)
    vr.finish_action(arm, "VELA_index_react")
    for f, v in ((0, 0.0), (14, 0.85), (20, 1.0)):
        ic["to_palm_L"] = v
        ic.keyframe_insert('["to_palm_L"]', frame=f, group="index")
    vr.finish_action(arm, "VELA_index_to_palm_L")
    vr.reset_pose(arm)
    for k, v in (("to_palm_L", 0.0), ("to_palm_R", 0.0), ("scan", 0.0), ("holo", 0.0), ("pulse", 0.0),
                 ("follow_body", 0.0)):
        ic[k] = v
    face = arm.pose.bones["face"]
    for k in ("mouth", "eyes_L", "eyes_R"):
        face[k] = 0
    face["blink_L"] = face["blink_R"] = 0.0
