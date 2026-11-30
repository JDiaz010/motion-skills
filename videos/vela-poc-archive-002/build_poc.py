"""
VELA × Archive 002 — cinematic proof-of-concept (Blender side).

Opens the reusable character asset (read-only), builds the night environment, the planetary
simulation (Earth + two moons), the Index-projected tide visualization, VELA's performance from the
real narration, and a cinematic camera. Writes poc_scene.blend, beauty frames, mist (depth) frames
and labels.json (screen positions for the motion-graphics layer).

    python build_poc.py build            -> poc_scene.blend + labels.json
    python build_poc.py render beauty    -> frames/beauty/f_####.png
    python build_poc.py render mist      -> frames/mist/f_####.png
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
VELA = os.path.normpath(os.path.join(HERE, "..", "..", "characters", "vela"))
sys.path.insert(0, VELA)
import vela_rig as VR  # noqa: E402
import vela_motion as VM  # noqa: E402
import vela_index as IDX  # noqa: E402
import vela_perform as PF  # noqa: E402
import vela_actions as VA  # noqa: E402
import build_archivist as BA  # noqa: E402

R = math.radians
FPS = 24
END = 352                       # 14.67 s
RES = (540, 960)
AUDIO = os.path.join(HERE, "assets", "narration_poc.wav")
WORDS = json.load(open(os.path.join(HERE, "assets", "words_poc.json")))
SCENE_BLEND = os.path.join(HERE, "poc_scene.blend")
SIM = Vector((2.35, -8.35, 1.95))        # planetary simulation centre
EARTH_R, M1_R, M2_R, M1_ORB, M2_ORB = 0.62, 0.17, 0.115, 1.55, 1.08
TURN_F0, TURN_F1, TURN_YAW = 168, 190, 62
C = dict(night0="#04070f", night1="#0a1428", night2="#13274a", horizon="#24406b", rock="#1a2438",
         moon1="#efe6cf", moon2="#a9bfdc", gold="#e3a947", cream="#f3e7cc", ocean="#1c4374")


def lin(h):
    return BA.hexcol(h)


def mat_basic(name, color, rough=0.9, emit=0.0, ecolor=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color) + (1,)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = lin(ecolor or color) + (1,)
        b.inputs["Emission Strength"].default_value = emit
    return m


def link(o, coll="POC_Env"):
    c = bpy.data.collections.get(coll) or bpy.data.collections.new(coll)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    c.objects.link(o)
    return o


def mesh_obj(name, bm, mats, coll="POC_Env", smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    for m in mats:
        me.materials.append(m)
    return link(o, coll)


def noise3(seed):
    rnd = random.Random(seed)
    g = [Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) for _ in range(256)]
    perm = list(range(256))
    rnd.shuffle(perm)
    def n(x, y, z):
        from mathutils import noise
        return noise.noise(Vector((x + seed * 13.1, y - seed * 7.7, z + seed * 3.3)))
    return n


# ---------------------------------------------------------------- environment --
def build_world():
    w = bpy.data.worlds.new("POC_Night")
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
    cr.elements[0].position, cr.elements[0].color = 0.0, lin(C["horizon"]) + (1,)
    cr.elements[1].position, cr.elements[1].color = 0.55, lin(C["night0"]) + (1,)
    e = cr.elements.new(0.18)
    e.color = lin(C["night2"]) + (1,)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.05, 0.9
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    # stars: voronoi points on the view direction, camera rays only
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 260
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    st = nt.nodes.new("ShaderNodeMapRange")
    st.inputs["From Min"].default_value, st.inputs["From Max"].default_value = 0.045, 0.0
    st.inputs["To Min"].default_value, st.inputs["To Max"].default_value = 0.0, 1.0
    nt.links.new(vor.outputs["Distance"], st.inputs["Value"])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.0
    nt.links.new(st.outputs["Result"], pw.inputs[0])
    hm = nt.nodes.new("ShaderNodeMath"); hm.operation = "MULTIPLY"
    hz = nt.nodes.new("ShaderNodeMapRange")
    hz.inputs["From Min"].default_value, hz.inputs["From Max"].default_value = 0.02, 0.25
    nt.links.new(sep.outputs["Z"], hz.inputs["Value"])
    nt.links.new(pw.outputs[0], hm.inputs[0]); nt.links.new(hz.outputs["Result"], hm.inputs[1])
    sm = nt.nodes.new("ShaderNodeMath"); sm.operation = "MULTIPLY"; sm.inputs[1].default_value = 2.2
    nt.links.new(hm.outputs[0], sm.inputs[0])
    add = nt.nodes.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "ADD"
    add.inputs["Factor"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], add.inputs["A"])
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        nt.links.new(sm.outputs[0], comb.inputs[k])
    nt.links.new(comb.outputs[0], add.inputs["B"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(add.outputs["Result"], bg_cam.inputs["Color"])
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = lin("#3b5288") + (1,)
    bg_amb.inputs["Strength"].default_value = 0.22
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg_amb.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return w


def build_ground():
    from mathutils import noise
    rock = mat_basic("poc_rock", C["rock"], 1.0)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=44, y_segments=44, size=34)
    for v in bm.verts:
        x, y = v.co.x, v.co.y - 6
        flat = max(0.0, min(1.0, (max(abs(x - 1.0) - 3.8, abs(y + 1.0) - 9.0)) / 6.0))
        v.co.z = (noise.noise(Vector((x * 0.11, y * 0.11, 0.3))) * 1.3 +
                  noise.noise(Vector((x * 0.37, y * 0.37, 1.7))) * 0.25) * (0.04 + flat) - 0.02
        v.co.y += -6
    mesh_obj("POC_Ground", bm, [rock])
    # distant boulders + archive monolith shards for parallax
    rnd = random.Random(7)
    dark = mat_basic("poc_rock_dk", "#121a2b", 1.0)
    for i in range(26):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(8, 26)
        x, y = 1.0 + math.cos(a) * d, -6 + math.sin(a) * d
        if abs(x - 1.0) < 5.0 and -15 < y < 10:
            continue
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        s = rnd.uniform(0.4, 1.6)
        tall = rnd.random() < 0.3
        for v in bm.verts:
            v.co = Vector((v.co.x * s * rnd.uniform(0.7, 1.2), v.co.y * s * rnd.uniform(0.7, 1.2),
                           v.co.z * s * (rnd.uniform(2.5, 4.5) if tall else rnd.uniform(0.5, 0.9))))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, (s * (1.6 if tall else 0.2))))
        mesh_obj(f"POC_Rock_{i}", bm, [dark])


def faceted_sphere(name, r, subd, color_fn, coll="POC_Sim", base_mats=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subd, radius=r)
    mats = []
    idx = {}
    for f in bm.faces:
        c = f.calc_center_median().normalized()
        col = color_fn(c)
        if col not in idx:
            idx[col] = len(mats)
            mats.append(col)
        f.material_index = idx[col]
    ms = [mat_basic(f"{name}_{i}", c, 0.85) for i, c in enumerate(mats)]
    return mesh_obj(name, bm, ms, coll)


def glow_sprite(name, size, color, strength, coll="POC_Sim"):
    """Camera-facing soft halo (radial gradient plane)."""
    m = bpy.data.materials.new(name + "_m")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1, -1, -1)
    mp.inputs["Scale"].default_value = (2, 2, 2)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], gr.inputs["Vector"])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.2
    nt.links.new(gr.outputs["Fac"], pw.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(color) + (1,)
    em.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(pw.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size)
    o = mesh_obj(name, bm, [m], coll)
    o.visible_shadow = False
    return o


def build_sky_moons():
    from mathutils import noise
    out = []
    for name, d, r, col, glow in (("SkyMoon_I", Vector((-0.22, 1.0, 0.60)), 22, C["moon1"], 1.3),
                                  ("SkyMoon_II", Vector((0.13, 1.0, 0.90)), 12, C["moon2"], 1.2)):
        p = d.normalized() * 320
        def cf(n, col=col):
            v = noise.noise(n * 3.2)
            return col if v < 0.25 else ("#cfc4ab" if col == C["moon1"] else "#8ea4c4")
        o = faceted_sphere(name, r, 2, cf, coll="POC_Sky")
        o.location = p
        for s in o.material_slots:
            b = s.material.node_tree.nodes["Principled BSDF"]
            b.inputs["Emission Color"].default_value = b.inputs["Base Color"].default_value
            b.inputs["Emission Strength"].default_value = glow
        g = glow_sprite(name + "_Halo", r * 3.0, col, 0.55, coll="POC_Sky")
        g.location = p + d.normalized() * 10
        g.rotation_euler = (Vector((0, 0, 1))).rotation_difference(-d.normalized()).to_euler()
        out.append(o)
    return out


def build_sim():
    """Projection dais + faceted Earth with atmosphere + two moons on orbit rings."""
    from mathutils import noise
    gold = mat_basic("poc_gold", C["gold"], 0.5, 0.6)
    dais_m = mat_basic("poc_dais", "#0e1626", 0.6)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=1.35, radius2=1.25, depth=0.2)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(SIM.x, SIM.y, 0.1))
    mesh_obj("POC_Dais", bm, [dais_m], "POC_Sim")
    for r, h, m in ((1.3, 0.205, gold), (0.95, 0.206, IDX.holo_material("poc_dais_ring", strength=2.0, alpha=0.8))):
        bm = bmesh.new()
        for k in range(8):
            a0, a1 = 2 * math.pi * k / 8 + math.pi / 8, 2 * math.pi * (k + 1) / 8 + math.pi / 8
            vs = [bm.verts.new((SIM.x + rr * math.cos(a), SIM.y + rr * math.sin(a), h))
                  for rr, a in ((r, a0), (r, a1), (r - 0.035, a1), (r - 0.035, a0))]
            bm.faces.new(vs)
        mesh_obj(f"POC_DaisRing_{r}", bm, [m], "POC_Sim")
    # projector light column (very faint)
    col = IDX.holo_material("poc_column", strength=0.8, alpha=0.08)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=8, radius1=0.95, radius2=0.5, depth=1.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(SIM.x, SIM.y, 0.7))
    mesh_obj("POC_Column", bm, [col], "POC_Sim")

    pivot = bpy.data.objects.new("SIM_Pivot", None)
    pivot.location = SIM
    pivot.rotation_euler = (R(14), R(-8), 0)         # orbit plane tipped toward the viewer
    link(pivot, "POC_Sim")

    def earth_col(n):
        e = noise.noise(n * 1.5) + 0.5 * noise.noise(n * 3.4) + 0.2 * noise.noise(n * 8)
        if abs(n.z) > 0.93:
            return "#b9c8dc"
        if e > 0.18:
            return "#a08a58" if (abs(n.z) < 0.4 and noise.noise(n * 2.5 + Vector((9, 0, 0))) > 0.15) else \
                ("#5f7a45" if e > 0.45 else "#4f6e3e")
        return "#1c4374" if e > -0.05 else "#15345e"
    earth = faceted_sphere("SIM_Earth", EARTH_R, 4, earth_col)
    earth.parent = pivot
    earth.rotation_euler = (0, R(23), 0)
    # clouds (sparse faceted shell)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=EARTH_R * 1.04)
    dead = [f for f in bm.faces if noise.noise(f.calc_center_median().normalized() * 3.2 + Vector((4, 1, 2))) < 0.3]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    cl = mesh_obj("SIM_Clouds", bm, [mat_basic("poc_cloud", "#f2f5fa", 1.0)], "POC_Sim")
    cl.parent = pivot
    # atmosphere rim glow
    atm = bpy.data.materials.new("poc_atmo")
    atm.use_nodes = True
    nt = atm.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.0
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    pw.inputs[1].default_value = 3.5
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(geo.outputs["Backfacing"], inv.inputs[1])
    cull = nt.nodes.new("ShaderNodeMath"); cull.operation = "MULTIPLY"
    nt.links.new(pw.outputs[0], cull.inputs[0]); nt.links.new(inv.outputs[0], cull.inputs[1])
    pw = cull
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = lin("#5fb3ff") + (1,)
    em.inputs["Strength"].default_value = 1.6
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(pw.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=EARTH_R * 1.07)
    a = mesh_obj("SIM_Atmosphere", bm, [atm], "POC_Sim", smooth=True)
    a.parent = pivot
    a.visible_shadow = False

    moons = {}
    for name, r, orb, col, alt, speed, a0 in (("SIM_Moon_I", M1_R, M1_ORB, C["moon1"], "#cfc4ab", 0.0016, -1.09),
                                               ("SIM_Moon_II", M2_R, M2_ORB, C["moon2"], "#8ea4c4", 0.0030, 0.6)):
        o = faceted_sphere(name, r, 2, lambda n, c=col, d=alt: c if noise.noise(n * 3.0) < 0.2 else d)
        holder = bpy.data.objects.new(name + "_Orbit", None)
        holder.parent = pivot
        link(holder, "POC_Sim")
        o.parent = holder
        o.location = (orb, 0, 0)
        holder.rotation_euler = (0, 0, a0)
        holder.keyframe_insert("rotation_euler", index=2, frame=0)
        holder.rotation_euler = (0, 0, a0 + speed * END * (2 * math.pi) / 2)
        holder.keyframe_insert("rotation_euler", index=2, frame=END)
        for fc in VR.action_fcurves(holder.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        # orbit ring
        bm = bmesh.new()
        n = 48
        for k in range(n):
            a0_, a1_ = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            vs = [bm.verts.new((rr * math.cos(a), rr * math.sin(a), 0))
                  for rr, a in ((orb + 0.006, a0_), (orb + 0.006, a1_), (orb - 0.006, a1_), (orb - 0.006, a0_))]
            bm.faces.new(vs)
        ring = mesh_obj(name + "_Ring", bm, [IDX.holo_material(name + "_ringm", lin(col)[:3], 1.6, 0.55)],
                        "POC_Sim")
        ring.parent = pivot
        moons[name] = o
    # Earth spin
    earth.keyframe_insert("rotation_euler", index=2, frame=0)
    earth.rotation_euler[2] = R(40)
    earth.keyframe_insert("rotation_euler", index=2, frame=END)
    for fc in VR.action_fcurves(earth.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    glow_sprite("SIM_EarthHalo", 2.6, "#5fb3ff", 0.25).location = SIM + Vector((0, 0.9, 0))
    return pivot, earth, moons


def build_tide_viz(arm, pivot, moons):
    """Index-projected scientific visualization: tidal bulge + gravity lines aligned to the Moon."""
    axis = bpy.data.objects.new("TIDE_Axis", None)
    axis.location = SIM
    link(axis, "POC_Viz")
    dt = axis.constraints.new("DAMPED_TRACK")
    dt.target, dt.track_axis = moons["SIM_Moon_I"], "TRACK_X"
    cyan = IDX.holo_material("tide_shell", strength=1.3, alpha=0.16)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=EARTH_R * 1.06)
    for v in bm.verts:
        v.co.x *= 1.24
    shell = mesh_obj("TIDE_Bulge", bm, [cyan], "POC_Viz")
    shell.parent = axis
    gold = IDX.holo_material("tide_gold", (0.78, 0.40, 0.06), 3.0, 0.85)
    objs = [shell]
    for k, off in enumerate((-0.16, 0.0, 0.16)):
        bm = bmesh.new()
        start, end = M1_ORB - M1_R - 0.08, EARTH_R * 1.35
        for zz in (off,):
            pts = [Vector((start, zz, -0.012)), Vector((start, zz, 0.012)), Vector((end, zz * 0.55, 0.012)),
                   Vector((end, zz * 0.55, -0.012))]
            bm.faces.new([bm.verts.new(p) for p in pts])
            tip = [Vector((end, zz * 0.55 - 0.05, 0)), Vector((end, zz * 0.55 + 0.05, 0)),
                   Vector((end - 0.11, zz * 0.55, 0))]
            bm.faces.new([bm.verts.new(p) for p in tip])
        o = mesh_obj(f"TIDE_Pull_{k}", bm, [gold], "POC_Viz")
        o.parent = axis
        objs.append(o)
    for o in objs:
        IDX.bind_to_index(o, arm, "diagram", alpha=0.17 if o is shell else 0.85)
    return axis


def build_lights(arm):
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)

    def sun(name, direction, energy, color, angle=3):
        L = bpy.data.lights.new(name, "SUN")
        L.energy, L.color, L.angle = energy, lin(color), R(angle)
        o = bpy.data.objects.new(name, L)
        link(o, "POC_Lights")
        o.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()
        return o
    sun("Moonlight", (-0.22, 1.0, 0.60), 2.4, "#c9d8f2")                  # from the big moon behind her
    sun("Archive_Fill", (0.5, -1.0, 0.25), 0.55, "#e9b765")                 # warm gold fill from the front
    sun("Sky_Bounce", (0.0, 0.0, -1.0), 0.18, "#5470a8")
    # Index light (cyan) rides the shard
    L = bpy.data.lights.new("Index_Light", "POINT")
    L.energy, L.color, L.shadow_soft_size = 14.0, lin("#4fe3d6"), 0.15
    o = bpy.data.objects.new("Index_Light", L)
    link(o, "POC_Lights")
    c = o.constraints.new("COPY_LOCATION")
    c.target, c.subtarget = arm, "index_mesh"
    L3 = bpy.data.lights.new("OTS_Fill", "SUN")
    L3.energy, L3.color = 0.5, lin("#8aa6d6")
    o3 = bpy.data.objects.new("OTS_Fill", L3)
    o3.rotation_euler = (-Vector((-0.9, 0.3, 0.45))).to_track_quat("-Z", "Y").to_euler()
    link(o3, "POC_Lights")
    L2 = bpy.data.lights.new("Sim_Glow", "POINT")
    L2.energy, L2.color, L2.shadow_soft_size = 70.0, lin("#5fb3ff"), 0.8
    o2 = bpy.data.objects.new("Sim_Glow", L2)
    o2.location = SIM + Vector((-0.6, 0.9, -0.4))
    link(o2, "POC_Lights")


# ------------------------------------------------------------------ performance --
def build_vela(arm):
    arm.pose.bones["root"]["outfit"] = 1                       # The Observer
    VR.reset_pose(arm)
    base = [("VELA_walk", 0, 6), ("VELA_walk_stop", 144), ("VELA_idle_breathe", 164),
            ("VELA_turn_step_L", TURN_F0 - 2), ("VELA_idle_breathe", TURN_F0 + 22)]
    VM.build_nla(arm, [base])
    ad = arm.animation_data
    shot = ad.action
    # root yaw: walk straight, then turn toward the simulation (eased)
    VM.set_root_yaw_keys(arm, [(0, 0), (TURN_F0, 0), (TURN_F1, TURN_YAW)])
    # custom presenting arms (REPLACE layer): open hand toward the simulation, beats on key words
    ad.action = None
    vr = VR
    arm_bones = [b for b in vr.BODY_BONES if b.split(".")[0] in ("upper_arm", "forearm", "hand", "fingers",
                                                                 "finger_index", "thumb")]
    REST = VA.REST
    PRES = ((-42, -14, 0), (-34, 0, 72))
    PRES_B = ((-46, -14, 0), (-40, 0, 74))
    def k(f, Rp, Lp=None, hands=("relaxed", "relaxed")):
        p = BA.P(BA.arm("L", *(Lp or REST["L"])), BA.arm("R", *Rp), hands=hands)
        VA.key_pose(arm, {kk: v for kk, v in p.items() if vr.JOINT2BONE.get(kk) in arm_bones}, f, arm_bones,
                    plant=False)
    F = lambda t: int(round(t * FPS))
    k(F(9.7), REST["R"])
    k(F(10.25), PRES, hands=("relaxed", "open"))
    k(F(11.05), PRES_B, hands=("relaxed", "open"))            # "gravity"
    k(F(11.6), PRES, hands=("relaxed", "open"))
    k(F(12.15), PRES_B, hands=("relaxed", "open"))            # "Earth's"
    k(F(12.8), PRES, hands=("relaxed", "open"))
    k(F(13.55), ((-30, -18, 10), (-52, 0, 70)), ((-14, -10, 0), (-40, 0, 60)), ("open", "open"))   # "tides"
    k(F(14.6), REST["R"])
    arms = vr.finish_action(arm, "POC_arms")
    tr = ad.nla_tracks.new(); tr.name = "poc_arms"
    st = tr.strips.new("POC_arms", int(arms.frame_range[0]), arms)
    if hasattr(st, "action_slot") and len(arms.slots):
        st.action_slot = arms.slots[0]
    st.blend_in, st.blend_out = 6, 8
    # narration performance: mouth (audio), blinks, eyes, head, face — tone per passage
    tones = [(0.0, 5.22, "curious"), (5.22, 9.84, "cautious"), (9.84, 99, "analytical")]
    looks = [(0.0, 3.85, "camera"), (3.85, 5.35, "up_left"), (5.35, 6.85, "camera"),
             (6.85, 7.9, (0.07, 0.03)), (7.9, 11.95, (0.0, 0.05)), (11.95, 12.75, "right"),
             (12.75, 99, (0.0, 0.05))]
    names = PF.perform(arm, AUDIO, WORDS, fps=FPS, start=0, tones=tones, looks=looks, gestures="none",
                       name="POC_perf")
    PF.add_tracks(arm, names)
    ad.action = shot
    # foot-locked travel, then coat/cape/satchel secondary
    st = VM.bake_root_motion(arm, 0, END)
    VM.bake_secondary(arm, 0, END)
    return st, names


def build_index(arm):
    scn = bpy.context.scene
    F = lambda t: int(round(t * FPS))
    # aim the scan at the simulated Earth
    scn.frame_set(F(9.5))
    root_m = arm.matrix_world @ arm.pose.bones["root"].matrix
    tb = arm.pose.bones["index_target"]
    rest = arm.data.bones["index_target"].head_local
    tb.location = VR.world_vec_to_local(arm, "index_target", root_m.inverted() @ SIM - rest)
    tb.keyframe_insert("location", frame=0)
    # navigation: shoulder -> beside the simulation (between her and Earth, a little high)
    to_sim = (SIM - (arm.matrix_world @ arm.pose.bones["root"].head))
    to_sim.z = 0
    hover = SIM - to_sim.normalized() * 1.0 + Vector((0, 0, 0.32))
    VM.index_fly_to(arm, F(9.9), F(11.0), hover, arc=0.35)
    VM.key_index(arm, 0, scan=0.0, diagram=0.0, insignia=0.0, pulse=0.0)
    VM.key_index(arm, F(10.95), scan=0.0, pulse=0.0, insignia=0.0)
    VM.key_index(arm, F(11.1), pulse=1.0, insignia=0.8)
    VM.key_index(arm, F(11.25), scan=1.0)
    VM.key_index(arm, F(11.6), pulse=0.0, insignia=0.35, diagram=0.0)
    VM.key_index(arm, F(12.2), diagram=1.0)
    VM.key_index(arm, F(13.4), scan=1.0)
    VM.key_index(arm, F(13.9), scan=0.35)
    for o in ("INDEX_ScanRing", "INDEX_Holo", "INDEX_HoloFrame", "INDEX_IDCard", "INDEX_Waypoint"):
        bpy.data.objects[o].hide_render = True
        if bpy.data.objects[o].animation_data:
            for d in bpy.data.objects[o].animation_data.drivers:
                if d.data_path == "hide_render":
                    d.mute = True


# ----------------------------------------------------------------------- camera --
def build_camera(arm):
    scn = bpy.context.scene
    for o in [o for o in bpy.data.objects if o.type == "CAMERA"]:
        bpy.data.objects.remove(o)
    cd = bpy.data.cameras.new("POC_Cam")
    cd.lens, cd.sensor_fit, cd.sensor_height = 27, "VERTICAL", 24
    cd.clip_start, cd.clip_end = 0.05, 2000
    cam = bpy.data.objects.new("POC_Cam", cd)
    link(cam, "POC_Lights")
    scn.camera = cam
    for o in bpy.data.objects:
        if o.name.endswith("_Halo"):
            c = o.constraints.new("TRACK_TO")
            c.target, c.track_axis, c.up_axis = cam, "TRACK_Z", "UP_Y"
    tgt = bpy.data.objects.new("POC_CamTarget", None)
    link(tgt, "POC_Lights")
    tc = cam.constraints.new("TRACK_TO")
    tc.target, tc.track_axis, tc.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    F = lambda t: int(round(t * FPS))
    pos = {}
    for f in range(0, END + 1):
        scn.frame_set(f)
        pos[f] = arm.matrix_world @ arm.pose.bones["root"].head
    def her(f):
        f = max(0, min(END, f))
        return pos[f]
    yaw_end = R(TURN_YAW)
    face = Vector((math.sin(yaw_end), -math.cos(yaw_end), 0))
    right = Vector((-math.cos(yaw_end), -math.sin(yaw_end), 0))
    keys_c, keys_t = [], []
    # A: low front tracking (walks toward lens), tilt up to the sky moons on "two moons"
    for t, off, look in ((0.0, (0.75, -3.3, 1.05), (0, 0, 1.3)), (3.2, (0.72, -3.1, 0.98), (0, 0, 1.4)),
                         (4.6, (0.5, -2.9, 0.7), (-0.25, 2.2, 3.55)), (5.6, (0.5, -2.8, 0.8), (-0.1, 1.6, 2.9))):
        f = F(t)
        keys_c.append((f, her(f) + Vector(off)))
        keys_t.append((f, her(f) + Vector(look)))
    # B: she stops & turns; camera swings around her left to an over-the-shoulder on the simulation
    f_stop = F(7.0)
    p_stop = her(TURN_F1)
    ots = p_stop - face * 2.7 + right * 1.2 + Vector((0, 0, 1.72))
    mid = p_stop + right * 2.4 - face * 0.6 + Vector((0, 0, 1.3))
    keys_c += [(f_stop, her(f_stop) + Vector((-0.6, -2.9, 1.0))), (F(8.3), mid), (F(9.6), ots)]
    keys_t += [(f_stop, her(f_stop) + Vector((0, 0, 1.35))), (F(8.3), p_stop + (SIM - p_stop) * 0.22 + Vector((0, 0, 1.3))),
               (F(9.6), SIM + Vector((0, 0, -0.1)))]
    # C: slow push-in past her shoulder while the Index projects
    push = ots + (SIM - ots).normalized() * 0.55 + Vector((0, 0, -0.05))
    keys_c += [(F(14.67), push)]
    keys_t += [(F(14.67), SIM + Vector((0.05, 0, 0.02)))]
    for f, p in keys_c:
        cam.location = p
        cam.keyframe_insert("location", frame=f)
    for f, p in keys_t:
        tgt.location = p
        tgt.keyframe_insert("location", frame=f)
    for o in (cam, tgt):
        for fc in VR.action_fcurves(o.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    return cam


# ----------------------------------------------------------------------- labels --
def export_labels(arm, moons, out_path):
    from bpy_extras.object_utils import world_to_camera_view
    scn = bpy.context.scene
    cam = scn.camera
    data = []
    axis = bpy.data.objects["TIDE_Axis"]
    for f in range(0, END + 1):
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        def scr(p):
            v = world_to_camera_view(scn, cam, p)
            return [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), round(v.z, 2)]
        m1 = moons["SIM_Moon_I"].matrix_world.translation
        m2 = moons["SIM_Moon_II"].matrix_world.translation
        ax = axis.matrix_world.to_3x3() @ Vector((1, 0, 0))
        b1 = SIM + ax * EARTH_R * 1.3
        b2 = SIM - ax * EARTH_R * 1.3
        data.append({"f": f, "diagram": round(float(arm.pose.bones["index_ctrl"]["diagram"]), 3),
                     "moon": scr(m1), "moon2": scr(m2), "earth": scr(SIM), "bulge1": scr(b1), "bulge2": scr(b2)})
    json.dump({"fps": FPS, "frames": data}, open(out_path, "w"))


# ------------------------------------------------------------------------ build --
def setup_render(scn):
    scn.render.resolution_x, scn.render.resolution_y = RES
    scn.render.resolution_percentage = 100
    scn.render.fps = FPS
    scn.frame_start, scn.frame_end = 0, END - 1
    scn.cycles.samples = 12
    scn.cycles.use_denoising = True
    scn.cycles.max_bounces, scn.cycles.diffuse_bounces, scn.cycles.glossy_bounces = 6, 2, 2
    scn.cycles.transparent_max_bounces = 12
    scn.cycles.caustics_reflective = scn.cycles.caustics_refractive = False
    scn.render.film_transparent = False
    scn.render.line_thickness = 1.0
    scn.view_settings.view_transform = "Standard"
    scn.render.image_settings.file_format = "PNG"


def build():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(VELA, "vela_v3.blend"))
    scn = bpy.context.scene
    arm = bpy.data.objects["VELA_Rig"]
    build_world()
    build_ground()
    build_sky_moons()
    pivot, earth, moons = build_sim()
    build_tide_viz(arm, pivot, moons)
    build_lights(arm)
    st, names = build_vela(arm)
    build_index(arm)
    build_camera(arm)
    setup_render(scn)
    # ink lines on VELA + the Index only; the environment stays flat-shaded like Archive 002
    # (also avoids Freestyle strokes from geometry behind the camera)
    env = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("TIDE_", "SIM_", "POC_", "Sky"))]
    IDX.exclude_from_outlines(env)
    export_labels(arm, moons, os.path.join(HERE, "overlay", "src", "data", "labels.json"))
    bpy.ops.wm.save_as_mainfile(filepath=SCENE_BLEND, compress=True)
    print("SAVED", SCENE_BLEND, "travel", round(st["travel_m"], 2), "perf", names)


def mist_mode(scn):
    """Depth pass: emission = normalised camera distance (sky = 1). Used for atmospheric haze in post."""
    m = bpy.data.materials.new("POC_MistOverride")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 4.0, 40.0
    nt.links.new(lp.outputs["Ray Length"], mr.inputs["Value"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mr.outputs["Result"], em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs[0])
    scn.view_layers[0].material_override = m
    w = scn.world.node_tree
    for n in list(w.nodes):
        w.nodes.remove(n)
    o = w.nodes.new("ShaderNodeOutputWorld")
    b = w.nodes.new("ShaderNodeBackground")
    b.inputs["Color"].default_value = (1, 1, 1, 1)
    w.links.new(b.outputs[0], o.inputs[0])
    scn.render.use_freestyle = False
    scn.cycles.samples = 1
    scn.cycles.use_denoising = False
    for o in bpy.data.objects:
        if o.name.endswith("_Halo") or o.name.startswith(("SIM_Atmosphere", "TIDE_", "INDEX_Beam", "POC_Column")):
            o.hide_render = True
            if o.animation_data:
                for d in o.animation_data.drivers:
                    if d.data_path == "hide_render":
                        d.mute = True


def render(kind, f0=None, f1=None):
    bpy.ops.wm.open_mainfile(filepath=SCENE_BLEND)
    scn = bpy.context.scene
    if kind == "mist":
        mist_mode(scn)
    if f0 is not None:
        scn.frame_start, scn.frame_end = f0, f1
    scn.render.filepath = os.path.join(HERE, "frames", kind, "f_")
    bpy.ops.render.render(animation=True)
    print("RENDERED", kind)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("build_poc.py") + 1:] if "build_poc.py" in " ".join(sys.argv) else sys.argv[1:]
    args = [a for a in sys.argv[1:] if not a.endswith("build_poc.py")]
    if args[0] == "build":
        build()
    elif args[0] == "render":
        rng = [int(x) for x in args[2:4]] if len(args) >= 4 else [None, None]
        render(args[1], *rng)
