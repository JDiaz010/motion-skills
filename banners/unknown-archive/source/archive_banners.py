"""
VELA at The Archive: channel-banner background plates (YouTube 2560x1440, TikTok 1080x1920).

    python archive_banners.py <vela_v2.blend> <outdir> <set> <format> [scale] [samples]
    set:    stacks | reading | vault
    format: yt | tt
Text is added afterwards by compose_banners.py.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Euler, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vela_rig as VR  # noqa: E402

R = math.radians
BLEND, OUT, SET, FMT = sys.argv[1:5]
SCALE = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
SAMPLES = int(sys.argv[6]) if len(sys.argv) > 6 else 64
os.makedirs(OUT, exist_ok=True)


def hexc(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)


# ---------------------------------------------------------------- pose helpers (from vela_preview.py)
def use_action(arm, act):
    arm.animation_data_create()
    arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and act and len(act.slots):
        arm.animation_data.action_slot = act.slots[0]


def apply_action_frame(arm, name, frame=1):
    use_action(arm, bpy.data.actions[name])
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    snap = {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.rotation_euler.copy())
            for pb in arm.pose.bones}
    face = arm.pose.bones["face"]
    props = {k: face[k] for k in VR.FACE_PROPS}
    ic = arm.pose.bones["index_ctrl"]
    iprops = {k: ic[k] for k in ("to_palm_L", "to_palm_R")}
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        l, q, e = snap[pb.name]
        pb.location, pb.rotation_quaternion, pb.rotation_euler = l, q, e
    for k, v in props.items():
        face[k] = v
    for k, v in iprops.items():
        ic[k] = v


def pose_vela(arm, gesture, expr, yaw, pos=(0, 0, 0)):
    VR.reset_pose(arm)
    apply_action_frame(arm, f"VELA_gest_{gesture}")
    apply_action_frame(arm, f"VELA_expr_{expr}")
    arm.pose.bones["root"].rotation_quaternion = VR.world_rot_to_local(
        arm, "root", Euler((0, 0, R(yaw)), "ZYX").to_quaternion())
    VR.set_hips_drop(arm, 0.0)
    VR.set_hips_drop(arm, -VR.ground_offset(arm))
    arm.location = Vector(pos)
    f = arm.pose.bones["face"]
    f["blink_L"] = f["blink_R"] = 0.0
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- materials
MATS = {}


def mat(name, color, rough=0.75, emit=0.0, emit_color=None, metal=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new("ARC_" + name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexc(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = hexc(emit_color or color)
        b.inputs["Emission Strength"].default_value = emit
    MATS[name] = m
    return m


INK = "#1A1424"
P = dict(
    floor="#221A2E", floor2="#2A2138", wood="#3B2A33", wood_dk="#2A1E28", back="#1C1522",
    brass="#C9A24B", mustard="#E2A93B", teal="#1F5D66", teal_dk="#163F47", cream="#EFE3CC",
    leather="#8A5232", boots="#7B4A2C", plum="#4A2E4E", rust="#9C4A36", cyan="#4FE3D6",
    stone="#2E2640", stone2="#3A3050",
)
BOOKS = ["teal", "teal_dk", "mustard", "leather", "cream", "plum", "rust", "boots", "stone2"]


def build_mats():
    for k, v in P.items():
        mat(k, v, rough=0.35 if k == "brass" else 0.8, metal=0.6 if k == "brass" else 0.0)
    mat("glow", P["cyan"], emit=6.0)
    mat("glow_soft", P["cyan"], emit=2.0)
    mat("lamp", "#FFD48A", emit=12.0)
    mat("floor_gloss", P["floor"], rough=0.25)


# ---------------------------------------------------------------- batched low-poly geometry
class Batch:
    """Collect boxes / prims per material and emit one mesh object per material."""

    def __init__(self, name):
        self.name, self.bm = name, {}

    def _bm(self, m):
        if m not in self.bm:
            self.bm[m] = bmesh.new()
        return self.bm[m]

    def box(self, m, center, size, rot=(0, 0, 0), pivot=None):
        bm = self._bm(m)
        r = bmesh.ops.create_cube(bm, size=1.0)
        M = (Matrix.Translation(Vector(center)) @ Euler(rot).to_matrix().to_4x4()
             @ Matrix.Diagonal(Vector(size).to_4d()))
        if pivot is not None:
            M = Matrix.Translation(Vector(pivot)) @ M
        bmesh.ops.transform(bm, matrix=M, verts=r["verts"])

    def prim(self, m, kind, M, **kw):
        bm = self._bm(m)
        if kind == "cyl":
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=kw.get("seg", 8),
                                      radius1=kw["r1"], radius2=kw.get("r2", kw["r1"]), depth=kw["d"])
        elif kind == "ico":
            r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=kw["r"])
        elif kind == "octa":
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=kw["r"], radius2=0, depth=kw["h"])
            bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0, kw["h"] / 2)), verts=r["verts"])
            r2 = bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=kw["r"], radius2=0, depth=kw["h"] * 1.25)
            bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0, -kw["h"] * 1.25 / 2)) @ Matrix.Rotation(math.pi, 4, "X"),
                                verts=r2["verts"])
            r = {"verts": r["verts"] + r2["verts"]}
        elif kind == "torus":
            return self.torus(m, M, kw["R"], kw["r"], kw.get("seg", 8), kw.get("tseg", 4))
        bmesh.ops.transform(bm, matrix=M, verts=r["verts"])

    def torus(self, m, M, Rr, r, seg=8, tseg=4):
        for i in range(seg):
            a0 = 2 * math.pi * i / seg
            a1 = 2 * math.pi * (i + 1) / seg
            p0 = Vector((math.cos(a0) * Rr, math.sin(a0) * Rr, 0))
            p1 = Vector((math.cos(a1) * Rr, math.sin(a1) * Rr, 0))
            mid = (p0 + p1) / 2
            L = (p1 - p0).length
            ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
            bm = self._bm(m)
            rr = bmesh.ops.create_cube(bm, size=1.0)
            T = M @ Matrix.Translation(mid) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((L * 1.02, r, r, 1))
            bmesh.ops.transform(bm, matrix=T, verts=rr["verts"])

    def emit(self):
        objs = []
        for m, bm in self.bm.items():
            me = bpy.data.meshes.new(f"{self.name}_{m}")
            bm.to_mesh(me)
            bm.free()
            for poly in me.polygons:
                poly.use_smooth = False
            o = bpy.data.objects.new(f"{self.name}_{m}", me)
            o.data.materials.append(MATS[m])
            bpy.context.scene.collection.objects.link(o)
            objs.append(o)
        self.bm = {}
        return objs


def M_at(loc=(0, 0, 0), rot=(0, 0, 0), s=1.0):
    return Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((s, s, s, 1))


rng = random.Random(7)


def bookcase(B, origin, yaw, w=1.2, h=4.8, d=0.45, shelf_gap=0.46, drawers_rows=(), glow_rate=0.08,
             top_row=None):
    """A bookcase whose open front faces local -Y, origin at the bottom-centre of its front."""
    T = M_at(origin, (0, 0, yaw))

    def bx(m, c, s):
        B.box(m, (T @ Vector(c)), s, rot=(0, 0, yaw))

    t = 0.07
    bx("wood", (-w / 2 + t / 2, d / 2, h / 2), (t, d, h))
    bx("wood", (w / 2 - t / 2, d / 2, h / 2), (t, d, h))
    bx("back", (0, d - 0.02, h / 2), (w, 0.04, h))
    bx("wood_dk", (0, d / 2, h + 0.06), (w + 0.12, d + 0.1, 0.12))  # cornice
    bx("wood_dk", (0, d / 2, 0.06), (w, d, 0.12))  # plinth
    n = int((h - 0.2) / shelf_gap)
    for i in range(n):
        z = 0.12 + i * shelf_gap
        bx("wood", (0, d / 2, z + 0.02), (w - 2 * t, d, 0.04))
        if i in drawers_rows:
            # card-catalogue drawers with glowing labels
            k = 4
            dw = (w - 2 * t) / k
            for j in range(k):
                x = -w / 2 + t + dw * (j + 0.5)
                bx("wood_dk", (x, 0.02, z + shelf_gap / 2 + 0.02), (dw - 0.03, 0.05, shelf_gap - 0.08))
                bx("glow_soft" if rng.random() < 0.55 else "cream", (x, -0.01, z + shelf_gap / 2 + 0.07),
                   (dw * 0.45, 0.01, 0.05))
                bx("brass", (x, -0.02, z + shelf_gap / 2 - 0.04), (0.06, 0.03, 0.025))
            continue
        # books
        x = -w / 2 + t + 0.01
        while x < w / 2 - t - 0.06:
            bw = rng.uniform(0.035, 0.085)
            bh = rng.uniform(0.24, shelf_gap - 0.09)
            bd = rng.uniform(0.24, 0.34)
            if rng.random() < 0.06:  # gap
                x += bw * 1.5
                continue
            col = rng.choice(BOOKS)
            if rng.random() < glow_rate:
                col = "glow_soft"
            lean = 0.0
            if rng.random() < 0.07:
                lean = rng.uniform(0.15, 0.3)
            c = T @ Vector((x + bw / 2, d - 0.04 - bd / 2, z + 0.04 + bh / 2))
            B.box(col, c, (bw, bd, bh), rot=(0, lean, yaw))
            if rng.random() < 0.35:  # spine band
                cb = T @ Vector((x + bw / 2, d - 0.04 - bd - 0.003, z + 0.04 + bh * 0.72))
                B.box("brass" if col != "mustard" else "wood_dk", cb, (bw * 1.02, 0.006, 0.02), rot=(0, lean, yaw))
            x += bw + 0.004 + (bh * math.sin(lean) if lean else 0)


def shard(B, loc, s=1.0, rot=0.0, ring=True):
    M = M_at(loc, (0, 0, rot), s)
    B.prim("glow", "octa", M, r=0.09, h=0.13)
    if ring:
        B.torus("brass", M @ M_at((0, 0, 0), (R(12), 0, 0)), 0.13, 0.012, seg=8)


def hanging_lamp(B, loc, drop=1.2):
    x, y, z = loc
    B.box("wood_dk", (x, y, z + drop / 2), (0.015, 0.015, drop))
    B.prim("mustard", "cyl", M_at((x, y, z + 0.1)), r1=0.32, r2=0.06, d=0.24, seg=8)
    B.prim("lamp", "ico", M_at((x, y, z - 0.02)), r=0.09)
    B.box("brass", (x, y, z + 0.24), (0.06, 0.06, 0.06))


def lamp_light(loc, power=180, color="#FFC77A", size=0.25):
    ld = bpy.data.lights.new("lamp", "POINT")
    ld.energy, ld.shadow_soft_size = power, size
    ld.color = hexc(color)[:3]
    o = bpy.data.objects.new("lamp", ld)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)
    return o


def area_light(loc, rot, power, color, size=4):
    ld = bpy.data.lights.new("area", "AREA")
    ld.energy, ld.size = power, size
    ld.color = hexc(color)[:3]
    o = bpy.data.objects.new("area", ld)
    o.location, o.rotation_euler = loc, rot
    bpy.context.scene.collection.objects.link(o)
    return o


def floor_tiles(B, x0, x1, y0, y1, tile=1.0, inset=0.03):
    B.box("floor", ((x0 + x1) / 2, (y0 + y1) / 2, -0.06), (x1 - x0, y1 - y0, 0.1))
    i = 0
    y = y0
    while y < y1:
        x = x0
        while x < x1:
            m = "floor_gloss" if (int(x / tile) + int(y / tile)) % 2 else "floor2"
            B.box(m, (x + tile / 2, y + tile / 2, 0.0), (tile - inset, tile - inset, 0.02))
            x += tile
        y += tile
        i += 1


def sigil(B, loc, s=1.0, m="glow_soft"):
    """Archive diamond sigil inlaid in the floor."""
    x, y, z = loc
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        c = Vector((math.cos(a), math.sin(a), 0)) * (0.7 * s) * math.sqrt(0.5)
        B.box(m, (x + c.x, y + c.y, z), (1.0 * s, 0.035 * s, 0.012), rot=(0, 0, a + math.pi / 2))
    B.torus("brass", M_at((x, y, z)), 1.05 * s, 0.03 * s, seg=16)


def volume_fog(center, size, density=0.02, color="#5A4A86"):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    o = bpy.context.active_object
    o.scale = size
    o.name = "fog"
    m = bpy.data.materials.new("fog")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Density"].default_value = density
    v.inputs["Color"].default_value = hexc(color)
    v.inputs["Anisotropy"].default_value = 0.3
    nt.links.new(v.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o


# ---------------------------------------------------------------- scenes
def railing(B, p0, p1, z, posts=8):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    ang = math.atan2(d.y, d.x)
    mid = (p0 + p1) / 2
    B.box("brass", (mid.x, mid.y, z + 1.0), (d.length, 0.05, 0.05), rot=(0, 0, ang))
    B.box("brass", (mid.x, mid.y, z + 0.5), (d.length, 0.03, 0.03), rot=(0, 0, ang))
    for i in range(posts + 1):
        p = p0 + d * (i / posts)
        B.box("brass", (p.x, p.y, z + 0.5), (0.04, 0.04, 1.0))
    B.box("wood_dk", (mid.x, mid.y, z - 0.08), (d.length, 0.7, 0.16), rot=(0, 0, ang))


def ladder(B, x, y, yaw, h=4.6):
    T = M_at((x, y, 0), (R(-12), 0, yaw))
    for sx in (-0.22, 0.22):
        B.box("brass", T @ Vector((sx, 0, h / 2)), (0.04, 0.04, h), rot=(R(-12), 0, yaw))
    for i in range(1, int(h / 0.32)):
        B.box("brass", T @ Vector((0, 0, i * 0.32)), (0.44, 0.03, 0.03), rot=(R(-12), 0, yaw))


def build_stacks():
    """A long central aisle of towering stacks, two tiers, leading to the glowing vault door."""
    B = Batch("stacks")
    floor_tiles(B, -4, 4, -8, 40, tile=1.0)
    sigil(B, (0, 0.2, 0.02), 1.0)
    # aisle runner
    B.box("teal_dk", (0, 16, 0.015), (1.4, 48, 0.01))
    for y in range(-6, 36, 2):
        B.box("glow_soft", (0.74, y, 0.02), (0.03, 0.9, 0.01))
        B.box("glow_soft", (-0.74, y, 0.02), (0.03, 0.9, 0.01))
    for side in (-1, 1):
        x = side * 2.15
        y = -6.0
        k = 0
        while y < 34:
            yaw = -side * math.pi / 2
            dr = (k % 3 == 1) and (2, 6) or ()
            bookcase(B, (x, y, 0), yaw, w=1.25, h=4.8, drawers_rows=dr)
            bookcase(B, (x + side * 0.45, y, 5.4), yaw, w=1.25, h=4.2, glow_rate=0.12)
            y += 1.32
            k += 1
        # upper balcony
        railing(B, (x - side * 0.25, -6, 0), (x - side * 0.25, 34, 0), 5.25, posts=40)
        # pillars
        for yy in range(-5, 34, 8):
            B.box("stone2", (side * 1.85, yy - 0.7, 5.0), (0.36, 0.36, 10.0))
            B.box("brass", (side * 1.85, yy - 0.7, 0.25), (0.46, 0.46, 0.5))
    ladder(B, -1.75, 9.7, -math.pi / 2)
    # vault door at the end
    door = M_at((0, 34.5, 3.4), (R(90), 0, 0))
    B.prim("stone2", "cyl", door, r1=3.6, d=0.4, seg=8)
    B.prim("glow", "cyl", door @ M_at((0, 0, 0.25)), r1=2.6, d=0.12, seg=8)
    B.torus("brass", door @ M_at((0, 0, 0.35)), 2.85, 0.16, seg=8)
    B.torus("brass", door @ M_at((0, 0, 0.35)), 1.3, 0.1, seg=8)
    B.prim("brass", "cyl", door @ M_at((0, 0, 0.4)), r1=0.5, d=0.25, seg=8)
    for k in range(8):
        a = k * math.pi / 4
        B.box("brass", door @ Vector((math.cos(a) * 2.0, math.sin(a) * 2.0, 0.38)), (1.3, 0.1, 0.1),
              rot=(R(90), a, 0))
    B.box("stone", (0, 35, 6), (8, 0.5, 12))
    # ceiling arches
    for yy in range(-4, 36, 4):
        for side in (-1, 1):
            B.box("wood_dk", (side * 1.2, yy, 10.6), (2.6, 0.25, 0.25), rot=(0, side * R(-28), 0))
    for y in (3, 7.5, 12, 17, 22, 27):
        hanging_lamp(B, (0, y, 3.9), drop=6)
        lamp_light((0, y, 3.75), 140)
    # floating shards
    for p, s in (((0.9, 2.2, 2.6), 0.8), ((-1.0, 5.0, 3.3), 0.7), ((0.6, 9, 3.8), 0.6), ((-0.4, 14, 2.9), 0.6),
                 ((1.1, 19, 4.2), 0.5), ((-1.3, 1.0, 4.4), 0.9), ((1.4, -0.6, 3.6), 0.7)):
        shard(B, p, s, rng.uniform(0, 3))
    B.emit()
    lamp_light((0, 31, 3.4), 2500, "#4FE3D6", 2.0)
    area_light((0, -6, 9), (R(20), 0, 0), 600, "#A7B4FF", 8)
    volume_fog((0, 14, 6), (9, 50, 13), 0.018)
    world("#120D1C")


def build_reading():
    """The rotunda reading room: a ring of two-tier stacks around a round desk and the holo table."""
    B = Batch("reading")
    floor_tiles(B, -9, 9, -9, 9, tile=1.0)
    sigil(B, (0, 0.6, 0.02), 1.6)
    Rr = 6.0
    n = 22
    for i in range(n):
        a = 2 * math.pi * i / n
        if -0.6 < math.sin(a) < -0.2 and abs(math.cos(a)) < 0.6:
            pass
        p = Vector((math.cos(a) * Rr, math.sin(a) * Rr, 0))
        yaw = a - math.pi / 2  # front faces centre
        dr = (3,) if i % 4 == 0 else ()
        bookcase(B, p, yaw, w=1.62, h=4.8, drawers_rows=dr, glow_rate=0.06)
        p2 = Vector((math.cos(a) * (Rr + 0.6), math.sin(a) * (Rr + 0.6), 5.4))
        bookcase(B, p2, yaw, w=1.78, h=4.2, glow_rate=0.12)
    # balcony ring
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        p0 = Vector((math.cos(a0), math.sin(a0), 0)) * (Rr - 0.35)
        p1 = Vector((math.cos(a1), math.sin(a1), 0)) * (Rr - 0.35)
        railing(B, p0, p1, 5.25, posts=2)
    for i in range(0, n, 2):
        a = 2 * math.pi * i / n + math.pi / n
        p = Vector((math.cos(a), math.sin(a), 0)) * (Rr - 0.25)
        B.box("stone2", (p.x, p.y, 6), (0.34, 0.34, 12), rot=(0, 0, a))
    # dome ribs + oculus
    for i in range(12):
        a = 2 * math.pi * i / 12
        for k in range(6):
            t0, t1 = k / 6, (k + 1) / 6
            r0, r1 = Rr * math.cos(t0 * math.pi / 2), Rr * math.cos(t1 * math.pi / 2)
            z0, z1 = 10 + 4 * math.sin(t0 * math.pi / 2), 10 + 4 * math.sin(t1 * math.pi / 2)
            mid = Vector((math.cos(a) * (r0 + r1) / 2, math.sin(a) * (r0 + r1) / 2, (z0 + z1) / 2))
            L = math.hypot(r1 - r0, z1 - z0)
            tilt = math.atan2(z1 - z0, r1 - r0)
            B.box("wood_dk", mid, (L, 0.22, 0.22), rot=(0, -tilt, a))
    B.torus("brass", M_at((0, 0, 13.6)), 1.4, 0.15, seg=12)
    # round desk (behind-right of VELA) + holo table
    desk = Vector((1.55, 1.3, 0))
    B.prim("wood", "cyl", M_at(desk + Vector((0, 0, 0.38))), r1=0.9, d=0.76, seg=8)
    B.prim("wood_dk", "cyl", M_at(desk + Vector((0, 0, 0.8))), r1=1.05, d=0.08, seg=8)
    B.torus("brass", M_at(desk + Vector((0, 0, 0.84))), 1.05, 0.025, seg=8)
    B.prim("glow", "cyl", M_at(desk + Vector((0, 0, 0.86))), r1=0.42, d=0.02, seg=8)
    # hologram: stacked rings + floating page panels
    for k, z in enumerate((1.15, 1.45, 1.8)):
        B.torus("glow_soft", M_at(desk + Vector((0, 0, z)), (0, 0, k * 0.4)), 0.38 - k * 0.07, 0.012, seg=8)
    for k in range(5):
        a = k * 2 * math.pi / 5
        c = desk + Vector((math.cos(a) * 0.55, math.sin(a) * 0.55, 1.35 + 0.12 * (k % 2)))
        B.box("glow_soft", c, (0.34, 0.01, 0.24), rot=(0, 0, a + math.pi / 2))
    # books & papers on desk
    for k in range(6):
        a = rng.uniform(0, 6.28)
        c = desk + Vector((math.cos(a) * 0.75, math.sin(a) * 0.75, 0.88))
        B.box(rng.choice(BOOKS), c, (0.22, 0.3, 0.05 + 0.04 * (k % 2)), rot=(0, 0, a))
    # globe on a stand, left
    g = Vector((-3.3, 2.4, 0))
    B.prim("brass", "cyl", M_at(g + Vector((0, 0, 0.5))), r1=0.04, d=1.0, seg=6)
    B.prim("brass", "cyl", M_at(g + Vector((0, 0, 0.03))), r1=0.35, r2=0.25, d=0.06, seg=8)
    B.prim("teal", "ico", M_at(g + Vector((0, 0, 1.3))), r=0.34)
    B.torus("brass", M_at(g + Vector((0, 0, 1.3)), (R(70), R(20), 0)), 0.42, 0.02, seg=12)
    # armchair-ish reading bench, stacks of books on floor
    for k, (x, y) in enumerate(((-1.2, 3.4), (2.9, -0.4), (-2.7, 0.2))):
        z = 0
        for j in range(rng.randint(3, 6)):
            hh = rng.uniform(0.05, 0.09)
            B.box(rng.choice(BOOKS), (x, y, z + hh / 2), (0.3, 0.22, hh), rot=(0, 0, rng.uniform(-0.3, 0.3)))
            z += hh
    for p, s in (((-0.95, 0.6, 2.3), 0.7), ((-2.0, 3.0, 3.4), 0.8), ((2.6, 3.2, 3.0), 0.7), ((0.4, 4.2, 4.0), 0.6),
                 ((-3.0, -1.0, 4.4), 0.8), ((3.3, 0.6, 4.6), 0.6)):
        shard(B, p, s, rng.uniform(0, 3))
    for a in range(0, 360, 60):
        p = (math.cos(R(a)) * 3.6, math.sin(R(a)) * 3.6, 4.6)
        hanging_lamp(B, p, drop=9)
        lamp_light(p, 160)
    B.emit()
    lamp_light(tuple(desk + Vector((0, 0, 1.4))), 220, "#4FE3D6", 0.4)
    area_light((0, 0, 13.5), (0, 0, 0), 900, "#9FB0FF", 2.5)
    area_light((0, -7, 6), (R(70), 0, 0), 400, "#FFD6A0", 6)
    volume_fog((0, 0, 7), (20, 20, 15), 0.012)
    world("#120D1C")


def _clear_of_vela(p):
    """Keep VELA's head/torso and the camera line in front of her readable."""
    x, y, z = p
    if abs(x) < 1.05 and -4.0 < y < 1.4 and 0.6 < z < 2.6:
        return False
    if math.hypot(x, y - 0.3) < 0.95 and z < 2.9:
        return False
    return True


