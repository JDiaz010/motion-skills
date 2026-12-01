"""
worldkit — reusable low-poly environment builders for Unknown Archive episodes (flat-shaded, faceted).

Every object is named ENV_* so epkit.finish() keeps it out of the ink outlines and post haze treats it as set.
Built for Archive 003 (winter village, Roman-Lycian Myra, 17th-century Dutch canal, interiors) and kept generic:

    import worldkit as WK
    WK.sky(top="#03060f", mid="#0b1a36", horizon="#2a4a78", stars=1.0)     # world gradient + stars
    WK.moon((0.3, 1, 0.55), 18, "#efe6cf")                                   # faceted moon + halo
    WK.ground("snow", size=60)                                                # faceted terrain
    WK.house(x, y, w, d, h, roof="gable", snow=True, windows=0.6)            # cottage with warm windows
    WK.pine(x, y, 6), WK.lantern(x, y), WK.light_rig(...)
    Mediterranean: med_house, rock_tomb_cliff, theatre, basilica, cypress, olive_tree
    Dutch:         canal_house(gable="stepped"|"bell"|"neck"), canal, arch_bridge
    Props:         desk, open_book, candle, pouch, coins, gift_box, xmas_tree, window_wall, cloaked_figure
Colours are sRGB hex. Sizes in metres; VELA is 1.79 m.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
import build_poc as POC

lin = POC.lin
R = math.radians
_MATS = {}


# ----------------------------------------------------------------------------- basics --
def mat(color, rough=0.9, emit=0.0, ecolor=None, metal=0.0, name=None):
    key = (color, rough, emit, ecolor, metal)
    if key in _MATS:
        try:
            if _MATS[key].name in bpy.data.materials and bpy.data.materials[_MATS[key].name] == _MATS[key]:
                return _MATS[key]
        except ReferenceError:            # the file was reopened (next shot): cached datablock is gone
            pass
    m = POC.mat_basic(name or f"env_{color[1:]}_{int(emit * 10)}", color, rough, emit, ecolor)
    if metal:
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = metal
    _MATS[key] = m
    return m


def obj(name, bm, mats, coll="ENV"):
    o = POC.mesh_obj("ENV_" + name, bm, mats, coll)
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def _box(bm, x0, y0, z0, x1, y1, z1, mi=0):
    v = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                    (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([v[i] for i in f]).material_index = mi
    return v


def box(name, c, size, color_or_mat, rot=0.0):
    bm = bmesh.new()
    sx, sy, sz = size
    _box(bm, -sx / 2, -sy / 2, 0, sx / 2, sy / 2, sz)
    m = color_or_mat if isinstance(color_or_mat, bpy.types.Material) else mat(color_or_mat)
    o = obj(name, bm, [m])
    o.location = c
    o.rotation_euler.z = rot
    return o


def _prism(bm, x0, x1, y0, y1, z0, h, mi=0, axis="x"):
    """Gable roof prism: ridge along `axis`."""
    if axis == "x":
        ym = (y0 + y1) / 2
        a = [bm.verts.new(p) for p in ((x0, y0, z0), (x0, y1, z0), (x0, ym, z0 + h))]
        b = [bm.verts.new(p) for p in ((x1, y0, z0), (x1, y1, z0), (x1, ym, z0 + h))]
    else:
        xm = (x0 + x1) / 2
        a = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (xm, y0, z0 + h))]
        b = [bm.verts.new(p) for p in ((x0, y1, z0), (x1, y1, z0), (xm, y1, z0 + h))]
    for f in ((a[0], a[2], a[1]), (b[0], b[1], b[2]), (a[0], b[0], b[2], a[2]), (a[1], a[2], b[2], b[1]),
              (a[0], a[1], b[1], b[0])):
        bm.faces.new(f).material_index = mi


def cyl(bm, x, y, z0, z1, r, seg=8, mi=0, r1=None):
    r1 = r if r1 is None else r1
    lo = [bm.verts.new((x + r * math.cos(2 * math.pi * i / seg), y + r * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
    hi = [bm.verts.new((x + r1 * math.cos(2 * math.pi * i / seg), y + r1 * math.sin(2 * math.pi * i / seg), z1)) for i in range(seg)]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = mi
    bm.faces.new(list(reversed(lo))).material_index = mi
    if r1 > 1e-4:
        bm.faces.new(hi).material_index = mi
    return lo, hi


def cone(bm, x, y, z0, h, r, seg=7, mi=0, rot=0.0):
    base = [bm.verts.new((x + r * math.cos(rot + 2 * math.pi * i / seg), y + r * math.sin(rot + 2 * math.pi * i / seg), z0)) for i in range(seg)]
    tip = bm.verts.new((x, y, z0 + h))
    for i in range(seg):
        bm.faces.new((base[i], base[(i + 1) % seg], tip)).material_index = mi
    bm.faces.new(list(reversed(base))).material_index = mi


def ico(bm, c, r, subd=1, mi=0, squash=(1, 1, 1), jitter=0.0, seed=0):
    rnd = random.Random(seed)
    res = bmesh.ops.create_icosphere(bm, subdivisions=subd, radius=r)
    for v in res["verts"]:
        v.co = Vector((v.co.x * squash[0], v.co.y * squash[1], v.co.z * squash[2])) * (1 + rnd.uniform(-jitter, jitter)) + Vector(c)
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mi
    return res["verts"]


# ------------------------------------------------------------------------ sky, light --
def sky(top="#03060f", mid="#0b1a36", horizon="#2a4a78", stars=1.0, ambient=0.25, ambient_color=None):
    """World: vertical gradient seen by the camera (+ stars), dim ambient for lighting."""
    w = bpy.data.worlds.new("ENV_Sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, lin(horizon) + (1,)
    cr.elements[1].position, cr.elements[1].color = 0.6, lin(top) + (1,)
    e = cr.elements.new(0.22)
    e.color = lin(mid) + (1,)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.02, 0.9
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    if stars > 0:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 240
        nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
        st = nt.nodes.new("ShaderNodeMapRange")
        st.inputs["From Min"].default_value, st.inputs["From Max"].default_value = 0.04, 0.0
        nt.links.new(vor.outputs["Distance"], st.inputs["Value"])
        pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.0
        nt.links.new(st.outputs["Result"], pw.inputs[0])
        hz = nt.nodes.new("ShaderNodeMapRange")
        hz.inputs["From Min"].default_value, hz.inputs["From Max"].default_value = 0.03, 0.3
        nt.links.new(sep.outputs["Z"], hz.inputs["Value"])
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        nt.links.new(pw.outputs[0], mul.inputs[0]); nt.links.new(hz.outputs["Result"], mul.inputs[1])
        mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; mul2.inputs[1].default_value = 2.0 * stars
        nt.links.new(mul.outputs[0], mul2.inputs[0])
        add = nt.nodes.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "ADD"
        add.inputs["Factor"].default_value = 1.0
        nt.links.new(col, add.inputs["A"])
        comb = nt.nodes.new("ShaderNodeCombineColor")
        for k in ("Red", "Green", "Blue"):
            nt.links.new(mul2.outputs[0], comb.inputs[k])
        nt.links.new(comb.outputs[0], add.inputs["B"])
        col = add.outputs["Result"]
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(col, bg_cam.inputs["Color"])
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = lin(ambient_color or mid) + (1,)
    bg_amb.inputs["Strength"].default_value = ambient
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg_amb.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return w


def moon(direction, r=16, color="#efe6cf", glow=1.4, dist=320, halo=0.45, name="Moon"):
    d = Vector(direction).normalized()

    def cf(n):
        return color if noise.noise(n * 3.0) < 0.2 else "#d6cbb2"
    o = POC.faceted_sphere("ENV_" + name, r, 2, cf, coll="ENV_Sky")
    o.location = d * dist
    for s in o.material_slots:
        b = s.material.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = b.inputs["Base Color"].default_value
        b.inputs["Emission Strength"].default_value = glow
    if halo:
        g = POC.glow_sprite("ENV_" + name + "_Halo", r * 3.2, color, halo, coll="ENV_Sky")
        g.location = d * (dist + 12)
        g.rotation_euler = Vector((0, 0, 1)).rotation_difference(-d).to_euler()
    return o


def sun(name, direction, energy, color, angle=3.0):
    L = bpy.data.lights.new("ENV_" + name, "SUN")
    L.energy, L.color, L.angle = energy, lin(color), R(angle)
    o = bpy.data.objects.new("ENV_" + name, L)
    POC.link(o, "ENV_Lights")
    o.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()
    return o


def point(name, loc, energy, color, radius=0.2):
    L = bpy.data.lights.new("ENV_" + name, "POINT")
    L.energy, L.color, L.shadow_soft_size = energy, lin(color), radius
    o = bpy.data.objects.new("ENV_" + name, L)
    POC.link(o, "ENV_Lights")
    o.location = loc
    return o


def area(name, loc, target, energy, color, size=2.0):
    L = bpy.data.lights.new("ENV_" + name, "AREA")
    L.energy, L.color, L.size = energy, lin(color), size
    o = bpy.data.objects.new("ENV_" + name, L)
    POC.link(o, "ENV_Lights")
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def light_rig(key_dir, key_color, key_energy, fill_dir=None, fill_color="#e9b765", fill_energy=0.4,
              bounce_color="#4a6aa0", bounce_energy=0.15):
    """Clear existing lights and add key (moon/sun), fill and sky bounce."""
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    sun("Key", key_dir, key_energy, key_color)
    if fill_dir:
        sun("Fill", fill_dir, fill_energy, fill_color)
    sun("Bounce", (0, 0, -1), bounce_energy, bounce_color)


def index_light(arm, energy=14.0):
    L = bpy.data.lights.new("Index_Light", "POINT")
    L.energy, L.color, L.shadow_soft_size = energy, lin("#4fe3d6"), 0.15
    o = bpy.data.objects.new("Index_Light", L)
    POC.link(o, "ENV_Lights")
    c = o.constraints.new("COPY_LOCATION")
    c.target, c.subtarget = arm, "index_mesh"
    return o


# --------------------------------------------------------------------------- ground --
GROUNDS = {"snow": ("#c9d6e8", "#b6c5dc"), "sand": ("#c9ad83", "#b89a70"), "paving": ("#a89a86", "#8f8371"),
           "cobble": ("#5b5552", "#4a4543"), "grass": ("#4c5a3a", "#3e4a30")}


def ground(kind="snow", size=60, seg=48, bump=0.12, seed=3, flat=(-4, 4, -4, 4), z=0.0, name="Ground"):
    """Faceted terrain; flat inside `flat` (x0, x1, y0, y1) so feet land exactly on z."""
    c0, c1 = GROUNDS[kind]
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=seg, y_segments=seg, size=size / 2)
    x0, x1, y0, y1 = flat
    for v in bm.verts:
        p = v.co
        dx = max(x0 - p.x, 0, p.x - x1)
        dy = max(y0 - p.y, 0, p.y - y1)
        w = min(1.0, math.hypot(dx, dy) / 4.0)
        v.co.z = z + w * bump * (noise.noise(Vector((p.x * 0.18, p.y * 0.18, seed))) * 1.6 + 0.4)
    m0, m1 = mat(c0, 0.95), mat(c1, 0.95)
    rnd = random.Random(seed)
    for f in bm.faces:
        f.material_index = 0 if rnd.random() < 0.6 else 1
    return obj(name, bm, [m0, m1])


# --------------------------------------------------------------------- winter village --
WINDOW_WARM = ("#ffcf7a", 7.0)


def _windows(bm, x0, x1, y_face, z0, z1, n, rnd, mi_lit, mi_dark, lit=0.7, outward=-1, w=0.55, h=0.75, axis="x"):
    """Window quads slightly proud of a facade. axis='x': facade spans x at y=y_face."""
    if n <= 0:
        return
    span = (x1 - x0)
    for i in range(n):
        cx = x0 + span * (i + 0.5) / n
        for zc in ([z0 + (z1 - z0) * 0.5] if z1 - z0 < 2.4 else [z0 + 1.0, z0 + (z1 - z0) - 1.0]):
            mi = mi_lit if rnd.random() < lit else mi_dark
            d = 0.02 * outward
            if axis == "x":
                q = [(cx - w / 2, y_face + d, zc - h / 2), (cx + w / 2, y_face + d, zc - h / 2),
                     (cx + w / 2, y_face + d, zc + h / 2), (cx - w / 2, y_face + d, zc + h / 2)]
            else:
                q = [(y_face + d, cx - w / 2, zc - h / 2), (y_face + d, cx + w / 2, zc - h / 2),
                     (y_face + d, cx + w / 2, zc + h / 2), (y_face + d, cx - w / 2, zc + h / 2)]
            vs = [bm.verts.new(p) for p in q]
            f = bm.faces.new(vs if outward < 0 else list(reversed(vs)))
            f.material_index = mi


def house(x, y, w=4.0, d=3.5, h=3.0, roof="gable", rot=0.0, wall="#6b5a4a", roof_col="#3a2e2a", snow=True,
          lit=0.7, seed=0, chimney=True, name=None, door=True):
    """Winter cottage: walls, gable roof (+ snow cap), warm windows on all four faces, door, chimney."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    mats = [mat(wall, 0.92), mat(roof_col, 0.85), mat("#eef2f6", 0.95),
            mat(WINDOW_WARM[0], 0.6, WINDOW_WARM[1], WINDOW_WARM[0]), mat("#121722", 0.6), mat("#2a1d15", 0.8)]
    _box(bm, -w / 2, -d / 2, 0, w / 2, d / 2, h, 0)
    rh = d * 0.45
    _prism(bm, -w / 2 - 0.25, w / 2 + 0.25, -d / 2 - 0.3, d / 2 + 0.3, h, rh, 1, "x")
    if snow:
        _prism(bm, -w / 2 - 0.3, w / 2 + 0.3, -d / 2 - 0.36, d / 2 + 0.36, h + 0.12, rh + 0.04, 2, "x")
    if chimney:
        cx = rnd.uniform(-w / 3, w / 3)
        _box(bm, cx - 0.25, -0.2, h + rh * 0.3, cx + 0.25, 0.3, h + rh + 0.5, 1)
        if snow:
            _box(bm, cx - 0.28, -0.23, h + rh + 0.5, cx + 0.28, 0.33, h + rh + 0.58, 2)
    nwin = max(1, int(w / 1.6))
    _windows(bm, -w / 2 + 0.3, w / 2 - 0.3, -d / 2, 0.3, h - 0.2, nwin, rnd, 3, 4, lit, -1)
    _windows(bm, -w / 2 + 0.3, w / 2 - 0.3, d / 2, 0.3, h - 0.2, nwin, rnd, 3, 4, lit * 0.6, 1)
    _windows(bm, -d / 2 + 0.4, d / 2 - 0.4, -w / 2, 0.3, h - 0.2, max(1, int(d / 2)), rnd, 3, 4, lit * 0.8, -1, axis="y")
    _windows(bm, -d / 2 + 0.4, d / 2 - 0.4, w / 2, 0.3, h - 0.2, max(1, int(d / 2)), rnd, 3, 4, lit * 0.8, 1, axis="y")
    if door:
        dx = rnd.uniform(-w / 4, w / 4)
        vs = [bm.verts.new(p) for p in ((dx - 0.45, -d / 2 - 0.03, 0), (dx + 0.45, -d / 2 - 0.03, 0),
                                         (dx + 0.45, -d / 2 - 0.03, 1.9), (dx - 0.45, -d / 2 - 0.03, 1.9))]
        bm.faces.new(vs).material_index = 5
    o = obj(name or f"House_{seed}", bm, mats)
    o.location = (x, y, 0)
    o.rotation_euler.z = rot
    return o


