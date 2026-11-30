# The Unknown Archive × VELA — production handoff

The single source of truth for continuing production in a new session. Read it fully before changing anything.
Last updated after the cinematic polish pass (commit `ecd5c04`), branch `claude/magical-brahmagupta-r19qev`.

---

## 1. Where things stand (summary)
| Area | Status |
|---|---|
| VELA character design (reference sheets) | **Approved, final.** Do not redesign. |
| Stage 1: rigged base model, face, lip-sync controls, Index controls, essential actions | **Approved** (`backup/stage1_approved/`, commit `20bd8f6`) |
| Stage 2: Observer coat, refined walk/idle/narration, foot-locked root motion, Index scan/hologram | **Approved** (`backup/stage2_approved/`, commit `2f8d5aa`) |
| Stage 3: exploration/interaction library, audio-driven performance, Index expansion, PoC | **Approved** (`backup/stage3_approved/`, commit `aacbf66`) |
| Archive 002 proof-of-concept (14.7 s vertical) | **Approved** as artistic direction (`videos/vela-poc-archive-002/`) |
| **Archive 002 full episode with VELA** | Creative direction, scene structure, VELA, the Index and branding were **approved**. A **cinematic polish pass** was then done (commit `ecd5c04`). Its new 540×960 preview (`videos/archive-002-vela/previews/archive002_vela_preview_540x960.mp4`) is **awaiting approval** before the final 1080×1920 render, which has **not** been done. |
| Character-library expansion (stages 4–6: render presets, more FX, new outfits) | **Paused.** Only build what an episode needs. The user's priority is finishing Archive 002. |

## 2. Rules (from the user's approvals)
1. **Never redesign VELA**: not her face, proportions, low-poly geometry, palette, hair, glasses or either approved outfit.
2. **Never modify approved assets**: `characters/archivist/*` (the reference sheets and original builder) and everything under `characters/vela/backup/`.
3. **The original Archive 002 is read-only**: branch `claude/zen-mayer-1ts8am`, folder `videos/archive-002-the-second-moon/`. Work only in the working copy `videos/archive-002-vela/`.
4. Preserve the original script, ElevenLabs narration, branding and strongest original visuals.
5. Don't replace working systems unnecessarily. Don't make full cloth simulation the default for the coat. Keep it low-poly, not photorealistic.
6. Generate **low-res previews for approval** before any final render. Work in stages.
7. Develop on `claude/magical-brahmagupta-r19qev`. Push to no other branch without explicit permission, and never force-push.

## 3. VELA: approved design (locked)
- **Source of truth:** `characters/archivist/vela_ref01_turnaround.png` (turnaround, palette, rig notes) and `vela_ref02_performance.png` (expressions, walk, gestures). The procedural builder is `characters/archivist/build_archivist.py` (imported read-only by every later stage).
- **Look:** low-poly, flat-shaded 2.5D, with a Freestyle ink outline (`#1A1424`) on VELA and the Index only. About 1.79 m tall (5.4 heads), roughly 2.2k tris.
- **Face:** an 8-point head section with a flat face plane, flat-card eyes with a highlight, wedge brows and nose, a card mouth, and **8-sided brass glasses**. That's the approved low-poly "round"; the user's brief said round, and the sheets win.
- **Hair:** a chunky dark plum bob that sits behind the face plane in profile, blunt bangs with two notches, and a teal-cyan streak over her LEFT brow.
- **Palette (sRGB):**

  | Element | Hex |
  |---|---|
  | Skin | `#B87A58` |
  | Hair | `#2B1F35` |
  | Streak | `#38B7B0` |
  | Archive Cyan (glow) | `#4FE3D6` |
  | Jacket teal | `#1F5D66` |
  | Jacket shadow | `#163F47` |
  | Mustard | `#E2A93B` |
  | Cream | `#EFE3CC` |
  | Trousers | `#2E3142` |
  | Boots | `#7B4A2C` |
  | Leather | `#8A5232` |
  | Brass | `#C9A24B` |
  | Line | `#1A1424` |

