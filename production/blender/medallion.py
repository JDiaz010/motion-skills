"""VELA narrator medallion: portrait stills per mouth shape (+ blink) for the off-screen narration badge.
    python production/blender/medallion.py <episode_dir>   -> <episode>/public/vela_medallion/*.png
    VELA_WARDROBE=winter_observer python ...                -> the same, wearing a vela_wardrobe variation"""
import bpy, os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
EPISODE = os.path.abspath([a for a in sys.argv[1:] if not a.endswith(".py")][0])
sys.path.insert(0, os.path.join(ROOT, "characters", "vela"))
import vela_rig as VR, vela_actions as VA
from mathutils import Vector, Euler
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "characters", "vela", "vela_v3.blend"))
s = bpy.context.scene
arm = bpy.data.objects["VELA_Rig"]
arm.pose.bones["root"]["outfit"] = 1
if os.environ.get("VELA_WARDROBE"):              # optional episode variation, e.g. VELA_WARDROBE=winter_observer
    import vela_wardrobe as WD
    getattr(WD, os.environ["VELA_WARDROBE"])(arm)
VR.reset_pose(arm); VR.set_pose(arm, VA.idle_pose(0.0)); VR.set_expression(arm, "smile")
arm.pose.bones["root"].rotation_quaternion = VR.world_rot_to_local(arm, "root", Euler((0, 0, math.radians(18)), "ZYX").to_quaternion())
for o in bpy.data.objects:
    if o.name.startswith("INDEX"):
        o.hide_render = True
s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.03, 0.07, 1)
s.render.film_transparent = False
s.render.resolution_x = s.render.resolution_y = 256
s.cycles.samples = 16
s.render.line_thickness = 1.2
c = s.camera; c.data.type = "ORTHO"; c.data.ortho_scale = 0.5
c.location = (0.05, -10, VR.HC - 0.02); c.rotation_euler = (math.radians(90), 0, 0)
out = os.path.join(EPISODE, "public", "vela_medallion"); os.makedirs(out, exist_ok=True)
face = arm.pose.bones["face"]
for shape in ("X_rest", "B_teeth", "C_open", "D_wide", "E_round", "F_pucker"):
    face["mouth"] = VR.MOUTHS.index(shape); face["blink_L"] = face["blink_R"] = 0.0
    s.render.filepath = os.path.join(out, f"{shape[0]}.png"); bpy.ops.render.render(write_still=True)
face["mouth"] = 0; face["blink_L"] = face["blink_R"] = 1.0
s.render.filepath = os.path.join(out, "blink.png"); bpy.ops.render.render(write_still=True)
print("MEDALLION OK")