def pine(x, y, h=6.0, snow=True, seed=0, color="#1d3a30", name=None, lights=0):
    rnd = random.Random(seed)
    bm = bmesh.new()
    mats = [mat("#3a281c", 0.9), mat(color, 0.9), mat("#e8eef4", 0.95), mat("#ffcf7a", 0.5, 6.0, "#ffcf7a"),
            mat("#e34a3c", 0.5, 4.0, "#ff6a50")]
    cyl(bm, 0, 0, 0, h * 0.18, h * 0.04, 5, 0)
    tiers = 4
    for i in range(tiers):
        z0 = h * (0.12 + 0.2 * i)
        r = h * (0.3 - 0.06 * i)
        rot = rnd.uniform(0, 1)
        cone(bm, 0, 0, z0, h * 0.36, r, 7, 1, rot)
        if snow:
            cone(bm, 0, 0, z0 + h * 0.1, h * 0.27, r * 0.72, 7, 2, rot + 0.2)
    for i in range(lights):
        a = rnd.uniform(0, 2 * math.pi)
        z = rnd.uniform(0.2, 0.85) * h
        rr = h * (0.31 - 0.3 * z / h) * 0.95 + 0.05
        ico(bm, (rr * math.cos(a), rr * math.sin(a), z), h * 0.018, 0, 3 if rnd.random() < 0.7 else 4)
    o = obj(name or f"Pine_{seed}", bm, mats)
    o.location = (x, y, 0)
    return o


