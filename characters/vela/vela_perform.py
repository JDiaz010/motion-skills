"""
Narration-driven performance for VELA.

    names = perform(arm, audio, words, fps=24, start=0, tones=[(0, 5.2, "curious"), ...],
                    looks=[(0, 4.0, "camera"), (4.0, 5.2, "up")], gestures="walking")
    add_tracks(arm, names)            # stacks them as independent NLA layers

Six separate actions (mute / scale any one of them independently):
  mouth  — audio-driven lip sync (vela_lipsync), openness scaled by tone
  blink  — natural blinks: sentence boundaries + tone-paced intervals, min 1.2 s apart
  eyes   — eye tracking via `look`: camera / up / down / left / right / (x, z) offsets, eyes lead the head
  head   — COMBINE deltas: tone posture, small nods on key words, look-follow turns (stable, no bobbing)
  face   — brows + eye shapes per tone, short brow accents on key words
  arms   — conversational gestures on stressed words, cooldown + variant rotation (no repetition)
Tones: curious · analytical · respectful · cautious · expressive  (her identity stays the same:
intelligent, warm, measured — tones only shift intensity and posture).
"""
import math, random
import bpy
from mathutils import Vector

import build_archivist as BA
import vela_lipsync as LS

TONES = {
    #               brow raise, brow angle, eyes, head (x,y,z), nod, gesture amp, openness, blink s, accent
    "curious":     dict(raise_=0.005, angle=4, eyes="open", head=(-2, 4, 0), nod=2.2, amp=0.9, open=1.0, blink=3.4, accent=0.004),
    "analytical":  dict(raise_=0.0, angle=-3, eyes="open", head=(0, 0, 0), nod=1.6, amp=0.8, open=0.9, blink=4.0, accent=0.002),
    "respectful":  dict(raise_=0.002, angle=-9, eyes="soft", head=(3, 0, 0), nod=1.0, amp=0.35, open=0.7, blink=4.6, accent=0.0),
    "cautious":    dict(raise_=-0.002, angle=6, eyes="open", head=(1, -2, 4), nod=1.2, amp=0.5, open=0.8, blink=3.0, accent=0.002),
    "expressive":  dict(raise_=0.007, angle=5, eyes="open", head=(-1, 5, 0), nod=2.8, amp=1.15, open=1.15, blink=3.2, accent=0.006),
}
LOOK = {"camera": (0, 0), "up": (0, 0.11), "down": (0, -0.07), "left": (0.11, 0), "right": (-0.11, 0),
        "up_left": (0.08, 0.09), "up_right": (-0.08, 0.09)}
HEAD_FOR_LOOK = {"camera": (0, 0, 0), "up": (-16, 0, 0), "down": (8, 0, 0), "left": (0, 0, 16), "right": (0, 0, -16),
                 "up_left": (-12, 0, 12), "up_right": (-12, 0, -12)}


def V():
    import vela_rig
    return vela_rig


def A():
    import vela_actions
    return vela_actions


def _tone_at(tones, t):
    for a, b, tone in tones:
        if a <= t < b:
            return tone
    return tones[-1][2] if tones else "curious"


def _new(arm):
    arm.animation_data_create()
    arm.animation_data.action = None


