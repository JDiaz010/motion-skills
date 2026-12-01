"""
Archive 003 · Before He Was Santa — Blender shots (24 fps preview, timed to the ElevenLabs narration).

    RES=540x960 python blender/shots.py build <shot|all>       (RES=1080x1920 for the final)
    python blender/shots.py render <shot|all> both
    python blender/shots.py still <shot> <f1,f2,...>
Shared helpers: production/blender/epkit.py (camera, lights, performance, finish, render, CLI) and
production/blender/worldkit.py (low-poly environments). VELA wears the winter Observer variation
(characters/vela/vela_wardrobe.py), applied at build time; the master asset is never saved.
Shots with no ground are listed in space_shots.txt (none here). Remotion-only segments (map, timeline)
are not in SHOTS.
"""
import os, sys
os.environ.setdefault("EP_FPS", "24")
_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(_DIR, "..", "..", "..", "production", "blender")))
from epkit import *  # noqa: F401,F403,E402
import worldkit as WK  # noqa: E402
import vela_wardrobe as WD  # noqa: E402

SHOTS = {  # name: (t0, t1) narration seconds, cut in the pauses (src/data/words.json)
    "s01_village": (0.00, 4.20),      # What if I told you that Santa Claus was once a real person?
    "s02_unmask": (4.20, 9.25),       # Before the flying reindeer, the red suit, and the North Pole, there was Nicholas.
    "s03_myra_wide": (9.25, 13.20),   # Nearly 1,700 years ago, in the ancient city of Myra,
    "s04_myra_walk": (13.20, 17.25),  # in what is now Turkey, lived a bishop known for his generosity.
    "s05_legend": (17.25, 23.15),     # According to legend, he secretly delivered gold ... under the cover of darkness.
    "s06_sill": (23.15, 25.45),       # He wanted nothing in return.
    "s08_canal": (29.30, 31.50),      # The Dutch called him Sinterklaas.
    "s10_book": (33.50, 36.40),       # poems and illustrations gave him flying reindeer,
    "s11_page": (36.40, 40.20),       # a magical sleigh, and eventually his familiar appearance.
    "s12_pouch": (47.68, 50.90),      # Beneath centuries of folklore and Christmas magic,
    "s13_gift": (50.90, 54.10),       # the legend began with something remarkably human,
    "s14_finale": (54.10, 60.50),     # the kindness of giving without expecting anything in return. (+ end card)
}
configure(_DIR, SHOTS)   # after the star import, which also binds the kit's own HERE

NIGHT = dict(top="#02050c", mid="#0a1830", horizon="#27487a")
MOON_DIR = (-0.017, 1.0, 0.23)         # ~25% frame height, right of the spire, clear of the chrome title


def winter_vela(arm):
    WD.winter_observer(arm)
    WK.index_light(arm, 12.0)