def lantern(x, y, z=2.6, color="#ffbe6a", energy=40.0, post=True, seed=0, name=None):
    bm = bmesh.new()
    mats = [mat("#15171d", 0.7, metal=0.6), mat(color, 0.5, 9.0, color)]
    if post:
        cyl(bm, 0, 0, 0, z - 0.2, 0.05, 6, 0)
    _box(bm, -0.13, -0.13, z - 0.25, 0.13, 0.13, z + 0.08, 1)
    cone(bm, 0, 0, z + 0.08, 0.2, 0.19, 4, 0, R(45))
    o = obj(name or f"Lantern_{seed}", bm, mats)
    o.location = (x, y, 0)
    point(f"LanternLight_{seed}_{int(x * 10)}_{int(y * 10)}", (x, y, z - 0.08), energy, color, 0.15)
    return o


# ------------------------------------------------------------------ Mediterranean (Myra) --
LIMESTONE = ("#d6c3a0", "#c4ad87", "#e1d1b2")


def med_house(x, y, w=4.0, d=4.0, h=3.2, roof="tile", rot=0.0, seed=0, lit=0.4, name=None):
    """Roman-Lycian town house: limestone walls, low terracotta hip roof or flat roof, small deep windows."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    mats = [mat(rnd.choice(LIMESTONE), 0.95), mat("#a1522f", 0.85), mat("#8a4428", 0.85),
            mat("#ffb860", 0.6, 6.0, "#ffb860"), mat("#1a1512", 0.8)]
    _box(bm, -w / 2, -d / 2, 0, w / 2, d / 2, h, 0)
    if roof == "tile":
        top = bm.verts.new((0, 0, h + d * 0.22))
        cs = [bm.verts.new(p) for p in ((-w / 2 - 0.2, -d / 2 - 0.2, h), (w / 2 + 0.2, -d / 2 - 0.2, h),
                                         (w / 2 + 0.2, d / 2 + 0.2, h), (-w / 2 - 0.2, d / 2 + 0.2, h))]
        ridge = [bm.verts.new((-w * 0.2, 0, h + d * 0.22)), bm.verts.new((w * 0.2, 0, h + d * 0.22))]
        bm.verts.remove(top)
        bm.faces.new((cs[0], cs[1], ridge[1], ridge[0])).material_index = 1
        bm.faces.new((cs[2], cs[3], ridge[0], ridge[1])).material_index = 2
        bm.faces.new((cs[1], cs[2], ridge[1])).material_index = 1
        bm.faces.new((cs[3], cs[0], ridge[0])).material_index = 2
    else:
        _box(bm, -w / 2 - 0.08, -d / 2 - 0.08, h, w / 2 + 0.08, d / 2 + 0.08, h + 0.25, 0)
    _windows(bm, -w / 2 + 0.6, w / 2 - 0.6, -d / 2, 0.6, h - 0.5, max(1, int(w / 2.2)), rnd, 3, 4, lit, -1, w=0.38, h=0.55)
    _windows(bm, -d / 2 + 0.6, d / 2 - 0.6, -w / 2, 0.6, h - 0.5, max(1, int(d / 2.4)), rnd, 3, 4, lit * 0.7, -1, w=0.38, h=0.55, axis="y")
    _windows(bm, -d / 2 + 0.6, d / 2 - 0.6, w / 2, 0.6, h - 0.5, max(1, int(d / 2.4)), rnd, 3, 4, lit * 0.7, 1, w=0.38, h=0.55, axis="y")
    vs = [bm.verts.new(p) for p in ((-0.5, -d / 2 - 0.02, 0), (0.5, -d / 2 - 0.02, 0), (0.5, -d / 2 - 0.02, 2.1), (-0.5, -d / 2 - 0.02, 2.1))]
    bm.faces.new(vs).material_index = 4
    o = obj(name or f"MedHouse_{seed}", bm, mats)
    o.location = (x, y, 0)
    o.rotation_euler.z = rot
    return o


def rock_tomb_cliff(x, y, width=40.0, height=18.0, depth=6.0, tombs=9, seed=0, rot=0.0, name=None):
    """A faceted limestone cliff with Lycian rock-cut tombs: temple/house facades carved into the face
    (pilasters, beams, pediments and dark doorways), stacked at irregular heights."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    mats = [mat("#b8a684", 0.98), mat("#cbb894", 0.95), mat("#17110c", 0.9), mat("#e2d3b4", 0.92)]
    nx, nz = 14, 7
    grid = []
    for i in range(nx + 1):
        col = []
        for j in range(nz + 1):
            px = -width / 2 + width * i / nx
            pz = height * j / nz
            py = (noise.noise(Vector((px * 0.15, pz * 0.15, seed))) * 1.4 + (pz / height) ** 2 * 2.0)
            if j == nz:
                pz += rnd.uniform(-1.5, 1.0)
            col.append(bm.verts.new((px, py, pz)))
        grid.append(col)
    for i in range(nx):
        for j in range(nz):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            f.material_index = 0 if (i + j) % 3 else 1
    back = [bm.verts.new((-width / 2, depth, 0)), bm.verts.new((width / 2, depth, 0)),
            bm.verts.new((width / 2, depth, height + 1)), bm.verts.new((-width / 2, depth, height + 1))]
    bm.faces.new(back).material_index = 0
    for k in range(tombs):
        tx = rnd.uniform(-width / 2 + 3, width / 2 - 3)
        tz = rnd.uniform(1.5, height * 0.55)
        tw, th = rnd.uniform(3.2, 4.8), rnd.uniform(3.6, 5.4)
        ty = noise.noise(Vector((tx * 0.15, tz * 0.15, seed))) * 1.4 + (tz / height) ** 2 * 2.0 - 0.35
        _box(bm, tx - tw / 2, ty - 0.25, tz, tx + tw / 2, ty + 0.4, tz + th, 3)              # facade slab
        for sx in (-1, 1):                                                                 # pilasters
            _box(bm, tx + sx * tw / 2 - 0.18, ty - 0.42, tz, tx + sx * tw / 2 + 0.18, ty - 0.2, tz + th, 1)
        _box(bm, tx - tw / 2 - 0.15, ty - 0.45, tz + th, tx + tw / 2 + 0.15, ty - 0.15, tz + th + 0.3, 1)  # beam
        if rnd.random() < 0.6:                                                             # pediment
            _prism(bm, tx - tw / 2 - 0.15, tx + tw / 2 + 0.15, ty - 0.45, ty - 0.15, tz + th + 0.3, 0.75, 3, "y")
        vs = [bm.verts.new(p) for p in ((tx - 0.45, ty - 0.27, tz + 0.2), (tx + 0.45, ty - 0.27, tz + 0.2),
                                         (tx + 0.45, ty - 0.27, tz + 1.55), (tx - 0.45, ty - 0.27, tz + 1.55))]
        bm.faces.new(vs).material_index = 2
    o = obj(name or f"TombCliff_{seed}", bm, mats)
    o.location = (x, y, 0)
    o.rotation_euler.z = rot
    return o