- **Outfit 1, The Archivist** (`root["outfit"] = 0`):
  - teal hip-length field jacket with a stand collar open to a cream V, dark placket and brass buttons
  - mustard belt and cuffs
  - Archive pin (cyan hexagon) on the left chest, and the diamond sigil on the back
  - pocket flap, leather cross-body strap and satchel (with a glowing card), brown boots
- **Outfit 2, The Observer** (`root["outfit"] = 1`), approved in Stage 2:
  - long charcoal coat (`#2B2D35`) below the knee, deep-teal lining (`#163F47`), gold (mustard) trim and belt
  - a short cloak-style shoulder cape, and a high collar that leaves the face visible
  - restrained cyan: the pin, the belt-clasp gem and the back-sigil gem
  - the satchel is kept, worn higher
- **Future outfits (not built):** The Expedition, The Astral (spacesuit), and The Projection (holographic). Build these only when an episode needs one.

## 4. The rig and animation library (`characters/vela/vela_v3.blend`)
- **Armature `VELA_Rig`, bone collections:** Body, Fingers, Face, Index, Coat, Props, IK, and Mechanics (hidden). Weights are rigid per part, blended only at the jacket skirt, elbows and knees, as the sheet's rig notes specify.
- **Face (`face` bone properties):**
  - `mouth`: 0–8 are the Rhubarb set X, A–H; 9–16 are the expression mouths smile, laugh, o, smirk, side, frown, firm, talk
  - `eyes_L` / `eyes_R`: 0–5 = open, wide, squint, happy, closed, soft
  - `blink_L` / `blink_R`: 0–1
  - bones `brow.*`, `eye.*`, and `look` (moves both eyes)
- **Coat (`coat_ctrl`):** `wind`, `wind_dir`, `gust` (live drivers), `follow_legs`, plus `secondary` and `stiffness` (read by the secondary bake). The four lower panels `coat_{FL,BL,BR,FR}.01/.02` follow the thighs and drape in deep flexion. The four cape bones `cape_*` get subtle secondary motion.
- **Hand IK:** `hand_ik.L/R` (property `ik` 0–1), with poles `elbow_pole.*` and prop sockets `prop.L/R`.
- **Actions** (authored at **24 fps**):

  | Group | Actions |
  |---|---|
  | Stage 1 reference | `VELA_ref_Apose` |
  | Expressions | `VELA_expr_{neutral, smile, delight, surprise, skeptical, thinking, concern, determined, talking}` |
  | Sheet gestures | `VELA_gest_{welcome, look_there, explain, reveal_index, thinking, behold}` |
  | Hand poses | `VELA_hand_*` |
  | Idle and walking | `VELA_idle_breathe` (192f loop); `VELA_walk` (24f, in place, about 7.6% shorter stride than Stage 1); `VELA_walk_start` / `VELA_walk_stop` |
  | Turning, sitting, crouching | `VELA_turn_step_L`, `VELA_sit_down`, `VELA_crouch_down` |
  | Narration layers | `VELA_layer_talk_arms` (standing), `VELA_layer_talk_arms_R` (walking), `VELA_layer_talk_head` (COMBINE) |
  | Index actions | `VELA_index_{scan, holo, react, to_palm_L}` |
  | Run and jog | `VELA_run` (16f), `VELA_jog` (20f) |
  | Exploring | `VELA_look_around`, `VELA_look_up`, `VELA_inspect` |
  | Objects | `VELA_pick_hold_place` (IK; grab frame 31, release 97) |
  | Reactions and interfaces | `VELA_react_discovery`, `VELA_react_startle`, `VELA_holo_interact` |

- **Layering contract:**
  - The base track (REPLACE) carries the body.
  - The arms layer is REPLACE; the head layer is COMBINE.
  - Expressions and lip sync drive only the face.
  - **Root travel is never keyed by hand.** `vela_motion.bake_root_motion()` derives it from the planted foot, so walks, runs, starts, stops and turns don't slide (measured slip 0–1 mm).
  - Start walking from an idle **at a loop boundary** (idle frame 0 or 192). A mid-idle crossfade slides a foot by about 3 cm.
