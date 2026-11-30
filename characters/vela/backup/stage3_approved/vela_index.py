"""
The Index — environmental interaction rig (Stage 2).

Bones (added in armature edit mode by add_bones):
  index_follow   socket on the chest (Index rides the body when follow_body = 1)
  index_target   free target in the world (what the Index scans / points at)
  index_beam     Stretch-To from the shard to index_target (scan beam mesh)
  index_scanring pulse ring at the target
  index_holo     hologram display panel, placed relative to the Index
Controls on index_ctrl (keyable):
  follow_body, to_palm_L/R, glow, bob, spin, scan, holo, pulse
"""
import math, os
import bpy, bmesh
from mathutils import Vector


def add_bones(eb, rest_shard):
    p = Vector(rest_shard)
    f = eb.new("index_follow")
    f.head, f.tail, f.parent, f.use_deform = p, p + Vector((0, 0, 0.06)), eb["chest"], False
    t = eb.new("index_target")
    tp = Vector((-0.78, -0.55, 0.95))
    t.head, t.tail, t.parent, t.use_deform = tp, tp + Vector((0, 0, 0.12)), eb["root"], False
    b = eb.new("index_beam")
    b.head, b.tail, b.parent = p, tp, eb["index_ctrl"]
    r = eb.new("index_scanring")
    r.head, r.tail, r.parent = tp, tp + Vector((0, 0, 0.08)), eb["index_target"]
    h = eb.new("index_holo")
    h.head, h.tail, h.parent = p + Vector((0.0, -0.03, 0.02)), p + Vector((0.0, -0.03, 0.14)), eb["index_ctrl"]


