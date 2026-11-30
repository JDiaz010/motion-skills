"""
Cinematic polish pass (episode-level only; never touches the approved character asset).

  detail_moons()          maria + crater facets on every moon; sky moons share one sun direction
  flatten_play_area()     terrain under VELA's paths sits exactly at ground level (no floating feet)
  midground(seed)         low-poly boulders, basalt shards and a nearer ridge ring for layered depth
  ground_vela(arm, n)     snap the character to whatever surface is under her boots (bluff, sand, dais)
  add_rim(arm, cam)       cool rim light behind her relative to the camera (separates her from the night)
"""
import bpy, bmesh, math, random
from mathutils import Vector, noise

import build_poc as POC

lin, link, mesh_obj, mat_basic = POC.lin, POC.link, POC.mesh_obj, POC.mat_basic

MOON_TONES = {   # base, maria (dark lowlands), crater rim (light), crater floor (dark)
    "I": ("#efe6cf", "#bcb197", "#fbf6e8", "#d3c8ae"),
    "II": ("#a9bfdc", "#8196b4", "#cfdcf1", "#94aac8"),
}
SUN_DIR = Vector((-0.62, -0.28, 0.73)).normalized()    # one sun for every moon in the sky


def _tone(n, which):
    base, maria, rim, floor = MOON_TONES[which]
    m = noise.noise(n * 1.6 + Vector((3.1, 0.4, 7.7))) + 0.45 * noise.noise(n * 3.3)
    if m > 0.28:
        return maria
    c = noise.cell(n * 5.5)
    if c > 0.78:
        return floor
    if c > 0.66:
        return rim
    return base


def detail_moons():
    mats = {}

    def mat(color, emit):
        key = (color, round(emit, 2))
        if key not in mats:
            m = mat_basic(f"moon_{color[1:]}_{key[1]}", color, 0.95, emit, color)
            mats[key] = m
        return mats[key]
    for o in list(bpy.data.objects):
        nm = o.name
        if nm in ("SkyMoon_I", "SkyMoon_II", "SIM_Moon_I", "SIM_Moon_II", "ECL_MoonII"):
            which = "II" if nm.endswith("II") else "I"
            sky = nm.startswith("Sky")
            me = o.data
            me.materials.clear()
            slots = {}
            for p in me.polygons:
                nrm = p.normal.normalized()
                col = _tone(nrm, which) if nm != "ECL_MoonII" else "#2a3550"
                if sky:
                    # baked phase shading from the shared sun: same terminator side on both moons
                    lvl = max(0.0, (o.matrix_world.to_3x3() @ nrm).normalized().dot(SUN_DIR))
                    emit = round(0.32 + 0.95 * min(1.0, lvl * 1.25), 1)
                else:
                    emit = 0.0
                m = mat(col, emit)
                if m.name not in slots:
                    me.materials.append(m)
                    slots[m.name] = len(me.materials) - 1
                p.material_index = slots[m.name]


def flatten_play_area(box=(-6.0, 7.0, -15.0, 4.0), blend=3.0):
    g = bpy.data.objects.get("POC_Ground")
    if not g:
        return
    x0, x1, y0, y1 = box
    for v in g.data.vertices:
        p = g.matrix_world @ v.co
        dx = max(x0 - p.x, 0.0, p.x - x1)
        dy = max(y0 - p.y, 0.0, p.y - y1)
        w = max(0.0, 1.0 - math.hypot(dx, dy) / blend)
        v.co.z = v.co.z * (1 - w)