# ------------------------------------------------------------------- environments --
def village(seed=1, warm=1.0, moon=True):
    """Snowy village lane at night: two rows of cottages with warm windows, pines, lanterns, a chapel at the
    end of the lane, a big moon over the roofs. The lane runs along +y; VELA's play area is x -3..3, y -6..8."""
    WK.sky(**NIGHT, stars=1.0, ambient=0.3, ambient_color="#3a5688")
    if moon:
        WK.moon(MOON_DIR, 15, "#efe6cf", 1.5, halo=0.5)
    WK.ground("snow", size=140, seg=60, bump=0.35, flat=(-4.5, 4.5, -30, 60), seed=seed)
    rnd = random.Random(seed)
    walls = ("#6b5a4a", "#5a4b40", "#7a6350", "#4f4a52", "#6a4d3f")
    roofs = ("#3a2e2a", "#2e2a30", "#43302a", "#2b3038")
    for side in (-1, 1):
        y = -10.0
        k = 0
        while y < 46:
            w, d, h = rnd.uniform(4.2, 6.0), rnd.uniform(4.0, 5.2), rnd.uniform(2.8, 4.2)
            x = side * (6.2 + d / 2 + rnd.uniform(0, 0.8))
            WK.house(x, y + w / 2, w, d, h, rot=R(90) if side < 0 else R(-90), wall=rnd.choice(walls),   # front faces the lane
                     roof_col=rnd.choice(roofs), lit=0.75 * warm, seed=seed * 100 + k + (50 if side > 0 else 0),
                     name=f"House_{side}_{k}")
            y += w + rnd.uniform(0.8, 2.6)
            k += 1
            if rnd.random() < 0.5:
                WK.pine(side * rnd.uniform(9.5, 13), y - 1, rnd.uniform(5, 8), seed=seed * 7 + k + side)
    # chapel closing the lane
    WK.house(0, 54, 7.0, 9.0, 6.0, wall="#5c5450", roof_col="#2a2e38", lit=0.6, seed=901, name="Chapel", chimney=False)
    WK.box("ChapelTower", (0, 49.0, 0), (2.6, 2.6, 13.0), "#58514d")
    bm = bmesh.new(); WK.cone(bm, 0, 49.0, 13.0, 5.5, 1.95, 4, 0, R(45)); WK.obj("ChapelSpire", bm, [WK.mat("#2a2e38")])
    bm = bmesh.new(); WK.cone(bm, 0, 49.0, 13.3, 5.2, 1.75, 4, 0, R(45)); WK.obj("ChapelSpireSnow", bm, [WK.mat("#e8eef4", 0.95)])
    WK.box("ChapelBelfry", (0, 47.68, 9.6), (0.9, 0.06, 1.6), WK.mat("#ffcf7a", 0.6, 5.0, "#ffcf7a"))
    # forest ring and hills for depth
    for i in range(70):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(26, 60)
        x, y = r * math.cos(a), r * math.sin(a) + 20
        if abs(x) < 15 and -12 < y < 50:
            continue
        WK.pine(x, y, rnd.uniform(6, 11), seed=seed * 31 + i)
    mountains(seed=seed + 5, r0=150, r1=230, hmin=8, hmax=22, color="#0d1a30")
    for i, y in enumerate((-4, 4, 12, 20, 28, 36)):
        WK.lantern(-4.2 if i % 2 else 4.2, y, seed=i, energy=55.0 * warm)
    WK.light_rig(MOON_DIR, "#a9c0ea", 1.05, fill_dir=(-0.4, -1, 0.3), fill_color="#e9b765", fill_energy=0.2,
                 bounce_color="#4a6aa0", bounce_energy=0.25)


def moon_point():
    o = bpy.data.objects.get("ENV_Moon")
    return o.matrix_world.translation.copy() if o else Vector((0, 0, 0))


# ------------------------------------------------------------------------- shots --
def s01_village():
    """Establishing: the snowy village at night, VELA walks up the lane and stops to look up at the moon,
    where the sleigh silhouette (Remotion) crosses. Slow crane-down push."""
    name = "s01_village"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    winter_vela(arm)
    village()
    cam, tgt = make_camera(28)
    polish_lights(arm, cam, face_energy=30.0, index_energy=10.0)
    shot = body(arm, [("VELA_walk_start", 0), ("VELA_walk", 12, 2), ("VELA_walk_stop", 60), ("VELA_look_up", 80)],
                [(0, 180)], n)
    perform(arm, shot, t0, t1, [(0, 99, "curious")], [(0, 2.6, "camera"), (2.6, 99, "up")], (0.6, -1.0), n)
    keys = [(0, (1.6, -9.5, 3.2), (0.2, 6, 3.4)), (n - 1, (1.2, -7.6, 1.6), (0.1, 6, 4.6))]
    key_camera(cam, tgt, keys)
    finish(name, arm, cam, {"moon": moon_point})


def bone_point(arm, bone):
    return lambda: arm.matrix_world @ arm.pose.bones[bone].head


def village_tree():
    """The lane's Christmas tree (warm finale)."""
    WK.xmas_tree(-3.2, 21.0, 6.5, seed=12, name="LaneTree")
    WK.point("TreeGlow", (-3.2, 20.0, 2.5), 200.0, "#ffb35c", 1.5)