def _emit_mat(name, color, strength, alpha_prop=None, image=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color + (1,)
    em.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.name = "alpha_mix"
    mix.inputs[0].default_value = 0.5
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    if image is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.name = "alpha_mul"
        mul.inputs[1].default_value = 0.85
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(tex.outputs["Color"], bw.inputs[0])
        nt.links.new(bw.outputs[0], mul.inputs[0])
        nt.links.new(mul.outputs[0], mix.inputs[0])
    try:
        m.blend_method = "BLEND"
    except Exception:
        pass
    return m


def _rigid(name, bm, bone, mats, arm, coll):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    ob.parent = arm
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    return ob


def holo_image(path):
    """Placeholder hologram content (map/diagram card) — swap the image per episode."""
    from PIL import Image, ImageDraw
    W, H = 512, 330
    im = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    c = (79, 227, 214)
    dim = (24, 90, 86)
    for x in range(0, W, 32):
        d.line((x, 0, x, H), fill=dim)
    for y in range(0, H, 32):
        d.line((0, y, W, y), fill=dim)
    for i, r in enumerate((110, 80, 52, 26)):
        d.polygon([(180 + r * math.cos(a) * (1 + 0.15 * math.sin(3 * a + i)),
                    170 + r * 0.7 * math.sin(a)) for a in [k * 2 * math.pi / 14 for k in range(14)]],
                  outline=c)
    d.line((300, 60, 300, 280), fill=c, width=2)
    for k in range(6):
        d.rectangle((320, 70 + k * 34, 320 + 40 + (k * 37) % 120, 84 + k * 34), fill=c if k % 2 == 0 else dim)
    d.polygon([(450, 40), (480, 80), (450, 120), (420, 80)], outline=c, width=3)
    d.rectangle((2, 2, W - 3, H - 3), outline=c, width=3)
    im.save(path)
    return path


def build_fx(arm, here):
    """Create beam / scan ring / hologram meshes (call after the clean reopen)."""
    coll = bpy.data.collections.get("INDEX")
    cyan = (0.08, 0.77, 0.69)
    beam_mat = _emit_mat("index_beam", cyan, 2.5)
    img_path = holo_image(os.path.join(here, "textures", "index_holo_placeholder.png"))
    img = bpy.data.images.load(img_path)
    img.pack()
    holo_mat = _emit_mat("index_holo", cyan, 2.0, image=img)
    ring_mat = bpy.data.materials["cyan"]

    # beam: 6-sided cone from the shard toward the target, along the bone
    bb = arm.data.bones["index_beam"]
    head, tail = bb.head_local, bb.tail_local
    axis = (tail - head).normalized()
    side = axis.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(axis).normalized()
    bm = bmesh.new()
    apex = bm.verts.new(head + axis * 0.03)
    ring = [bm.verts.new(tail + (side * math.cos(a) + up * math.sin(a)) * 0.15)
            for a in [k * 2 * math.pi / 6 for k in range(6)]]
    for i in range(6):
        bm.faces.new((apex, ring[i], ring[(i + 1) % 6]))
    _rigid("INDEX_Beam", bm, "index_beam", [beam_mat], arm, coll)

    # scan ring: flat octagon ring at the target
    tp = arm.data.bones["index_scanring"].head_local
    bm = bmesh.new()
    o = [bm.verts.new(tp + Vector((0.17 * math.cos(a), 0.17 * math.sin(a), 0.002))) for a in
         [k * 2 * math.pi / 8 for k in range(8)]]
    i_ = [bm.verts.new(tp + Vector((0.15 * math.cos(a), 0.15 * math.sin(a), 0.002))) for a in
          [k * 2 * math.pi / 8 for k in range(8)]]
    for k in range(8):
        bm.faces.new((o[k], o[(k + 1) % 8], i_[(k + 1) % 8], i_[k]))
    _rigid("INDEX_ScanRing", bm, "index_scanring", [ring_mat], arm, coll)

    # hologram panel (XZ plane facing -Y) + thin frame
    hb = arm.data.bones["index_holo"]
    c = hb.head_local + Vector((0, 0, 0.08))
    w, h = 0.29, 0.187
    bm = bmesh.new()
    vs = [bm.verts.new(c + Vector(p)) for p in ((-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = (u, v)
    _rigid("INDEX_Holo", bm, "index_holo", [holo_mat], arm, coll)
    bm = bmesh.new()
    t = 0.008
    for (x0, z0, x1, z1) in ((-w - t, h, w + t, h + t), (-w - t, -h - t, w + t, -h), (-w - t, -h, -w, h),
                             (w, -h, w + t, h)):
        bm.faces.new([bm.verts.new(c + Vector(p)) for p in ((x0, -0.002, z0), (x1, -0.002, z0),
                                                              (x1, -0.002, z1), (x0, -0.002, z1))])
    _rigid("INDEX_HoloFrame", bm, "index_holo", [ring_mat], arm, coll)
    return beam_mat, holo_mat


def setup_controls(arm, beam_mat, holo_mat, add_prop, drv_var):
    pb = arm.pose.bones
    ic = pb["index_ctrl"]
    add_prop(ic, "follow_body", 0.0, 0.0, 1.0, "0 = follow root, 1 = ride the chest (sit/crouch/run)")
    add_prop(ic, "scan", 0.0, 0.0, 1.0, "Scan beam + ring on index_target")
    add_prop(ic, "holo", 0.0, 0.0, 1.0, "Hologram display (scales in)")
    add_prop(ic, "pulse", 0.0, 0.0, 1.0, "Reaction pulse: glow spike + swell")
    # follow-body goes first in the stack so palm moves still override it
    c = ic.constraints.new("COPY_LOCATION")
    c.name = "follow_body"
    c.target, c.subtarget = arm, "index_follow"
    while ic.constraints[0].name != "follow_body":
        ic.constraints.move(len(ic.constraints) - 1, 0)
    fc = c.driver_add("influence")
    drv_var(fc.driver, "v", arm, 'pose.bones["index_ctrl"]["follow_body"]')
    fc.driver.expression = "v"
    # beam stretches to the target
    st = pb["index_beam"].constraints.new("STRETCH_TO")
    st.target, st.subtarget = arm, "index_target"
    st.volume = "NO_VOLUME"
    # visibility + intensity
    for name, prop in (("INDEX_Beam", "scan"), ("INDEX_ScanRing", "scan"), ("INDEX_Holo", "holo"),
                       ("INDEX_HoloFrame", "holo")):
        ob = bpy.data.objects[name]
        for attr in ("hide_render", "hide_viewport"):
            fc = ob.driver_add(attr)
            drv_var(fc.driver, "v", arm, f'pose.bones["index_ctrl"]["{prop}"]')
            fc.driver.expression = "v < 0.01"
    fc = beam_mat.node_tree.nodes["alpha_mix"].inputs[0].driver_add("default_value")
    drv_var(fc.driver, "v", arm, 'pose.bones["index_ctrl"]["scan"]')
    fc.driver.expression = "0.42*v"
    fc = holo_mat.node_tree.nodes["alpha_mul"].inputs[1].driver_add("default_value")
    drv_var(fc.driver, "v", arm, 'pose.bones["index_ctrl"]["holo"]')
    fc.driver.expression = "0.9*v"
    # holo scales in; scan ring pulses
    h = pb["index_holo"]
    for ax in range(3):
        fc = h.driver_add("scale", ax)
        drv_var(fc.driver, "v", arm, 'pose.bones["index_ctrl"]["holo"]')
        fc.driver.expression = "max(0.001, v)"
        fc = pb["index_scanring"].driver_add("scale", ax)
        drv_var(fc.driver, "v", arm, 'pose.bones["index_ctrl"]["scan"]')
        fc.driver.expression = "max(0.001, v*(0.75 + 0.3*sin(frame*0.45)))"
        fc = pb["index_mesh"].driver_add("scale", ax)
        drv_var(fc.driver, "p", arm, 'pose.bones["index_ctrl"]["pulse"]')
        fc.driver.expression = "1 + 0.4*p"
    # glow spike on pulse/scan (replace the Stage 1 glow driver expression)
    glow = bpy.data.materials["index_glow"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    ad = bpy.data.materials["index_glow"].node_tree.animation_data
    for d in ad.drivers:
        if "Emission Strength" in d.data_path or "inputs[" in d.data_path:
            drv_var(d.driver, "p", arm, 'pose.bones["index_ctrl"]["pulse"]')
            drv_var(d.driver, "s", arm, 'pose.bones["index_ctrl"]["scan"]')
            d.driver.expression = "g*(1 + 3*p + 0.8*s)"


# =====================================================================================
# Stage 3: navigation, identification, diagrams, transitions, transformation, insignia
# =====================================================================================
INSIGNIA_PIECES = ("Pin", "OBS_Pin", "OBS_SigilGem", "OBS_ClaspGem")


def add_bones3(eb, rest_shard):
    p = Vector(rest_shard)
    w = eb.new("index_waypoint")
    w.head, w.tail, w.parent, w.use_deform = Vector((-0.6, -1.6, 0.0)), Vector((-0.6, -1.6, 0.12)), eb["root"], True
    c = eb.new("index_idcard")
    tp = eb["index_target"].head.copy()
    c.head, c.tail, c.parent = tp + Vector((0.0, 0.0, 0.34)), tp + Vector((0.0, 0.0, 0.46)), eb["index_target"]
    t = eb.new("index_transition")
    t.head, t.tail, t.parent = p, p + Vector((0, 0, 0.1)), eb["index_ctrl"]
    r = eb.new("index_transform")
    r.head, r.tail, r.parent = Vector((0, 0, 0.02)), Vector((0, 0, 0.14)), eb["root"]


def idcard_image(path, title, sub):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 512, 200
    im = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    c, dim = (79, 227, 214), (24, 90, 86)
    try:
        fb = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 46)
        fs = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 24)
    except Exception:
        fb = fs = ImageFont.load_default()
    d.rectangle((3, 3, W - 4, H - 4), outline=c, width=3)
    d.polygon([(30, 40), (46, 62), (30, 84), (14, 62)], outline=c, width=3)
    d.text((62, 22), "IDENTIFIED", font=fs, fill=dim)
    d.text((62, 56), title.upper(), font=fb, fill=c)
    d.text((62, 124), sub, font=fs, fill=c)
    for k in range(6):
        d.rectangle((62 + k * 40, 166, 62 + k * 40 + 28, 172), fill=c if k % 2 == 0 else dim)
    im.save(path)
    return path


def set_idcard(title, sub, here):
    """Swap the identification label (re-renders the packed texture)."""
    import os
    path = idcard_image(os.path.join(here, "textures", "index_idcard.png"), title, sub)
    img = bpy.data.images.get("index_idcard.png")
    if img:
        img.unpack(method="REMOVE") if img.packed_file else None
        img.filepath = path
        img.reload()
        img.pack()
    return path


def build_fx3(arm, here):
    import os
    coll = bpy.data.collections.get("INDEX")
    cyan = (0.08, 0.77, 0.69)
    ring_mat = bpy.data.materials["cyan"]
    # waypoint: double octagon ring on the ground
    wp = arm.data.bones["index_waypoint"].head_local
    bm = bmesh.new()
    for r_out, r_in in ((0.30, 0.27), (0.17, 0.15)):
        o = [bm.verts.new(wp + Vector((r_out * math.cos(a), r_out * math.sin(a), 0.004))) for a in
             [k * 2 * math.pi / 8 + math.pi / 8 for k in range(8)]]
        i_ = [bm.verts.new(wp + Vector((r_in * math.cos(a), r_in * math.sin(a), 0.004))) for a in
              [k * 2 * math.pi / 8 + math.pi / 8 for k in range(8)]]
        for k in range(8):
            bm.faces.new((o[k], o[(k + 1) % 8], i_[(k + 1) % 8], i_[k]))
    _rigid("INDEX_Waypoint", bm, "index_waypoint", [ring_mat], arm, coll)
    # identification card
    img_path = idcard_image(os.path.join(here, "textures", "index_idcard.png"), "Artifact", "origin unknown · scanning")
    img = bpy.data.images.load(img_path)
    img.pack()
    card_mat = _emit_mat("index_idcard", cyan, 2.2, image=img)
    c = arm.data.bones["index_idcard"].head_local
    w, h = 0.21, 0.082
    bm = bmesh.new()
    vs = [bm.verts.new(c + Vector(p)) for p in ((-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = (u, v)
    _rigid("INDEX_IDCard", bm, "index_idcard", [card_mat], arm, coll)
    # transition shell: faceted sphere around the Index, expands outward
    shell_mat = _emit_mat("index_transition", cyan, 3.0)
    tp = arm.data.bones["index_transition"].head_local
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=tp)
    _rigid("INDEX_TransitionShell", bm, "index_transition", [shell_mat], arm, coll)
    # transformation: horizontal ring sweeping up her body + a soft light column
    col_mat = _emit_mat("index_transform_column", cyan, 2.2)
    base = arm.data.bones["index_transform"].head_local
    bm = bmesh.new()
    o = [bm.verts.new(base + Vector((0.46 * math.cos(a), 0.46 * math.sin(a), 0))) for a in
         [k * 2 * math.pi / 8 + math.pi / 8 for k in range(8)]]
    i_ = [bm.verts.new(base + Vector((0.41 * math.cos(a), 0.41 * math.sin(a), 0))) for a in
          [k * 2 * math.pi / 8 + math.pi / 8 for k in range(8)]]
    for k in range(8):
        bm.faces.new((o[k], o[(k + 1) % 8], i_[(k + 1) % 8], i_[k]))
    _rigid("INDEX_TransformRing", bm, "index_transform", [ring_mat], arm, coll)
    bm = bmesh.new()
    bot = [bm.verts.new(Vector((0.44 * math.cos(a), 0.44 * math.sin(a), 0.0))) for a in
           [k * 2 * math.pi / 8 + math.pi / 8 for k in range(8)]]
    top = [bm.verts.new(Vector((0.44 * math.cos(a), 0.44 * math.sin(a), 2.0))) for a in
           [k * 2 * math.pi / 8 + math.pi / 8 for k in range(8)]]
    for k in range(8):
        bm.faces.new((bot[k], bot[(k + 1) % 8], top[(k + 1) % 8], top[k]))
    _rigid("INDEX_TransformColumn", bm, "root", [col_mat], arm, coll)
    return dict(card=card_mat, shell=shell_mat, column=col_mat)


def holo_material(name, color=(0.08, 0.77, 0.69), strength=2.5, alpha=0.5):
    m = _emit_mat(name, color, strength)
    m.node_tree.nodes["alpha_mix"].inputs[0].default_value = alpha
    return m


def bind_to_index(obj, arm, prop="diagram", alpha=0.55):
    """Make any hologram object (diagram, chart, model) appear/disappear with index_ctrl[prop].
    Bound holograms are also excluded from Freestyle ink lines so they glow cleanly."""
    exclude_from_outlines([obj])
    for attr in ("hide_render", "hide_viewport"):
        fc = obj.driver_add(attr)
        v = fc.driver.variables.new()
        v.name, v.type = "v", "SINGLE_PROP"
        v.targets[0].id_type, v.targets[0].id = "OBJECT", arm
        v.targets[0].data_path = f'pose.bones["index_ctrl"]["{prop}"]'
        fc.driver.expression = "v < 0.01"
    for slot in obj.material_slots:
        nt = slot.material.node_tree if slot.material else None
        if nt and "alpha_mix" in nt.nodes:
            fc = nt.nodes["alpha_mix"].inputs[0].driver_add("default_value")
            v = fc.driver.variables.new()
            v.name, v.type = "v", "SINGLE_PROP"
            v.targets[0].id_type, v.targets[0].id = "OBJECT", arm
            v.targets[0].data_path = f'pose.bones["index_ctrl"]["{prop}"]'
            fc.driver.expression = f"{alpha}*v"


def setup_controls3(arm, mats, add_prop, drv_var):
    pb = arm.pose.bones
    ic = pb["index_ctrl"]
    for k, d in (("waypoint", "Navigation waypoint on the ground (move index_waypoint)"),
                 ("identify", "Identification card above index_target"),
                 ("transition", "Holographic scene transition: 0 -> 1 expands the shell past the camera"),
                 ("transform", "Outfit transformation sweep 0 -> 1 (use vela_motion.outfit_transform)"),
                 ("insignia", "Illuminate the Archive insignia (pin, sigil gem, clasp gem)"),
                 ("diagram", "Show hologram diagrams bound with vela_index.bind_to_index")):
        add_prop(ic, k, 0.0, 0.0, 1.0, d)

    def drv(owner, path, idx, expr, prop):
        fc = owner.driver_add(path, idx) if idx is not None else owner.driver_add(path)
        drv_var(fc.driver, "v", arm, f'pose.bones["index_ctrl"]["{prop}"]')
        fc.driver.expression = expr
        return fc

    vis = {"INDEX_Waypoint": ("waypoint", "v < 0.01"), "INDEX_IDCard": ("identify", "v < 0.01"),
           "INDEX_TransitionShell": ("transition", "v < 0.005 or v > 0.995"),
           "INDEX_TransformRing": ("transform", "v < 0.005 or v > 0.995"),
           "INDEX_TransformColumn": ("transform", "v < 0.005 or v > 0.995")}
    for name, (prop, expr) in vis.items():
        ob = bpy.data.objects[name]
        for attr in ("hide_render", "hide_viewport"):
            drv(ob, attr, None, expr, prop)
    for ax in range(3):
        drv(pb["index_waypoint"], "scale", ax, "max(0.001, v*(0.85 + 0.15*sin(frame*0.3)))", "waypoint")
        drv(pb["index_idcard"], "scale", ax, "max(0.001, v)", "identify")
        drv(pb["index_transition"], "scale", ax, "0.05 + 38*v*v", "transition")
    drv(pb["index_transform"], "location", 1, "1.95*v", "transform")   # bone Y axis = world up
    drv(mats["shell"].node_tree.nodes["alpha_mix"].inputs[0], "default_value", None,
        "0.85*sin(3.14159*v)", "transition")
    drv(mats["column"].node_tree.nodes["alpha_mix"].inputs[0], "default_value", None,
        "0.55*sin(3.14159*v)", "transform")
    ins = bpy.data.materials.get("insignia_glow")
    if ins:
        drv(ins.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], "default_value", None,
            "1.2 + 10*v", "insignia")


def exclude_from_outlines(objs, scene=None):
    """Holograms and light effects glow; they must not get Freestyle ink lines."""
    scene = scene or bpy.context.scene
    c = bpy.data.collections.get("FX_NoOutline")
    if c is None:
        c = bpy.data.collections.new("FX_NoOutline")
        scene.collection.children.link(c)
    for o in objs:
        if o.name not in c.objects:
            c.objects.link(o)
    for vl in scene.view_layers:
        for ls in vl.freestyle_settings.linesets:
            ls.select_by_collection = True
            ls.collection = c
            ls.collection_negation = "EXCLUSIVE"
    return c