def perform(arm, audio, words, fps=24, start=0, tones=None, looks=None, gestures="standing", seed=2,
            name="PERF", lipsync_cues=None):
    vr = V()
    rnd = random.Random(seed)
    tones = tones or [(0, 999, "curious")]
    looks = looks or [(0, 999, "camera")]
    F = lambda t: start + int(round(t * fps))
    end_t = max(w["e"] for w in words) + 0.6
    face = arm.pose.bones["face"]
    names = {}

    # ---- mouth (audio-driven); openness per word from its tone
    _new(arm)
    if lipsync_cues is None:
        cues = []
        for a, b, tone in tones:
            ws = [w for w in words if a <= w["t"] < b]
            if ws:
                cues += LS.analyse(audio, ws, openness=TONES[tone]["open"])
        cues.sort()
    else:
        cues = lipsync_cues
    frames = LS.to_frames(cues, fps)
    face["mouth"] = vr.MOUTHS.index("X_rest")
    face.keyframe_insert('["mouth"]', frame=start, group="face")
    for fa, fb, s in frames:
        face["mouth"] = vr.MOUTHS.index(LS.RIG_NAME[s])
        face.keyframe_insert('["mouth"]', frame=start + fa, group="face")
    face["mouth"] = 0
    face.keyframe_insert('["mouth"]', frame=start + frames[-1][1] + 1, group="face")
    names["mouth"] = vr.finish_action(arm, f"{name}_mouth").name

    # ---- blinks
    _new(arm)
    sentence_ends = [w["e"] for w in words if w["w"].endswith((".", "?", "!"))]
    look_changes = [a for a, b, l in looks[1:]]
    times, t = [], 0.6
    cands = sorted([e + 0.08 for e in sentence_ends] + [c - 0.05 for c in look_changes])
    while t < end_t:
        nxt = t + TONES[_tone_at(tones, t)]["blink"] * rnd.uniform(0.7, 1.3)
        c = [x for x in cands if t + 1.2 <= x < nxt]
        t = c[0] if c else nxt
        if t < end_t:
            times.append(t)
    for s in ("L", "R"):
        face[f"blink_{s}"] = 0.0
        face.keyframe_insert(f'["blink_{s}"]', frame=start, group="face")
    for t in times:
        f = F(t)
        for s in ("L", "R"):
            for df, v in ((-1, 0.0), (1, 1.0), (2, 0.85), (4, 0.1), (5, 0.0)):
                face[f"blink_{s}"] = v
                face.keyframe_insert(f'["blink_{s}"]', frame=f + df, group="face")
    names["blink"] = vr.finish_action(arm, f"{name}_blink").name

    # ---- eyes (look), leading the head by ~3 frames
    _new(arm)
    lk = arm.pose.bones["look"]
    def look_vec(l):
        x, z = LOOK[l] if isinstance(l, str) else l
        return vr.world_vec_to_local(arm, "look", (x, 0, z))
    prev = None
    for a, b, l in looks:
        fa = F(a) - (3 if prev is not None else 0)
        if prev is not None:
            lk.location = look_vec(prev)
            lk.keyframe_insert("location", frame=max(start, fa - 1), group="face")
        lk.location = look_vec(l)
        lk.keyframe_insert("location", frame=max(start, fa + 2), group="face")
        prev = l
    names["eyes"] = vr.finish_action(arm, f"{name}_eyes").name

    # ---- head (COMBINE deltas): tone posture + look-follow + key-word nods
    _new(arm)
    def head_at(t, nod=0.0):
        tone = TONES[_tone_at(tones, t)]
        l = next((l for a, b, l in looks if a <= t < b), "camera")
        hl = HEAD_FOR_LOOK.get(l, (0, 0, 0)) if isinstance(l, str) else (-l[1] * 120, 0, l[0] * 120)
        hx, hy, hz = tone["head"]
        return (hx + hl[0] + nod, hy + hl[1], hz + hl[2])
    keys = {}
    for a, b, l in looks:
        keys[F(a) + 2] = 0.0
        keys[F(a) + 9] = 0.0
    last_nod = -9
    for w in words:
        if w.get("k") and w["t"] - last_nod > 1.4:
            tone = TONES[_tone_at(tones, w["t"])]
            keys[F(w["t"]) - 2] = keys.get(F(w["t"]) - 2, 0.0)
            keys[F(w["t"]) + 2] = tone["nod"]
            keys[F(w["t"]) + 8] = 0.0
            last_nod = w["t"]
    for a, b, tone in tones:
        keys.setdefault(F(a), 0.0)
        keys.setdefault(F(a) + 10, 0.0)
    keys.setdefault(start, 0.0)
    keys.setdefault(F(end_t), 0.0)
    for f in sorted(keys):
        t = (f - start) / fps
        hx, hy, hz = head_at(t, keys[f])
        A().key_pose(arm, {"head": (hx, hy, hz * 0.7), "neck": (0, 0, hz * 0.3)}, f, ["neck", "head"], plant=False)
    names["head"] = vr.finish_action(arm, f"{name}_head").name

    # ---- face: brows + eye shapes per tone, accents on key words
    _new(arm)
    def face_key(f, tone_name, accent=0.0):
        tn = TONES[tone_name]
        for s, sx in (("L", 1), ("R", -1)):
            pb = arm.pose.bones[f"brow.{s}"]
            pb.location = vr.world_vec_to_local(arm, pb.name, (0, 0, tn["raise_"] + accent))
            from mathutils import Quaternion
            q = Quaternion(Vector((0, 1, 0)), -math.radians(tn["angle"]) * sx)
            pb.rotation_quaternion = vr.world_rot_to_local(arm, pb.name, q)
            pb.keyframe_insert("location", frame=f, group="face")
            pb.keyframe_insert("rotation_quaternion", frame=f, group="face")
            face[f"eyes_{s}"] = vr.EYE_SHAPES.index(tn["eyes"])
            face.keyframe_insert(f'["eyes_{s}"]', frame=f, group="face")
    for a, b, tone in tones:
        face_key(max(start, F(a) - 4), _tone_at(tones, a - 0.01) if a > 0 else tone)
        face_key(F(a) + 4, tone)
    last = -9
    for w in words:
        tone = _tone_at(tones, w["t"])
        if w.get("k") and TONES[tone]["accent"] and w["t"] - last > 1.5:
            face_key(F(w["t"]) - 2, tone)
            face_key(F(w["t"]) + 2, tone, TONES[tone]["accent"])
            face_key(F(w["t"]) + 10, tone)
            last = w["t"]
    names["face"] = vr.finish_action(arm, f"{name}_face").name

    # ---- arms: conversational beats on stressed words (cooldown, rotate variants, tone amplitude)
    if gestures in ("standing", "walking"):
        _new(arm)
        acts = A()
        sides = ("R",) if gestures == "walking" else ("L", "R")
        bones = [b for b in vr.BODY_BONES if b.split(".")[0] in ("upper_arm", "forearm", "hand", "fingers",
                                                                     "finger_index", "thumb") and b[-1] in sides]
        rest = {s: acts.REST[s] for s in ("L", "R")}
        variants = ([("R", acts.SMALL, acts.BEAT, "open"), ("both", acts.FRAME, acts.FRAME_B, "open"),
                     ("L", acts.SMALL, acts.BEAT, "open"), ("R", acts.LOW, acts.SMALL, "relaxed")]
                    if gestures == "standing" else
                    [("R", ((-26, -14, -18), (-62, 0, 80)), ((-28, -14, -18), (-70, 0, 82)), "open"),
                     ("R", ((-20, -12, -10), (-50, 0, 70)), ((-22, -12, -10), (-56, 0, 72)), "open")])
        def mix(p0, p1, k):
            return tuple(tuple(a + (b - a) * k for a, b in zip(u, v)) for u, v in zip(p0, p1))
        def key_arms(f, L_, R_, hands):
            p = BA.P(BA.arm("L", *L_), BA.arm("R", *R_), hands=hands)
            acts.key_pose(arm, {k: v for k, v in p.items() if vr.JOINT2BONE.get(k) in bones}, f, bones,
                          plant=False)
        key_arms(start, rest["L"], rest["R"], ("relaxed", "relaxed"))
        last, vi = -9, rnd.randrange(len(variants))
        for w in words:
            tone = TONES[_tone_at(tones, w["t"])]
            if not w.get("k") or w["t"] - last < 2.8 or tone["amp"] < 0.3:
                continue
            side, up, beat, hand = variants[vi % len(variants)]
            vi += 1
            k = tone["amp"]
            Lp = mix(rest["L"], up, k) if side in ("L", "both") else rest["L"]
            Rp = mix(rest["R"], up, k) if side in ("R", "both") else rest["R"]
            Lb = mix(rest["L"], beat, k) if side in ("L", "both") else rest["L"]
            Rb = mix(rest["R"], beat, k) if side in ("R", "both") else rest["R"]
            hands = (hand if side in ("L", "both") else "relaxed", hand if side in ("R", "both") else "relaxed")
            f0 = F(w["t"])
            key_arms(f0 - 10, rest["L"], rest["R"], ("relaxed", "relaxed"))
            key_arms(f0 - 3, Lp, Rp, hands)
            key_arms(f0 + 2, Lb, Rb, hands)
            key_arms(f0 + 10, Lp, Rp, hands)
            key_arms(f0 + 24, rest["L"], rest["R"], ("relaxed", "relaxed"))
            last = w["t"]
        names["arms"] = vr.finish_action(arm, f"{name}_arms").name
    return names


BLEND = {"mouth": "REPLACE", "blink": "REPLACE", "eyes": "REPLACE", "head": "COMBINE", "face": "REPLACE",
         "arms": "REPLACE"}


def add_tracks(arm, names, influence=None):
    """Append performance layers above existing NLA tracks (shot layer stays active on top)."""
    ad = arm.animation_data
    for key in ("arms", "face", "eyes", "head", "blink", "mouth"):
        if key not in names:
            continue
        act = bpy.data.actions[names[key]]
        tr = ad.nla_tracks.new()
        tr.name = f"perf_{key}"
        st = tr.strips.new(act.name, int(act.frame_range[0]), act)
        if hasattr(st, "action_slot") and len(act.slots):
            st.action_slot = act.slots[0]
        st.blend_type = BLEND[key]
        st.extrapolation = "HOLD"          # keep the last look / brow / tone value beyond the final key
        if influence and key in influence:
            st.use_animated_influence = False
            st.influence = influence[key]
