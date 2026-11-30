"""
VELA — Stage 1: rigged base character + essential animation library.

Imports the ORIGINAL sheet builder read-only (../archivist/build_archivist.py)
so geometry, proportions, palette and face match the reference sheets exactly,
then converts it into a production asset:

  * one armature (VELA_Rig) with deform, face, Index and socket bones
  * independent meshes per body / wardrobe piece (skinned, rigid weights + a
    few blended rings exactly where the sheet's rig notes allow)
  * 2.5D replacement face: eye-shape + mouth-shape cards switched by integer
    controls on the `face` bone; brow / eye / look / blink bones
  * Rhubarb-compatible lip-sync mouths (X, A-H) + expression mouths
  * The Index: follow / to-palm / glow / bob / spin controls
  * actions: idle, walk, narrate layer, expressions, sheet gestures, hand poses

    python vela_rig.py build <out.blend>
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "archivist"))
import build_archivist as BA  # noqa: E402  (read-only reuse of the official design)
import vela_observer as OBS  # noqa: E402
import vela_index as IDX  # noqa: E402

R = math.radians
HC = BA.HC

# ---------------------------------------------------------------- bones ----
JOINT2BONE = {"root": "root", "hips": "hips", "spine": "spine", "chest": "chest", "neck": "neck",
              "head": "head", "index_shard": "index_mesh"}
for s in ("L", "R"):
    JOINT2BONE.update({f"shoulder_{s}": f"upper_arm.{s}", f"elbow_{s}": f"forearm.{s}",
                       f"wrist_{s}": f"hand.{s}", f"fingers_{s}": f"fingers.{s}",
                       f"index_{s}": f"finger_index.{s}", f"thumb_{s}": f"thumb.{s}",
                       f"hip_{s}": f"thigh.{s}", f"knee_{s}": f"shin.{s}", f"ankle_{s}": f"foot.{s}"})

BODY_BONES = [b for j, b in JOINT2BONE.items() if j != "index_shard"]

EYE_SHAPES = ["open", "wide", "squint", "happy", "closed", "soft"]
MOUTHS = ["X_rest", "A_mbp", "B_teeth", "C_open", "D_wide", "E_round", "F_pucker", "G_fv", "H_l",
          "smile", "laugh", "o", "smirk", "side", "frown", "firm", "talk"]
EXPR_MOUTH = {"line": "X_rest", "smile": "smile", "laugh": "laugh", "o": "o", "smirk": "smirk",
              "side": "side", "frown": "frown", "firm": "firm", "talk": "talk"}

# mesh groups: (object name, collection, [source prefixes])
GROUPS = [
    ("VELA_Body", "VELA_Base", ["Head", "Nose", "Ear", "Neck", "Palm_", "Fingers_", "Index_L", "Index_R", "Thumb_"]),
    ("VELA_Hair", "VELA_Base", ["Hair", "Bangs_"]),
    ("VELA_Glasses", "VELA_Base", ["Rim", "Temple", "Bridge"]),
    ("ARC_Jacket", "OUTFIT_Archivist", ["Jacket_", "Collar", "V_Inset", "Placket_", "Button", "Pin", "Pocket",
                                        "Sigil", "Vent", "Pad_", "UpperArm_", "Forearm_", "Cuff_"]),
    ("ARC_Turtleneck", "OUTFIT_Archivist", ["Turtleneck"]),
    ("ARC_Belt", "OUTFIT_Archivist", ["Belt", "Buckle"]),
    ("ARC_Satchel", "OUTFIT_Archivist", ["Strap_", "Satchel", "Clasp", "Card"]),
    ("ARC_Trousers", "OUTFIT_Archivist", ["Thigh_", "Shin_"]),
    ("ARC_Boots", "OUTFIT_Archivist", ["BootShaft_", "BootCuff_", "Boot_", "Sole_"]),
    ("INDEX_Shard", "INDEX", ["Index_Shard", "Index_Ring"]),
] + OBS.GROUPS


def group_of(name):
    for gname, col, prefixes in GROUPS:
        for p in prefixes:
            if name == p or name.startswith(p):
                return gname
    return None


# ------------------------------------------------------- face card sets ----
def viseme_shapes(k):
    o, a = BA.oval, BA.arc_strip
    teeth_top = lambda w, z: [(-w / 2, z), (w / 2, z), (w / 2 * 0.85, z - 0.004), (-w / 2 * 0.85, z - 0.004)]
    return {
        "X_rest": [(a(0.032, 0.0055, 0.002), "lip")],
        "A_mbp": [(a(0.030, 0.0075, 0.0), "lip")],
        "B_teeth": [(o(0.030, 0.011, 8, cz=-0.001), "mouth"), (teeth_top(0.024, 0.0035), "teeth")],
        "C_open": [(o(0.030, 0.019, 8, cz=-0.003), "mouth"), (teeth_top(0.024, 0.005), "teeth")],
        "D_wide": [(o(0.036, 0.028, 8, cz=-0.006), "mouth"), (teeth_top(0.028, 0.006), "teeth")],
        "E_round": [(o(0.022, 0.022, 8, cz=-0.003), "mouth")],
        "F_pucker": [(o(0.020, 0.017, 8, cz=-0.002), "lip"), (o(0.010, 0.009, 6, cz=-0.002), "mouth")],
        "G_fv": [(o(0.030, 0.009, 8, cz=-0.002), "mouth"), (teeth_top(0.026, 0.0025), "teeth")],
        "H_l": [(o(0.028, 0.02, 8, cz=-0.003), "mouth"), (o(0.012, 0.007, 6, cz=0.0), "lip"),
                (teeth_top(0.022, 0.005), "teeth")],
    }[k]


def mouth_cards(name):
    if name in ("X_rest", "A_mbp", "B_teeth", "C_open", "D_wide", "E_round", "F_pucker", "G_fv", "H_l"):
        return viseme_shapes(name)
    return BA.mouth_shapes(name)


def build_face_cards():
    """All eye/brow/mouth cards at neutral placement, parented to the head joint."""
    made = []
    for side, sx in (("L", 1), ("R", -1)):
        for kind in EYE_SHAPES:
            for k, (pts, m) in enumerate(BA.eye_shapes(kind, sx)):
                cx, cz = 0.038 * sx, 0.0
                y = BA.head_front_y(cz) - 0.001 - 0.0015 * k
                bm = BA.prism_xz([(cx + x, cz + z) for x, z in pts], y - 0.002, y + 0.004, off=(0, 0, HC))
                o = BA.obj(f"FACE_eye_{side}_{kind}_{k}", bm, m, "head")
                o["face_set"], o["face_bone"] = f"eyes_{side}:{kind}", f"eye_blink.{side}"
                made.append(o)
        bw, bh, cz, cx = 0.036, 0.0085, 0.043, 0.040 * sx
        pts = [(cx + x * sx, cz + z) for x, z in
               [(-bw / 2, -bh / 2), (bw / 2, -bh / 2 * 0.6), (bw / 2, bh / 2 * 0.6), (-bw / 2, bh / 2)]]
        y = BA.head_front_y(cz) - 0.002
        o = BA.obj(f"FACE_brow_{side}", BA.prism_xz(pts, y - 0.003, y + 0.006, off=(0, 0, HC)), "hair", "head")
        o["face_bone"] = f"brow.{side}"
        made.append(o)
    for name in MOUTHS:
        for k, (pts, m) in enumerate(mouth_cards(name)):
            cz = -0.072
            y = BA.head_front_y(cz) - 0.001 - 0.0015 * k
            bm = BA.prism_xz([(x, cz + z) for x, z in pts], y - 0.002, y + 0.005, off=(0, 0, HC))
            o = BA.obj(f"FACE_mouth_{name}_{k}", bm, m, "head")
            o["face_set"], o["face_bone"] = f"mouth:{name}", "mouth"
            made.append(o)
    return made


# --------------------------------------------------------- weight rules ----
def weights_for(src_name, joint, co):
    """Bone weights for one vertex (world rest coords)."""
    b = JOINT2BONE[joint]
    w = OBS.weights(src_name, b, co)
    if w is not None:
        return w
    if src_name == "Jacket_Lower":
        # skirt follows the thighs below the belt: blend hips -> thigh on the near side
        side = "L" if co.x > 0 else "R"
        t = max(0.0, min(1.0, (0.95 - co.z) / 0.175))      # 0 at z>=.95 ... 1 at hem
        side_w = min(1.0, abs(co.x) / 0.09)                # centre line stays with hips
        w = 0.55 * t * side_w
        return {"hips": 1 - w, f"thigh.{side}": w} if w > 0.001 else {"hips": 1.0}
    if src_name.startswith("UpperArm_") and co.z < 1.10:
        s = src_name[-1]
        return {f"upper_arm.{s}": 0.5, f"forearm.{s}": 0.5}
    if src_name.startswith("Thigh_") and co.z < 0.50:
        s = src_name[-1]
        return {f"thigh.{s}": 0.5, f"shin.{s}": 0.5}
    return {b: 1.0}


# ------------------------------------------------------------- build -------
def bone_axis_world(bone_name, arm):
    return arm.data.bones[bone_name].matrix_local.to_3x3()


def build(out_path):
    BA.reset()
    scene = bpy.context.scene
    BA.setup_render((640, 960), 1.95, (0, 0.9), line=1.6, samples=12)
    BA.build_skeleton()
    BA.build_body("neutral")
    # drop the sheet's baked neutral face; the rig carries every card set instead
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name.split("_")[0] in ("Eye", "Brow", "Mouth"):
            bpy.data.objects.remove(o)
    build_face_cards()
    OBS.build_observer()
    bpy.context.view_layer.update()

    rest = {k: v.copy() for k, v in BA.REST.items()}
    # Index shard gets its own glow material so its glow is independently controllable
    idx_mat = BA.mat("cyan").copy()
    idx_mat.name = "index_glow"
    ins_mat = BA.mat("cyan").copy()        # Archive insignia: illuminated on activation (Stage 3)
    ins_mat.name = "insignia_glow"

    # ---------------- armature -------------------------------------------
    arm_data = bpy.data.armatures.new("VELA_Rig")
    arm = bpy.data.objects.new("VELA_Rig", arm_data)
    scene.collection.objects.link(arm)
    arm.show_in_front = True
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    parent_of = {}
    for jn, e in BA.JOINTS.items():
        parent_of[jn] = next((k for k, v in BA.JOINTS.items() if v == e.parent), None)
    child_tip = {
        "root": rest["root"] + Vector((0, 0.3, 0)),
        "hips": rest["spine"], "spine": rest["chest"], "chest": rest["neck"], "neck": rest["head"],
        "head": rest["head"] + Vector((0, 0, 0.30)),
    }
    for s in ("L", "R"):
        child_tip.update({
            f"shoulder_{s}": rest[f"elbow_{s}"], f"elbow_{s}": rest[f"wrist_{s}"],
            f"wrist_{s}": rest[f"fingers_{s}"],
            f"fingers_{s}": rest[f"fingers_{s}"] + Vector((0, 0, -0.065)),
            f"index_{s}": rest[f"index_{s}"] + Vector((0, 0, -0.07)),
            f"thumb_{s}": rest[f"thumb_{s}"] + Vector((0, 0, -0.05)),
            f"hip_{s}": rest[f"knee_{s}"], f"knee_{s}": rest[f"ankle_{s}"],
            f"ankle_{s}": rest[f"ankle_{s}"] + Vector((0, -0.13, -0.06)),
        })
    child_tip["index_shard"] = rest["index_shard"] + Vector((0, 0, 0.12))
    for jn, bn in JOINT2BONE.items():
        b = eb.new(bn)
        b.head, b.tail, b.roll = rest[jn], child_tip[jn], 0.0
    for jn, bn in JOINT2BONE.items():
        p = parent_of[jn]
        if p:
            eb[bn].parent = eb[JOINT2BONE[p]]
    # Index control (follows root), mesh bone under it
    ic = eb.new("index_ctrl")
    ic.head, ic.tail = rest["index_shard"], rest["index_shard"] + Vector((0, 0, 0.16))
    ic.parent = eb["root"]
    eb["index_mesh"].parent = ic
    eb["index_mesh"].use_deform = True
    # palm sockets (where the Index hovers on reveals): along the palm normal
    for s, sx in (("L", 1), ("R", -1)):
        b = eb.new(f"palm_socket.{s}")
        h = rest[f"wrist_{s}"] + Vector((-0.14 * sx, 0, -0.05))
        b.head, b.tail, b.parent, b.use_deform = h, h + Vector((0, 0, 0.05)), eb[f"hand.{s}"], False
    # face bones (children of head)
    def fbone(name, head, tail, parent="head", deform=True):
        b = eb.new(name)
        b.head, b.tail, b.parent, b.use_deform, b.roll = Vector(head), Vector(tail), eb[parent], deform, 0.0
        return b
    fy = BA.head_front_y(0.0)
    for s, sx in (("L", 1), ("R", -1)):
        fbone(f"eye.{s}", (0.038 * sx, fy, HC), (0.038 * sx, fy - 0.03, HC))
        fbone(f"eye_blink.{s}", (0.038 * sx, fy, HC), (0.038 * sx, fy - 0.02, HC), parent=f"eye.{s}")
        by = BA.head_front_y(0.043)
        fbone(f"brow.{s}", (0.040 * sx, by, HC + 0.043), (0.040 * sx, by - 0.03, HC + 0.043))
    my = BA.head_front_y(-0.072)
    fbone("mouth", (0, my, HC - 0.072), (0, my - 0.03, HC - 0.072))
    fbone("look", (0, -0.45, HC), (0, -0.48, HC), deform=False)
    fbone("face", (0, 0.0, HC + 0.26), (0, 0.0, HC + 0.33), deform=False)
    OBS.add_bones(eb)
    IDX.add_bones(eb, rest["index_shard"])
    import vela_actions3 as VA3
    VA3.add_bones(eb, rest)
    IDX.add_bones3(eb, rest["index_shard"])
    bpy.ops.object.mode_set(mode="OBJECT")

    # ---------------- merge pieces into skinned meshes --------------------
    dg = bpy.context.evaluated_depsgraph_get()
    all_bones = [b.name for b in arm_data.bones]
    collections = {}
    for gname, cname, _ in GROUPS:
        if cname not in collections:
            c = bpy.data.collections.new(cname)
            scene.collection.children.link(c)
            collections[cname] = c

    def merge(name, sources, coll_name):
        bm = bmesh.new()
        dl = bm.verts.layers.deform.verify()
        mats = []
        for o in sources:
            ev = o.evaluated_get(dg)
            tmp = ev.to_mesh()
            tmp.transform(o.matrix_world)
            n_v, n_f = len(bm.verts), len(bm.faces)
            bm.from_mesh(tmp)
            bm.verts.ensure_lookup_table()
            bm.faces.ensure_lookup_table()
            remap = []
            for m in o.data.materials:
                mm = idx_mat if (name == "INDEX_Shard" and m.name == "cyan") else m
                if m.name == "cyan" and o.name.split(".")[0] in IDX.INSIGNIA_PIECES:
                    mm = ins_mat
                if mm not in mats:
                    mats.append(mm)
                remap.append(mats.index(mm))
            for f in bm.faces[n_f:]:
                f.material_index = remap[f.material_index] if f.material_index < len(remap) else 0
            for v in bm.verts[n_v:]:
                for bn, w in weights_for(o.name.split(".")[0], o["joint"], v.co).items():
                    v[dl][all_bones.index(bn)] = w
            ev.to_mesh_clear()
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = False
        ob = bpy.data.objects.new(name, me)
        collections[coll_name].objects.link(ob)
        for m in mats:
            me.materials.append(m)
        for bn in all_bones:
            ob.vertex_groups.new(name=bn)
        ob.parent = arm
        md = ob.modifiers.new("Armature", "ARMATURE")
        md.object = arm
        return ob

    srcs = [o for o in bpy.data.objects if o.type == "MESH"]
    stray = [o.name for o in srcs if not o.name.startswith("FACE_") and group_of(o.name) is None]
    assert not stray, f"unassigned pieces: {stray}"
    for gname, cname, _ in GROUPS:
        members = [o for o in srcs if group_of(o.name) == gname]
        merge(gname, members, cname)

    # face cards: one mesh per card set (replacement animation)
    fc = bpy.data.collections.new("VELA_Face")
    scene.collection.children.link(fc)
    sets = {}
    for o in srcs:
        if o.name.startswith("FACE_brow"):
            sets[o.name] = [o]
        elif o.name.startswith("FACE_"):
            sets.setdefault(o["face_set"], []).append(o)
    face_objs = {}
    for key, members in sets.items():
        # brows / cards follow their face bone instead of the head joint
        for m in members:
            m["joint_bone"] = m["face_bone"]
        nm = "FACE_" + key.replace(":", "_") if not key.startswith("FACE_") else key
        bm_name = nm
        ob = merge_face(bm_name, members, arm, all_bones, dg, fc)
        face_objs[key] = ob

    # remove the construction objects + joints
    # Deleting the construction pieces in this session crashes headless bpy 5.2,
    # so save, reopen clean, then remove them.
    keep = {o.name for o in bpy.data.objects if o not in srcs}
    face_keys = {k: ob.name for k, ob in face_objs.items()}
    del dg
    tmp = os.path.abspath(out_path) + ".stage.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp)
    bpy.ops.wm.open_mainfile(filepath=tmp)
    os.remove(tmp)
    bpy.data.batch_remove([o for o in bpy.data.objects if o.name not in keep or o.type == "EMPTY"])
    bpy.context.view_layer.update()
    arm = bpy.data.objects["VELA_Rig"]
    face_objs = {k: bpy.data.objects[n] for k, n in face_keys.items()}
    idx_mat = bpy.data.materials["index_glow"]
    os.makedirs(os.path.join(HERE, "textures"), exist_ok=True)
    beam_mat, holo_mat = IDX.build_fx(arm, HERE)
    setup_controls(arm, face_objs, idx_mat)
    OBS.setup_controls(arm, add_prop, drv_var)
    IDX.setup_controls(arm, beam_mat, holo_mat, add_prop, drv_var)
    import vela_actions3 as VA3
    mats3 = IDX.build_fx3(arm, HERE)
    VA3.setup_ik(arm, add_prop, drv_var)
    IDX.setup_controls3(arm, mats3, add_prop, drv_var)
    IDX.exclude_from_outlines([o for o in bpy.data.objects if o.name.startswith(
        ("INDEX_Beam", "INDEX_ScanRing", "INDEX_Holo", "INDEX_IDCard", "INDEX_Waypoint", "INDEX_Transition",
         "INDEX_Transform"))])
    bc = arm.data.collections
    for gname, names in (("Coat", OBS.PANEL_BONES + ["coat_ctrl"]), ("Props", ["satchel"]),
                         ("Index", ["index_target", "index_holo"]),
                         ("Mechanics", OBS.WIND_BONES + ["index_beam", "index_scanring", "index_follow",
                                                         "index_transition", "index_transform", "prop.L", "prop.R"]),
                         ("IK", ["hand_ik.L", "hand_ik.R", "elbow_pole.L", "elbow_pole.R"]),
                         ("Coat", OBS.CAPE_BONES), ("Index", ["index_waypoint", "index_idcard"])):
        c = bc.get(gname) or bc.new(gname)
        for n in names:
            c.assign(arm.data.bones[n])
    for o in bpy.data.collections["OUTFIT_Observer"].objects:
        pass
    import vela_actions
    vela_actions.build_actions(arm)
    VA3.build(arm)
    arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_path), compress=True)
    print("SAVED", out_path)


def merge_face(name, members, arm, all_bones, dg, coll):
    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    mats = []
    for o in members:
        tmp = o.evaluated_get(dg).to_mesh()
        tmp.transform(o.matrix_world)
        n_v, n_f = len(bm.verts), len(bm.faces)
        bm.from_mesh(tmp)
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        m = o.data.materials[0]
        if m not in mats:
            mats.append(m)
        for f in bm.faces[n_f:]:
            f.material_index = mats.index(m)
        for v in bm.verts[n_v:]:
            v[dl][all_bones.index(o["joint_bone"])] = 1.0
        o.evaluated_get(dg).to_mesh_clear()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    for bn in all_bones:
        ob.vertex_groups.new(name=bn)
    ob.parent = arm
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    return ob


# ------------------------------------------------------------ controls -----
def add_prop(pb, name, val, lo, hi, desc):
    pb[name] = val
    ui = pb.id_properties_ui(name)
    ui.update(min=lo, max=hi, soft_min=lo, soft_max=hi, description=desc)


def drv_var(d, name, arm, path):
    v = d.variables.new()
    v.name = name
    v.type = "SINGLE_PROP"
    v.targets[0].id_type = "OBJECT"
    v.targets[0].id = arm
    v.targets[0].data_path = path
    return v


def local_axis_for_world(arm, bone, world_axis):
    """Index of the bone-local axis most aligned with a world axis (and its sign)."""
    m = arm.data.bones[bone].matrix_local.to_3x3()
    best = max(range(3), key=lambda i: abs(m.col[i].dot(world_axis)))
    return best, 1 if m.col[best].dot(world_axis) > 0 else -1


def setup_controls(arm, face_objs, idx_mat):
    pose = arm.pose
    face = pose.bones["face"]
    add_prop(face, "mouth", 0, 0, len(MOUTHS) - 1, "Mouth card: " + ", ".join(f"{i}={m}" for i, m in enumerate(MOUTHS)))
    for s in ("L", "R"):
        add_prop(face, f"eyes_{s}", 0, 0, len(EYE_SHAPES) - 1,
                 "Eye card: " + ", ".join(f"{i}={m}" for i, m in enumerate(EYE_SHAPES)))
        add_prop(face, f"blink_{s}", 0.0, 0.0, 1.0, "0 open … 1 closed")
    # card visibility drivers
    for key, ob in face_objs.items():
        if key.startswith("FACE_brow"):
            continue
        prop, shape = key.split(":")
        idx = (MOUTHS if prop == "mouth" else EYE_SHAPES).index(shape)
        for attr in ("hide_render", "hide_viewport"):
            fcu = ob.driver_add(attr)
            d = fcu.driver
            d.type = "SCRIPTED"
            drv_var(d, "v", arm, f'pose.bones["face"]["{prop}"]')
            d.expression = f"round(v) != {idx}"
    # blink: scale the eye_blink bone along world Z
    for s in ("L", "R"):
        bn = f"eye_blink.{s}"
        ax, _ = local_axis_for_world(arm, bn, Vector((0, 0, 1)))
        pb = pose.bones[bn]
        fcu = pb.driver_add("scale", ax)
        d = fcu.driver
        d.type = "SCRIPTED"
        drv_var(d, "b", arm, f'pose.bones["face"]["blink_{s}"]')
        d.expression = "max(0.08, 1 - 0.92*b)"
        # eyes follow the shared `look` control (offset, clamped to the face plane)
        e = pose.bones[f"eye.{s}"]
        c = e.constraints.new("COPY_LOCATION")
        c.target, c.subtarget = arm, "look"
        c.use_offset = True
        c.target_space = c.owner_space = "LOCAL"
        c.influence = 0.08
        lim = e.constraints.new("LIMIT_LOCATION")
        lim.owner_space = "LOCAL"
        for a in ("x", "y", "z"):
            setattr(lim, f"use_min_{a}", True)
            setattr(lim, f"use_max_{a}", True)
            setattr(lim, f"min_{a}", -0.009)
            setattr(lim, f"max_{a}", 0.009)
    # The Index
    ic = pose.bones["index_ctrl"]
    add_prop(ic, "to_palm_L", 0.0, 0.0, 1.0, "Fly to / hover over the left palm")
    add_prop(ic, "to_palm_R", 0.0, 0.0, 1.0, "Fly to / hover over the right palm")
    add_prop(ic, "glow", 2.2, 0.0, 20.0, "Emission strength")
    add_prop(ic, "bob", 1.0, 0.0, 3.0, "Hover bob amount")
    add_prop(ic, "spin", 1.0, -5.0, 5.0, "Idle spin speed")
    for s in ("L", "R"):
        c = ic.constraints.new("COPY_LOCATION")
        c.name = f"to_palm_{s}"
        c.target, c.subtarget = arm, f"palm_socket.{s}"
        fcu = c.driver_add("influence")
        drv_var(fcu.driver, "v", arm, f'pose.bones["index_ctrl"]["to_palm_{s}"]')
        fcu.driver.expression = "v"
    im = pose.bones["index_mesh"]
    im.rotation_mode = "XYZ"
    up_ax, sgn = local_axis_for_world(arm, "index_mesh", Vector((0, 0, 1)))
    fcu = im.driver_add("location", up_ax)
    drv_var(fcu.driver, "b", arm, 'pose.bones["index_ctrl"]["bob"]')
    fcu.driver.expression = f"{sgn}*0.018*b*sin(frame*0.11)"
    fcu = im.driver_add("rotation_euler", up_ax)
    drv_var(fcu.driver, "s", arm, 'pose.bones["index_ctrl"]["spin"]')
    fcu.driver.expression = "frame*0.035*s"
    bsdf = idx_mat.node_tree.nodes.get("Principled BSDF")
    fcu = bsdf.inputs["Emission Strength"].driver_add("default_value")
    drv_var(fcu.driver, "g", arm, 'pose.bones["index_ctrl"]["glow"]')
    fcu.driver.expression = "g"
    # bone collections for animators
    groups = {
        "Body": BODY_BONES, "Fingers": [b for b in BODY_BONES if b.split(".")[0] in ("fingers", "finger_index", "thumb")],
        "Face": ["face", "look", "eye.L", "eye.R", "brow.L", "brow.R", "mouth"],
        "Index": ["index_ctrl"], "Mechanics": ["index_mesh", "eye_blink.L", "eye_blink.R", "palm_socket.L", "palm_socket.R"],
    }
    for gname, names in groups.items():
        bc = arm.data.collections.new(gname)
        for n in names:
            bc.assign(arm.data.bones[n])
    arm.data.collections["Mechanics"].is_visible = False
    for pb in pose.bones:
        pb.rotation_mode = "XYZ" if pb.name == "index_mesh" else "QUATERNION"


# -------------------------------------------------------------- posing -----
def world_rot_to_local(arm, bone, q_world):
    rr = arm.data.bones[bone].matrix_local.to_quaternion()
    return rr.inverted() @ q_world @ rr


def world_vec_to_local(arm, bone, v):
    return arm.data.bones[bone].matrix_local.to_3x3().inverted() @ Vector(v)


def reset_pose(arm, bones=None):
    for pb in arm.pose.bones:
        if bones and pb.name not in bones:
            continue
        pb.location = (0, 0, 0)
        if pb.rotation_mode == "QUATERNION":
            pb.rotation_quaternion = (1, 0, 0, 0)
        else:
            pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)


def set_pose(arm, pose, root_rot=0.0):
    """Apply a sheet pose (joint-name -> world-axis ZYX euler degrees)."""
    for jn, rot in pose.items():
        if jn not in BA.REST and jn not in JOINT2BONE:
            continue
        bn = JOINT2BONE.get(jn)
        if not bn or bn == "index_mesh":
            continue
        q = Euler([R(a) for a in rot], "ZYX").to_quaternion()
        arm.pose.bones[bn].rotation_quaternion = world_rot_to_local(arm, bn, q)
    if root_rot:
        arm.pose.bones["root"].rotation_quaternion = world_rot_to_local(
            arm, "root", Euler((0, 0, R(root_rot)), "ZYX").to_quaternion())


def ground_offset(arm):
    """Lowest body vertex z for the current pose (used to plant the feet)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    zmin = 1e9
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm and o.name.startswith(("ARC_Boots", "VELA_Body", "ARC_Trousers")):
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            mw = o.matrix_world
            for v in me.vertices:
                zmin = min(zmin, (mw @ v.co).z)
            ev.to_mesh_clear()
    return zmin


