"""Turnaround check of the Archive 003 winter Observer variation against the approved Observer.
    python characters/vela/previews/winter/preview_winter.py   -> winter_turnaround.png (stock top row, winter bottom row)"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(_HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "production", "blender"))
os.environ.setdefault("RES", "360x640")
from epkit import *  # noqa
import vela_wardrobe as WD
import numpy as np
from PIL import Image

configure(os.path.join(ROOT, "videos", "archive-002-vela", "blender"), {"x": (0, 1)})
out = []
for winter in (False, True):
    row = []
    for yaw in (0, 35, 90, 180):
        scn, arm = open_asset()
        night_env(arm)
        if winter:
            WD.winter_observer(arm)
        cam, tgt = make_camera(50)
        polish_lights(arm, cam)
        VM.build_nla(arm, [[("VELA_idle_breathe", 0)]], time_scale=1)
        VM.set_root_yaw_keys(arm, [(0, yaw)])
        cam.location = (0, -5.6, 1.1); tgt.location = (0, 0, 0.98)
        PL.add_rim(arm, cam)
        scn.frame_set(20)
        scn.render.resolution_x, scn.render.resolution_y = RES
        scn.cycles.samples = 16; scn.cycles.use_denoising = True
        scn.render.line_thickness = 0.8 * RES[0] / 540
        scn.view_settings.view_transform = "Standard"
        p = os.path.join(_HERE, f"_t_{int(winter)}_{yaw}.png")
        scn.render.filepath = p
        bpy.ops.render.render(write_still=True)
        row.append(np.asarray(Image.open(p).convert("RGB"))[40:600, 50:310])
        os.remove(p)
    out.append(np.concatenate(row, 1))
Image.fromarray(np.concatenate(out, 0)).save(os.path.join(_HERE, "winter_turnaround.png"))
print("SHEET", os.path.join(_HERE, "winter_turnaround.png"))