def floating_book(B, c, s, rot, open_=False):
    col = rng.choice(["teal", "plum", "rust", "leather", "teal_dk", "mustard"])
    M = M_at(c, rot, s)
    if open_:
        for side in (-1, 1):
            T = M @ M_at((side * 0.11, 0, 0), (0, side * R(18), 0))
            B.box(col, T @ Vector((0, 0, 0)), (0.22 * s, 0.3 * s, 0.012 * s), rot=(rot[0], rot[1] + side * R(18), rot[2]))
            B.box("cream", T @ Vector((0, 0, 0.012 * s)), (0.2 * s, 0.28 * s, 0.016 * s), rot=(rot[0], rot[1] + side * R(18), rot[2]))
    else:
        B.box(col, c, (0.2 * s, 0.28 * s, 0.06 * s), rot=rot)
        B.box("cream", M @ Vector((0.012, 0, 0)), (0.185 * s, 0.27 * s, 0.045 * s), rot=rot)


def vault_extras(B):
    r2 = random.Random(42)
    placed = 0
    # many more Index shards, big and small, spiralling up the light-well and around the room
    while placed < 90:
        a = r2.uniform(0, 2 * math.pi)
        r = r2.uniform(0.4, 4.6)
        p = (math.cos(a) * r, 1.8 + math.sin(a) * r * 0.75, r2.uniform(0.5, 11))
        if not _clear_of_vela(p):
            continue
        shard(B, p, r2.uniform(0.25, 1.0), r2.uniform(0, 3), ring=r2.random() < 0.5)
        placed += 1
    # a few large foreground shards at the edges for depth
    for p, sc in (((-2.3, -1.6, 2.9), 1.6), ((2.5, -1.4, 1.2), 1.3), ((-2.0, -1.2, 0.7), 1.1),
                  ((2.2, -1.9, 3.3), 1.2), ((-1.6, -0.6, 3.9), 1.0)):
        shard(B, p, sc, r2.uniform(0, 3), ring=True)
    # index cards: a lot more, some glowing
    placed = 0
    while placed < 120:
        a = r2.uniform(0, 2 * math.pi)
        r = r2.uniform(0.6, 4.8)
        c = (math.cos(a) * r, 1.6 + math.sin(a) * r * 0.7, r2.uniform(0.4, 10))
        if not _clear_of_vela(c):
            continue
        B.box(r2.choice(["cream", "cream", "cream", "glow_soft"]), c, (0.2, 0.004, 0.13),
              rot=(r2.uniform(-0.9, 0.9), r2.uniform(-0.9, 0.9), r2.uniform(0, 3)))
        placed += 1
    # floating books, some open
    placed = 0
    while placed < 22:
        a = r2.uniform(0, 2 * math.pi)
        r = r2.uniform(1.2, 4.2)
        c = (math.cos(a) * r, 1.8 + math.sin(a) * r * 0.7, r2.uniform(0.8, 8))
        if not _clear_of_vela(c):
            continue
        floating_book(B, c, r2.uniform(0.9, 1.4), (r2.uniform(-0.7, 0.7), r2.uniform(-0.7, 0.7), r2.uniform(0, 3)),
                      open_=r2.random() < 0.45)
        placed += 1
    # glowing motes / dust
    for k in range(260):
        p = (r2.uniform(-4.5, 4.5), r2.uniform(-2.0, 5.0), r2.uniform(0.2, 11))
        if not _clear_of_vela(p):
            continue
        B.box(r2.choice(["glow", "glow", "lamp"]), p, (0.018, 0.018, 0.018), rot=(r2.uniform(0, 3),) * 3)
    # orbiting brass rings around the light-well
    for k, (z, rr) in enumerate(((3.2, 2.4), (5.6, 2.0), (8.2, 1.6))):
        B.torus("brass", M_at((0, 3.6, z), (R(8 - 5 * k), R(6 * k), 0)), rr, 0.025, seg=16)
        B.torus("glow_soft", M_at((0, 3.6, z + 0.05), (R(8 - 5 * k), R(6 * k), 0)), rr * 0.97, 0.008, seg=16)


