"""
VELA wardrobe variations, applied at shot-build time and never saved back into the master asset.

    import vela_wardrobe as WD
    WD.winter_observer(arm)            # after open_asset() and root["outfit"] = 1

The approved outfits (The Archivist, The Observer) in vela_v3.blend are locked. A variation here:
  * copies the outfit's materials before recolouring them, so the shared master materials (also used by
    the Archivist and the body) are untouched;
  * adds new parts as separate objects parented to the rig, whose visibility follows the same
    outfit driver as the coat;
  * keeps VELA's silhouette, face, proportions, hair and glasses.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix


def _hex(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


def _recolour(objs, mapping, suffix):
    """Give `objs` private copies of the mapped materials, recoloured. mapping: {material: (hex, roughness)}."""
    made = {}
    for o in objs:
        for slot in o.material_slots:
            m = slot.material
            if not m or m.name not in mapping:
                continue
            if m.name not in made:
                c = m.copy()
                c.name = f"{m.name}_{suffix}"
                b = c.node_tree.nodes.get("Principled BSDF")
                hexc, rough = mapping[m.name]
                b.inputs["Base Color"].default_value = _hex(hexc)
                if rough is not None:
                    b.inputs["Roughness"].default_value = rough
                made[m.name] = c
            slot.material = made[m.name]
    return made


def _copy_visibility(src, dst):
    """dst follows src's outfit visibility drivers (hide_render / hide_viewport)."""
    if not src.animation_data:
        return
    for d in src.animation_data.drivers:
        nd = dst.driver_add(d.data_path).driver
        nd.type, nd.expression = d.driver.type, d.driver.expression
        for v in d.driver.variables:
            nv = nd.variables.new()
            nv.name, nv.type = v.name, v.type
            for i, t in enumerate(v.targets):
                nv.targets[i].id_type = t.id_type
                nv.targets[i].id = t.id
                nv.targets[i].data_path = t.data_path
                nv.targets[i].bone_target = t.bone_target
                nv.targets[i].transform_type = t.transform_type
                nv.targets[i].transform_space = t.transform_space


def _fur_collar(arm, coat, z=1.432, rx=0.118, ry=0.106, tube=0.034, seg=16, colour="#cdbfa8"):
    """A chunky faceted fur ring at the base of the high collar, parented to the chest bone."""
    bm = bmesh.new()
    rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        c = Vector((rx * math.cos(a), ry * math.sin(a), z))
        out = Vector((math.cos(a), math.sin(a), 0)).normalized()
        ring = []
        for j in range(5):                                  # 5-sided tube: reads as soft fur, stays low-poly
            b = 2 * math.pi * j / 5 + 0.3
            k = 1.0 + 0.28 * ((i * 7 + j * 3) % 5) / 4      # irregular tufts
            p = c + out * (math.cos(b) * tube * k) + Vector((0, 0, math.sin(b) * tube * 0.8 * k))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for i in range(seg):
        r0, r1 = rings[i], rings[(i + 1) % seg]
        for j in range(5):
            bm.faces.new((r0[j], r0[(j + 1) % 5], r1[(j + 1) % 5], r1[j]))
    me = bpy.data.meshes.new("OBS_WinterCollar")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    mat = bpy.data.materials.new("winter_fur")
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = _hex(colour)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.1
    me.materials.append(mat)
    o = bpy.data.objects.new("OBS_WinterCollar", me)
    for c in coat.users_collection:
        c.objects.link(o)
    # bone parent to the chest, keeping the rest-pose placement
    o.parent, o.parent_type, o.parent_bone = arm, "BONE", "chest"
    pb = arm.data.bones["chest"]
    o.matrix_parent_inverse = (arm.matrix_world @ pb.matrix_local @ Matrix.Translation(Vector((0, pb.length, 0)))).inverted()
    _copy_visibility(coat, o)
    return o


def winter_observer(arm):
    """Archive 003 winter variation of The Observer: dark midnight coat, deep crimson lining,
    antique-gold trim and a fur-lined collar. Same silhouette, same cape, same Archive cyan insignia."""
    coat = bpy.data.objects["OBS_Coat"]
    parts = [coat, bpy.data.objects["OBS_CoatPanels"], bpy.data.objects["OBS_BeltSet"]]
    _recolour(parts, {
        "charcoal": ("#1b2030", 0.85),      # dark midnight winter wool (was #2B2D35)
        "deep_teal": ("#5c171d", 0.8),      # deep crimson lining (was deep teal)
        "mustard": ("#b8893a", 0.55),       # antique gold trim (was mustard)
        "cream": ("#cdbfa8", 0.95),         # inner collar reads as fur lining
    }, "winter")
    collar = _fur_collar(arm, coat)
    arm.pose.bones["root"]["outfit"] = 1
    return collar