def s02_unmask():
    """Medium: VELA turns to camera under a lantern; the Index rises to her palm and projects the familiar
    Santa silhouette, which comes apart into the 4th-century bishop (hologram drawn in Remotion at the Index)."""
    name = "s02_unmask"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    winter_vela(arm)
    village()
    cam, tgt = make_camera(35)
    polish_lights(arm, cam, face_energy=42.0, index_energy=16.0)
    shot = body(arm, [("VELA_idle_breathe", 0), ("VELA_index_to_palm_L", 8), ("VELA_idle_breathe", 30)], [(0, -8)], n)
    perform(arm, shot, t0, t1, [(0, 99, "curious")],
            [(0, 5.6, "camera"), (5.6, 7.9, (0.07, -0.05)), (7.9, 99, "camera")], (0.4, 9.0), n)
    keys = [(0, (1.75, 5.9, 1.62), (0.2, 9.0, 1.42)), (n - 1, (1.05, 6.25, 1.55), (0.25, 9.0, 1.42))]
    key_camera(cam, tgt, keys)
    finish(name, arm, cam, {"index": bone_point(arm, "index_mesh"), "palm": bone_point(arm, "hand.L")})


def s14_finale():
    """Warm finale: the lane now glows (more windows, the tree lit). VELA faces us, smiles at the last words;
    the Index circles and lights her insignia as the archive closes. Slow pull back and rise."""
    name = "s14_finale"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    winter_vela(arm)
    village(warm=1.35)
    village_tree()
    cam, tgt = make_camera(32)
    polish_lights(arm, cam, face_energy=48.0, index_energy=18.0)
    shot = body(arm, [("VELA_idle_breathe", 0), ("VELA_index_react", 70), ("VELA_idle_breathe", 94)], [(0, 6)], n)
    perform(arm, shot, t0, t1, [(0, 99, "expressive")], [(0, 3.5, "camera"), (3.5, 5.0, "up_left"), (5.0, 99, "camera")],
            (0.6, 11.0), n)
    ic = arm.pose.bones["index_ctrl"]
    for f, v in ((60, 0.0), (80, 1.0), (n - 1, 1.0)):
        ic["insignia"] = v; ic.keyframe_insert('["insignia"]', frame=f)
    for f, v in ((70, 0.0), (82, 1.0), (100, 0.2)):
        ic["pulse"] = v; ic.keyframe_insert('["pulse"]', frame=f)
    keys = [(0, (1.2, 8.2, 1.6), (0.5, 11.0, 1.45)), (n - 1, (2.4, 4.4, 2.9), (0.0, 13.0, 2.6))]
    key_camera(cam, tgt, keys)
    finish(name, arm, cam, {"index": bone_point(arm, "index_mesh")})


# ------------------------------------------------------------------- Myra (4th c.) --
MYRA_SKY = dict(top="#030713", mid="#122046", horizon="#3d4a72")
MYRA_MOON = (-0.85, -0.55, 0.5)       # behind-left of camera: rakes the tomb cliff; not in frame


def myra(seed=3):
    """Roman-Lycian Myra at night: rock-cut tombs in the cliff, the theatre at its foot, a limestone town
    with terracotta roofs, a small basilica at the end of the street, cypresses and olives. No snow."""
    WK.sky(**MYRA_SKY, stars=1.3, ambient=0.16, ambient_color="#2c3866")
    WK.ground("sand", size=200, seg=60, bump=0.5, flat=(-5, 5, -30, 40), seed=seed)
    WK.rock_tomb_cliff(0, 64, width=90, height=26, depth=8, tombs=14, seed=seed)
    WK.rock_tomb_cliff(-58, 50, width=40, height=20, depth=6, tombs=4, seed=seed + 4, rot=R(30))
    WK.theatre(16, 47, r0=6, r1=15, rows=9, rot=R(-8))
    WK.basilica(0, 40, length=13, width=7, h=6.2, rot=R(90))
    rnd = random.Random(seed)
    k = 0
    for side in (-1, 1):
        y = -18.0
        while y < 30:
            w, d, h = rnd.uniform(3.6, 5.2), rnd.uniform(3.6, 5.0), rnd.uniform(2.8, 4.6)
            x = side * (4.6 + d / 2 + rnd.uniform(0, 0.6))
            WK.med_house(x, y + w / 2, w, d, h, roof="tile" if rnd.random() < 0.65 else "flat",
                         rot=R(90) if side < 0 else R(-90), seed=seed * 50 + k, lit=0.45, name=f"Med_{side}_{k}")
            y += w + rnd.uniform(0.4, 1.8)
            k += 1
    for i in range(46):                                    # the wider town, off the street
        x, y = rnd.uniform(-60, 60), rnd.uniform(-20, 40)
        if abs(x) < 13 or (x > 4 and 34 < y < 60):
            continue
        WK.med_house(x, y, rnd.uniform(3.5, 6), rnd.uniform(3.5, 6), rnd.uniform(2.8, 5.5),
                     roof="tile" if rnd.random() < 0.6 else "flat", rot=rnd.uniform(-0.3, 0.3), seed=seed * 70 + i, lit=0.35)
    for i in range(26):
        x, y = rnd.uniform(-50, 50), rnd.uniform(-15, 52)
        if abs(x) < 5:
            continue
        if rnd.random() < 0.55:
            WK.cypress(x, y, rnd.uniform(7, 11), seed=i)
        else:
            WK.olive_tree(x, y, rnd.uniform(3.2, 4.6), seed=i)
    for i, y in enumerate((-6, 2, 10, 18, 26)):
        WK.lantern(-4.0 if i % 2 else 4.0, y, z=2.3, color="#ffa94d", energy=45.0, seed=100 + i)
    WK.light_rig(MYRA_MOON, "#aebee0", 1.2, fill_dir=(0.6, -1, 0.25), fill_color="#ffb066", fill_energy=0.12,
                 bounce_color="#3a4266", bounce_energy=0.2)