def theatre(x, y, r0=6.0, r1=16.0, rows=9, rot=0.0, name="Theatre"):
    """Roman theatre: semicircular stepped cavea facing -y, orchestra and a low stage building."""
    bm = bmesh.new()
    mats = [mat("#cbb894", 0.95), mat("#b9a47f", 0.95), mat("#a8916c", 0.95)]
    seg = 18
    for k in range(rows):
        ra, rb = r0 + (r1 - r0) * k / rows, r0 + (r1 - r0) * (k + 1) / rows
        z = 0.45 * (k + 1)
        for i in range(seg):
            a0, a1 = math.pi * i / seg, math.pi * (i + 1) / seg
            p = [(ra * math.cos(a0), ra * math.sin(a0)), (ra * math.cos(a1), ra * math.sin(a1)),
                 (rb * math.cos(a1), rb * math.sin(a1)), (rb * math.cos(a0), rb * math.sin(a0))]
            lo = [bm.verts.new((px, py, 0)) for px, py in p]
            hi = [bm.verts.new((px, py, z)) for px, py in p]
            for f in ((0, 1, 2, 3),):
                bm.faces.new([hi[j] for j in f]).material_index = k % 2
            bm.faces.new((lo[0], lo[1], hi[1], hi[0])).material_index = 2
    _box(bm, -r1 * 0.8, -3.2, 0, r1 * 0.8, -1.8, 3.2, 2)
    for i in range(7):
        px = -r1 * 0.7 + i * r1 * 1.4 / 6
        cyl(bm, px, -3.6, 0, 3.0, 0.22, 6, 1)
    o = obj(name, bm, mats)
    o.location = (x, y, 0)
    o.rotation_euler.z = rot
    return o