def set_hips_drop(arm, dz):
    arm.pose.bones["hips"].location = world_vec_to_local(arm, "hips", (0, 0, dz))


def set_expression(arm, name):
    e = BA.EXPR[name]
    face = arm.pose.bones["face"]
    for s, sx in (("L", 1), ("R", -1)):
        raise_, ang = (e["brow"][0], e["brow"][1]) if s == "L" else (e["brow"][2], e["brow"][3])
        pb = arm.pose.bones[f"brow.{s}"]
        pb.location = world_vec_to_local(arm, pb.name, (0, 0, raise_))
        q = Quaternion(Vector((0, 1, 0)), -R(ang) * sx)
        pb.rotation_quaternion = world_rot_to_local(arm, pb.name, q)
        kind = e["eyes"]
        if kind == "open_l_squint_r":
            kind = "open" if s == "L" else "squint"
        face[f"eyes_{s}"] = EYE_SHAPES.index(kind)
        face[f"blink_{s}"] = 0.0
    face["mouth"] = MOUTHS.index(EXPR_MOUTH[e["mouth"]])
    lx, lz = e["look"]
    arm.pose.bones["look"].location = world_vec_to_local(arm, "look", (lx / 0.08, 0, lz / 0.08))


FACE_BONES = ["brow.L", "brow.R", "look"]
FACE_PROPS = ["mouth", "eyes_L", "eyes_R", "blink_L", "blink_R"]


