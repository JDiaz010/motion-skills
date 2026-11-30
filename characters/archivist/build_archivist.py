"""
VELA — The Archivist. Low-poly 2.5D documentary-host character.

Builds the character procedurally in Blender (bpy), poses her on a simple
joint hierarchy and renders orthographic reference views with Freestyle
outlines. The renders are assembled into reference sheets by make_sheets.py.

    python build_archivist.py <job> <outdir>
    jobs: turnaround | expressions | walk | gestures | details | blend | all

Conventions (world space, rest pose):
  Z up, character faces -Y, her LEFT side is +X.
  Every joint is an Empty whose rest rotation is identity, so pose angles are
  read against world axes. rotation_mode = 'ZYX' -> Z (twist) is applied
  first, then Y (side swing), then X (forward/back swing).
    leg/arm forward  = -X        knee bend (shin back) = +X
    elbow bend       = -X        head nod down          = +X
    head turn to her left = +Z   head tilt to her left  = +Y
    left arm out to side  = -Y   right arm out to side  = +Y
"""
import bpy, bmesh, math, sys, os, json
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

R = math.radians

# --------------------------------------------------------------------------
# Palette (sRGB hex) — the sheet prints these same values.
# --------------------------------------------------------------------------
PALETTE = {
    "skin":     "#B87A58",
    "hair":     "#2B1F35",
    "cyan":     "#4FE3D6",   # Archive Cyan (glows): Index shard, pin, card
    "streak":   "#38B7B0",   # hair streak — same hue, no glow
    "jacket":   "#1F5D66",
    "jacket_dk":"#163F47",
    "mustard":  "#E2A93B",
    "cream":    "#EFE3CC",
    "trousers": "#2E3142",
    "boots":    "#7B4A2C",
    "sole":     "#2A1F1A",
    "brass":    "#C9A24B",
    "leather":  "#8A5232",
    "leather_dk":"#5E3520",
    "eye":      "#1B1726",
    "white":    "#FFFFFF",
    "mouth":    "#5A2230",
    "lip":      "#8E4A45",
    "teeth":    "#F4EEE6",
}
LINE = "#1A1424"
GLOW = {"cyan": 2.2}


def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexcol(h, lin=True):
    h = h.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(srgb2lin(x) for x in v) if lin else tuple(v)


_MATS = {}


def mat(name):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    col = hexcol(PALETTE[name]) + (1,)
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = 0.9
    for k in ("Specular IOR Level", "Specular"):
        if k in b.inputs:
            b.inputs[k].default_value = 0.15
    if name in GLOW:
        b.inputs["Emission Color"].default_value = col
        b.inputs["Emission Strength"].default_value = GLOW[name]
    m.diffuse_color = col
    _MATS[name] = m
    return m