def midground(seed=4, keep_clear=(-6.5, 7.5, -16.0, 5.0)):
    rnd = random.Random(seed)
    dark = mat_basic(f"poc_mid_dk_{seed}", "#141d31", 1.0)
    mid = mat_basic(f"poc_mid_{seed}", "#1b263d", 1.0)
    x0, x1, y0, y1 = keep_clear
    for i in range(60):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(11, 48)
        x, y = 0.5 + math.cos(a) * d, -6 + math.sin(a) * d
        if x0 < x < x1 and y0 < y < y1:
            continue
        bm = bmesh.new()
        shard = rnd.random() < 0.35
        if shard:     # basalt column / standing shard: 5-6 sided prism, slanted top
            seg = rnd.choice((5, 6))
            r, h = rnd.uniform(0.35, 0.9), rnd.uniform(2.0, 6.5)
            bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r * 0.8, depth=h)
            for v in bm.verts:
                if v.co.z > 0:
                    v.co.z += v.co.x * rnd.uniform(-0.5, 0.5)
            bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, h / 2 - 0.2))
        else:
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
            s = rnd.uniform(0.5, 2.2)
            for v in bm.verts:
                v.co = Vector((v.co.x * s * rnd.uniform(0.8, 1.4), v.co.y * s * rnd.uniform(0.8, 1.4),
                               v.co.z * s * rnd.uniform(0.35, 0.7)))
            bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, -0.1))
        mesh_obj(f"POC_Mid_{seed}_{i}", bm, [dark if rnd.random() < 0.6 else mid])
    # a nearer, lower ridge ring between the boulders and the far mountains
    mat = mat_basic(f"poc_ridge_near_{seed}", "#111a2e", 1.0)
    bm = bmesh.new()
    n = 64
    base = [bm.verts.new((78 * math.cos(2 * math.pi * i / n), 78 * math.sin(2 * math.pi * i / n) - 6, -1))
            for i in range(n)]
    top = [bm.verts.new((rr * math.cos(2 * math.pi * i / n), rr * math.sin(2 * math.pi * i / n) - 6, rnd.uniform(2.5, 8.5)))
           for i, rr in enumerate([78 + rnd.uniform(-5, 5) for _ in range(n)])]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((base[i], base[j], top[j], top[i]))
    mesh_obj(f"POC_RidgeNear_{seed}", bm, [mat])


def ground_vela(arm, n, extra_skip=("TURT_", "INDEX", "TIDE_", "SIM_", "Sky", "MET_", "SEA_")):
    """Measure the boot-to-surface gap over the shot and move the armature so she stands on it."""
    scn = bpy.context.scene
    boots = bpy.data.objects["ARC_Boots"]
    skip = {o.name for o in bpy.data.objects if o.parent == arm or o.name.startswith(extra_skip)}
    gaps = []
    for f in range(0, n, max(1, n // 10)):
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = boots.evaluated_get(dg)
        me = ev.to_mesh()
        mw = boots.matrix_world
        low = sorted((mw @ v.co for v in me.vertices), key=lambda p: p.z)[:2]
        ev.to_mesh_clear()
        for p in low:
            o = Vector((p.x, p.y, p.z + 0.8))
            for _ in range(8):
                hit, loc, nrm, i, ob, m = scn.ray_cast(dg, o, Vector((0, 0, -1)), distance=4.0)
                if not hit or ob is None or ob.name not in skip:
                    break
                o = loc + Vector((0, 0, -0.002))
            if hit:
                gaps.append(p.z - loc.z)
    if gaps:
        gaps.sort()
        arm.location.z -= gaps[len(gaps) // 2]
        bpy.context.view_layer.update()
    return gaps


def add_rim(arm, cam, energy=70.0, color="#a9c2ee"):
    """Cool rim from behind her (relative to the camera), tracking her head."""
    scn = bpy.context.scene
    n = scn.frame_end + 1 if scn.frame_end > 0 else 60
    scn.frame_set(n // 2)
    h = arm.matrix_world @ arm.pose.bones["head"].head
    d = (h - cam.matrix_world.translation).length
    L = bpy.data.lights.new("Rim_Back", "SPOT")
    L.energy, L.color, L.spot_size, L.spot_blend, L.shadow_soft_size = energy, lin(color), math.radians(22), 0.8, 0.4
    o = bpy.data.objects.new("Rim_Back", L)
    link(o, "POC_Lights")
    o.parent = cam
    o.location = (0.9, 1.4, -(d + 1.8))
    c = o.constraints.new("TRACK_TO")
    c.target, c.subtarget, c.track_axis, c.up_axis = arm, "head", "TRACK_NEGATIVE_Z", "UP_Y"
    return o
