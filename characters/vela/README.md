# VELA — production character asset

**The official design source is `../archivist/` (reference sheets + original builder), which is never modified.**
This folder holds the rigged, reusable character built from it. See `DEVELOPMENT_PLAN.md` for the stages.

| File | What |
|---|---|
| `vela_v2.blend` | **Stage 2 (approved):** rig with both outfits (`root["outfit"]`: 0 Archivist, 1 Observer), the full action library and the Index FX |
| `vela_base.blend` | Stage 1 (approved); also preserved in `backup/stage1_approved/` together with its scripts and previews |
| `vela_rig.py` | Builds the asset from the official builder: `python vela_rig.py build vela_v2.blend` |
| `vela_observer.py` · `vela_index.py` · `vela_actions.py` | Observer coat, Index interaction rig, action library |
| `vela_motion.py` | Shot tools: NLA stacking, foot-locked root motion, coat/satchel secondary bake, follow cam, optional cloth |
| `vela_preview2.py` · `vela_review2.py` | Stage 2 test renders, review sheet and GIFs (`previews/stage2/`) |

## Using the rig (`VELA_Rig`)
- **Bone collections:** Body, Fingers, Face, Index, Coat, Props (Mechanics is hidden).
- **Outfit:** `root["outfit"]`: 0 = The Archivist, 1 = The Observer. The body, hair, glasses, face, trousers, boots and the Index are shared.
- **Face (`face` bone):**
  - `mouth`: 0 X_rest · 1 A_mbp · 2 B_teeth · 3 C_open · 4 D_wide · 5 E_round · 6 F_pucker · 7 G_fv · 8 H_l (Rhubarb lip-sync set), then 9 smile · 10 laugh · 11 o · 12 smirk · 13 side · 14 frown · 15 firm · 16 talk
  - `eyes_L` / `eyes_R`: 0 open · 1 wide · 2 squint · 3 happy · 4 closed · 5 soft
  - `blink_L` / `blink_R`: 0–1
  - Bones: `brow.*`, `eye.*`, `look`
- **The Index (`index_ctrl`):**
  - `follow_body`: ride the chest for sit, crouch and run
  - `to_palm_L` / `to_palm_R`, `glow`, `bob`, `spin`
  - `scan`: beam and ring onto `index_target`, which you move to the object
  - `holo`: hologram panel on `index_holo`; swap the packed placeholder image per episode
  - `pulse`: reaction
- **Observer coat (`coat_ctrl`):**
  - `wind`, `wind_dir` (direction the coat is blown toward), `gust` (live)
  - `follow_legs`
  - `secondary`, `stiffness` (read by the secondary bake)
  - Animators can key `coat_XX.01/.02` on top.

## Actions
| Action | Use |
|---|---|
| `VELA_idle_breathe` (192f loop) | Breathing, a weight shift R→L→R, a posture settle, irregular blinks, glances |
| `VELA_walk` (24f) | Relaxed presenter walk, in place: pelvis yaw and roll, counter-rotating shoulders, stable head |
| `VELA_walk_start` / `VELA_walk_stop` | Transitions from and to the idle stand pose |
| `VELA_turn_step_L` | Stepping turn; rotate the root in the shot (feet stay locked by the root bake) |
| `VELA_sit_down`, `VELA_crouch_down` | Sit and crouch from standing |
| `VELA_layer_talk_arms` (standing) / `VELA_layer_talk_arms_R` (walking) | Conversational hands with pauses (REPLACE layer) |
| `VELA_layer_talk_head` | Head beats, look at the object then back to camera, blinks, brows, placeholder mouth (COMBINE layer) |
| `VELA_index_scan`, `VELA_index_holo`, `VELA_index_react`, `VELA_index_to_palm_L` | Index interactions |
| `VELA_expr_*`, `VELA_gest_*`, `VELA_hand_*`, `VELA_ref_Apose` | Approved Stage 1 library, unchanged |

## A shot, in code
```python
import vela_motion as VM
VM.build_nla(arm, [[("VELA_walk_start", 0), ("VELA_walk", 12, 2), ("VELA_walk_stop", 60), ("VELA_idle_breathe", 80)],
                   [("VELA_layer_talk_arms", 84, 1, "REPLACE", 10, 12)],
                   [("VELA_layer_talk_head", 0, 1, "COMBINE")]])
VM.set_root_yaw_keys(arm, [(0, -30)])
VM.bake_root_motion(arm, 0, 272)      # travel from the planted foot
VM.bake_secondary(arm, 0, 272)        # coat panels + satchel
```