# --------------------------------------------------------------------------
# Geometry helpers
# --------------------------------------------------------------------------
def ell(rx, ry, n=8, cx=0.0, cy=0.0):
    """Elliptical ring with a flat edge centred at the front (-Y)."""
    a0 = -math.pi / 2 + math.pi / n
    return [(cx + rx * math.cos(a0 + 2 * math.pi * i / n),
             cy + ry * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def head_ring(r, d, f, cy=0.0, dfront=None):
    """8-point head/hair section with a wide flat face plane at the front."""
    df = d if dfront is None else dfront
    pts = [(f, -df), (r, -0.35 * d), (0.92 * r, 0.5 * d), (0.8 * f, d),
           (-0.8 * f, d), (-0.92 * r, 0.5 * d), (-r, -0.35 * d), (-f, -df)]
    return [(x, y + cy) for x, y in pts]


def loft(rings, axis="Z", cap0=True, cap1=True, tip0=None, tip1=None,
         off=(0, 0, 0)):
    """rings: [(t, [(a,b),...]), ...] all with the same point count.
    axis Z: (a,b,t)->(x,y,z);  axis Y: (a,b,t)->(x,z?,..) see below."""
    bm = bmesh.new()
    vrings = []
    for t, pts in rings:
        vr = []
        for a, b in pts:
            if axis == "Z":
                co = (a, b, t)
            else:  # axis Y: a=x, b=z, t=y
                co = (a, t, b)
            vr.append(bm.verts.new((co[0] + off[0], co[1] + off[1], co[2] + off[2])))
        vrings.append(vr)
    n = len(vrings[0])
    grid = []
    for r0, r1 in zip(vrings, vrings[1:]):
        row = []
        for i in range(n):
            row.append(bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i])))
        grid.append(row)

    def cap(ring, tip):
        if tip is None:
            bm.faces.new(ring)
        else:
            c = bm.verts.new((tip[0] + off[0], tip[1] + off[1], tip[2] + off[2]))
            for i in range(n):
                bm.faces.new((ring[i], ring[(i + 1) % n], c))

    if cap0:
        cap(vrings[0], tip0)
    if cap1:
        cap(vrings[-1], tip1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm, grid


def prism_xz(pts, y0, y1, off=(0, 0, 0)):
    """Flat polygon drawn in the XZ plane, extruded along Y (y0 front)."""
    bm = bmesh.new()
    f = [bm.verts.new((x + off[0], y0 + off[1], z + off[2])) for x, z in pts]
    b = [bm.verts.new((x + off[0], y1 + off[1], z + off[2])) for x, z in pts]
    n = len(pts)
    bm.faces.new(f)
    bm.faces.new(list(reversed(b)))
    for i in range(n):
        bm.faces.new((f[i], f[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def ring_prism_xz(cx, cz, ro, ri, n, y0, y1, rot=0.0):
    """Octagonal rim (glasses / Index ring) in the XZ plane."""
    bm = bmesh.new()
    def pt(r, i, y):
        a = rot + math.pi / n + 2 * math.pi * i / n
        return bm.verts.new((cx + r * math.cos(a), y, cz + r * math.sin(a)))
    of = [pt(ro, i, y0) for i in range(n)]
    inf = [pt(ri, i, y0) for i in range(n)]
    ob = [pt(ro, i, y1) for i in range(n)]
    ib = [pt(ri, i, y1) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((of[i], of[j], inf[j], inf[i]))
        bm.faces.new((ob[i], ib[i], ib[j], ob[j]))
        bm.faces.new((of[i], ob[i], ob[j], of[j]))
        bm.faces.new((inf[i], inf[j], ib[j], ib[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def box(c, s):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((c[0] + v.co.x * s[0], c[1] + v.co.y * s[1], c[2] + v.co.z * s[2]))
    return bm


def ico(c, r, sc=(1, 1, 1), subd=1):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subd, radius=r)
    for v in bm.verts:
        v.co = Vector((c[0] + v.co.x * sc[0], c[1] + v.co.y * sc[1], c[2] + v.co.z * sc[2]))
    return bm


def arc_strip(w, h, curve, tilt=0.0, n=6):
    """Mouth/eye arc as a 2D polygon (x,z) — curve>0 smiles (ends up)."""
    top, bot = [], []
    for i in range(n + 1):
        u = -1 + 2 * i / n
        z = curve * (u * u) + tilt * u
        x = u * w / 2
        top.append((x, z + h / 2))
        bot.append((x, z - h / 2))
    return bot + list(reversed(top))


def oval(w, h, n=8, cx=0, cz=0):
    return [(cx + w / 2 * math.cos(math.pi / n + 2 * math.pi * i / n),
             cz + h / 2 * math.sin(math.pi / n + 2 * math.pi * i / n)) for i in range(n)]


# --------------------------------------------------------------------------
# Scene objects
# --------------------------------------------------------------------------
JOINTS = {}
REST = {}


def coll():
    return bpy.context.scene.collection


def joint(name, parent, pos):
    e = bpy.data.objects.new("J_" + name, None)
    e.empty_display_type = "SPHERE"
    e.empty_display_size = 0.02
    coll().objects.link(e)
    if parent:
        p = JOINTS[parent]
        e.parent = p
        e.location = Vector(pos) - REST[parent]
    else:
        e.location = pos
    e.rotation_mode = "ZYX"
    REST[name] = Vector(pos)
    JOINTS[name] = e
    return e


def obj(name, bm, material, jname, mats_extra=None, solidify=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll().objects.link(o)
    o.data.materials.append(mat(material))
    for m in (mats_extra or []):
        o.data.materials.append(mat(m))
    if solidify:
        md = o.modifiers.new("Solidify", "SOLIDIFY")
        md.thickness = solidify
        md.offset = 1.0
    j = JOINTS[jname]
    o.parent = j
    o.matrix_parent_inverse = Matrix.Translation(REST[jname]).inverted()
    o["joint"] = jname
    return o


# --------------------------------------------------------------------------
# Character dimensions
# --------------------------------------------------------------------------
HC = 1.585          # head centre (z)
ARM_X = 0.19
LEG_X = 0.088

HEAD_RINGS = [  # z(rel), r, d, f, cy
    (-0.125, 0.030, 0.034, 0.024, -0.016),
    (-0.090, 0.068, 0.070, 0.042, -0.008),
    (-0.040, 0.094, 0.094, 0.050, 0.0),
    (0.020, 0.100, 0.104, 0.052, 0.0),
    (0.080, 0.094, 0.100, 0.048, 0.004),
    (0.125, 0.068, 0.074, 0.032, 0.010),
]
HEAD_TOP = 0.150


def head_front_y(z):
    pts = [(zz, cy - d) for zz, r, d, f, cy in HEAD_RINGS]
    for (z0, y0), (z1, y1) in zip(pts, pts[1:]):
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0)
            return y0 + t * (y1 - y0)
    return pts[-1][1]


def build_skeleton():
    joint("root", None, (0, 0, 0))
    joint("hips", "root", (0, 0, 0.92))
    joint("spine", "hips", (0, 0, 1.00))
    joint("chest", "spine", (0, 0, 1.12))
    joint("neck", "chest", (0, 0, 1.40))
    joint("head", "neck", (0, 0, 1.47))
    for s, sx in (("L", 1), ("R", -1)):
        x = ARM_X * sx
        joint("shoulder_" + s, "chest", (x, 0, 1.345))
        joint("elbow_" + s, "shoulder_" + s, (x, 0, 1.075))
        joint("wrist_" + s, "elbow_" + s, (x, 0, 0.845))
        joint("fingers_" + s, "wrist_" + s, (x, 0.004, 0.768))
        joint("index_" + s, "wrist_" + s, (x, -0.018, 0.768))
        joint("thumb_" + s, "wrist_" + s, (x - 0.004 * sx, -0.027, 0.835))
        lx = LEG_X * sx
        joint("hip_" + s, "hips", (lx, 0, 0.88))
        joint("knee_" + s, "hip_" + s, (lx, 0, 0.47))
        joint("ankle_" + s, "knee_" + s, (lx, 0, 0.085))
    joint("index_shard", "root", (-0.37, 0.07, 1.62))


def surface_fn(objs):
    """Ray-cast helper: returns y on the given meshes' surface at (x,z)."""
    bm = bmesh.new()
    for o in objs:
        tmp = bmesh.new()
        tmp.from_mesh(o.data)
        tmp.transform(Matrix.Translation(REST[o["joint"]]) @ o.matrix_parent_inverse)
        me = bpy.data.meshes.new("tmp")
        tmp.to_mesh(me)
        tmp.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    tree = BVHTree.FromBMesh(bm)

    def y_at(x, z, side=-1, default=0.0):
        hit = tree.ray_cast(Vector((x, side * 2.0, z)), Vector((0, -side, 0)))
        return hit[0].y if hit[0] is not None else default
    return y_at


def surf_poly(y_at, pts, side=-1, lift=0.004, thick=0.004):
    """Decal polygon (x,z pts) wrapped onto a surface, given small thickness."""
    bm = bmesh.new()
    fr, bk = [], []
    for x, z in pts:
        y = y_at(x, z, side)
        fr.append(bm.verts.new((x, y + side * (lift + thick), z)))
        bk.append(bm.verts.new((x, y + side * lift * 0.2, z)))
    n = len(pts)
    bm.faces.new(fr)
    bm.faces.new(list(reversed(bk)))
    for i in range(n):
        bm.faces.new((fr[i], fr[(i + 1) % n], bk[(i + 1) % n], bk[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def surf_strip(y_at, p0, p1, w, n=10, side=-1, lift=0.006, thick=0.008):
    """Strap following a surface from p0 to p1 (x,z)."""
    d = Vector((p1[0] - p0[0], p1[1] - p0[1]))
    nrm = Vector((-d.y, d.x)).normalized() * (w / 2)
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        t = i / n
        c = Vector(p0).lerp(Vector(p1), t)
        row = []
        for s in (-1, 1):
            x, z = c.x + s * nrm.x, c.y + s * nrm.y
            y = y_at(x, z, side)
            row.append(bm.verts.new((x, y + side * (lift + thick), z)))
            row.append(bm.verts.new((x, y + side * lift * 0.2, z)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        # front, back, two sides
        bm.faces.new((a[0], a[2], b[2], b[0]))
        bm.faces.new((a[1], b[1], b[3], a[3]))
        bm.faces.new((a[0], b[0], b[1], a[1]))
        bm.faces.new((a[2], a[3], b[3], b[2]))
    for r in (rows[0], rows[-1]):
        bm.faces.new((r[0], r[1], r[3], r[2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


# --------------------------------------------------------------------------
# Expressions
# --------------------------------------------------------------------------
EXPR = {
    #            brows: (raise L, angle L, raise R, angle R)  angle>0 = outer end up
    "neutral":   dict(brow=(0, 0, 0, 0), eyes="open", mouth="line", look=(0, 0)),
    "smile":     dict(brow=(0.004, 4, 0.004, 4), eyes="open", mouth="smile", look=(0, 0)),
    "delight":   dict(brow=(0.008, 8, 0.008, 8), eyes="happy", mouth="laugh", look=(0, 0)),
    "surprise":  dict(brow=(0.014, 6, 0.014, 6), eyes="wide", mouth="o", look=(0, 0)),
    "skeptical": dict(brow=(0.012, 10, -0.002, -8), eyes="open_l_squint_r", mouth="smirk", look=(0, 0)),
    "thinking":  dict(brow=(0.006, -6, 0.0, 8), eyes="open", mouth="side", look=(0.006, 0.004)),
    "concern":   dict(brow=(0.006, -14, 0.006, -14), eyes="soft", mouth="frown", look=(0, -0.002)),
    "determined": dict(brow=(-0.004, 14, -0.004, 14), eyes="squint", mouth="firm", look=(0, 0)),
    "talking":   dict(brow=(0.005, 4, 0.005, 4), eyes="open", mouth="talk", look=(0, 0)),
}


def eye_shapes(kind, side):
    """Returns list of (pts, material) in local eye coords (x,z)."""
    hl = [(oval(0.006, 0.006, 6, cx=0.004 * side, cz=0.006), "white")]
    if kind == "open":
        return [(oval(0.018, 0.025, 8), "eye")] + hl
    if kind == "soft":
        return [(oval(0.017, 0.021, 8, cz=-0.001), "eye")] + hl
    if kind == "wide":
        return [(oval(0.021, 0.031, 8), "eye"),
                (oval(0.007, 0.007, 6, cx=0.005 * side, cz=0.008), "white")]
    if kind == "squint":
        return [(oval(0.02, 0.012, 8, cz=-0.002), "eye")]
    if kind == "happy":
        return [(arc_strip(0.026, 0.0065, -0.008), "eye")]
    if kind == "closed":
        return [(arc_strip(0.024, 0.005, 0.005), "eye")]
    return eye_shapes("open", side)


def mouth_shapes(kind):
    if kind == "line":
        return [(arc_strip(0.032, 0.0055, 0.002), "lip")]
    if kind == "smile":
        return [(arc_strip(0.04, 0.0065, 0.008), "lip")]
    if kind == "laugh":
        pts = [(0.024 * math.cos(a), 0.004 + 0.026 * math.sin(a))
               for a in [math.pi * (1 + i / 8) for i in range(9)]]
        pts = [(-0.026, 0.006)] + pts[1:-1] + [(0.026, 0.006)]
        return [(pts, "mouth"), ([(-0.02, 0.006), (0.02, 0.006), (0.017, -0.0015), (-0.017, -0.0015)], "teeth")]
    if kind == "o":
        return [(oval(0.016, 0.022, 8, cz=-0.003), "mouth")]
    if kind == "smirk":
        return [(arc_strip(0.034, 0.0055, 0.003, tilt=-0.006), "lip")]
    if kind == "side":
        return [(arc_strip(0.02, 0.005, 0.0, tilt=0.002, n=2), "lip")]
    if kind == "frown":
        return [(arc_strip(0.03, 0.0055, -0.005), "lip")]
    if kind == "firm":
        return [(arc_strip(0.034, 0.006, 0.0015), "lip")]
    if kind == "talk":
        return [(oval(0.026, 0.014, 8, cz=-0.002), "mouth"),
                ([(-0.011, 0.003), (0.011, 0.003), (0.009, 0.0005), (-0.009, 0.0005)], "teeth")]
    return mouth_shapes("line")


def build_face(expr):
    e = EXPR[expr]
    lx, lz = e["look"]
    eye_z = 0.0
    for side, sx in (("L", 1), ("R", -1)):
        kind = e["eyes"]
        if kind == "open_l_squint_r":
            kind = "open" if side == "L" else "squint"
        for k, (pts, m) in enumerate(eye_shapes(kind, sx)):
            cx, cz = 0.038 * sx + lx, eye_z + lz
            y = head_front_y(cz) - 0.001 - 0.0015 * k
            bm = prism_xz([(cx + x, cz + z) for x, z in pts], y - 0.002, y + 0.004, off=(0, 0, HC))
            obj(f"Eye_{side}_{k}", bm, m, "head")
        raise_, ang = (e["brow"][0], e["brow"][1]) if side == "L" else (e["brow"][2], e["brow"][3])
        a = R(ang) * sx
        bw, bh = 0.036, 0.0085
        cz = 0.043 + raise_
        cx = 0.040 * sx
        pts = []
        for x, z in [(-bw / 2, -bh / 2), (bw / 2, -bh / 2 * 0.6), (bw / 2, bh / 2 * 0.6), (-bw / 2, bh / 2)]:
            x *= sx  # thicker end toward the nose
            pts.append((cx + x * math.cos(a) - z * math.sin(a), cz + x * math.sin(a) + z * math.cos(a)))
        y = head_front_y(cz) - 0.002
        obj(f"Brow_{side}", prism_xz(pts, y - 0.003, y + 0.006, off=(0, 0, HC)), "hair", "head")
    for k, (pts, m) in enumerate(mouth_shapes(e["mouth"])):
        cz = -0.072
        y = head_front_y(cz) - 0.001 - 0.0015 * k
        bm = prism_xz([(x, cz + z) for x, z in pts], y - 0.002, y + 0.005, off=(0, 0, HC))
        obj(f"Mouth_{k}", bm, m, "head")


# --------------------------------------------------------------------------
# Body
# --------------------------------------------------------------------------
def build_body(expr="neutral", hands=("relaxed", "relaxed")):
    # ---- head -------------------------------------------------------------
    rings = [(z, head_ring(r, d, f, cy)) for z, r, d, f, cy in HEAD_RINGS]
    bm, _ = loft(rings, tip1=(0, 0.01, HEAD_TOP), off=(0, 0, HC))
    obj("Head", bm, "skin", "head")
    # nose: low-poly wedge
    ny = head_front_y(-0.03)
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in [(0, ny - 0.02, HC - 0.035), (-0.012, ny + 0.002, HC - 0.04),
                                   (0.012, ny + 0.002, HC - 0.04), (0, ny + 0.002, HC - 0.0)]]
    for f in [(v[0], v[1], v[2]), (v[0], v[2], v[3]), (v[0], v[3], v[1]), (v[1], v[3], v[2])]:
        bm.faces.new(f)
    obj("Nose", bm, "skin", "head")
    # ears (mostly under the bob)
    for sx in (1, -1):
        obj("Ear", ico((0.1 * sx, 0.0, HC - 0.01), 0.022, (0.5, 0.8, 1.2), 0), "skin", "head")
    build_face(expr)

    # ---- hair: chunky bob -------------------------------------------------
    hr = [  # z, r, d, f, cy, front depth (sides sit behind the face plane)
        (-0.110, 0.124, 0.118, 0.080, 0.014, 0.040),
        (-0.050, 0.118, 0.120, 0.074, 0.010, 0.042),
        (0.020, 0.115, 0.122, 0.068, 0.006, 0.050),
        (0.095, 0.108, 0.118, 0.058, 0.008, 0.118),
        (0.150, 0.080, 0.090, 0.040, 0.012, 0.090),
    ]
    rings = [(z, head_ring(r, d, f, cy, df)) for z, r, d, f, cy, df in hr]
    bm, grid = loft(rings, cap0=False, tip1=(0, 0.016, 0.188), off=(0, 0, HC))
    # open the face: front column (segment 7 -> between pts 7 and 0) below the bangs
    dead = [grid[i][7] for i in range(3)]
    # streak: her left front-side column (segment 0), all rows
    for row in grid[2:]:
        row[0].material_index = 1
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    obj("Hair", bm, "hair", "head", mats_extra=["streak"], solidify=0.012)
    # bangs: blunt with two notches, tilted back along the forehead
    fy = HC  # placeholder for readability
    y0 = -0.131
    bang_l = [(0.012, 0.134), (0.062, 0.128), (0.066, 0.074), (0.038, 0.064), (0.012, 0.072)]
    bang_r = [(-0.066, 0.128), (0.012, 0.134), (0.012, 0.072), (-0.018, 0.062), (-0.044, 0.072), (-0.066, 0.068)]
    for nm, pts, m in (("Bangs_R", bang_r, "hair"), ("Bangs_L", bang_l, "streak")):
        bm = prism_xz(pts, y0, y0 + 0.05, off=(0, 0, HC))
        # tilt back around the bangs' bottom edge
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, y0, HC + 0.07),
                         matrix=Matrix.Rotation(R(-24), 3, "X"))
        obj(nm, bm, m, "head")

    # ---- glasses: octagonal brass rims -----------------------------------
    gy = head_front_y(0.0) - 0.013
    for sx in (1, -1):
        obj("Rim", ring_prism_xz(0.038 * sx, HC + 0.002, 0.031, 0.0245, 8, gy - 0.003, gy + 0.002),
            "brass", "head")
        obj("Temple", box((0.069 * sx, gy + 0.06, HC + 0.006), (0.005, 0.12, 0.005)), "brass", "head")
    obj("Bridge", box((0, gy, HC + 0.006), (0.018, 0.004, 0.005)), "brass", "head")

    # ---- neck & turtleneck ----------------------------------------------
    bm, _ = loft([(1.38, ell(0.038, 0.036, 6)), (1.53, ell(0.036, 0.034, 6))])
    obj("Neck", bm, "skin", "neck")
    bm, _ = loft([(1.36, ell(0.054, 0.05, 8)), (1.445, ell(0.049, 0.047, 8))])
    obj("Turtleneck", bm, "cream", "neck")

    # ---- jacket -----------------------------------------------------------
    up = [(1.00, ell(0.125, 0.090)), (1.10, ell(0.135, 0.096)), (1.22, ell(0.145, 0.106)),
          (1.31, ell(0.158, 0.100)), (1.365, ell(0.128, 0.084)), (1.395, ell(0.07, 0.06))]
    bm, _ = loft(up)
    j_up = obj("Jacket_Upper", bm, "jacket", "chest")
    lo = [(0.775, ell(0.162, 0.122)), (0.86, ell(0.156, 0.116)), (0.94, ell(0.141, 0.104)),
          (1.03, ell(0.128, 0.093))]
    bm, _ = loft(lo)
    j_lo = obj("Jacket_Lower", bm, "jacket", "hips")
    bm, _ = loft([(0.972, ell(0.142, 0.105)), (1.028, ell(0.137, 0.101))])
    belt = obj("Belt", bm, "mustard", "hips")
    obj("Buckle", box((0, -0.101 * 0.924 - 0.006, 1.0), (0.03, 0.006, 0.04)), "brass", "hips")
    # stand collar, open at the front
    bm, grid = loft([(1.365, ell(0.088, 0.078)), (1.455, ell(0.082, 0.074))], cap0=False, cap1=False)
    bmesh.ops.delete(bm, geom=[grid[0][7]], context="FACES")
    obj("Collar", bm, "jacket", "chest", solidify=0.01)

    yu = surface_fn([j_up])
    yl = surface_fn([j_lo, belt])
    yall = surface_fn([j_up, j_lo, belt])
    obj("V_Inset", surf_poly(yu, [(-0.046, 1.39), (0.046, 1.39), (0.0, 1.265)]), "cream", "chest")
    obj("Placket_Up", surf_poly(yu, [(-0.008, 1.27), (0.008, 1.27), (0.008, 1.01), (-0.008, 1.01)]),
        "jacket_dk", "chest")
    obj("Placket_Lo", surf_poly(yl, [(-0.008, 0.965), (0.008, 0.965), (0.008, 0.78), (-0.008, 0.78)]),
        "jacket_dk", "hips")
    for z in (1.205, 1.125):
        obj("Button", surf_poly(yu, oval(0.016, 0.016, 6, cx=0.0, cz=z), lift=0.009), "brass", "chest")
    # lapel pin: the Archive mark (hexagon)
    obj("Pin", surf_poly(yu, oval(0.024, 0.024, 6, cx=0.075, cz=1.25), lift=0.004, thick=0.006),
        "cyan", "chest")
    # pocket flap (her left)
    obj("Pocket", surf_poly(yl, [(0.04, 0.905), (0.118, 0.905), (0.112, 0.875), (0.046, 0.875)]),
        "jacket_dk", "hips")
    # back: Archive sigil (diamond) + seam
    yb = surface_fn([j_up])
    obj("Sigil", surf_poly(yb, [(0, 1.29), (0.04, 1.235), (0, 1.18), (-0.04, 1.235)], side=1), "mustard", "chest")
    obj("Sigil_In", surf_poly(yb, [(0, 1.262), (0.018, 1.235), (0, 1.208), (-0.018, 1.235)], side=1,
                              lift=0.008), "jacket", "chest")
    obj("Vent", surf_poly(surface_fn([j_lo]), [(-0.006, 0.86), (0.006, 0.86), (0.006, 0.775), (-0.006, 0.775)],
                          side=1), "jacket_dk", "hips")

    # ---- cross-body strap + satchel -------------------------------------
    obj("Strap_F", surf_strip(yu, (0.115, 1.335), (-0.098, 1.015), 0.03), "leather", "chest")
    obj("Strap_B", surf_strip(yb, (0.115, 1.335), (-0.098, 1.015), 0.03, side=1), "leather", "chest")
    obj("Strap_Lo", surf_strip(yl, (-0.098, 1.035), (-0.118, 0.918), 0.03, lift=0.008), "leather", "hips")
    obj("Strap_Lo_B", surf_strip(yl, (-0.098, 1.035), (-0.118, 0.94), 0.03, side=1, lift=0.008),
        "leather", "hips")
    sy = -0.108 - 0.032
    obj("Satchel", box((-0.105, sy, 0.86), (0.15, 0.05, 0.12)), "leather", "hips")
    obj("Satchel_Flap", prism_xz([(-0.18, 0.92), (-0.03, 0.92), (-0.035, 0.87), (-0.105, 0.852), (-0.175, 0.87)],
                                 sy - 0.031, sy - 0.024), "leather_dk", "hips")
    obj("Satchel_Top", box((-0.105, sy, 0.921), (0.152, 0.054, 0.006)), "leather_dk", "hips")
    obj("Clasp", box((-0.105, sy - 0.033, 0.862), (0.02, 0.006, 0.02)), "brass", "hips")
    obj("Card", box((-0.075, sy + 0.012, 0.934), (0.05, 0.006, 0.03)), "cyan", "hips")

    # ---- arms ------------------------------------------------------------
    for s, sx in (("L", 1), ("R", -1)):
        x = ARM_X * sx
        obj("Pad_" + s, ico((x - 0.008 * sx, 0, 1.338), 0.062, (1.0, 0.9, 0.85)), "jacket", "shoulder_" + s)
        bm, _ = loft([(1.35, ell(0.052, 0.05, 6)), (1.08, ell(0.043, 0.042, 6))], off=(x, 0, 0))
        obj("UpperArm_" + s, bm, "jacket", "shoulder_" + s)
        bm, _ = loft([(1.095, ell(0.044, 0.043, 6)), (0.865, ell(0.036, 0.035, 6))], off=(x, 0, 0))
        obj("Forearm_" + s, bm, "jacket", "elbow_" + s)
        bm, _ = loft([(0.895, ell(0.045, 0.044, 6)), (0.85, ell(0.043, 0.042, 6))], off=(x, 0, 0))
        obj("Cuff_" + s, bm, "mustard", "elbow_" + s)
        build_hand(s, sx)

    # ---- legs ------------------------------------------------------------
    for s, sx in (("L", 1), ("R", -1)):
        x = LEG_X * sx
        bm, _ = loft([(0.93, ell(0.076, 0.072)), (0.70, ell(0.066, 0.062)), (0.47, ell(0.055, 0.053))],
                     off=(x, 0, 0))
        obj("Thigh_" + s, bm, "trousers", "hip_" + s)
        bm, _ = loft([(0.49, ell(0.054, 0.052)), (0.30, ell(0.05, 0.047)), (0.2, ell(0.044, 0.042))],
                     off=(x, 0, 0))
        obj("Shin_" + s, bm, "trousers", "knee_" + s)
        bm, _ = loft([(0.235, ell(0.052, 0.052)), (0.09, ell(0.053, 0.056))], off=(x, 0, 0))
        obj("BootShaft_" + s, bm, "boots", "knee_" + s)
        bm, _ = loft([(0.235, ell(0.056, 0.056)), (0.212, ell(0.056, 0.056))], off=(x, 0, 0))
        obj("BootCuff_" + s, bm, "leather_dk", "knee_" + s)

        def sec(w, h, z0=0.0):
            return [(-w, z0), (w, z0), (w, z0 + h * 0.62), (w * 0.6, z0 + h), (-w * 0.6, z0 + h), (-w, z0 + h * 0.62)]
        bm, _ = loft([(0.05, sec(0.042, 0.11, 0.015)), (-0.03, sec(0.047, 0.09, 0.015)),
                      (-0.095, sec(0.047, 0.058, 0.015)), (-0.15, sec(0.036, 0.04, 0.015))],
                     axis="Y", off=(x, 0, 0))
        obj("Boot_" + s, bm, "boots", "ankle_" + s)
        bm, _ = loft([(0.056, sec(0.046, 0.02, 0.0)), (-0.155, sec(0.04, 0.02, 0.0))], axis="Y", off=(x, 0, 0))
        obj("Sole_" + s, bm, "sole", "ankle_" + s)

    # ---- the Index: floating archive shard ------------------------------
    c = REST["index_shard"].copy()
    bm = bmesh.new()
    v = [bm.verts.new(c + Vector(p)) for p in [(0, 0, 0.09), (0, 0, -0.09), (0.05, 0, 0), (-0.05, 0, 0),
                                               (0, 0.05, 0), (0, -0.05, 0)]]
    eq = [v[2], v[4], v[3], v[5]]
    for i in range(4):
        bm.faces.new((v[0], eq[i], eq[(i + 1) % 4]))
        bm.faces.new((v[1], eq[(i + 1) % 4], eq[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.rotate(bm, verts=bm.verts, cent=c, matrix=Matrix.Rotation(R(20), 3, "Z"))
    obj("Index_Shard", bm, "cyan", "index_shard")
    bm = ring_prism_xz(c.x, c.y, 0.08, 0.072, 8, -0.006, 0.006)
    # lay the ring horizontal around the shard
    for vv in bm.verts:
        vv.co = Vector((vv.co.x, c.y + (vv.co.z - c.y), c.z + vv.co.y))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=c, matrix=Matrix.Rotation(R(14), 3, "X"))
    obj("Index_Ring", bm, "brass", "index_shard")


def build_hand(s, sx):
    x = ARM_X * sx
    bm, _ = loft([(0.858, [(-0.012, -0.019), (0.012, -0.019), (0.013, 0.018), (-0.013, 0.018)]),
                  (0.80, [(-0.013, -0.028), (0.013, -0.028), (0.013, 0.027), (-0.013, 0.027)]),
                  (0.766, [(-0.012, -0.027), (0.012, -0.027), (0.012, 0.026), (-0.012, 0.026)])],
                 off=(x, 0, 0))
    obj("Palm_" + s, bm, "skin", "wrist_" + s)
    # three fingers as one mitten block
    bm, _ = loft([(0.772, [(-0.011, -0.007), (0.011, -0.007), (0.011, 0.026), (-0.011, 0.026)]),
                  (0.712, [(-0.009, -0.006), (0.009, -0.006), (0.009, 0.023), (-0.009, 0.023)])],
                 tip1=(0, 0.009, 0.700), off=(x, 0, 0))
    obj("Fingers_" + s, bm, "skin", "fingers_" + s)
    bm, _ = loft([(0.772, [(-0.01, -0.027), (0.01, -0.027), (0.01, -0.01), (-0.01, -0.01)]),
                  (0.706, [(-0.008, -0.025), (0.008, -0.025), (0.008, -0.012), (-0.008, -0.012)])],
                 tip1=(0, -0.018, 0.694), off=(x, 0, 0))
    obj("Index_" + s, bm, "skin", "index_" + s)
    tx, ty = x - 0.004 * sx, -0.027
    bm, _ = loft([(0.84, ell(0.009, 0.009, 5)), (0.795, ell(0.007, 0.007, 5))],
                 tip1=(0, 0, 0.785), off=(tx, ty, 0))
    obj("Thumb_" + s, bm, "skin", "thumb_" + s)


# --------------------------------------------------------------------------
# Poses  (degrees, (X, Y, Z) applied Z->Y->X; see header)
# --------------------------------------------------------------------------
def hand_preset(kind, s):
    sx = 1 if s == "L" else -1
    k = {
        "relaxed": (25, 18, (-20, 0, 0)),
        "open":    (0, 0, (-40, 0, 0)),
        "spread":  (-8, -12, (-55, 0, 0)),
        "cup":     (30, 22, (-35, 0, 0)),
        "point":   (105, 0, (-10, 15, 0)),
        "fist":    (105, 100, (-10, 25, 0)),
        "chin":    (60, 20, (-30, 0, 0)),
    }[kind]
    return {
        "fingers_" + s: (0, k[0] * sx, 0),
        "index_" + s: (0, k[1] * sx, 0),
        "thumb_" + s: (k[2][0], k[2][1] * sx, k[2][2] * sx),
    }


def arm(s, sh=(0, 0, 0), el=(0, 0, 0), wr=(0, 0, 0)):
    """Arm rotations given for her LEFT side; right side mirrored (Y,Z negated)."""
    m = 1 if s == "L" else -1
    return {"shoulder_" + s: (sh[0], sh[1] * m, sh[2] * m),
            "elbow_" + s: (el[0], el[1] * m, el[2] * m),
            "wrist_" + s: (wr[0], wr[1] * m, wr[2] * m)}


def leg(s, hip=(0, 0, 0), knee=0, ankle=0):
    m = 1 if s == "L" else -1
    return {"hip_" + s: (hip[0], hip[1] * m, hip[2] * m), "knee_" + s: (knee, 0, 0), "ankle_" + s: (ankle, 0, 0)}


def P(*parts, hands=("relaxed", "relaxed"), **kw):
    d = {}
    for p in parts:
        d.update(p)
    d.update(hand_preset(hands[0], "L"))
    d.update(hand_preset(hands[1], "R"))
    d.update(kw)
    return d


A_POSE = P(arm("L", (0, -12, 0), (-6, 0, 0)), arm("R", (0, -12, 0), (-6, 0, 0)),
           leg("L", (0, -2, 0)), leg("R", (0, -2, 0)))

WALK = {
    "contact": P(leg("L", (-24, 0, 0), 4, 10), leg("R", (20, 0, 0), 14, 26),
                 arm("L", (18, -4, 0), (-12, 0, 0)), arm("R", (-22, -4, 0), (-22, 0, 0)),
                 spine=(2, 0, -4), chest=(0, 0, 8), neck=(0, 0, -4), head=(-2, 0, 0)),
    "down": P(leg("L", (-16, 0, 0), 22, -6), leg("R", (16, 0, 0), 42, 14),
              arm("L", (12, -4, 0), (-12, 0, 0)), arm("R", (-14, -4, 0), (-20, 0, 0)),
              spine=(4, 0, -3), chest=(0, 0, 6), head=(-3, 0, 0)),
    "passing": P(leg("L", (-2, 0, 0), 6, -4), leg("R", (-16, 0, 0), 58, -12),
                 arm("L", (0, -4, 0), (-10, 0, 0)), arm("R", (0, -4, 0), (-12, 0, 0)),
                 spine=(2, 0, 0), head=(-2, 0, 0)),
    "up": P(leg("L", (14, 0, 0), 2, 10), leg("R", (-30, 0, 0), 34, -4),
            arm("L", (-14, -4, 0), (-20, 0, 0)), arm("R", (14, -4, 0), (-12, 0, 0)),
            spine=(0, 0, 3), chest=(0, 0, -6), head=(-2, 0, 0)),
    "contact_b": P(leg("R", (-24, 0, 0), 4, 10), leg("L", (20, 0, 0), 14, 26),
                   arm("R", (18, -4, 0), (-12, 0, 0)), arm("L", (-22, -4, 0), (-22, 0, 0)),
                   spine=(2, 0, 4), chest=(0, 0, -8), neck=(0, 0, 4), head=(-2, 0, 0)),
}
WALK["walk_talk"] = P(leg("L", (-20, 0, 0), 6, 8), leg("R", (18, 0, 0), 16, 24),
                      arm("L", (12, -6, 0), (-10, 0, 0)),
                      arm("R", (-30, -18, -20), (-75, 0, 85)),
                      spine=(2, 0, -6), chest=(0, 0, 4), neck=(0, 0, -10), head=(-4, -4, -12),
                      hands=("relaxed", "open"))

GESTURES = {
    "welcome": P(arm("L", (-22, -22, 0), (-62, 0, 90)), arm("R", (-22, -22, 0), (-62, 0, 90)),
                 leg("L", (0, -3, 0)), leg("R", (-4, -4, 10), 2, 0),
                 chest=(-3, 0, 0), head=(-4, 5, 0), hands=("open", "open")),
    "look_there": P(arm("R", (-70, -40, 0), (-8, 0, 0), (0, 0, 0)), arm("L", (8, -8, 0), (-30, 0, 0)),
                    leg("L", (-2, -4, 0)), leg("R", (2, -6, -10)),
                    chest=(0, 0, -14), neck=(0, 0, -10), head=(-6, -6, -22), hands=("relaxed", "point")),
    "explain": P(arm("L", (-26, -6, 30), (-78, 0, 40)), arm("R", (-26, -6, 30), (-78, 0, 40)),
                 leg("L", (0, -3, 0)), leg("R", (-3, -3, 8), 3, 0),
                 head=(2, -6, 6), hands=("open", "open")),
    "reveal_index": P(arm("L", (-40, -26, 0), (-60, 0, 90), (0, 0, 0)), arm("R", (6, -6, 0), (-18, 0, 0)),
                      leg("L", (-3, -3, 0)), leg("R", (2, -5, -8)),
                      chest=(0, 0, 8), neck=(6, 0, 10), head=(14, 6, 10),
                      hands=("cup", "relaxed"), shard_on="L"),
    "thinking": P(arm("R", (-48, 14, 0), (-130, 34, 0), (0, 0, 0)),
                  arm("L", (-8, 10, 0), (-95, 0, -70)),
                  leg("L", (0, -3, 0)), leg("R", (-4, -6, 10), 4, 0),
                  head=(4, 10, -10), hands=("fist", "chin")),
    "behold": P(arm("L", (-38, -56, 0), (-14, 0, 70)), arm("R", (-38, -56, 0), (-14, 0, 70)),
                leg("L", (-4, -6, 0)), leg("R", (6, -6, 0), 4, 0),
                spine=(-3, 0, 0), chest=(-6, 0, 0), head=(-14, 0, 0), hands=("spread", "spread")),
}


def apply_pose(pose, root_rot=0.0):
    for nm, e in JOINTS.items():
        e.rotation_euler = Euler((0, 0, 0), "ZYX")
    JOINTS["root"].location = (0, 0, 0)
    for nm, rot in pose.items():
        if nm in JOINTS:
            JOINTS[nm].rotation_euler = Euler([R(a) for a in rot], "ZYX")
    JOINTS["root"].rotation_euler = Euler((0, 0, R(root_rot)), "ZYX")
    bpy.context.view_layer.update()
    if "shard_at" in pose:
        JOINTS["index_shard"].location = pose["shard_at"]
    shard_on = pose.get("shard_on")
    if shard_on:
        w = JOINTS["wrist_" + shard_on]
        # palm centre (offset from wrist toward the fingers, in the wrist frame)
        palm = w.matrix_world @ Vector((0, 0, -0.06))
        root = JOINTS["root"]
        local = root.matrix_world.inverted() @ (palm + Vector((0, 0, 0.17)))
        JOINTS["index_shard"].location = local
    bpy.context.view_layer.update()
    # ground the lowest vertex
    zmin = 1e9
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Index"):
            mw = o.matrix_world
            for v in o.data.vertices:
                zmin = min(zmin, (mw @ v.co).z)
    JOINTS["root"].location.z -= zmin
    bpy.context.view_layer.update()


# --------------------------------------------------------------------------
# Scene / render
# --------------------------------------------------------------------------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    JOINTS.clear()
    REST.clear()
    _MATS.clear()


def setup_render(res, ortho, center, line=2.0, samples=24):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = res
    s.render.film_transparent = True
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    # world
    w = bpy.data.worlds.new("W")
    s.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = hexcol("#C9C2D6") + (1,)
    bg.inputs[1].default_value = 0.55

    def sun(name, frm, energy, color):
        L = bpy.data.lights.new(name, "SUN")
        L.energy = energy
        L.color = hexcol(color)
        L.angle = R(4)
        o = bpy.data.objects.new(name, L)
        coll().objects.link(o)
        o.rotation_euler = (-Vector(frm)).to_track_quat("-Z", "Y").to_euler()
    sun("Key", (-1.0, -1.3, 1.4), 2.6, "#FFF4E6")
    sun("Rim", (1.3, 1.2, 0.6), 2.2, "#8FF3EA")
    sun("Fill", (1.2, -1.0, 0.2), 0.5, "#C7C9FF")
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    coll().objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho
    cam.location = (center[0], -10, center[1])
    cam.rotation_euler = (R(90), 0, 0)
    s.camera = cam
    # freestyle outlines
    s.render.use_freestyle = True
    s.render.line_thickness_mode = "ABSOLUTE"
    s.render.line_thickness = line
    vl = s.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = R(100)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("L")
    ls.select_by_visibility = True
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_material_boundary = True
    ls.select_external_contour = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("LS")
    ls.linestyle.color = hexcol(LINE)
    ls.linestyle.thickness = line


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)


FULL = dict(res=(800, 1600), ortho=1.95, center=(0, 0.9))
WIDE = dict(res=(1000, 1600), ortho=1.95, center=(0, 0.9))
HEAD = dict(res=(640, 640), ortho=0.44, center=(0, HC + 0.005))


def scene_for(expr="neutral", hands=("relaxed", "relaxed"), view=FULL, line=2.0):
    reset()
    setup_render(view["res"], view["ortho"], view["center"], line=line)
    build_skeleton()
    build_body(expr, hands)


def job_turnaround(out):
    meta = {}
    for name, rot in (("front", 0), ("three_quarter", 45), ("side", 90), ("three_quarter_back", 135), ("back", 180)):
        scene_for(view=FULL)
        pose = dict(A_POSE)
        # off her right shoulder; tucked behind her in profile so it never covers the head
        pose["shard_at"] = (-0.30, 0.25, 1.64) if rot == 90 else (-0.40, 0.05, 1.64)
        apply_pose(pose, rot)
        render(f"{out}/turn_{name}.png")
    meta.update(ppm=FULL["res"][1] / FULL["ortho"], center_z=FULL["center"][1], res=FULL["res"])
    json.dump(meta, open(f"{out}/turn_meta.json", "w"))


def job_expressions(out):
    for ex in ("neutral", "smile", "delight", "surprise", "skeptical", "thinking", "concern", "determined"):
        scene_for(ex, view=HEAD, line=2.2)
        pose = dict(A_POSE)
        tilt = {"skeptical": (0, -6, -8), "thinking": (-6, 6, 10), "concern": (4, 4, 0),
                "delight": (-4, -3, 0), "surprise": (-3, 0, 0), "determined": (3, 0, 0),
                "smile": (0, 3, 0)}.get(ex, (0, 0, 0))
        pose["head"] = tilt
        apply_pose(pose, 0)
        JOINTS["index_shard"].hide_render = True
        for o in bpy.context.scene.objects:
            if o.name.startswith("Index_"):
                o.hide_render = True
        render(f"{out}/expr_{ex}.png")


def job_walk(out):
    for k in ("contact", "down", "passing", "up", "contact_b"):
        scene_for("neutral", view=WIDE)
        pose = dict(WALK[k])
        pose["shard_at"] = (-0.12, 0.42, 1.66)
        apply_pose(pose, 90)
        render(f"{out}/walk_{k}.png")
    scene_for("talking", view=WIDE)
    apply_pose(WALK["walk_talk"], 35)
    render(f"{out}/walk_walk_talk.png")


GEST_EXPR = {"welcome": "smile", "look_there": "surprise", "explain": "talking",
             "reveal_index": "delight", "thinking": "thinking", "behold": "delight"}
GEST_ROT = {"welcome": 0, "look_there": 30, "explain": 20, "reveal_index": 25, "thinking": 25, "behold": 0}
GWIDE = dict(res=(1200, 1600), ortho=1.95, center=(0, 0.9))


def job_gestures(out):
    for k, pose in GESTURES.items():
        scene_for(GEST_EXPR[k], view=GWIDE)
        apply_pose(pose, GEST_ROT[k])
        render(f"{out}/gest_{k}.png")


def job_details(out):
    # head 3/4 close-up, and the Index prop
    scene_for("smile", view=dict(res=(700, 700), ortho=0.5, center=(0, HC - 0.01)), line=2.2)
    apply_pose(A_POSE, 35)
    render(f"{out}/detail_head34.png")
    scene_for("neutral", view=dict(res=(700, 700), ortho=0.5, center=(0, HC - 0.01)), line=2.2)
    apply_pose(A_POSE, 90)
    for o in bpy.context.scene.objects:
        if o.name.startswith("Index_"):
            o.hide_render = True
    render(f"{out}/detail_headside.png")
    scene_for("neutral", view=dict(res=(500, 500), ortho=0.3, center=(-0.37, 1.62)), line=2.0)
    apply_pose(A_POSE, 0)
    JOINTS["index_shard"].location = (-0.37, 0.07, 1.62)
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Index"):
            o.hide_render = True
    render(f"{out}/detail_index.png")
    # satchel close-up
    scene_for("neutral", view=dict(res=(500, 500), ortho=0.34, center=(-0.1, 0.9)), line=2.0)
    apply_pose(A_POSE, 20)
    render(f"{out}/detail_satchel.png")
    # hand set
    for hk in ("relaxed", "open", "point", "fist"):
        scene_for("neutral", view=dict(res=(360, 360), ortho=0.2, center=(0, 0)), line=1.8)
        pose = dict(A_POSE)
        pose.update(hand_preset(hk, "L"))
        pose.update(arm("L", (0, 0, 0)))
        apply_pose(pose, 90)
        w = JOINTS["wrist_L"].matrix_world.translation
        cam = bpy.context.scene.camera
        cam.location = (w.x, -10, w.z - 0.07)
        for o in bpy.context.scene.objects:
            if o.type == "MESH" and not any(o.name.startswith(p) for p in
                                            ("Palm_L", "Fingers_L", "Index_L", "Thumb_L", "Cuff_L", "Forearm_L")):
                o.hide_render = True
        render(f"{out}/hand_{hk}.png")


def job_blend(out):
    scene_for("smile", view=FULL)
    apply_pose(A_POSE, 0)
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            for p in o.data.polygons:
                p.use_smooth = False
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons)
               for o in bpy.context.scene.objects if o.type == "MESH")
    print("TRIS (before solidify)", tris)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f"{out}/vela_blockout.blend"), compress=True)


if __name__ == "__main__":
    job, out = sys.argv[-2], sys.argv[-1]
    os.makedirs(out, exist_ok=True)
    jobs = ["turnaround", "expressions", "walk", "gestures", "details", "blend"] if job == "all" else [job]
    for j in jobs:
        globals()["job_" + j](out)