def key_bones(arm, bones, frame, loc=False):
    for bn in bones:
        pb = arm.pose.bones[bn]
        pb.keyframe_insert("rotation_quaternion", frame=frame, group=bn)
        if loc:
            pb.keyframe_insert("location", frame=frame, group=bn)


def key_face(arm, frame):
    for bn in FACE_BONES:
        arm.pose.bones[bn].keyframe_insert("location", frame=frame, group="face")
        arm.pose.bones[bn].keyframe_insert("rotation_quaternion", frame=frame, group="face")
    face = arm.pose.bones["face"]
    for p in FACE_PROPS:
        face.keyframe_insert(f'["{p}"]', frame=frame, group="face")


def finish_action(arm, name, cyclic=False, constant_props=True):
    act = arm.animation_data.action
    act.name = name
    act.use_fake_user = True
    for fc in action_fcurves(act):
        if constant_props and fc.data_path.endswith(('["mouth"]', '["eyes_L"]', '["eyes_R"]')):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
        if cyclic:
            fc.modifiers.new("CYCLES")
    try:
        act.asset_mark()
    except Exception:
        pass
    arm.animation_data.action = None
    return act


def action_fcurves(act):
    try:
        return list(act.fcurves)
    except Exception:
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out


# ------------------------------------------------------------- actions -----
def mirror_pose(p):
    out = {}
    for k, v in p.items():
        if not isinstance(v, tuple):
            continue
        nk = k[:-2] + ("_R" if k.endswith("_L") else "_L") if k.endswith(("_L", "_R")) else k
        out[nk] = (v[0], -v[1], -v[2])
    return out


