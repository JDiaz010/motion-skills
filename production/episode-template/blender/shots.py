"""<Archive 00N> — Blender shots. Copy this file into <episode>/blender/ and add one function per shot.
Shared helpers come from production/blender/epkit.py (see docs/EPISODE_TEMPLATE.md)."""
import os, sys
_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(_DIR, "..", "..", "..", "production", "blender")))
from epkit import *  # noqa: F401,F403

SHOTS = {  # name: (t0, t1) in narration seconds — cut on word boundaries from src/data/words.json
    "s02_example": (5.0, 9.5),
}
configure(_DIR, SHOTS)   # after the star import, which also binds the kit's own HERE


def s02_example():
    """Medium presenter shot: VELA walks, stops, talks to camera (Observer coat)."""
    name = "s02_example"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    night_env(arm)
    cam, tgt = make_camera(32)
    polish_lights(arm, cam)
    shot = body(arm, [("VELA_walk", 0, 2), ("VELA_walk_stop", 60), ("VELA_idle_breathe", 85)], [(0, 0)], n)
    perform(arm, shot, t0, t1, [(0, 99, "curious")], [(0, 99, "camera")], (1.0, -1.0), n)
    keys = []
    for f in (0, n - 1):
        p = root_pos(arm, f)
        keys.append((f, p + Vector((0.8, -2.5, 1.05)), p + Vector((0, 0, 1.5))))
    key_camera(cam, tgt, keys)
    finish(name, arm, cam)


if __name__ == "__main__":
    main(globals())
