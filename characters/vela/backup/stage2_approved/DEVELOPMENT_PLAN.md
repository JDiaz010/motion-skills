# VELA — Character Development Plan

The source of truth is `../archivist/vela_ref01_turnaround.png` and `../archivist/vela_ref02_performance.png`.
Those sheets, the original builder `../archivist/build_archivist.py` and the blockout `.blend` are **never modified**.
Everything here imports the builder read-only, so the geometry, proportions, palette and face stay identical to the sheets.

## Reference review: what is locked
| Element | Locked spec (from the sheets) |
|---|---|
| Proportions | ≈1.79 m to top of bob, 5.4 heads, head 33 cm; A-pose rest; shoulder 1.36 · belt 1.00 · hem 0.775 · knee 0.47 |
| Face | 8-point head section with a flat face plane; flat card eyes with a highlight, wedge brows, card mouth, wedge nose |
| Hair | Chunky square bob that sits behind the face plane in profile; blunt two-notch bangs; cyan streak over her LEFT brow |
| Glasses | Brass rims, **8-sided** (low-poly round), bridge and temples |
| Outfit | Teal hip-length field jacket, stand collar open to a cream V, dark placket, brass buttons, mustard belt and cuffs, hexagon Archive pin on the left chest, diamond Archive sigil on the back, pocket flap |
| Kit | Leather cross-body strap (L shoulder → R hip), satchel with a brass clasp and a glowing index card, brown boots with dark soles |
| The Index | Cyan emissive octahedron with a brass octagonal ring, floats off her right shoulder |
| Palette | 13 sRGB swatches on REF 01 (`PALETTE` in the builder) |
| Style | Flat-shaded low poly, Freestyle outline `#1A1424`, about 2.2k tris |

## Environment findings (checked before starting)
- **Blender:** headless `bpy` 5.2.5 in a cloud container; no Blender app and no live Blender connection. All work is scripted and saved as `.blend` files you can open in Blender 4.4+ / 5.x.
- **ElevenLabs:** no narration files or credentials are present. The lip-sync pipeline is built against the Rhubarb A–H/X mouth set so any narration WAV can drive it when it arrives.
- **Motion Skills:** only the index repo is here; no packs are installed. Typography, diagram and transition work will need e.g. `npx skills add iart-ai/motion-design-skills` when we reach episode production.
- **Existing Archive projects:** none in this repo besides `characters/archivist/`, which stays untouched.

## Rig architecture
- **One armature `VELA_Rig`.** The deform bones mirror the sheet's rig map: root › hips › spine › chest › neck › head; chest › upper_arm › forearm › hand › fingers / finger_index / thumb; hips › thigh › shin › foot.
- **Rigid weights, as the sheet specifies.** Joints are hidden by the pads, cuffs, belt and boot tops. The only blended areas are the jacket skirt (hips ↔ thighs) and the bottom rings of the upper arm and thigh, so they stay closed when bent.
- **Face, as 2.5D replacement animation.** The eye-shape and mouth-shape cards are swapped by integer controls on the `face` bone. Bones handle brows (raise and angle), eye position, a shared `look` control and blink (`blink_L` / `blink_R`, 0–1).
- **Lip sync.** There are 9 Rhubarb visemes (X, A–H) plus 8 expression mouths, all on one `mouth` control.
- **The Index.** `index_ctrl` follows the root and carries controls for `to_palm_L`, `to_palm_R`, `glow`, `bob` and `spin`. `index_mesh` hovers and spins by driver. Its material is separate so it can glow without affecting the pin or the card.
- **Independent meshes per wardrobe piece.** `VELA_Body`, `VELA_Hair`, `VELA_Glasses` and the face cards are shared by every outfit. The Archivist outfit pieces are separate meshes, each in its own collection, so they can be swapped.

## Stages
| # | Stage | Contents | Status |
|---|---|---|---|
| 1 | **Base model + rig + essentials** | Rigged base `.blend`, face and lip-sync controls, hands, Index controls; idle, walk, narrate layer, expressions, sheet gestures | **approved**, backed up in `backup/stage1_approved/` |
| 2 | **Observer coat + motion refinements + Index interactions** | Hybrid-rigged Observer coat (wind, drama, thigh follow, flex drape, baked secondary); relaxed walk with pelvis/shoulder rotation and a stable head; satchel secondary; foot-locked root motion; 192f idle; conversational talk layers; walk start/stop, turn, sit, crouch; Index follow-body, scan, hologram, pulse | **in review** |
| 3 | Rest of the locomotion + interaction library | Run, look-around, point/present variants, inspect, pick-up (IK hand targets), environment interaction, discovery reactions, Index hand-off/summon variants | next |
| 4 | Render presets | Original low-poly · 2.5D cel · flat 2D cartoon · cinematic stylized · holographic · scientific wireframe, as scene/material presets on one asset | after 3 |
| 5 | The Index FX kit (rest) | Transition wipe, wardrobe-transform burst, richer hologram content, event reactions | after 4 |
| 6 | Expedition · Astral · Projection outfits | Built when episodes need them | on demand |
| 7 | Episode integration | Lip sync from ElevenLabs WAVs (Rhubarb → `mouth` keys), Motion Skills overlays, shot templates | per episode |

Each stage ends with low-res previews for approval before anything is finalized.

## Layering rules (so animations combine)
- Locomotion actions key the body only (the hips carry the vertical bob). The **root carries travel** and is animated per shot.
- Narration and gesture layers key only the arms, neck and head, and sit on an NLA track above the locomotion.
- Expression actions key only the face controls and brow/eye bones; lip sync keys only `mouth`. Face, upper-body gesture and locomotion layers stack without fighting.

## Layering rules: Stage 2 additions
- **Root travel is never keyed by hand.** `vela_motion.bake_root_motion()` derives it from the planted foot, so walks, starts, stops and turns don't slide.
- **Standing actions pin the stance:** the feet keep the standing relationship and weight shifts move the hips. Start walking from an idle **at a loop boundary** (idle frame 0/192 equals the stand pose). Crossfading from mid-idle into a walk can slide a foot by about 3 cm.
- **Coat panels and the satchel** get secondary motion from `vela_motion.bake_secondary()` after the root bake. Wind lives on `coat_ctrl` and is live, not baked.
- **Full cloth is optional:** `vela_motion.enable_cinematic_cloth()` for special shots only.
