"""
The Observer — long cloak-style coat for VELA (Stage 2).

Hybrid rig, no cloth sim by default:
  * upper coat, waist, collar, mantle and sleeves are skinned to the torso/arms
  * four lower panels (FL, BL, BR, FR) hang from the hips on 2-bone chains:
        hips > coat_XX.w1 (wind driver) > coat_XX.01 (keys + thigh follow)
             > coat_XX.w2 (wind driver) > coat_XX.02 (keys)
  * secondary motion is baked per shot (vela_motion.bake_secondary);
    wind/drama are live driver controls on `coat_ctrl`.
Palette: charcoal body, deep-teal lining/placket, gold trim, restrained cyan.
"""
import math
import bmesh
from mathutils import Vector

import build_archivist as BA

BA.PALETTE.setdefault("charcoal", "#2B2D35")
BA.PALETTE.setdefault("deep_teal", "#163F47")

PANELS = {          # code: (theta start, theta end) degrees from front (-Y) toward her left (+X)
    "FL": (7, 90),
    "BL": (90, 173),
    "BR": (187, 270),
    "FR": (270, 353),
}
ROWS = [  # z, rx, ry   (A-line flare, hem below the knee)
    (0.905, 0.172, 0.131),
    (0.640, 0.214, 0.165),
    (0.430, 0.244, 0.190),
    (0.385, 0.249, 0.194),
]
HINGE_Z, MID_Z, HEM_Z = 0.905, 0.640, 0.385
CAPE = {"FL": 45, "BL": 135, "BR": 225, "FR": 315}     # cape bone angles (deg from front toward her left)
FOLLOW = {"FL": 0.55, "FR": 0.55, "BL": 0.32, "BR": 0.32}   # thigh-follow influence
PANEL_SIDE = {"FL": "L", "BL": "L", "BR": "R", "FR": "R"}
PHASE = {"FL": 0.0, "BL": 1.7, "BR": 3.1, "FR": 4.6}


def ring_pt(theta_deg, rx, ry):
    t = math.radians(theta_deg)
    return (rx * math.sin(t), -ry * math.cos(t))


def panel_center(code, z_index):
    a0, a1 = PANELS[code]
    z, rx, ry = ROWS[z_index]
    x, y = ring_pt((a0 + a1) / 2, rx, ry)
    return Vector((x, y, z))


def panel_thetas(code, cols=4, trim=3.5):
    a0, a1 = PANELS[code]
    if code == "FL":
        return [a0, a0 + trim] + [a0 + trim + (a1 - a0 - trim) * i / cols for i in range(1, cols + 1)]
    if code == "FR":
        return [a0 + (a1 - trim - a0) * i / cols for i in range(cols)] + [a1 - trim, a1]
    return [a0 + (a1 - a0) * i / cols for i in range(cols + 1)]


def build_panel(code, cols=4):
    thetas = panel_thetas(code, cols)
    cols = len(thetas) - 1
    bm = bmesh.new()
    grid = []
    for z, rx, ry in ROWS:
        row = []
        for th in thetas:
            x, y = ring_pt(th, rx, ry)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for r in range(len(ROWS) - 1):
        for i in range(cols):
            f = bm.faces.new((grid[r][i], grid[r][i + 1], grid[r + 1][i + 1], grid[r + 1][i]))
            hem = r == len(ROWS) - 2
            front_edge = (code == "FL" and i == 0) or (code == "FR" and i == cols - 1)
            f.material_index = 1 if (hem or front_edge) else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # make normals point outward
    c = Vector((0, 0, 0.6))
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() - c) < 0:
            f.normal_flip()
    return bm


