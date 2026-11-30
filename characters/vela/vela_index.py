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
