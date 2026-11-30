"""QA for Blender shots: foot/ground contact, Index-to-lens distance, face inside the 9:16 safe area.
    python production/qa/qa_shots.py <episode_dir> <shot|all>   (reads <episode>/blender/scenes/<shot>.blend)"""
import bpy, os, sys, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ARGS = [a for a in sys.argv[1:] if not a.endswith(".py")]
SC = os.path.join(os.path.abspath(ARGS[0]), "blender", "scenes")
SAFE = dict(top=210, bottom=1920 - 440, left=60, right=1080 - 170)   # TikTok ∩ YouTube Shorts UI-safe

def ground_z(scn, dg, p, skip):
    hit, loc, n, i, ob, m = scn.ray_cast(dg, Vector((p.x, p.y, p.z + 0.6)), Vector((0, 0, -1)), distance=3.0)
    while hit and ob is not None and (ob.name in skip):
        hit, loc, n, i, ob, m = scn.ray_cast(dg, loc + Vector((0, 0, -0.001)), Vector((0, 0, -1)), distance=3.0)
    return loc.z if hit else None

def qa(name):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(SC, f"{name}.blend"))
    scn = bpy.context.scene
    arm = bpy.data.objects.get("VELA_Rig")
    cam = scn.camera
    vis = arm and any(o.parent == arm and not o.hide_render for o in bpy.data.objects if o.type == "MESH")
    out = {"shot": name}
    if not vis:
        out["vela"] = "off"
        print("QA", json.dumps(out)); return
    boots = bpy.data.objects["ARC_Boots"]
    skip = {o.name for o in bpy.data.objects if o.parent == arm} | {o.name for o in bpy.data.objects if o.name.startswith(("TURT_", "INDEX"))}
    gaps, idx_d, face_out = [], [], 0
    n = scn.frame_end + 1
    for f in range(0, n, max(1, n // 12)):
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = boots.evaluated_get(dg); me = ev.to_mesh()
        mw = boots.matrix_world
        for side in (1, -1):
            pts = [mw @ v.co for v in me.vertices if (mw @ v.co - arm.matrix_world.translation).x * 0 == 0]
        low = sorted((mw @ v.co for v in me.vertices), key=lambda p: p.z)[:6]
        ev.to_mesh_clear()
        for p in low[:2]:
            g = ground_z(scn, dg, p, skip)
            if g is not None:
                gaps.append(round(p.z - g, 3))
        ic = arm.matrix_world @ arm.pose.bones["index_mesh"].head
        idx_d.append(round((ic - cam.matrix_world.translation).length, 2))
        h = arm.matrix_world @ arm.pose.bones["head"].head
        v = world_to_camera_view(scn, cam, h)
        x, y = v.x * 1080, (1 - v.y) * 1920
        if v.z > 0 and 0 <= x <= 1080 and 0 <= y <= 1920 and not (SAFE["left"] <= x <= SAFE["right"] and SAFE["top"] <= y <= SAFE["bottom"]):
            face_out += 1
    out.update(foot_gap_min=min(gaps) if gaps else None, foot_gap_max=max(gaps) if gaps else None,
               index_cam_min=min(idx_d), face_outside_safe_samples=face_out)
    print("QA", json.dumps(out), flush=True)

names = sorted(f[:-6] for f in os.listdir(SC) if f.endswith(".blend")) if ARGS[1] == "all" else ARGS[1].split(",")
for nm in names:
    qa(nm)