def build_observer():
    """Create OBS_* construction pieces (pre-merge), using the sheet builder's helpers."""
    ell, loft = BA.ell, BA.loft
    # --- upper coat (chest) and waist (hips)
    up = [(1.00, ell(0.133, 0.098)), (1.10, ell(0.143, 0.104)), (1.22, ell(0.154, 0.114)),
          (1.31, ell(0.167, 0.108)), (1.365, ell(0.136, 0.091)), (1.40, ell(0.075, 0.066))]
    bm, _ = loft(up)
    c_up = BA.obj("OBS_CoatUpper", bm, "charcoal", "chest")
    lo = [(0.86, ell(0.169, 0.129)), (0.94, ell(0.151, 0.113)), (1.035, ell(0.136, 0.100))]
    bm, _ = loft(lo)
    c_lo = BA.obj("OBS_CoatWaist", bm, "charcoal", "hips")
    bm, _ = loft([(0.962, ell(0.156, 0.117)), (1.038, ell(0.145, 0.108))])
    belt = BA.obj("OBS_Belt", bm, "mustard", "hips")
    by = -0.108 * 0.924 - 0.009
    BA.obj("OBS_Clasp", BA.prism_xz(BA.oval(0.044, 0.044, 6), by - 0.004, by + 0.004, off=(0, 0, 1.0)),
           "brass", "hips")
    BA.obj("OBS_ClaspGem", BA.prism_xz(BA.oval(0.018, 0.018, 6), by - 0.007, by - 0.003, off=(0, 0, 1.0)),
           "cyan", "hips")

    # --- tall flared collar, open at the front, teal lining (solidify material offset)
    bm, grid = loft([(1.36, ell(0.094, 0.084)), (1.43, ell(0.103, 0.093)), (1.478, ell(0.112, 0.101))],
                    cap0=False, cap1=False)
    bmesh.ops.delete(bm, geom=[grid[0][7], grid[1][7]], context="FACES")
    col = BA.obj("OBS_Collar", bm, "charcoal", "chest", mats_extra=["deep_teal"], solidify=0.012)
    col.modifiers["Solidify"].material_offset = 1
    bm, grid = loft([(1.472, ell(0.115, 0.104)), (1.488, ell(0.116, 0.105))], cap0=False, cap1=False)
    bmesh.ops.delete(bm, geom=[grid[0][7]], context="FACES")
    BA.obj("OBS_CollarTrim", bm, "mustard", "chest", solidify=0.006)

    # --- shoulder mantle (cloak capelet), open front, gold hem
    rings = [(1.405, ell(0.11, 0.092)), (1.36, ell(0.218, 0.145)), (1.29, ell(0.268, 0.172)),
             (1.185, ell(0.29, 0.19))]
    bm, grid = loft(rings, cap0=False, cap1=False)
    bmesh.ops.delete(bm, geom=[g[7] for g in grid], context="FACES")
    bm.faces.ensure_lookup_table()
    m = BA.obj("OBS_Mantle", bm, "charcoal", "chest", mats_extra=["deep_teal"], solidify=0.011)
    m.modifiers["Solidify"].material_offset = 1
    bm, grid = loft([(1.193, ell(0.292, 0.192)), (1.172, ell(0.294, 0.194))], cap0=False, cap1=False)
    bmesh.ops.delete(bm, geom=[grid[0][7]], context="FACES")
    BA.obj("OBS_MantleTrim", bm, "mustard", "chest", solidify=0.008)

    # --- decals on the coat (same placement logic as the original jacket)
    yu = BA.surface_fn([c_up])
    yl = BA.surface_fn([c_lo, belt])
    BA.obj("OBS_V", BA.surf_poly(yu, [(-0.05, 1.395), (0.05, 1.395), (0.0, 1.255)]), "cream", "chest")
    BA.obj("OBS_Placket", BA.surf_poly(yu, [(-0.009, 1.26), (0.009, 1.26), (0.009, 1.0), (-0.009, 1.0)]),
           "deep_teal", "chest")
    BA.obj("OBS_PlacketLo", BA.surf_poly(yl, [(-0.009, 0.958), (0.009, 0.958), (0.009, 0.865), (-0.009, 0.865)]),
           "deep_teal", "hips")
    for z in (1.175, 1.105):
        BA.obj("OBS_Button", BA.surf_poly(yu, BA.oval(0.016, 0.016, 6, cz=z), lift=0.009), "mustard", "chest")
    BA.obj("OBS_Pin", BA.surf_poly(yu, BA.oval(0.024, 0.024, 6, cx=0.075, cz=1.15), lift=0.004, thick=0.006),
           "cyan", "chest")
    ym = BA.surface_fn([m])
    BA.obj("OBS_Sigil", BA.surf_poly(ym, [(0, 1.31), (0.045, 1.25), (0, 1.19), (-0.045, 1.25)], side=1,
                                      lift=0.014), "mustard", "chest")
    BA.obj("OBS_SigilGem", BA.surf_poly(ym, [(0, 1.27), (0.015, 1.25), (0, 1.23), (-0.015, 1.25)], side=1,
                                         lift=0.02), "cyan", "chest")

    # --- sleeves
    for s, sx in (("L", 1), ("R", -1)):
        x = BA.ARM_X * sx
        BA.obj("OBS_Pad_" + s, BA.ico((x - 0.008 * sx, 0, 1.338), 0.065, (1.0, 0.92, 0.86)), "charcoal",
               "shoulder_" + s)
        bm, _ = loft([(1.35, ell(0.056, 0.054, 6)), (1.08, ell(0.047, 0.046, 6))], off=(x, 0, 0))
        BA.obj("OBS_UpperArm_" + s, bm, "charcoal", "shoulder_" + s)
        bm, _ = loft([(1.095, ell(0.048, 0.047, 6)), (0.885, ell(0.042, 0.041, 6))], off=(x, 0, 0))
        BA.obj("OBS_Forearm_" + s, bm, "charcoal", "elbow_" + s)
        bm, _ = loft([(0.905, ell(0.052, 0.051, 6)), (0.858, ell(0.05, 0.049, 6))], off=(x, 0, 0))
        BA.obj("OBS_Cuff_" + s, bm, "deep_teal", "elbow_" + s)
        bm, _ = loft([(0.862, ell(0.053, 0.052, 6)), (0.85, ell(0.052, 0.051, 6))], off=(x, 0, 0))
        BA.obj("OBS_CuffTrim_" + s, bm, "mustard", "elbow_" + s)

    # --- lower panels
    for code in PANELS:
        o = BA.obj("OBS_Panel_" + code, build_panel(code), "charcoal", "hips",
                   mats_extra=["mustard", "deep_teal", "deep_teal"], solidify=0.011)
        o.modifiers["Solidify"].material_offset = 2
        o.modifiers["Solidify"].offset = -1.0

    # --- satchel worn over the coat (identity kit), slightly higher and forward
    sy = -0.119 - 0.033
    BA.obj("OBS_Strap", BA.surf_strip(yu, (0.118, 1.33), (-0.10, 1.02), 0.03, lift=0.008), "leather", "chest")
    BA.obj("OBS_StrapB", BA.surf_strip(BA.surface_fn([c_up]), (0.118, 1.33), (-0.10, 1.02), 0.03, side=1,
                                       lift=0.008), "leather", "chest")
    BA.obj("OBS_StrapLo", BA.surf_strip(yl, (-0.10, 1.04), (-0.125, 0.985), 0.03, lift=0.012), "leather", "hips")
    BA.obj("OBS_Satchel", BA.box((-0.105, sy, 0.93), (0.15, 0.05, 0.11)), "leather", "hips")
    BA.obj("OBS_SatchelFlap", BA.prism_xz([(-0.18, 0.985), (-0.03, 0.985), (-0.035, 0.937), (-0.105, 0.92),
                                           (-0.175, 0.937)], sy - 0.031, sy - 0.024), "leather_dk", "hips")
    BA.obj("OBS_SatchelTop", BA.box((-0.105, sy, 0.986), (0.152, 0.054, 0.006)), "leather_dk", "hips")
    BA.obj("OBS_SClasp", BA.box((-0.105, sy - 0.033, 0.93), (0.02, 0.006, 0.02)), "brass", "hips")
    BA.obj("OBS_Card", BA.box((-0.075, sy + 0.012, 0.999), (0.05, 0.006, 0.03)), "cyan", "hips")