def build_vault():
    """The Index Vault: a curved wall of card-catalogue drawers, shards drifting up a light-well."""
    B = Batch("vault")
    floor_tiles(B, -10, 10, -9, 12, tile=1.0)
    sigil(B, (0, 0.4, 0.02), 1.3)
    # steps + plinth platform VELA stands on
    for k, (r, h) in enumerate(((2.3, 0.12), (1.9, 0.24))):
        B.prim("stone2", "cyl", M_at((0, 0.3, h / 2)), r1=r, d=h, seg=8)
        B.torus("brass", M_at((0, 0.3, h)), r, 0.03, seg=8)
    sigil(B, (0, 0.3, 0.255), 1.2, m="glow")
    # curved drawer wall, 3 tiers
    Rr = 5.2
    for tier, (z, rr, h) in enumerate(((0, Rr, 3.4), (3.8, Rr + 0.5, 3.4), (7.6, Rr + 1.0, 3.4))):
        for i in range(-9, 10):
            a = math.pi / 2 + i * 0.16
            p = Vector((math.cos(a) * rr, math.sin(a) * rr - 0.0, z)) + Vector((0, 0.6, 0))
            yaw = a - math.pi / 2
            bookcase(B, p, yaw, w=0.84, h=h, shelf_gap=0.42, drawers_rows=tuple(range(9)), glow_rate=0)
        if tier:
            pts = [Vector((math.cos(math.pi / 2 + i * 0.16) * (rr - 0.35), math.sin(math.pi / 2 + i * 0.16) * (rr - 0.35) + 0.6, 0)) for i in range(-9, 10)]
            for p0, p1 in zip(pts, pts[1:]):
                railing(B, p0, p1, z - 0.15, posts=1)
    # pillars
    for i in (-9, -4, 4, 9):
        a = math.pi / 2 + i * 0.16 - 0.08
        p = Vector((math.cos(a) * (Rr - 0.2), math.sin(a) * (Rr - 0.2) + 0.6, 0))
        B.box("stone2", (p.x, p.y, 6), (0.4, 0.4, 12), rot=(0, 0, a))
    # light well beam column behind
    B.prim("glow", "cyl", M_at((0, 4.2, 0.03)), r1=0.9, d=0.04, seg=8)
    # swarm of shards rising
    for k in range(38):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.6, 4.0)
        p = (math.cos(a) * r, 2.2 + math.sin(a) * r * 0.7, rng.uniform(1.6, 9.5))
        if abs(p[0]) < 0.9 and p[1] < 1.2 and p[2] < 2.4:
            continue
        shard(B, p, rng.uniform(0.35, 0.8), rng.uniform(0, 3), ring=rng.random() < 0.6)
    # floating index cards
    for k in range(26):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(1.0, 4.0)
        c = (math.cos(a) * r, 2.0 + math.sin(a) * r * 0.6, rng.uniform(1.2, 8))
        B.box(rng.choice(["cream", "cream", "glow_soft"]), c, (0.2, 0.004, 0.13),
              rot=(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, 3)))
    if os.environ.get("VAULT_DENSE"):
        vault_extras(B)
    for x in (-3.2, 3.2):
        hanging_lamp(B, (x, 1.6, 5.2), drop=8)
        lamp_light((x, 1.6, 5.1), 200)
    B.emit()
    lamp_light((0, 4.2, 1.0), 900, "#4FE3D6", 1.0)
    area_light((0, 4.2, 14), (0, 0, 0), 1400, "#7FEFE6", 1.8)
    area_light((0, -7, 5), (R(70), 0, 0), 300, "#FFD6A0", 6)
    volume_fog((0, 2, 7), (22, 22, 15), 0.02, "#4A5E86")
    world("#0E0F1E")