def basilica(x, y, length=14.0, width=7.0, h=6.0, rot=0.0, lit=0.8, name="Basilica"):
    """Small late-antique basilica: nave with clerestory, lower aisles, apse, tiled roofs, warm lamp-lit windows."""
    bm = bmesh.new()
    mats = [mat("#d2bf9b", 0.95), mat("#9c4f2e", 0.85), mat("#ffb860", 0.6, 7.0, "#ffb860"), mat("#1b1511", 0.8)]
    rnd = random.Random(7)
    _box(bm, -length / 2, -width / 2, 0, length / 2, width / 2, h * 0.6, 0)
    _box(bm, -length / 2, -width / 4, h * 0.6, length / 2, width / 4, h, 0)
    _prism(bm, -length / 2 - 0.2, length / 2 + 0.2, -width / 4 - 0.25, width / 4 + 0.25, h, 1.4, 1, "x")
    _prism(bm, -length / 2 - 0.2, length / 2 + 0.2, -width / 2 - 0.25, width / 2 + 0.25, h * 0.6, 0.6, 1, "x")
    lo, hi = cyl(bm, length / 2, 0, 0, h * 0.55, width * 0.3, 10, 0)
    _windows(bm, -length / 2 + 1, length / 2 - 1, -width / 4, h * 0.62, h - 0.1, 6, rnd, 2, 3, lit, -1, w=0.4, h=0.8)
    _windows(bm, -length / 2 + 1, length / 2 - 1, -width / 2, 0.6, h * 0.55, 5, rnd, 2, 3, lit * 0.7, -1, w=0.45, h=1.0)
    vs = [bm.verts.new(p) for p in ((-length / 2 - 0.02, -0.7, 0), (-length / 2 - 0.02, 0.7, 0),
                                     (-length / 2 - 0.02, 0.7, 2.6), (-length / 2 - 0.02, -0.7, 2.6))]
    bm.faces.new(list(reversed(vs))).material_index = 2
    o = obj(name, bm, mats)
    o.location = (x, y, 0)
    o.rotation_euler.z = rot
    return o


def cypress(x, y, h=8.0, seed=0, name=None):
    bm = bmesh.new()
    mats = [mat("#3a2a1e", 0.9), mat("#1f3326", 0.9), mat("#26402e", 0.9)]
    cyl(bm, 0, 0, 0, h * 0.12, h * 0.03, 5, 0)
    lo, hi = cyl(bm, 0, 0, h * 0.08, h * 0.55, h * 0.085, 6, 1, h * 0.09)
    cone(bm, 0, 0, h * 0.55, h * 0.45, h * 0.09, 6, 2)
    o = obj(name or f"Cypress_{seed}", bm, mats)
    o.location = (x, y, 0)
    return o


def olive_tree(x, y, h=4.0, seed=0, name=None):
    rnd = random.Random(seed)
    bm = bmesh.new()
    mats = [mat("#4a3b2c", 0.9), mat("#5f6b4a", 0.9), mat("#6f7b57", 0.9)]
    cyl(bm, 0, 0, 0, h * 0.45, h * 0.06, 6, 0, h * 0.04)
    for i in range(5):
        c = (rnd.uniform(-1, 1) * h * 0.25, rnd.uniform(-1, 1) * h * 0.25, h * rnd.uniform(0.55, 0.85))
        ico(bm, c, h * rnd.uniform(0.18, 0.26), 1, 1 + (i % 2), (1, 1, 0.75), 0.1, seed + i)
    o = obj(name or f"Olive_{seed}", bm, mats)
    o.location = (x, y, 0)
    return o