GROUPS = [
    ("OBS_Coat", "OUTFIT_Observer", ["OBS_CoatUpper", "OBS_CoatWaist", "OBS_Collar", "OBS_Mantle", "OBS_V",
                                     "OBS_Placket", "OBS_Button", "OBS_Pin", "OBS_Sigil", "OBS_Pad_",
                                     "OBS_UpperArm_", "OBS_Forearm_", "OBS_Cuff"]),
    ("OBS_CoatPanels", "OUTFIT_Observer", ["OBS_Panel_"]),
    ("OBS_BeltSet", "OUTFIT_Observer", ["OBS_Belt", "OBS_Clasp"]),
    ("OBS_SatchelSet", "OUTFIT_Observer", ["OBS_Strap", "OBS_Satchel", "OBS_SClasp", "OBS_Card"]),
]

SATCHEL_PIECES = ("Satchel", "Clasp", "Card", "OBS_Satchel", "OBS_SClasp", "OBS_Card")


def weights(src, joint_bone, co):
    """Observer-specific weights; returns None to fall back to the default rule."""
    if src.startswith("OBS_Panel_"):
        code = src.split("_")[2]
        if co.z > HINGE_Z - 0.01:
            return {f"coat_{code}.01": 1.0}
        return {f"coat_{code}.02": 1.0}
    if src.startswith(("OBS_Mantle", "OBS_MantleTrim")):
        side = "L" if co.x > 0 else "R"
        t = max(0.0, min(1.0, (abs(co.x) - 0.15) / 0.12)) * max(0.0, min(1.0, (1.33 - co.z) / 0.12))
        wa = 0.45 * t
        # lower mantle edge rides the four cape bones (secondary motion), blended by angle
        wc = 0.8 * max(0.0, min(1.0, (1.315 - co.z) / 0.11)) * (1 - wa)
        out = {"chest": max(0.0, 1 - wa - wc)}
        if wa > 0.001:
            out[f"upper_arm.{side}"] = wa
        if wc > 0.001:
            ang = math.degrees(math.atan2(co.x, -co.y)) % 360          # 0 = front, 90 = her left
            for code, ca in CAPE.items():
                d = abs((ang - ca + 180) % 360 - 180)
                k = max(0.0, 1 - d / 90.0)
                if k > 0:
                    out[f"cape_{code}"] = out.get(f"cape_{code}", 0) + wc * k
        return out
    if src.startswith(SATCHEL_PIECES):
        return {"satchel": 1.0}
    return None