def world(color):
    w = bpy.context.scene.world
    w.node_tree.nodes["Background"].inputs[0].default_value = hexc(color)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0


# ---------------------------------------------------------------- shots
# per set: VELA pose, and camera per format (loc, look-at, lens)
SHOTS = {
    "stacks": dict(
        pose=("welcome", "smile", 8, (0, 0, 0)),
        yt=((0.0, -3.6, 1.3), (0.0, 4, 1.45), 30, 0.17, 0.035),
        tt=((0.0, -2.9, 1.05), (0.0, 4, 1.75), 26, 0.0, 0.0),
        pf=((0.0, -1.35, 1.52), (0.0, 4, 1.56), 48, 0.0, 0.0),
    ),
    "reading": dict(
        pose=("reveal_index", "delight", -28, (0, 0, 0)),
        yt=((0.0, -3.4, 1.35), (0.0, 3, 1.5), 30, -0.12, 0.03),
        tt=((0.45, -3.1, 1.1), (0.45, 3, 1.8), 26, 0.0, 0.0),
        pf=((0.05, -1.45, 1.5), (0.12, 3, 1.42), 44, 0.0, 0.0),
    ),
    "vault": dict(
        pose=("behold", "delight", 0, (0, 0.3, 0.24)),
        yt=((0.0, -3.7, 1.0), (0.0, 4, 1.75), 28, 0.17, 0.035),
        tt=((0.0, -2.9, 0.95), (0.0, 4, 2.15), 24, 0.0, 0.0),
    ),
}


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(BLEND))
    s = bpy.context.scene
    arm = bpy.data.objects["VELA_Rig"]
    arm.pose.bones["root"]["outfit"] = 0
    if arm.animation_data:
        arm.animation_data.action = None
    build_mats()
    shot = SHOTS[SET]
    g, e, yaw, pos = shot["pose"]
    pose_vela(arm, g, e, yaw, pos)
    {"stacks": build_stacks, "reading": build_reading, "vault": build_vault}[SET]()
    # character lights: keep the key/rim, soften
    bpy.data.objects["Key"].data.energy = 2.2
    bpy.data.objects["Rim"].data.energy = 2.6
    bpy.data.objects["Fill"].data.energy = 0.35
    # camera
    c = s.camera
    c.data.type = "PERSP"
    loc, tgt, lens, sx, sy = shot[FMT]
    c.data.shift_x, c.data.shift_y = sx, sy
    # character key: soft warm area light from camera-left, aimed at VELA's chest
    vp = Vector(shot["pose"][3]) + Vector((0, 0, 1.3))
    kl = area_light((loc[0] - 1.6, loc[1] + 1.0, loc[2] + 1.6), (0, 0, 0), 220, "#FFE2B8", 1.5)
    kl.rotation_euler = (vp - kl.location).to_track_quat("-Z", "Y").to_euler()
    fl = area_light((loc[0] + 1.8, loc[1] + 1.2, loc[2] + 0.4), (0, 0, 0), 60, "#9FD8FF", 2.0)
    fl.rotation_euler = (vp - fl.location).to_track_quat("-Z", "Y").to_euler()
    c.location = Vector(loc)
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lens
    c.data.clip_end = 200
    W, H = {"yt": (2560, 1440), "tt": (1080, 1920), "pf": (1080, 1080)}[FMT]
    s.render.resolution_x, s.render.resolution_y = int(W * SCALE), int(H * SCALE)
    s.render.resolution_percentage = 100
    s.render.film_transparent = False
    s.render.line_thickness = SCALE * {"yt": 2.6, "tt": 2.0, "pf": 2.4}[FMT]
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 4
    s.cycles.volume_bounces = 0
    s.cycles.volume_step_rate = 4.0
    s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    s.render.image_settings.file_format = "PNG"
    s.render.filepath = os.path.join(OUT, f"plate_{SET}_{FMT}.png")
    import time; t=time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDER_SECONDS", round(time.time()-t), flush=True)
    print("RENDERED", s.render.filepath, flush=True)


main()