## Stage 3 (approved): `vela_v3.blend` is the current production asset
`vela_v2.blend` (both approved outfits) and Stage 1 stay untouched; snapshots are in `backup/`.

| New | Use |
|---|---|
| `VELA_run` (16f) / `VELA_jog` (20f) | In place; `bake_root_motion` handles the flight phase (≈3.4 m/s and 1.8 m/s) |
| `VELA_look_around`, `VELA_look_up` | Survey a space; gaze up at structures or the sky (holds on the last key) |
| `VELA_inspect` | Lean in, head tilts, point at a detail, hand to chin |
| `VELA_pick_hold_place` | Right-hand IK reach, grasp, lift, inspect, place. Carry the object with `vela_motion.attach_prop(obj, arm, "prop.R", 31, 97, f0, f1)` |
| `VELA_react_discovery`, `VELA_react_startle` | Discovery (open, lifted) and unexpected event (quick recoil) |
| `VELA_holo_interact` | Tap, tap, swipe, two-hand pinch-open on a hologram |
| `vela_motion.walk_to()` | Plans start → walk cycles → stop toward a target and returns the start mark so she lands exactly `stop_short` from it |
| IK | `hand_ik.L/R` (`["ik"]` 0–1), `elbow_pole.L/R`, sockets `prop.L/R` |
| Cape | `cape_FL/BL/BR/FR` get subtle secondary from `bake_secondary` |

**Narration performance** (`vela_lipsync.py`, `vela_perform.py`):
- `perform(arm, audio, words, tones=[(t0, t1, "curious" | "analytical" | "respectful" | "cautious" | "expressive")], looks=[(t0, t1, "camera" | "up" | ... | (x, z))], gestures="standing" | "walking" | "none")` builds six independent NLA layers: mouth, blink, eyes, head, face and arms.
- Lip sync is driven by the actual audio. Mouth openness, nods, brow accents and gesture size all scale with the tone.
- Gestures have a cooldown and rotate between variants, so nothing repeats.

**The Index** (`index_ctrl` properties):
- `waypoint`: navigation marker, plus `vela_motion.index_fly_to()`
- `identify`: ID card; set its text with `vela_index.set_idcard()`
- `diagram`: shows any hologram bound with `vela_index.bind_to_index()`
- `transition`: expanding holographic shell for scene changes
- `transform`: outfit sweep, via `vela_motion.outfit_transform(arm, frame, to_outfit)`
- `insignia`: lights her Archive pin, sigil and clasp gems

## Layering contract (keep it)
- The base track (REPLACE) carries the body. The arms layer is REPLACE; the head layer is COMBINE. Expressions and lip sync drive only the face.
- **Root travel is never keyed by hand.** `bake_root_motion()` derives it from the planted foot (measured slip 0–1 mm). Its planted-foot switch uses hysteresis `hyst = 0.012`, so pelvis roll doesn't flip the foot a frame early.
- Start walking from an idle **at a loop boundary** (idle frame 0 or 192). A mid-idle crossfade slides a foot by about 3 cm.
- `walk_to` works in whole 1.132 m cycles. It returns `start_xy`; pass that to `bake_root_motion(start=...)` so she lands on the mark.
- Weights are rigid per part, blended only at the jacket skirt, elbows and knees (the sheet's rig notes).
- Tone (`vela_perform.TONES`) changes intensity only: mouth openness, nods, brow accents, gesture size and blink rate.
- In episode shots, `epkit.polish_lights` adds a `LIMIT_DISTANCE` constraint that keeps the Index at least 1.4 m from the camera.

## Status
- Stages 1–3 are approved, with snapshots in `backup/stage{1,2,3}_approved/`.
- **Use `vela_v3.blend` for production.** In 30-fps episodes, stack actions with `vela_motion.build_nla(..., time_scale=30/24)`.
- Full project status, workflows and next steps: `../../docs/PRODUCTION_HANDOFF.md`.