def add_bones(eb):
    """Coat panel chains, satchel hinge and coat_ctrl (call in armature edit mode)."""
    for code in PANELS:
        h, m, t = panel_center(code, 0), panel_center(code, 1), panel_center(code, 3)
        w1 = eb.new(f"coat_{code}.w1"); w1.head, w1.tail, w1.parent = h, m, eb["hips"]
        b1 = eb.new(f"coat_{code}.01"); b1.head, b1.tail, b1.parent = h, m, w1
        w2 = eb.new(f"coat_{code}.w2"); w2.head, w2.tail, w2.parent = m, t, b1
        b2 = eb.new(f"coat_{code}.02"); b2.head, b2.tail, b2.parent = m, t, w2
        for b in (w1, b1, w2, b2):
            b.roll = 0.0
        w1.use_deform = w2.use_deform = False
    for code, ca in CAPE.items():
        t = math.radians(ca)
        h = Vector((0.24 * math.sin(t), -0.155 * math.cos(t), 1.31))
        tl = Vector((0.285 * math.sin(t), -0.19 * math.cos(t), 1.18))
        b = eb.new(f"cape_{code}")
        b.head, b.tail, b.parent, b.roll = h, tl, eb["chest"], 0.0
    s = eb.new("satchel")
    s.head, s.tail, s.parent = Vector((-0.105, -0.145, 0.975)), Vector((-0.105, -0.145, 0.86)), eb["hips"]
    cc = eb.new("coat_ctrl")
    cc.head, cc.tail, cc.parent, cc.use_deform = Vector((0, 0.35, 0.05)), Vector((0, 0.35, 0.25)), eb["root"], False


PANEL_BONES = [f"coat_{c}.{n}" for c in PANELS for n in ("01", "02")]
CAPE_BONES = [f"cape_{c}" for c in ("FL", "BL", "BR", "FR")]
WIND_BONES = [f"coat_{c}.{n}" for c in PANELS for n in ("w1", "w2")]


OUTFITS = {0: ("ARC_Jacket", "ARC_Belt", "ARC_Satchel"),
           1: ("OBS_Coat", "OBS_CoatPanels", "OBS_BeltSet", "OBS_SatchelSet")}