# -------------------------------------------------------------------------- Dutch canal --
BRICKS = ("#6e3a2c", "#7d4632", "#5e3326", "#83503a", "#6a3f33")


def canal_house(x, y, w=4.6, d=9.0, h=10.0, gable="stepped", seed=0, lit=0.55, rot=0.0, snow=True, name=None):
    """17th-century Dutch canal house: narrow brick front facing -y, stepped/bell/neck gable, white-framed
    windows in a grid (warm or dark), stone cornices, snow on the steps."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    mats = [mat(rnd.choice(BRICKS), 0.95), mat("#e8e2d6", 0.9), mat("#ffc074", 0.6, 3.2, "#ffc074"),
            mat("#141821", 0.6), mat("#2d2622", 0.9), mat("#eef2f6", 0.95)]
    _box(bm, -w / 2, -d / 2, 0, w / 2, d / 2, h, 0)
    _prism(bm, -w / 2 + 0.05, w / 2 - 0.05, -d / 2 + 0.5, d / 2, h, w * 0.55, 4, "y")
    gh = w * 0.9
    if gable == "stepped":
        steps = 4
        for s in range(steps):
            sw = w * (1 - s / steps)
            _box(bm, -sw / 2, -d / 2, h + gh * s / steps, sw / 2, -d / 2 + 0.5, h + gh * (s + 1) / steps, 0)
            if snow:
                _box(bm, -sw / 2 - 0.03, -d / 2 - 0.03, h + gh * (s + 1) / steps, sw / 2 + 0.03, -d / 2 + 0.53,
                     h + gh * (s + 1) / steps + 0.08, 5)
    elif gable == "bell":
        prof = [(-w / 2, 0), (-w / 2 + 0.25, gh * 0.35), (-w * 0.3, gh * 0.55), (-w * 0.22, gh * 0.85),
                (-w * 0.12, gh), (w * 0.12, gh), (w * 0.22, gh * 0.85), (w * 0.3, gh * 0.55), (w / 2 - 0.25, gh * 0.35), (w / 2, 0)]
        fr = [bm.verts.new((px, -d / 2, h + pz)) for px, pz in prof]
        bk = [bm.verts.new((px, -d / 2 + 0.5, h + pz)) for px, pz in prof]
        bm.faces.new(list(reversed(fr))).material_index = 0
        bm.faces.new(bk).material_index = 0
        for i in range(len(prof) - 1):
            bm.faces.new((fr[i], fr[i + 1], bk[i + 1], bk[i])).material_index = 1 if i in (0, len(prof) - 2) else 0
        _box(bm, -w * 0.16, -d / 2 - 0.05, h + gh, w * 0.16, -d / 2 + 0.5, h + gh + 0.18, 1)
    else:  # neck gable
        _box(bm, -w * 0.28, -d / 2, h, w * 0.28, -d / 2 + 0.5, h + gh, 0)
        for sx in (-1, 1):
            vs = [bm.verts.new(p) for p in ((sx * w / 2, -d / 2 - 0.01, h), (sx * w * 0.28, -d / 2 - 0.01, h),
                                             (sx * w * 0.28, -d / 2 - 0.01, h + gh * 0.5))]
            bm.faces.new(vs if sx < 0 else list(reversed(vs))).material_index = 1
        _prism(bm, -w * 0.32, w * 0.32, -d / 2 - 0.05, -d / 2 + 0.5, h + gh, 0.5, 1, "y")
    _box(bm, -w / 2 - 0.08, -d / 2 - 0.12, h - 0.25, w / 2 + 0.08, -d / 2 + 0.1, h, 1)        # cornice
    floors = max(2, int(h / 2.8))
    for fl in range(floors):
        z0 = 0.6 + fl * (h - 0.8) / floors
        for i in range(2 if w < 5 else 3):
            cx = -w / 2 + w * (i + 0.5) / (2 if w < 5 else 3)
            ww, hh = 0.85, (h - 0.8) / floors * 0.62
            _box(bm, cx - ww / 2 - 0.08, -d / 2 - 0.06, z0 - 0.08, cx + ww / 2 + 0.08, -d / 2 + 0.02, z0 + hh + 0.08, 1)
            vs = [bm.verts.new(p) for p in ((cx - ww / 2, -d / 2 - 0.07, z0), (cx + ww / 2, -d / 2 - 0.07, z0),
                                             (cx + ww / 2, -d / 2 - 0.07, z0 + hh), (cx - ww / 2, -d / 2 - 0.07, z0 + hh))]
            bm.faces.new(vs).material_index = 2 if rnd.random() < lit else 3
    o = obj(name or f"CanalHouse_{seed}", bm, mats)
    o.location = (x, y, 0)
    o.rotation_euler.z = rot
    return o


def canal(y0, y1, x0=-60, x1=60, water_z=-1.4, quay_z=0.0, name="Canal"):
    """Canal between two quays (along x, spanning y0..y1): stone quay walls, dark water with moon sheen."""
    bm = bmesh.new()
    mats = [mat("#5a5550", 0.9), mat("#050b16", 0.22)]
    _box(bm, x0, y0 - 0.6, water_z - 0.5, x1, y0, quay_z, 0)
    _box(bm, x0, y1, water_z - 0.5, x1, y1 + 0.6, quay_z, 0)
    vs = [bm.verts.new(p) for p in ((x0, y0, water_z), (x1, y0, water_z), (x1, y1, water_z), (x0, y1, water_z))]
    bm.faces.new(vs).material_index = 1
    return obj(name, bm, mats)


def arch_bridge(x, y0, y1, width=4.0, rise=1.6, deck_z=0.0, name="Bridge"):
    """Low brick arch bridge along y across a canal."""
    bm = bmesh.new()
    mats = [mat("#6b3c2e", 0.95), mat("#e9e3d8", 0.9)]
    n = 10
    L = y1 - y0
    for i in range(n):
        a, b = i / n, (i + 1) / n
        za = deck_z + rise * math.sin(math.pi * a) * 0.35
        zb = deck_z + rise * math.sin(math.pi * b) * 0.35
        ua = deck_z - rise + rise * math.sin(math.pi * a) * 1.0
        ub = deck_z - rise + rise * math.sin(math.pi * b) * 1.0
        for sx in (-1, 1):
            q = [(x + sx * width / 2, y0 + L * a, ua), (x + sx * width / 2, y0 + L * b, ub),
                 (x + sx * width / 2, y0 + L * b, zb), (x + sx * width / 2, y0 + L * a, za)]
            vs = [bm.verts.new(p) for p in q]
            bm.faces.new(vs if sx > 0 else list(reversed(vs))).material_index = 0
        top = [bm.verts.new(p) for p in ((x - width / 2, y0 + L * a, za), (x + width / 2, y0 + L * a, za),
                                          (x + width / 2, y0 + L * b, zb), (x - width / 2, y0 + L * b, zb))]
        bm.faces.new(top).material_index = 1
        _box(bm, x - width / 2, y0 + L * a, za, x - width / 2 + 0.25, y0 + L * b, za + 0.8, 0)
        _box(bm, x + width / 2 - 0.25, y0 + L * a, za, x + width / 2, y0 + L * b, za + 0.8, 0)
    return obj(name, bm, mats)


# ------------------------------------------------------------------------------- props --
def desk(x, y, w=1.6, d=0.8, h=0.78, name="Desk"):
    bm = bmesh.new()
    mats = [mat("#4a2e1d", 0.6)]
    _box(bm, -w / 2, -d / 2, h - 0.05, w / 2, d / 2, h, 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _box(bm, sx * (w / 2 - 0.08) - 0.04, sy * (d / 2 - 0.08) - 0.04, 0, sx * (w / 2 - 0.08) + 0.04, sy * (d / 2 - 0.08) + 0.04, h - 0.05, 0)
    o = obj(name, bm, mats)
    o.location = (x, y, 0)
    return o


def open_book(x, y, z, w=0.42, d=0.3, rot=0.0, name="Book"):
    """An open book: leather cover, two gently curved page blocks (ivory)."""
    bm = bmesh.new()
    mats = [mat("#5a1f1a", 0.7), mat("#efe5cf", 0.9)]
    _box(bm, -w / 2 - 0.015, -d / 2 - 0.01, 0, w / 2 + 0.015, d / 2 + 0.01, 0.012, 0)
    n = 6
    for side in (-1, 1):
        for i in range(n):
            a, b = i / n, (i + 1) / n
            xa, xb = side * (w / 2) * a, side * (w / 2) * b
            za = 0.012 + 0.03 * math.sin(math.pi * (0.15 + 0.85 * a)) + 0.012
            zb = 0.012 + 0.03 * math.sin(math.pi * (0.15 + 0.85 * b)) + 0.012
            vs = [bm.verts.new(p) for p in ((xa, -d / 2, za), (xb, -d / 2, zb), (xb, d / 2, zb), (xa, d / 2, za))]
            bm.faces.new(vs if side > 0 else list(reversed(vs))).material_index = 1
    o = obj(name, bm, mats)
    o.location = (x, y, z)
    o.rotation_euler.z = rot
    return o


def candle(x, y, z, h=0.18, energy=6.0, name="Candle"):
    bm = bmesh.new()
    mats = [mat("#efe6d2", 0.8), mat("#ffcf70", 0.5, 18.0, "#ffd27a"), mat("#8a6a3a", 0.5, metal=0.7)]
    cyl(bm, 0, 0, 0, 0.012, 0.06, 8, 2)
    cyl(bm, 0, 0, 0.012, h, 0.022, 7, 0)
    ico(bm, (0, 0, h + 0.03), 0.014, 1, 1, (1, 1, 2.2))
    o = obj(name, bm, mats)
    o.location = (x, y, z)
    point(name + "_Flame", (x, y, z + h + 0.06), energy, "#ffb35c", 0.03)
    return o


def pouch(x, y, z, r=0.085, name="Pouch", seed=4):
    """Low-poly leather coin pouch, cinched neck with a cord."""
    bm = bmesh.new()
    mats = [mat("#7d4c2b", 0.85), mat("#5a3420", 0.85), mat("#c9a04a", 0.35, metal=0.9)]
    vs = ico(bm, (0, 0, r * 0.82), r, 2, 0, (1.05, 1.0, 0.82), 0.05, seed)
    for v in vs:                                    # sack: wide, slumped base, tapering to the neck
        dz = (v.co.z) / (r * 1.6)
        k = 1.0 - 0.45 * max(0.0, dz - 0.35)
        v.co.x *= k; v.co.y *= k
    cyl(bm, 0, 0, r * 1.36, r * 1.5, r * 0.26, 8, 1, r * 0.24)                 # cinched neck
    cone_r = r * 0.5
    lo = [bm.verts.new((r * 0.24 * math.cos(2 * math.pi * i / 8), r * 0.24 * math.sin(2 * math.pi * i / 8), r * 1.5)) for i in range(8)]
    hi = [bm.verts.new((cone_r * math.cos(2 * math.pi * i / 8 + 0.2), cone_r * math.sin(2 * math.pi * i / 8 + 0.2),
                        r * (1.85 + 0.08 * (i % 2)))) for i in range(8)]
    for i in range(8):                                                           # flared, ruffled top
        j = (i + 1) % 8
        bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = 0
    cyl(bm, 0, 0, r * 1.4, r * 1.47, r * 0.3, 8, 2)                             # gold cord
    o = obj(name, bm, mats)
    o.location = (x, y, z)
    return o


def coins(cx, cy, z, n=7, spread=0.12, seed=2, name="Coins"):
    rnd = random.Random(seed)
    bm = bmesh.new()
    mats = [mat("#e0b04a", 0.25, 0.4, "#ffcf6a", metal=1.0)]
    for i in range(n):
        x, y = cx + rnd.uniform(-spread, spread), cy + rnd.uniform(-spread, spread) * 0.6
        lo, hi = cyl(bm, x, y, z + 0.004 * i, z + 0.004 * i + 0.006, 0.018, 8, 0)
        ang = rnd.uniform(-0.3, 0.3)
        for v in lo + hi:
            v.co = (Matrix.Rotation(ang, 3, "X") @ (v.co - Vector((x, y, z)))) + Vector((x, y, z))
    return obj(name, bm, mats)


def gift_box(x, y, z=0.0, s=0.32, paper="#8f1f28", ribbon="#d9a84a", rot=0.0, name="Gift"):
    bm = bmesh.new()
    mats = [mat(paper, 0.6), mat(ribbon, 0.35, 0.2, ribbon, metal=0.6)]
    _box(bm, -s / 2, -s / 2, 0, s / 2, s / 2, s * 0.8, 0)
    _box(bm, -s * 0.07, -s / 2 - 0.004, 0, s * 0.07, s / 2 + 0.004, s * 0.8 + 0.004, 1)
    _box(bm, -s / 2 - 0.004, -s * 0.07, 0, s / 2 + 0.004, s * 0.07, s * 0.8 + 0.004, 1)
    for a in (R(35), R(145)):
        c = Vector((math.cos(a) * s * 0.16, math.sin(a) * s * 0.16, s * 0.8 + s * 0.09))
        ico(bm, c, s * 0.12, 1, 1, (1.4, 0.6, 0.7))
    o = obj(name, bm, mats)
    o.location = (x, y, z)
    o.rotation_euler.z = rot
    return o


def window_wall(x, y, w=6.0, h=4.5, win=(1.0, 1.25), win_z=1.3, wall="#cdb99a", rot=0.0, interior_glow=None, name="WindowWall",
                room=True):
    """A thick wall (facing -y) with a window opening, deep sill and two open wooden shutters."""
    bm = bmesh.new()
    mats = [mat(wall, 0.95), mat("#5a3b26", 0.85), mat("#c2ab84", 0.9),
            mat(interior_glow or "#0c0a09", 0.8, 3.0 if interior_glow else 0.0, interior_glow)]
    ww, wh = win
    t = 0.45
    _box(bm, -w / 2, 0, 0, -ww / 2, t, h, 0)
    _box(bm, ww / 2, 0, 0, w / 2, t, h, 0)
    _box(bm, -ww / 2, 0, 0, ww / 2, t, win_z, 0)
    _box(bm, -ww / 2, 0, win_z + wh, ww / 2, t, h, 0)
    _box(bm, -ww / 2 - 0.08, -0.12, win_z - 0.06, ww / 2 + 0.08, t, win_z, 2)                 # sill
    for sx in (-1, 1):                                                                       # shutters, open
        x0 = sx * ww / 2
        _box(bm, min(x0, x0 + sx * 0.55), -0.1, win_z, max(x0, x0 + sx * 0.55), -0.04, win_z + wh, 1)
    if room:                                                                                 # the room beyond (seen from outside)
        vs = [bm.verts.new(p) for p in ((-ww / 2, t + 1.6, win_z - 0.3), (ww / 2, t + 1.6, win_z - 0.3),
                                         (ww / 2, t + 1.6, win_z + wh + 0.3), (-ww / 2, t + 1.6, win_z + wh + 0.3))]
        bm.faces.new(vs).material_index = 3
    o = obj(name, bm, mats)
    o.location = (x, y, 0)
    o.rotation_euler.z = rot
    return o


def xmas_tree(x, y, h=2.2, seed=5, name="XmasTree"):
    return pine(x, y, h, snow=False, seed=seed, color="#1e4a34", name=name, lights=26)


def cloaked_figure(x, y, rot=0.0, colour="#2a2230", name="Figure"):
    """Faceless hooded figure (for legend reenactments): cloak cone, hood, shoulders, one tossing arm.
    Returns (body, arm_pivot): rotate arm_pivot.rotation_euler.x to swing the arm forward."""
    bm = bmesh.new()
    m = [mat(colour, 0.95), mat("#120e14", 0.9)]
    cone(bm, 0, 0, 0, 1.55, 0.42, 8, 0)
    cyl(bm, 0, 0, 1.0, 1.45, 0.26, 8, 0, 0.2)
    ico(bm, (0, 0.02, 1.58), 0.16, 1, 0, (1, 1.15, 1.15), 0.0)
    cyl(bm, 0, -0.06, 1.47, 1.62, 0.1, 6, 1, 0.08)
    body = obj(name, bm, m)
    body.location = (x, y, 0)
    body.rotation_euler.z = rot
    bma = bmesh.new()
    cyl(bma, 0, 0, -0.62, 0.0, 0.07, 6, 0, 0.09)
    ico(bma, (0, 0, -0.66), 0.06, 0, 1)
    armo = obj(name + "_Arm", bma, m)
    armo.parent = body
    armo.location = (0.27, 0, 1.38)
    return body, armo


def keyframes(o, path, keys, index=-1):
    """keys: [(frame, value)], value scalar (with index) or tuple."""
    for f, v in keys:
        if index >= 0:
            getattr(o, path)[index] = v
            o.keyframe_insert(path, index=index, frame=f)
        else:
            setattr(o, path, v)
            o.keyframe_insert(path, frame=f)