RELAXED = BA.P(BA.arm("L", (0, -6, 0), (-8, 0, 0)), BA.arm("R", (0, -6, 0), (-8, 0, 0)),
               BA.leg("L", (0, -2, 0)), BA.leg("R", (0, -2, 0)))


def build_actions(arm):
    arm.animation_data_create()
    body = BODY_BONES
    bpy.context.view_layer.update()

    # -------- rest / A-pose reference
    reset_pose(arm)
    set_pose(arm, BA.A_POSE)
    key_bones(arm, body, 1, loc=True)
    finish_action(arm, "VELA_ref_Apose")

    # -------- idle + breathing (96f loop, 2 breaths, weight on R leg, blinks, glance)
    def idle_pose(t):
        breath = math.sin(t * 2 * math.pi * 2)       # 2 breaths per loop
        sway = math.sin(t * 2 * math.pi)
        p = dict(RELAXED)
        p.update(BA.leg("R", (0, -3, 0)))
        p.update(BA.leg("L", (-4, -5, 6), 6, -2))
        p["hips"] = (0, 2.5 + 0.6 * sway, 0)
        p["spine"] = (0, -1.5, 0)
        p["chest"] = (-1.5 * breath, -1.0, 0)
        p["neck"] = (0.8 * breath, 0, 0)
        p["head"] = (-0.5 * breath, 1.5, 3 * sway)
        p.update(BA.arm("L", (0, -6 - 1.2 * breath, 0), (-8, 0, 0)))
        p.update(BA.arm("R", (0, -6 - 1.2 * breath, 0), (-10, 0, 0)))
        return p
    for f in range(0, 97, 8):
        reset_pose(arm, body)
        set_pose(arm, idle_pose(f / 96))
        set_hips_drop(arm, 0.0)
        set_hips_drop(arm, -ground_offset(arm))
        key_bones(arm, body, f, loc=True)
    face = arm.pose.bones["face"]
    for f, b in ((0, 0), (30, 0), (32, 1), (35, 0), (78, 0), (80, 1), (82, 0.2), (84, 0), (96, 0)):
        for s in ("L", "R"):
            face[f"blink_{s}"] = b
            face.keyframe_insert(f'["blink_{s}"]', frame=f, group="face")
    lk = arm.pose.bones["look"]
    for f, x in ((0, 0), (44, 0), (48, 0.09), (64, 0.09), (68, 0), (96, 0)):
        lk.location = world_vec_to_local(arm, "look", (x, 0, 0))
        lk.keyframe_insert("location", frame=f, group="face")
    finish_action(arm, "VELA_idle_breathe", cyclic=True)

    # -------- walk (24f loop, in place; travel lives on the root per shot)
    W = BA.WALK
    keys = [(0, W["contact"]), (3, W["down"]), (6, W["passing"]), (9, W["up"]), (12, mirror_pose(W["contact"])),
            (15, mirror_pose(W["down"])), (18, mirror_pose(W["passing"])), (21, mirror_pose(W["up"])),
            (24, W["contact"])]
    for f, p in keys:
        reset_pose(arm, body)
        set_pose(arm, p)
        set_hips_drop(arm, 0.0)
        set_hips_drop(arm, -ground_offset(arm))
        key_bones(arm, body, f, loc=True)
    # measure stride: planted left foot travels back from f0 to f12
    def foot_y(frame_pose, side):
        reset_pose(arm, body)
        set_pose(arm, frame_pose)
        bpy.context.view_layer.update()
        return (arm.matrix_world @ arm.pose.bones[f"foot.{side}"].head).y
    stride = foot_y(mirror_pose(W["contact"]), "L") - foot_y(W["contact"], "L")
    act = finish_action(arm, "VELA_walk", cyclic=True)
    act["stride_m_per_24f"] = 2 * stride
    act["note"] = "In place. Animate root travel at -Y speed = stride_m_per_24f / 24 per frame."

    # -------- narrate layer (upper body + mouth only, 48f) — stacks on walk/idle
    talk_bones = ["upper_arm.R", "forearm.R", "hand.R", "fingers.R", "finger_index.R", "thumb.R", "neck", "head"]
    beats = [(0, 0), (12, 1), (24, 0.3), (36, 1), (48, 0)]
    for f, b in beats:
        reset_pose(arm, talk_bones)
        p = BA.P(BA.arm("R", (-28 - 10 * b, -16, -18), (-72 - 12 * b, 0, 85)),
                 neck=(0, 0, -8), head=(-4 + 5 * b, -4, -10 + 4 * b), hands=("relaxed", "open"))
        set_pose(arm, {k: v for k, v in p.items() if JOINT2BONE.get(k) in talk_bones})
        key_bones(arm, talk_bones, f)
    babble = ["X_rest", "C_open", "B_teeth", "E_round", "D_wide", "B_teeth", "A_mbp", "C_open", "F_pucker",
              "B_teeth", "D_wide", "H_l", "X_rest"]
    for i, m in enumerate(babble):
        face["mouth"] = MOUTHS.index(m)
        face.keyframe_insert('["mouth"]', frame=i * 4, group="face")
    finish_action(arm, "VELA_layer_narrate", cyclic=True)

    # -------- expressions (face-only actions)
    for name in ("neutral", "smile", "delight", "surprise", "skeptical", "thinking", "concern", "determined",
                 "talking"):
        set_expression(arm, name)
        key_face(arm, 1)
        finish_action(arm, f"VELA_expr_{name}")
    set_expression(arm, "neutral")

    # -------- sheet gestures (full-body poses) + hand poses
    for name, p in BA.GESTURES.items():
        reset_pose(arm, body)
        set_pose(arm, p)
        set_hips_drop(arm, 0.0)
        set_hips_drop(arm, -ground_offset(arm))
        key_bones(arm, body, 1, loc=True)
        ic = arm.pose.bones["index_ctrl"]
        ic["to_palm_L"] = 1.0 if p.get("shard_on") == "L" else 0.0
        ic.keyframe_insert('["to_palm_L"]', frame=1, group="index")
        finish_action(arm, f"VELA_gest_{name}")
    for hk in ("relaxed", "open", "spread", "cup", "point", "fist", "chin"):
        for s in ("L", "R"):
            hp = BA.hand_preset(hk, s)
            hb = [JOINT2BONE[j] for j in hp]
            reset_pose(arm, hb)
            set_pose(arm, hp)
            key_bones(arm, hb, 1)
            finish_action(arm, f"VELA_hand_{hk}.{s}")
    reset_pose(arm)
    arm.pose.bones["index_ctrl"]["to_palm_L"] = 0.0


if __name__ == "__main__":
    cmd, out = sys.argv[-2], sys.argv[-1]
    if cmd == "build":
        build(out)