def flex_var(d, arm, side):
    """driver variable t = thigh local X rotation (negative = flexed forward)."""
    v = d.variables.new()
    v.name, v.type = "t", "TRANSFORMS"
    tg = v.targets[0]
    tg.id, tg.bone_target = arm, f"thigh.{side}"
    tg.transform_type, tg.transform_space, tg.rotation_mode = "ROT_X", "LOCAL_SPACE", "AUTO"
    return v


def setup_controls(arm, add_prop, drv_var):
    import bpy
    pb = arm.pose.bones
    root = pb["root"]
    add_prop(root, "outfit", 0, 0, 1, "0 = The Archivist, 1 = The Observer")
    for idx, names in OUTFITS.items():
        for n in names:
            ob = bpy.data.objects[n]
            for attr in ("hide_render", "hide_viewport"):
                fc = ob.driver_add(attr)
                drv_var(fc.driver, "o", arm, 'pose.bones["root"]["outfit"]')
                fc.driver.expression = f"round(o) != {idx}"
    cc = pb["coat_ctrl"]
    add_prop(cc, "wind", 0.0, 0.0, 3.0, "Wind strength (live)")
    add_prop(cc, "wind_dir", 0.0, -180.0, 180.0, "Direction the coat is blown toward: 0 back, 90 her left")
    add_prop(cc, "gust", 1.0, 0.1, 4.0, "Gust / flutter speed")
    add_prop(cc, "follow_legs", 1.0, 0.0, 1.5, "How much the lower panels follow the thighs")
    add_prop(cc, "secondary", 1.0, 0.0, 3.0, "Baked secondary amount (read by vela_motion.bake_secondary)")
    add_prop(cc, "stiffness", 1.0, 0.3, 3.0, "Baked spring stiffness (read by bake_secondary)")
    for code in PANELS:
        side = PANEL_SIDE[code]
        b1 = pb[f"coat_{code}.01"]
        c = b1.constraints.new("COPY_ROTATION")
        c.name = "follow_thigh"
        c.target, c.subtarget = arm, f"thigh.{side}"
        c.owner_space = c.target_space = "LOCAL"
        c.mix_mode = "BEFORE"
        fc = c.driver_add("influence")
        drv_var(fc.driver, "f", arm, 'pose.bones["coat_ctrl"]["follow_legs"]')
        flex_var(fc.driver, arm, side)
        front_panel = code.startswith("F")
        if front_panel:   # deep flexion (sit/crouch): front panels lie along the thighs
            fc.driver.expression = (f"min(1.0, {FOLLOW[code]}*f + (1-{FOLLOW[code]}*f)"
                                    f"*min(1, max(0, (-t-0.8)/0.7)))")
        else:
            fc.driver.expression = f"min(1.0, {FOLLOW[code]}*f)"
        front = 0.75 if code.startswith("F") else 1.0
        ph = PHASE[code]
        for wb, base, amp, spd, ph2 in ((f"coat_{code}.w1", 0.26, 0.16, 0.21, ph),
                                        (f"coat_{code}.w2", 0.10, 0.24, 0.37, ph + 1.1)):
            w = pb[wb]
            w.rotation_mode = "XYZ"
            for ax, trig in ((0, "cos"), (2, "sin")):
                fc = w.driver_add("rotation_euler", ax)
                d = fc.driver
                drv_var(d, "w", arm, 'pose.bones["coat_ctrl"]["wind"]')
                drv_var(d, "a", arm, 'pose.bones["coat_ctrl"]["wind_dir"]')
                drv_var(d, "g", arm, 'pose.bones["coat_ctrl"]["gust"]')
                sign = "" if ax == 0 else "-"
                d.expression = (f"{sign}w*{front}*({base}+{amp}*sin(frame*g*{spd}+{ph2:.2f}))"
                                f"*{trig}(a*0.017453)")
                if ax == 0:   # flex term: drape front hem over the knee / kick back panels clear of floor
                    k = {("F", "w1"): 0.0, ("F", "w2"): 1.0, ("B", "w1"): 1.25, ("B", "w2"): 0.15}[
                        (code[0], wb.split(".")[-1])]
                    if k:
                        flex_var(d, arm, side)
                        d.expression += f" + {k}*min(1, max(0, (-t-0.8)/0.7))"
