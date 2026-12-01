# Asset library — reusable production assets

A catalogue of what exists and where it lives. Detailed rig controls and the action list are in [`characters/vela/README.md`](../characters/vela/README.md). Workflows are in [PRODUCTION_HANDOFF.md](PRODUCTION_HANDOFF.md) §7.

🔒 = locked or approved. Don't modify without explicit approval.

## Character
| Asset | Path | Notes |
|---|---|---|
| 🔒 VELA reference sheets + original builder | `characters/archivist/` | The design source of truth (read-only) |
| 🔒 **VELA production rig (current)** | `characters/vela/vela_v3.blend` | Both outfits (`root["outfit"]` 0 = Archivist, 1 = Observer); face, lip-sync, IK, coat, cape and Index controls |
| 🔒 Earlier approved rigs | `characters/vela/vela_base.blend` (Stage 1), `vela_v2.blend` (Stage 2) | History; use v3 |
| 🔒 Approved snapshots | `characters/vela/backup/stage{1,2,3}_approved/` | Never edit |
| **Wardrobe variations** (non-destructive) | `characters/vela/vela_wardrobe.py` | `winter_observer(arm)`: midnight coat, crimson lining, antique-gold trim, fur collar (Archive 003). Material copies + new parts; the master is never saved. Turnaround check: `characters/vela/previews/winter/` |
| Rig builder + modules | `characters/vela/vela_rig.py`, `vela_observer.py`, `vela_index.py`, `vela_actions.py`, `vela_actions3.py` | Rebuild the rig only for an approved change |

**Animation actions**, authored at 24 fps and played ×1.25 at 30 fps (full list and controls in the [VELA README](../characters/vela/README.md)):

| Group | Actions |
|---|---|
| Locomotion | idle/breathe, walk, walk start/stop, run, jog, stepping turn |
| Poses | sit down, crouch |
| Exploring | look around, look up, inspect |
| Objects | pick/hold/place (hand IK) |
| Reactions | discovery, startle |
| Interfaces | holographic interface |
| Narration layers | talk arms (standing and walking), talk head |
| Library poses | 9 expressions, 6 sheet gestures, 7 hand poses |
| The Index | scan, hologram, react, to-palm |

## Character tools (Python)
| Tool | Path | Use |
|---|---|---|
| NLA stacking, root and secondary bakes | `characters/vela/vela_motion.py` | `build_nla(..., time_scale=1.25)`, `bake_root_motion` (foot-locked travel), `bake_secondary` (coat, cape, satchel), `walk_to`, `attach_prop`, `index_fly_to`, `outfit_transform`, `measure_foot_slip` |
| Audio-driven lip sync | `characters/vela/vela_lipsync.py` | Narration audio + word timings → Rhubarb X/A–H cues; `load_rhubarb_json()` for real Rhubarb |
| Performance layers | `characters/vela/vela_perform.py` | `perform(...)` builds mouth, blink, eyes, head, face and arms layers by tone; `add_tracks` |

## Episode production kit (`production/`)
| Asset | Path | Use |
|---|---|---|
| **epkit** (shared Blender shot toolkit) | `production/blender/epkit.py` | `configure`, `open_asset`, `night_env`, `make_camera`, `key_camera`, `polish_lights`, `body`, `perform`, `present_arms`, `finish` (grounding, rim light, moon detail, plate JSON, render settings), `water`, `space_world`, `space_scene`, `mountains`, `render`, `main` |
| **worldkit** (environment builders) | `production/blender/worldkit.py` | `sky`, `moon`, `ground`, `light_rig`/`sun`/`point`/`area`, `index_light`; winter (`house`, `pine`, `lantern`, `xmas_tree`); Mediterranean (`med_house`, `rock_tomb_cliff`, `theatre`, `basilica`, `cypress`, `olive_tree`); Dutch (`canal_house` stepped/bell/neck, `canal`, `arch_bridge`); props (`desk`, `open_book`, `candle`, `pouch`, `coins`, `gift_box`, `window_wall`, `cloaked_figure`); `keyframes`. All objects are named `ENV_*` |
| **synth** (original audio) | `production/audio/synth.py` | Instruments (`celesta`, `bell`, `pluck`, `pad`, `drone`), ambience and SFX (`wind`, `sleigh_bells`, `whoosh`, `sparkle`, `coins`, `thump`, `tick`, `crackle`), `Mix`, `reverb`, `voice_envelope` + `duck`, `normalize`, `write_wav` |
| Polish helpers | `production/blender/polish.py` | `detail_moons`, `flatten_play_area`, `midground`, `ground_vela`, `add_rim` |
| Atmosphere post | `production/blender/post.py` | Depth haze + gentle bloom (no Blender compositor needed) |
| Narrator medallion | `production/blender/medallion.py` | VELA portrait per mouth shape + blink; `VELA_WARDROBE=<fn>` wears a wardrobe variation |
| **Episode template** | `production/episode-template/` | `episode.ts` config, generic Remotion components (`CaptionsVela`, `ChromeVela`, `EndCard`, `FilmVela`, `Labels` with `SAFE`/`Label`/`Note`/`Headline`/`fade`, `Plate`, `SafeCheck`, auto-loading `plates.ts`), `blender/shots.py` skeleton, `make_episode.sh` |
| QA | `production/qa/qa_shots.py <episode> <shot|all>` | Foot/ground gap, Index-to-lens distance, face inside the safe area |

