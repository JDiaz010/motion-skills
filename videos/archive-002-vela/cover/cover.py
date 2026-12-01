"""Archive 002 cover / thumbnail: VELA on the shore, looking up at the two moons (9:16, 1080x1920).
    RES=360x640 python cover/cover.py         # draft
    RES=1080x1920 python cover/cover.py       # final  -> cover/render/{beauty,mist}.png, cover/render/plate.png
Then: python cover/compose.py                 -> cover/archive002_cover_1080x1920.png (+ a 3:4 grid crop)
Uses the episode kit (production/blender/epkit.py) for the same world, moons, light, grounding and post as the film.
"""
import os, sys
_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(_DIR, "..", "..", "..", "production", "blender")))
from epkit import *  # noqa: F401,F403,E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("kit_post", os.path.join(KIT, "post.py"))   # not the PoC's post.py
POST = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(POST)

configure(os.path.join(_DIR, "..", "blender"), {"cover": (56.2, 59.2)})   # silent tail: mouth stays closed
FRAME = int(os.environ.get("FRAME", "62"))
CAM = tuple(float(v) for v in os.environ.get("CAM", "-1.0,-5.0,1.1").split(","))
AIM = tuple(float(v) for v in os.environ.get("AIM", "3.7,30,6.9").split(","))
LENS = float(os.environ.get("LENS", "20"))
YAW = float(os.environ.get("YAW", "-90"))                       # VELA in profile, facing screen-left
MOONS = {"SkyMoon_I": (0.28, 0.43), "SkyMoon_II": (0.62, 0.37)}   # screen placement (fraction of width, height)


def build():
    name = "cover"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    night_env(arm)
    cam, tgt = make_camera(LENS)
    polish_lights(arm, cam)
    shot = body(arm, [("VELA_idle_breathe", 0), ("VELA_look_up", 10)], [(0, YAW)], n)
    INDEX_OFF = tuple(float(v) for v in os.environ.get("INDEX_OFF", "0,0.5,-0.4").split(","))
    perform(arm, shot, t0, t1, [(0, 99, "curious")], [(0, 99, "up")], (0.0, 0.0), n)
    cam.location = CAM
    ic = arm.pose.bones["index_ctrl"]
    ic.location = Vector(ic.location) + Vector(INDEX_OFF)      # keep the Index off her face
    tgt.location = AIM
    scn.render.resolution_x, scn.render.resolution_y = RES
    scn.frame_set(FRAME)
    bpy.context.view_layer.update()
    hh = 12 / LENS; hw = hh * RES[0] / RES[1]                  # vertical sensor fit, 24 mm
    for k, (sx, sy) in MOONS.items():                          # place each moon on its screen point, 320 m out
        d = cam.matrix_world.to_3x3() @ Vector(((sx - 0.5) * 2 * hw, (0.5 - sy) * 2 * hh, -1)).normalized()
        bpy.data.objects[k].location = cam.matrix_world.translation + d * 320
    from bpy_extras.object_utils import world_to_camera_view as w2c
    for o in [o for o in bpy.data.objects if o.name.startswith(("POC_Mid_", "POC_Rock_"))]:   # keep the sky clear above the horizon
        top = min(1 - w2c(scn, cam, o.matrix_world @ Vector(c)).y for c in o.bound_box)
        if top < 0.40:
            o.hide_render = True
    m1 = bpy.data.objects["SkyMoon_I"].location
    ld = bpy.data.lights.new("Cover_Moonlight", "SUN")          # her face is lit by the moons she looks at
    ld.energy, ld.angle = 3.2, math.radians(8)
    ld.color = lin("#efe6cf")[:3] if len(lin("#efe6cf")) > 3 else lin("#efe6cf")
    sun = bpy.data.objects.new("Cover_Moonlight", ld)
    link(sun, "POC_Lights")
    gaze = (arm.matrix_world @ arm.pose.bones["head"].matrix).to_3x3() @ Vector((0, 0, 1))
    sun.rotation_euler = (-gaze.normalized()).to_track_quat("-Z", "Y").to_euler()   # light arrives along her gaze
    PL.detail_moons()
    for o in bpy.data.objects:                                  # soft glows are painted in compose.py instead
        if o.name.endswith("_Halo"):
            o.hide_render = True
    PL.ground_vela(arm, n)
    PL.add_rim(arm, cam)
    env = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(
        ("TIDE_", "SIM_", "POC_", "Sky", "SEA_", "moon"))]
    IDX.exclude_from_outlines(env)
    scn.render.resolution_x, scn.render.resolution_y = RES
    scn.render.resolution_percentage = 100
    scn.frame_set(FRAME)
    scn.cycles.samples = 12 if RES[0] < 600 else 48            # a single still: afford more samples
    scn.cycles.use_adaptive_sampling, scn.cycles.adaptive_threshold, scn.cycles.use_denoising = True, 0.01, True
    scn.cycles.max_bounces, scn.cycles.diffuse_bounces, scn.cycles.glossy_bounces = 6, 2, 2
    scn.render.line_thickness = 0.8 * RES[0] / 540
    scn.view_settings.view_transform = "Standard"
    scn.render.image_settings.file_format = "PNG"
    from bpy_extras.object_utils import world_to_camera_view
    pts = {}
    for k in ("SkyMoon_I", "SkyMoon_II"):
        o = bpy.data.objects[k]
        c = world_to_camera_view(scn, cam, o.matrix_world.translation)
        e = world_to_camera_view(scn, cam, o.matrix_world.translation + cam.matrix_world.to_3x3() @ Vector((max(o.dimensions) / 2, 0, 0)))
        pts[k] = [c.x, 1 - c.y, abs(e.x - c.x)]                 # normalised centre + radius (fraction of width)
    head = arm.matrix_world @ arm.pose.bones["head"].head
    h = world_to_camera_view(scn, cam, head)
    pts["head"] = [h.x, 1 - h.y]
    ix = [o for o in bpy.data.objects if o.name == "INDEX_Shard"]
    if ix:
        q = world_to_camera_view(scn, cam, sum((ix[0].matrix_world @ Vector(c) for c in ix[0].bound_box), Vector()) / 8)
        pts["index"] = [round(q.x, 3), round(1 - q.y, 3), ix[0].name]
    pts["feet"] = [world_to_camera_view(scn, cam, arm.matrix_world @ arm.pose.bones["root"].head).y]
    fwd = (arm.matrix_world @ arm.pose.bones["head"].matrix).to_3x3() @ Vector((0, 0, 1))
    pts["head_dir"] = [round(v, 2) for v in fwd]
    os.makedirs(os.path.join(_DIR, "render"), exist_ok=True)
    json.dump(pts, open(os.path.join(_DIR, "render", "points.json"), "w"))
    return scn


if __name__ == "__main__":
    out = os.path.join(_DIR, "render")
    scn = build()
    for kind in ("beauty", "mist"):
        if kind == "mist":
            mist_mode(scn)
        d = os.path.join(out, "blender", "frames", "cover", kind)
        os.makedirs(d, exist_ok=True)
        scn.render.filepath = os.path.join(d, "f_0000.png")
        bpy.ops.render.render(write_still=True)
    POST.HERE = os.path.join(out, "blender")                  # same haze + bloom as the film plates
    POST.process("cover", 0)
    print("COVER_PLATE", os.path.join(out, "public", "blender", "cover", "f_0000.png"))