- **Personality / tone** (`vela_perform.TONES`): curious, analytical, respectful, cautious, expressive. Tone changes intensity only (mouth openness, nods, brow accents, gesture size, blink rate); she stays an intelligent, approachable host.

## 5. The Index (VELA's companion), controls on `index_ctrl`
- **Following:** follows the root by default. `follow_body` rides the chest (use it for sit, crouch and run).
- **Palms:** `to_palm_L` / `to_palm_R` fly it to hover over a palm.
- **Look:** `glow`, `bob`, `spin`.
- **Scanning:** `scan` sends a beam and ring to `index_target`; move that bone onto the object.
- **Holograms:**
  - `holo` shows a panel on `index_holo` (a packed placeholder image; swap it per episode).
  - `diagram` shows any object bound with `vela_index.bind_to_index(obj, arm)`. Binding also removes its ink outline.
- **Reacting and identifying:** `pulse` is a reaction swell plus glow spike. `identify` shows an ID card above the target; set its text with `vela_index.set_idcard(title, sub, here)`.
- **Navigation:** `waypoint` shows a ground marker (`index_waypoint`), and `vela_motion.index_fly_to(arm, f0, f1, point)` moves it.
- **Transitions and outfits:**
  - `transition` expands a holographic shell for scene changes.
  - `transform` is the outfit sweep; use `vela_motion.outfit_transform(arm, frame, to_outfit)`.
- **Insignia:** `insignia` lights the Archive pin and the sigil and clasp gems.
- **In episode shots:** a `LIMIT_DISTANCE` constraint keeps the Index at least 1.4 m from the camera (added by `polish_lights` in `shots.py`).

## 6. Archive branding and visual identity (from Archive 002, keep it)
- **Format:** 1080×1920, **30 fps**, vertical.
- **Type:** Cinzel (titles) and Montserrat 900/600 (captions and labels). The fonts are in `public/fonts/`.
- **Palette:**

  | Name | Hex |
  |---|---|
  | night0 | `#04070f` |
  | night1 | `#0a1428` |
  | night2 | `#13274a` |
  | horizon | `#24406b` |
  | Moon (ivory) | `#efe6cf` |
  | Moon II (blue-silver) | `#a9bfdc` |
  | Gold | `#e3a947` |
  | Cream | `#f3e7cc` |
  | Crimson (danger only) | `#b8322a` / `#e0503c` |

- **Chrome:** grain overlay, vignette, gold hairline frame, and "THE UNKNOWN ARCHIVE / ARCHIVE 00N · TITLE" top-left. VELA's narrator medallion appears only while she narrates off-screen.
- **Captions:** word-synced, uppercase Montserrat 900, keywords in gold, 1–4 words per page. Bands are high 560 / mid 1190 / low 1310, chosen per page to stay clear of VELA's face (`CaptionsVela.tsx`), with insets of 80 left and 170 right.
- **Safe area (TikTok ∩ YouTube Shorts, 1080×1920):** top 210, bottom 440 (content ends at y ≤ 1480), left 60, right 170 (the button rail). It's defined as `SAFE` in `src/vela/Labels.tsx`. Captions, chrome (medallion at 60/214 and title at y 262), labels and diagram notes all stay inside it.
- **Diagram labels:** at least 34–38 px (mobile-readable) on a dark backing pill. The tide diagram's labels are enlarged ×1.35 in `src/vela/OrbitsVela.tsx`, a copy; the original `scenes/Orbits.tsx` stays unchanged.
- **Motion language:** calm and premium with no overshoot. Easing curves come from `theme.ts`. Long holds, hard cuts and occasional short dissolves; one camera move per shot.
- **Diagrams:** labelled "ILLUSTRATIVE DIAGRAM · NOT TO SCALE".