## Render, assembly and asset tooling
| Asset | Path | Use |
|---|---|---|
| Resumable renderer | `production/render/render_manager.py` | `render` (per frame, verified, manifest, resume; CPU/HIP/HIP RT/CUDA/OptiX; JSON profiles), `status`, `verify` |
| Recoverable assembly | `production/render/assemble.py` | Remotion in verified chunks + WAV + FFmpeg concat and delivery encode |
| Benchmark harness | `production/render/benchmark.py` | Seconds/frame and PSNR vs a reference across render variants |
| Episode QA | `production/qa/qa_episode.py` | Report + contact sheet (plates, fps, stream, decode, peak, speech-to-bed, faces) |
| Asset manifest + tool | `assets/manifest.json`, `production/assets/asset_tool.py` | Provenance, licence policy, credits, fetchers (CC0 samples, Poly Haven, ambientCG, Freesound) |
| **Recorded CC0 instruments** | `assets/cache/samples/` (git-ignored; `asset_tool.py fetch-samples`) | VSCO 2 CE + VCSL: string sections (sustain, tremolo, pizzicato), harp, flute, horn, piano, glockenspiel, hand chimes, mark trees, bell tree, frame drum; played by `synth.Sampler` |
| Windows render PC scripts | `tools/windows/setup.ps1`, `tools/windows/archive.ps1` | Setup (pinned, verified Blender) and sync/build/render/status/post/assemble/bench/backup |

## Covers / thumbnails
| Asset | Path | Use |
|---|---|---|
| Cover generator (Archive 002) | `videos/archive-002-vela/cover/cover.py` + `compose.py` | `cover.py` builds a single still with epkit: VELA posed with an action at a chosen frame, the camera by `CAM`/`AIM`/`LENS`, the Index nudged off her face (`INDEX_OFF`), sky objects placed **by screen position** (`MOONS`), a light along her gaze, and occluding rocks hidden. It renders beauty and mist and applies the kit post. `compose.py` adds the night sky gradient, stars, moon glows, far-ridge haze, vignette, grain, the gold hairline frame and the title type, then writes 9:16 and 3:4 PNGs. Copy and adapt both per episode. |

## Archive 003 Remotion overlays (reusable patterns)
`videos/archive-003-before-santa/src/a003/`:
- `Snow`: deterministic layered snowfall
- `SleighCross`: silhouette across a plate point
- `Unmask`: an Index hologram anchored to the exported Index point, whose parts dissolve on words
- `IrisIn`: a circular Index transition
- `MapScene`: an illustrative low-poly map, with `mapdata.ts` (Europe, the Mediterranean, the Atlantic, eastern North America), routes and nodes
- `TimelineScene`: a myth card plus a vertical timeline
- `InkLift` and `InkPage`: ink drawings anchored to the book-page corners
- `PlaceLabel`, `LegendTag`
- `shapes.tsx`: original faceted silhouettes (Santa, bishop, reindeer, sleigh)

## Environment builders (from the approved PoC, imported by epkit)
`videos/vela-poc-archive-002/build_poc.py` provides:
- `build_world` (night gradient + stars)
- `build_ground` (faceted terrain)
- `build_sky_moons` (two moons + halos)
- `build_sim` (projection dais, faceted Earth with clouds and atmosphere, two moons on orbit rings)
- `build_tide_viz` (tidal bulge + gravity lines bound to the Index)
- `build_lights`, `glow_sprite`, `faceted_sphere`, `mat_basic`, `mist_mode`

Treat it as a stable dependency and don't change its functions' behaviour. Episode-only builders (city, seawall, turtles, eclipse, meteors, collision) live in [`videos/archive-002-vela/blender/shots.py`](../videos/archive-002-vela/blender/shots.py) and can be copied into a new episode.

## Remotion scenes and branding
| Asset | Path | Notes |
|---|---|---|
| 🔒 Original Archive 002 scenes (`Coast` open/bright/end, `Orbits`), parts (`Earth`, `Moon`, `Stars`, `Ocean`, `CloudBank`, `MoonPath`, `OrbitRing`, `TideShell`) | `videos/archive-002-vela/src/scenes`, `src/three` | Copied from the original branch; keep unchanged. Reuse them by importing. |
| `OrbitsVela` | `videos/archive-002-vela/src/vela/OrbitsVela.tsx` | The tide diagram with mobile-sized labels |
| Theme (palette, fonts, easing, `sec`) | `videos/archive-002-vela/src/theme.ts` | Copy into each new episode |
| Fonts, grain | `videos/archive-002-vela/public/fonts`, `public/grain.png` | Copy into each new episode |