def s03_myra_wide():
    """Establishing reconstruction of Myra: the camera drifts down over the town toward the tomb cliff."""
    name = "s03_myra_wide"
    n = nframes(name)
    scn, arm = open_asset()
    hide_character(arm)
    myra()
    cam, tgt = make_camera(30)
    keys = [(0, (-12, -31, 15.5), (2, 50, 15.5)), (n - 1, (-9, -25, 11.0), (3, 50, 14.0))]
    key_camera(cam, tgt, keys)
    finish(name, None, cam)


def s04_myra_walk():
    """Tracking: VELA walks up the street of Myra toward the basilica, glancing up at the tombs. Parallax from
    an olive tree in the foreground."""
    name = "s04_myra_walk"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    winter_vela(arm)
    myra()
    WK.olive_tree(3.9, 6.0, 3.4, seed=77, name="FG_Olive")
    cam, tgt = make_camera(30)
    polish_lights(arm, cam, face_energy=40.0, index_energy=10.0)
    shot = body(arm, [("VELA_walk_start", 0), ("VELA_walk", 12, 3), ("VELA_walk_stop", 84)], [(0, 168)], n)
    perform(arm, shot, t0, t1, [(0, 99, "respectful")], [(0, 1.0, "camera"), (1.0, 2.6, "up_right"), (2.6, 99, "camera")],
            (0.2, -2.0), n, gestures="walking")
    keys = []
    for f in (0, n // 2, n - 1):
        p = root_pos(arm, f)
        keys.append((f, p + Vector((2.6, -3.1, 1.25)), p + Vector((-0.75, 0.5, 1.45))))
    key_camera(cam, tgt, keys)
    finish(name, arm, cam)


def legend_house():
    """A narrow Myra alley at night with the poor family's house: a window with open shutters, the room dark."""
    WK.sky(**MYRA_SKY, stars=1.0, ambient=0.2, ambient_color="#3f4b78")
    WK.moon((-0.6, 1.0, 0.55), 13, "#f1e6cc", 1.4, halo=0.4)
    WK.ground("paving", size=80, seg=40, bump=0.05, flat=(-10, 10, -10, 10), seed=8)
    WK.window_wall(0, 0, w=7.0, h=5.0, win=(1.0, 1.2), win_z=1.35, wall="#c9b694", interior_glow="#3a2414")
    WK.med_house(-7.6, 2.4, 6, 5, 5.2, roof="flat", seed=9, lit=0.1)
    WK.med_house(7.8, 2.0, 7, 5, 4.6, roof="tile", seed=10, lit=0.2)
    WK.med_house(0, -9.5, 14, 4, 5.6, roof="tile", rot=R(180), seed=11, lit=0.15)
    WK.cypress(-4.5, 4.5, 9, seed=3)
    WK.light_rig((-0.6, 1.0, 0.55), "#c9d2e6", 1.0, fill_dir=(0.8, -1, 0.2), fill_color="#7a86b0", fill_energy=0.12,
                 bounce_color="#3a3a5a", bounce_energy=0.15)
    WK.point("Ember", (0.3, 1.6, 0.6), 18.0, "#ff8a3c", 0.4)


def s05_legend():
    """Stylized reenactment (labelled LEGEND): a faceless cloaked figure crosses the moonlit alley, tosses a pouch
    of gold through the open window on 'delivered gold', then turns back into the darkness. Low OTS push."""
    name = "s05_legend"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    hide_character(arm)
    legend_house()
    fig, farm = WK.cloaked_figure(-3.8, -1.6, rot=R(-70))
    F = lambda t: int(round((t - t0) * FPS))
    WK.keyframes(fig, "location", [(0, (-4.2, -2.6, 0)), (F(19.3), (-1.05, -1.05, 0)), (F(20.6), (-1.0, -1.0, 0)),
                                    (F(22.9), (-3.6, -3.2, 0))])
    WK.keyframes(fig, "rotation_euler", [(0, R(-55)), (F(19.3), R(-25)), (F(20.6), R(-20)), (F(21.4), R(150)), (F(22.9), R(160))], 2)
    WK.keyframes(farm, "rotation_euler", [(F(19.2), 0.0), (F(19.55), R(-40)), (F(19.85), R(105)), (F(20.6), R(30)), (F(21.3), 0.0)], 0)
    pch = WK.pouch(0, 0, 0, r=0.07, name="LegendPouch")
    toss = F(19.8)
    arc = [(toss + i, Vector((-0.7 + 0.82 * i / 8, -0.55 + 0.95 * i / 8, 1.3 + 0.7 * math.sin(math.pi * i / 9))))
           for i in range(9)]
    WK.keyframes(pch, "location", [(0, Vector((-0.7, -0.55, -3))), (toss - 1, Vector((-0.7, -0.55, -3)))] + arc +
                 [(toss + 12, Vector((0.12, 0.55, 1.36)))])
    keys = [(0, (-3.6, -6.4, 1.25), (-1.0, 0.0, 1.6)), (n - 1, (-2.5, -4.6, 1.35), (-0.4, 0.2, 1.65))]
    key_camera(cam := make_camera(30)[0], bpy.data.objects["EP_CamTarget"], keys)
    finish(name, None, cam, {"window": lambda: Vector((0, 0, 1.95))})


def sill_room(pouch_at=(0.0, 0.55), spill=True):
    """Inside the house: the window seen from the room, moonlight falling through, the pouch on the sill."""
    WK.sky(**MYRA_SKY, stars=1.0, ambient=0.12, ambient_color="#3f4b78")
    WK.moon((0.12, -1.0, 0.2), 9, "#f1e6cc", 1.8, halo=0.6)          # low in the window, behind the pouch
    WK.window_wall(0, 0, w=7.0, h=4.0, win=(1.0, 1.2), win_z=1.35, wall="#b8a483", name="SillWall", room=False)
    WK.box("InnerSill", (0, 0.62, 1.29), (1.3, 0.38, 0.06), "#a89270")
    WK.box("RoomFloor", (0, 3, -0.02), (8, 7, 0.02), "#4a3a2c")
    WK.box("RoomWallL", (-3.5, 3, 0), (0.3, 7, 4), "#7d6a52")
    for i, (x, y, w, h) in enumerate(((-6, -14, 6, 4.0), (3, -18, 7, 3.2), (11, -26, 8, 5.0), (-14, -24, 9, 3.6))):
        WK.med_house(x, y, w, 5, h, roof="tile" if i % 2 else "flat", rot=R(180), seed=300 + i, lit=0.35)
    WK.ground("paving", size=40, seg=20, bump=0.02, flat=(-20, 20, -20, 0), seed=2, z=-0.01)
    p = WK.pouch(pouch_at[0], pouch_at[1], 1.32, r=0.085, name="SillPouch")
    p.rotation_euler.z = R(25)
    if spill:
        WK.coins(pouch_at[0] + 0.14, pouch_at[1] + 0.02, 1.325, n=6, spread=0.07, seed=5)
    # moonlight falling through the window onto the sill (a real light pool, no fog geometry)
    WK.area("MoonShaft", (0.25, -1.6, 2.9), (0.0, 0.6, 1.3), 140.0, "#c4d2ee", 0.9)
    WK.light_rig((0.12, -1.0, 0.2), "#c4d2ee", 0.9, fill_dir=(0, -1, 0.4), fill_color="#ff9a52", fill_energy=0.08,
                 bounce_color="#2a2a3a", bounce_energy=0.05)
    WK.point("Hearth", (1.8, 3.6, 0.4), 30.0, "#ff8a3c", 0.6)
    WK.candle(0.62, 0.7, 1.32, h=0.1, energy=4.0, name="OilLamp")             # warm glint on the gold


def s06_sill():
    """Close: the pouch lands on the inner sill, coins spilled, moonlight; the figure's shadow is gone."""
    name = "s06_sill"
    n = nframes(name)
    scn, arm = open_asset()
    hide_character(arm)
    sill_room()
    cam, tgt = make_camera(32)
    keys = [(0, (0.55, 2.4, 1.5), (0.0, 0.3, 1.72)), (n - 1, (0.4, 1.95, 1.47), (0.0, 0.3, 1.7))]
    key_camera(cam, tgt, keys)
    finish(name, None, cam, {"pouch": lambda: Vector((0.0, 0.55, 1.42))})


def s12_pouch():
    """Close-up on the ancient pouch (match-cut source): centred, slow push. Its screen point matches s13's gift."""
    name = "s12_pouch"
    n = nframes(name)
    scn, arm = open_asset()
    hide_character(arm)
    sill_room()
    cam, tgt = make_camera(42)
    keys = [(0, (0.3, 1.75, 1.47), (0.0, 0.4, 1.56)), (n - 1, (0.22, 1.45, 1.46), (0.0, 0.4, 1.55))]
    key_camera(cam, tgt, keys)
    finish(name, None, cam, {"pouch": lambda: Vector((0.0, 0.55, 1.42))})


def s13_gift():
    """Match-cut target: a modern gift with a gold ribbon by the Christmas tree, fire glow, snow at the window.
    Same screen position and size as the pouch; slow pull back to reveal the tree."""
    name = "s13_gift"
    n = nframes(name)
    scn, arm = open_asset()
    hide_character(arm)
    WK.sky(top="#050a18", mid="#13244a", horizon="#2e4a7a", stars=0.5, ambient=0.15)
    WK.box("Floor", (0, 0, -0.02), (12, 12, 0.02), "#5a3b26")
    WK.box("Rug", (0, 0.4, 0), (3.2, 2.2, 0.012), "#6a1f26")
    WK.box("BackWall", (0, 3.0, 0), (12, 0.2, 3.2), "#3b4a5a")
    WK.box("SideWall", (-3.2, 0, 0), (0.2, 12, 3.2), "#3a4656")
    WK.box("WinGlass", (1.6, 2.88, 1.0), (1.4, 0.02, 1.5), WK.mat("#3a5f9a", 0.4, 1.2, "#5a7fb8"))
    WK.box("Mantel", (-3.0, 1.2, 0), (0.5, 1.8, 1.3), "#6b5a4a")
    WK.box("Fire", (-2.74, 1.2, 0.12), (0.05, 0.9, 0.55), WK.mat("#ff8a3c", 0.5, 12.0, "#ff8a3c"))
    WK.point("FireLight", (-2.3, 1.2, 0.5), 120.0, "#ff8a3c", 0.5)
    WK.xmas_tree(-1.3, 2.0, 2.3, seed=8, name="RoomTree")
    WK.point("TreeLight", (-1.0, 1.6, 1.2), 70.0, "#ffbd6a", 0.8)
    WK.gift_box(0.0, 0.55, 0.0, s=0.3, name="Gift")
    WK.gift_box(-0.62, 1.25, 0.0, s=0.24, paper="#1f4a3a", rot=R(20), name="Gift2")
    WK.gift_box(0.55, 1.4, 0.0, s=0.2, paper="#efe6d2", ribbon="#a3262c", rot=R(-15), name="Gift3")
    WK.light_rig((0.4, 1.0, 0.6), "#9fb4dc", 0.25, fill_dir=(1, -0.6, 0.4), fill_color="#ffcf8a", fill_energy=0.35,
                 bounce_color="#3a2a22", bounce_energy=0.15)
    cam, tgt = make_camera(60)
    keys = [(0, (0.35, -0.65, 0.42), (0.0, 0.55, 0.18)), (n - 1, (0.55, -1.25, 0.62), (-0.15, 0.85, 0.42))]
    key_camera(cam, tgt, keys)
    finish(name, None, cam, {"pouch": lambda: Vector((0.0, 0.55, 0.2))})


# ---------------------------------------------------------- Netherlands (17th c.) --
def s08_canal():
    """17th-century Dutch canal at night (light snow): VELA walks along the quay toward us, the gabled houses
    across the canal, a brick bridge, lanterns. Gentle backward track."""
    name = "s08_canal"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    winter_vela(arm)
    WK.sky(top="#02050c", mid="#0b1832", horizon="#30507e", stars=0.8, ambient=0.3, ambient_color="#3a5688")
    WK.moon((0.55, -1.0, 0.45), 12, "#efe6cf", 1.4, halo=0.45)
    snowcob = WK.mat("#9aa7b8", 0.95)
    WK.box("QuayNear", (-21.5, 0, -0.5), (43, 160, 0.5), snowcob)
    WK.box("QuayFar", (39.5, 0, -0.5), (60, 160, 0.5), snowcob)
    c = WK.canal(-9.6, -2.4, x0=-80, x1=80); c.rotation_euler.z = R(90)
    b = WK.arch_bridge(-14, -9.6, -2.4, width=4.0, rise=1.6); b.rotation_euler.z = R(90)
    rnd = random.Random(4)
    gables = ("stepped", "bell", "neck")
    y = -40.0
    k = 0
    while y < 40:
        w = rnd.uniform(4.2, 5.6)
        WK.canal_house(10.0 + 4.5, y + w / 2, w, 9.0, rnd.uniform(8.5, 12.5), gable=gables[k % 3], seed=k, lit=0.45,
                       rot=R(-90), name=f"Canal_F{k}")
        y += w + 0.05
        k += 1
    # (the near-side row is behind the camera in this side track, so it is not built)
    for i, yy in enumerate((-16, -6, 4, 14)):
        WK.lantern(2.1, yy, z=2.7, color="#ffc070", energy=50.0, seed=200 + i)
    WK.light_rig((0.55, -1.0, 0.45), "#aac0e6", 0.9, fill_dir=(-0.6, -1, 0.3), fill_color="#e9b765", fill_energy=0.2,
                 bounce_color="#4a6aa0", bounce_energy=0.25)
    cam, tgt = make_camera(24)
    polish_lights(arm, cam, face_energy=40.0, index_energy=10.0)
    shot = body(arm, [("VELA_walk", 0, 3)], [(0, -35)], n)
    perform(arm, shot, t0, t1, [(0, 99, "curious")], [(0, 99, "camera")], (0.4, 4.0), n, gestures="walking")
    keys = []
    for f in (0, n - 1):                      # side track from the near quay, looking across the canal at the gables
        p = root_pos(arm, f)
        keys.append((f, Vector((-4.6, p.y - 1.2, 1.7)), Vector((8.0, p.y + 3.2, 2.6))))
    key_camera(cam, tgt, keys)
    finish(name, arm, cam)


# --------------------------------------------------------------- New York, 1820s --
def study(candle_e=6.0):
    """A New York study, 1820s, night: panelled walls, a snowy window, a bookcase, desk, candle, open book."""
    WK.sky(top="#050a18", mid="#13244a", horizon="#2e4a7a", stars=0.4, ambient=0.1)
    WK.box("StudyFloor", (0, 0, -0.02), (10, 10, 0.02), "#3e2a1c")
    WK.box("StudyBack", (0, 1.4, 0), (10, 0.2, 3.2), "#3a2c24")
    WK.box("StudyWin", (1.25, 1.28, 1.05), (1.0, 0.02, 1.3), WK.mat("#30528a", 0.4, 0.9, "#4a6ea8"))
    WK.box("StudyWinBar", (1.25, 1.26, 1.05), (0.05, 0.02, 1.3), "#2a1d15")
    WK.box("StudyWinBar2", (1.25, 1.26, 1.7), (1.0, 0.02, 0.05), "#2a1d15")
    WK.box("Shelf", (-1.6, 1.15, 0), (1.6, 0.35, 2.3), "#4a2e1d")
    rnd = random.Random(3)
    for r in range(4):
        x = -2.35
        while x < -0.9:
            wb = rnd.uniform(0.04, 0.09)
            WK.box(f"Bk{r}_{int(x * 100)}", (x + wb / 2, 1.05, 0.25 + r * 0.52), (wb, 0.2, rnd.uniform(0.28, 0.4)),
                   rnd.choice(("#5a1f1a", "#2a3a2a", "#6b4a26", "#2a2a40", "#7a5a2a")))
            x += wb + 0.006
    WK.desk(0, 0.2, w=1.5, d=0.75, h=0.78)
    WK.open_book(0.05, 0.2, 0.78, w=0.44, d=0.31, rot=R(4), name="Book")
    WK.candle(0.5, 0.36, 0.78, energy=candle_e)
    WK.box("Inkwell", (-0.42, 0.42, 0.78), (0.07, 0.07, 0.06), "#141821")
    bm = bmesh.new(); WK.cone(bm, 0, 0, 0, 0.32, 0.012, 4); q = WK.obj("Quill", bm, [WK.mat("#efe6d2")])
    q.location, q.rotation_euler = (-0.4, 0.42, 0.84), (R(-30), R(10), R(20))
    WK.light_rig((0.3, 1.0, 0.5), "#9fb4dc", 0.35, fill_dir=(-1, -0.4, 0.3), fill_color="#ffb066", fill_energy=0.15,
                 bounce_color="#2a2018", bounce_energy=0.1)
    WK.area("DeskWarm", (0.6, 0.0, 1.7), (0.05, 0.22, 0.8), 7.0 * candle_e / 10, "#ffb066", 0.8)


def s10_book():
    """Over-the-shoulder: VELA leans over an 1820s book by candlelight (inspect), the ink reindeer will rise
    from the page (Remotion, anchored to the page corners)."""
    name = "s10_book"
    t0, t1 = SHOTS[name]
    n = nframes(name)
    scn, arm = open_asset()
    winter_vela(arm)
    study(16.0)
    cam, tgt = make_camera(35)
    polish_lights(arm, cam, face_energy=26.0, index_energy=8.0)
    shot = body(arm, [("VELA_idle_breathe", 0), ("VELA_inspect", 4)], [(0, 180)], n)
    perform(arm, shot, t0, t1, [(0, 99, "analytical")], [(0, 99, (0.0, -0.08))], (0.05, -0.55), n)
    keys = [(0, (1.35, -2.45, 2.05), (0.0, 0.2, 0.95)), (n - 1, (1.1, -2.1, 1.92), (0.02, 0.2, 0.92))]
    key_camera(cam, tgt, keys)
    pc = [(-0.23, 0.06), (0.23, 0.06), (0.23, 0.36), (-0.23, 0.36)]
    pts = {f"page{i}": (lambda x=x, y=y: Vector((x + 0.05, y, 0.83))) for i, (x, y) in enumerate(pc)}
    finish(name, arm, cam, pts)


def s11_page():
    """Close, nearly top-down on the open book: the page is the canvas for the ink sleigh and the Santa figure."""
    name = "s11_page"
    n = nframes(name)
    scn, arm = open_asset()
    hide_character(arm)
    study(10.0)
    cam, tgt = make_camera(40)
    keys = [(0, (0.12, -0.12, 1.62), (0.05, 0.22, 0.8)), (n - 1, (0.1, -0.05, 1.5), (0.05, 0.22, 0.8))]
    key_camera(cam, tgt, keys)
    pc = [(-0.23, 0.065), (0.23, 0.065), (0.23, 0.355), (-0.23, 0.355)]
    pts = {f"page{i}": (lambda x=x, y=y: Vector((x + 0.05, y, 0.83))) for i, (x, y) in enumerate(pc)}
    finish(name, None, cam, pts)


BUILDERS = {k: globals()[k] for k in SHOTS if k in globals()}

if __name__ == "__main__":
    main(globals())