## 7. Workflows
### Environment setup (a fresh cloud container)
```bash
python3 -m venv /tmp/bvenv && /tmp/bvenv/bin/pip install bpy==5.2.5 pillow numpy cmudict fonttools brotli
cd videos/archive-002-vela && npm ci          # or: cp -al ../vela-poc-archive-002/overlay/node_modules node_modules (same lockfile)
```
- Remotion uses the preinstalled headless Chromium (`remotion.config.ts` points to `/opt/pw-browsers/chromium_headless_shell-1243/...`).
- No Blender GUI is available. Everything is scripted with headless `bpy`, and the `.blend` files open in Blender 4.4+ / 5.x.

### Blender (character + shots)
- **Rebuild the character asset:** `cd characters/vela && python vela_rig.py build vela_v3.blend`. Only needed for a deliberate, approved change; it imports `../archivist/build_archivist.py`.
- **Episode shots:** `videos/archive-002-vela/blender/shots.py`

  ```bash
  RES=360x640 python blender/shots.py build all
  RES=360x640 python blender/shots.py render all both
  python blender/post.py all
  ```

  - The narration-second cut list is `SHOTS` in `shots.py`.
  - Actions play at ×1.25 through `vela_motion.build_nla(time_scale=30/24)`.
  - Lip sync, blinks, eyes, head and face come from `vela_perform.perform()` on `public/narration.mp3` plus `src/data/words.json`.
  - Each shot exports per-frame face and label screen positions to `src/data/plates/<shot>.json`.
- **Polish:** applied by default in `shots.py` (camera-side face light, the Index rim, the Index kept off the lens, ridges, and haze from the depth pass with gentle bloom in `post.py`).
- **Medallion:** `python blender/medallion.py` renders the mouth-shape portraits into `public/vela_medallion/`.
- **Polish helpers:** `blender/polish.py`, applied automatically by `shots.py`:
  - `detail_moons()`: maria and crater facets, with the sky moons sharing one sun direction
  - `flatten_play_area()` and `ground_vela()`: feet on the surface
  - `midground()`: boulders, basalt shards and a near ridge ring
  - `add_rim()`: a cool back rim

  `polish_lights` sets the face key to ×1.35 energy, a 30° spot and a softer blend.
- **QA:** `python qa/qa_shots.py all` reports, per shot, the foot-to-ground gap, the closest Index-to-lens distance, and face samples outside the safe area.
  - Gaps that look like +0.2 to +0.7 m are ray artifacts: the ray slipped past a mesh edge or started inside a curved surface. The real contact is the minimum.
  - Check captions and labels against the safe area with `npx remotion still src/index.ts FilmVelaSafeCheck x.png --frame=N --scale=0.25`. That composition draws the safe box; it's for QA only.

### Remotion (graphics, captions, transitions)
- **Compositions:** `FilmVela` (the new cut: `src/vela/*`) and `Film` (the original, unchanged).
- **Edit decision list:** `src/vela/edit.tsx`. It reuses the original `Coast` (open / bright / end) and `Orbits` scenes, plus the Blender plates (`PlateSeq`).
- **Preview:** `npx remotion render src/index.ts FilmVela out/x.mp4 --scale=0.5`. The scale must give integer dimensions, so 0.5 works and 1/3 does not.
- **One command:** `./make_episode.sh preview|final` (`SKIP_BLENDER=1` reuses the existing plates).

### ElevenLabs narration and lip sync
- Narration is the existing ElevenLabs MP3 per episode (Archive 002: `public/narration.mp3`, 55.95 s) with whisper word timings in `src/data/words.json` (`{t, e, w, k}`, where `k` is a keyword shown in gold). **Keep the existing narration**; no new TTS is needed, and no ElevenLabs key is configured here.
- **Lip sync:** `characters/vela/vela_lipsync.py` is driven by the audio loudness envelope, the word timings and the CMU pronouncing dictionary, and produces Rhubarb X/A–H shapes. Its results are acceptable, so it's the production path.
- **Rhubarb Lip Sync** is an *optional* future replacement: feed its JSON through `load_rhubarb_json()`. It couldn't run here because executing downloaded binaries is blocked by the session's policy.

