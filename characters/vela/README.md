# VELA — production character asset

**The official design source is `../archivist/` (reference sheets + original builder), which is never modified.**
This folder holds the rigged, reusable character built from it. See `DEVELOPMENT_PLAN.md` for the stages.

## Stage 1 (in review)
| File | What |
|---|---|
| `vela_base.blend` | Rigged VELA in the Archivist outfit, with the action library (open in Blender 4.4+ / 5.x) |
| `vela_rig.py` | Rebuilds `vela_base.blend` from the official builder: `python vela_rig.py build vela_base.blend` |
| `vela_preview.py` | Low-res test renders: `python vela_preview.py vela_base.blend out/ [turn face gestures deform walk idle narrate]` |
| `previews/` | Review sheet and GIFs (walk, walk+narrate, idle) |

### Using the rig (`VELA_Rig`)
- **Bone collections:** Body, Fingers, Face, Index (Mechanics is hidden).
- **`face` bone properties:**
  - `mouth`: 0 X_rest · 1 A_mbp · 2 B_teeth · 3 C_open · 4 D_wide · 5 E_round · 6 F_pucker · 7 G_fv · 8 H_l (Rhubarb lip-sync set), then 9 smile · 10 laugh · 11 o · 12 smirk · 13 side · 14 frown · 15 firm · 16 talk
  - `eyes_L` / `eyes_R`: 0 open · 1 wide · 2 squint · 3 happy · 4 closed · 5 soft
  - `blink_L` / `blink_R`: 0–1
- **Face bones:** `brow.L` / `brow.R` (move = raise, roll = angle), `eye.L` / `eye.R`, and `look` (both eyes follow, clamped to the face plane).
- **`index_ctrl`:** move it to place the Index (it follows `root`). Properties: `to_palm_L` / `to_palm_R` (0–1 fly to the palm), `glow`, `bob`, `spin`.
- **Meshes:** `VELA_Body`, `VELA_Hair`, `VELA_Glasses` and the `FACE_*` cards are shared by every outfit. Each `ARC_*` piece lives in `OUTFIT_Archivist`, so outfits can be swapped by collection.
- **Actions:**
  - `VELA_idle_breathe` (96f loop) and `VELA_walk` (24f in-place loop; root speed = custom property `stride_m_per_24f` / 24).
  - `VELA_layer_narrate`: upper body + mouth only. Put it on an NLA track above locomotion.
  - `VELA_expr_*` (face only), `VELA_gest_*` (sheet gestures), `VELA_hand_*` (hand poses) and `VELA_ref_Apose`.
- **Layering:** locomotion = body; narrate/gesture = arms, neck and head; expressions and lip sync = face. Root travel is per shot.