### Motion Skills
- They were unavailable because this repo is only the **index** of the packs (`iart-ai/*` repos), and nothing had installed them. They are reachable: `npx skills add iart-ai/motion-design-skills iart-ai/tiktok-video-skills iart-ai/b-roll-skills iart-ai/youtube-video-skills` (or `git clone --depth 1` to read them).
- Applied without replacing working systems: `shot-composition` (9:16 safe areas), `beat-sync-editing` (pacing), `caption-animation` (bands and size), `talking-head-b-roll` (≤8 s on host, 3–8 s graphics), `youtube-intro-outro` (end card) and `motion-art-direction`.

## 8. Archive 002 production status (`videos/archive-002-vela/`)
- **Plan:** `INTEGRATION_PLAN.md` holds the 14-scene table, shot mix (about 42% wide, 23% medium, 28% B-roll, 7% close-up), the science review and the polish list.
- **Preview:** `previews/archive002_vela_preview_540x960.mp4` (57.5 s, 30 fps, narration). **Awaiting user approval.**
- **Science:** all claims were verified. The tide visual shows **two** bulges (near and far side), labelled. Diagrams keep the not-to-scale note.
- **Polish pass (done, commit `ecd5c04`):**
  - softer, brighter face light plus a cool back rim
  - mid-ground and near-ridge depth, and grounding (gaps of 2–9 cm are now about 0–1 cm)
  - the flood made legible: a seawall with a gold "today's high tide" mark that the water crosses on "flooding", lamps, and a label
  - moon surface detail with consistent lighting
  - larger labels on backing pills, every element inside the safe area
  - s11 camera tracking her
  - single labels through the dissolve into the tide diagram
- **Remaining minor limitations:**
  - The turtles are still small at 540×960; they read better at 1080.
  - The city is simple boxes.
  - In s03 the "not to scale" note sits over her hair, not her face, for about 1.5 s.
  - The coast opening ends on its original upward tilt into empty sky for about 0.2 s before the cut.

## 9. Known bugs, limitations and workarounds
| Issue | Workaround / status |
|---|---|
| Deleting objects in a headless bpy 5.2 session after evaluated-mesh merges segfaults | `vela_rig.build()` saves, reopens, then `batch_remove`s. Keep that pattern. |
| Blender's compositor needs EGL/GPU, so it isn't available headless | Haze and bloom run in numpy/PIL (`post.py`) using a mist pass rendered with a material override (`POC.mist_mode`). |
| Workbench and EEVEE can't render headless here | Use Cycles CPU (+ Freestyle). |
| Freestyle draws stray strokes from geometry behind the camera | Exclude environment meshes from ink with `vela_index.exclude_from_outlines()` (collection `FX_NoOutline`). Only VELA and the Index get lines. |
| NLA performance strips stopped affecting frames after their last key | Fixed: `vela_perform.add_tracks` uses `extrapolation = "HOLD"`. |
| NLA: adding a strip that overlaps the previous one errors | `vela_motion.build_nla` trims the previous strip, accounting for repeat × scale. |
| Root-bake planted-foot switch at heel strike | Tolerance `hyst = 0.012`. Pelvis roll otherwise flips the planted foot one frame early. |
| `walk_to` granularity is whole 1.132 m cycles | It returns `start_xy` so she lands at the target mark. Pass that to `bake_root_motion(start=...)`. |
| Observer coat, deep crouch | The back hem can graze the floor and the hem doesn't pool. Workarounds are in `characters/vela/DEVELOPMENT_PLAN.md`: raise `follow_legs`, key `coat_B*.02`, frame above the hem, or use the optional cloth only for hero shots. |
| World-node lookups by float value | Compare with a tolerance (`abs(x - v) < 1e-4`). Exact `==` failed in `space_world()`. |
| Shell working directory resets after background (`&`) commands | Use absolute paths in follow-up commands. |
| Remotion `--scale` must yield integer width and height | Use 0.5 for preview and 1 for final. |
| Rhubarb binary blocked | Custom lip sync, as above. |
| PoC terrain sat 2–5 cm below zero under VELA, so her feet floated | Fixed in episode shots: `polish.flatten_play_area()` + `ground_vela()`. Don't edit `build_poc.py` (approved PoC). |
| Building a shot changes its `src/data/plates/<shot>.json` (face and label positions) | Always commit the plates JSON together with `shots.py` changes. Captions and labels read it. |

## 10. Branches and key locations
- **`claude/magical-brahmagupta-r19qev`** (this work, develop here):
  - `characters/archivist/`: approved reference sheets plus the original builder (read-only)
  - `characters/vela/`:
    - assets: `vela_base.blend` (Stage 1), `vela_v2.blend` (Stage 2), `vela_v3.blend` (**current production asset**)
    - scripts: `vela_rig.py`, `vela_observer.py`, `vela_index.py`, `vela_actions*.py`, `vela_motion.py`, `vela_lipsync.py`, `vela_perform.py`
    - also `previews/stage{2,3}/`, `backup/stage{1,2,3}_approved/`, `README.md` and `DEVELOPMENT_PLAN.md`
  - `videos/vela-poc-archive-002/`: the approved 14.7 s proof-of-concept (`build_poc.py`, whose environment builders `shots.py` imports, plus `post.py`, `overlay/` and `out/*.mp4`)
  - `videos/archive-002-vela/`: the **episode working copy** (`INTEGRATION_PLAN.md`, `blender/`, `src/vela/`, `previews/`, `make_episode.sh`)
- **`claude/zen-mayer-1ts8am`:** the original Archive 002 (`videos/archive-002-the-second-moon/`) and the Library of Alexandria short. **Read-only**; read it with `git show` or `git archive`.
- **`master`:** the public Motion Skills index (README, showcase). Unrelated to production.
- **Ignored, rebuildable intermediates:** `blender/frames/`, `blender/scenes/`, `public/blender/`, `node_modules/` and `out/`. Rebuild them with `make_episode.sh`.

## 11. Pending tasks: exact next steps
1. **Wait for the user's verdict on the polished Archive 002 preview** (commit `ecd5c04`). Apply requested changes scene by scene, editing `blender/shots.py` (one function per shot) or `src/vela/*`. Then rebuild only the affected shots:
   ```bash
   python blender/shots.py build <shot>
   python blender/shots.py render <shot> both
   python blender/post.py <shot>
   ```
   Re-render the preview with `SKIP_BLENDER=1 ./make_episode.sh preview`.
2. Optional improvements the user may ask for:
   - bigger turtles (s08)
   - richer city geometry (s05)
   - moving the s03 note
   
   Re-run `qa/qa_shots.py` and the `FilmVelaSafeCheck` stills after any change.
3. **After approval, the final render:**
   ```bash
   cd videos/archive-002-vela
   RES=1080x1920 python blender/shots.py build all
   RES=1080x1920 python blender/shots.py render all both
   python blender/medallion.py
   python blender/post.py all
   npx remotion render src/index.ts FilmVela out/archive002_vela_1080x1920.mp4 --scale=1 --codec=h264 --crf=18
   ```
   Expect several hours of Cycles CPU time (`finish()` uses 48 samples at full resolution). Verify the result with `ffprobe` (1080×1920, 30/1, 57.5 s, audio present) and check stills before delivering.
4. **Future episodes:** copy the `archive-002-vela` structure. Use `vela_v3.blend`, `shots.py` patterns, `perform()` with the episode's narration and words, and the Remotion `src/vela` components. Pick outfit, animation and render style per scenario.
5. **Deferred until an episode needs them:**
   - render-style presets (cel, flat 2D, cinematic, holographic, wireframe)
   - the Expedition, Astral and Projection outfits
   - Rhubarb integration
