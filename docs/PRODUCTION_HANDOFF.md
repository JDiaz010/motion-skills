# The Unknown Archive × VELA — production handoff

The single source of truth for continuing production in a new session. Read it fully before changing anything.
Branches `claude/archive-003-before-santa` (Archive 003, current) and `claude/magical-brahmagupta-r19qev` (Archive 002 history). Updated during **Archive 003 preview production**.

**Documentation map** (one owner per topic; see `CLAUDE.md`):

| Doc | Owns |
|---|---|
| This file | Status, rules, workflows, bugs, file map, next steps |
| [EPISODE_REGISTRY.md](EPISODE_REGISTRY.md) | Every episode, its status, outputs and final render settings |
| [SERIES_BIBLE.md](SERIES_BIBLE.md) | The show, VELA's design and personality, branding, shot language, science standards, safe areas |
| [EPISODE_TEMPLATE.md](EPISODE_TEMPLATE.md) | How to make a new episode, step by step |
| [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md) | Review gates for previews and finals |
| [ASSET_LIBRARY.md](ASSET_LIBRARY.md) | Catalogue of reusable assets, code and the production kit |
| [INFRASTRUCTURE.md](INFRASTRUCTURE.md) | Hybrid cloud/PC architecture, resumable rendering, storage, tool evaluations, licence policy, Windows setup |
| [`characters/vela/README.md`](../characters/vela/README.md) | Rig controls, actions, the Index, layering contract |
| [`characters/vela/DEVELOPMENT_PLAN.md`](../characters/vela/DEVELOPMENT_PLAN.md) | Character roadmap and stages, coat limits |

---

## 1. Where things stand (summary)
| Area | Status |
|---|---|
| VELA character design (reference sheets) | **Approved, final, locked.** Do not redesign. |
| Character Stages 1–3 (rig, both outfits, animation library, performance, the Index) | **Approved and locked** (`characters/vela/backup/stage{1,2,3}_approved/`) |
| Archive 002 proof-of-concept | **Approved** (`videos/vela-poc-archive-002/`) |
| **Archive 002 with VELA** | **Final, delivered and frozen** (`videos/archive-002-vela/final/archive002_vela_1080x1920.mp4`). See [EPISODE_REGISTRY.md](EPISODE_REGISTRY.md) for the settings, verification and limitations. Its shots now run on the shared kit, with identical output. |
| Production kit (`production/`) | **Done:** the shared Blender shot toolkit, post, medallion, QA and the episode template, all extracted from Archive 002 |
| **Archive 003 · Before He Was Santa** | **Preview stage** on branch `claude/archive-003-before-santa` (`videos/archive-003-before-santa/`). Research, storyboard, winter outfit, 12 Blender shots, overlays and the original score are done. The 540×960 / 24 fps preview and `QA_REPORT.md` are delivered for approval. **The final render must wait for the user's explicit approval.** |
| Character-library expansion (render presets, new outfits) | **Paused.** Only build what an episode needs. |

## 2. Rules (from the user's approvals)
1. **Never redesign VELA**: not her face, proportions, low-poly geometry, palette, hair, glasses or either approved outfit ([SERIES_BIBLE.md](SERIES_BIBLE.md) §Host).
2. **Never modify approved assets**: `characters/archivist/*`, everything under `characters/vela/backup/`, and `characters/vela/vela_{base,v2,v3}.blend`. Hashes are in [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md).
3. **Read-only:** the original Archive 002 on branch `claude/zen-mayer-1ts8am`. **Frozen:** the finished `videos/archive-002-vela/`; change it only on request.
4. Preserve each episode's script, ElevenLabs narration and the Archive branding.
5. Don't replace working systems unnecessarily. Don't make full cloth simulation the default for the coat. Keep it low-poly, not photorealistic.
6. Make **low-res previews for approval** before any final render. Work in stages.
7. Develop on `claude/magical-brahmagupta-r19qev`. Push to no other branch without explicit permission, and never force-push.

## 3. VELA: design → [SERIES_BIBLE.md](SERIES_BIBLE.md) §Host
The locked source is the sheets in `characters/archivist/` (`vela_ref01_turnaround.png`, `vela_ref02_performance.png`), built by `build_archivist.py`, which later stages import read-only.

## 4. Rig, animation library and the Index → [`characters/vela/README.md`](../characters/vela/README.md)
The production asset is `characters/vela/vela_v3.blend`. Actions are authored at 24 fps and played at 30 fps with `build_nla(..., time_scale=30/24)`. Read the README's **layering contract** before animating.

## 5. Reusable assets and the production kit → [ASSET_LIBRARY.md](ASSET_LIBRARY.md)

## 6. Branding, captions, safe areas → [SERIES_BIBLE.md](SERIES_BIBLE.md)
Technical constants live in code: `SAFE` in `src/vela/Labels.tsx`; caption bands (high 560, mid 1190, low 1310; insets 80 left, 170 right) in `src/vela/CaptionsVela.tsx`.

## 7. Workflows
### Environment setup (a fresh cloud container)
```bash
python3 -m venv /tmp/bvenv && /tmp/bvenv/bin/pip install bpy==5.2.5 pillow numpy cmudict fonttools brotli
cd videos/<episode> && npm ci          # or hard-link: cp -al ../archive-002-vela/node_modules node_modules (same lockfile)
```
- Remotion uses the preinstalled headless Chromium (`remotion.config.ts` points to `/opt/pw-browsers/chromium_headless_shell-1243/...`).
- No Blender GUI. Everything is scripted with headless `bpy` (Cycles CPU and Freestyle); the `.blend` files open in Blender 4.4+ / 5.x.

### New episode
Follow [EPISODE_TEMPLATE.md](EPISODE_TEMPLATE.md). In short: copy `production/episode-template/` plus the base files, add the narration and words, write `INTEGRATION_PLAN.md`, write the shots against `production/blender/epkit.py`, preview, get approval, render the final, verify, and close out.

### Blender shots (any episode)
```bash
cd videos/<episode>
RES=360x640 python blender/shots.py build <shot|all>     # RES=1080x1920 for the final
python blender/shots.py render <shot|all> both            # beauty + mist (resumable: existing frames are kept)
python ../../production/blender/post.py . <shot|all>      # depth haze + bloom → public/blender/<shot>
python ../../production/blender/medallion.py .            # narrator medallion portraits
python ../../production/qa/qa_shots.py . <shot|all>       # foot gap, Index-to-lens, face in safe area
```
- `SHOTS` in `shots.py` is the narration-second cut list. Each build exports per-frame face and label positions to `src/data/plates/<shot>.json`; **commit those together with `shots.py`**.
- `epkit.finish()` applies the polish (grounding, rim, moon detail, Index distance) and the render settings: 10 samples below 600 px wide; 16 at full resolution with adaptive sampling (threshold 0.02) and OIDN denoising.
- Shots with no ground go in `blender/space_shots.txt`, so post skips ground haze.
- In QA, foot gaps that look like +0.2 to +0.7 m are ray artifacts; the real contact is the minimum.

### Remotion and the one-command build
- `./make_episode.sh preview` gives `out/preview_540x960.mp4` (scale 0.5). `./make_episode.sh final` renders with Remotion (H.264 CRF 17, preset slow, AAC 192k), then converts with ffmpeg to the delivery file `final/<name>_1080x1920.mp4` (limited-range BT.709 `yuv420p`, CRF 16, `+faststart`, audio copied). `SKIP_BLENDER=1` reuses existing plates.
- Safe-area check: `npx remotion still src/index.ts FilmVelaSafeCheck x.png --frame=N --scale=0.25`.
- `--scale` must give integer dimensions: 0.5 works, 1/3 does not.

### ElevenLabs narration and lip sync
- Each episode uses its existing ElevenLabs MP3 with whisper word timings in `src/data/words.json` (`{t, e, w, k}`, where `k` marks a gold keyword). No new TTS is needed, and no ElevenLabs key is configured here.
- Lip sync: `characters/vela/vela_lipsync.py` (loudness envelope, word timings and the CMU dictionary → Rhubarb X/A–H shapes) is the production path. Real Rhubarb is an optional replacement via `load_rhubarb_json()`; its binary couldn't run here because the session's policy blocks downloaded executables.

### Motion Skills
This repo is only the **index** of the packs. Read or install them with `npx skills add iart-ai/motion-design-skills iart-ai/tiktok-video-skills iart-ai/b-roll-skills iart-ai/youtube-video-skills`. Their rules that we follow are folded into [SERIES_BIBLE.md](SERIES_BIBLE.md): safe areas, pacing, caption bands, the time limit on the host, and the end card.

## 8. Archive 002: final status
Final and frozen. The output, render settings, verification results and remaining limitations are recorded in [EPISODE_REGISTRY.md](EPISODE_REGISTRY.md). The plan, science review and polish notes are in `videos/archive-002-vela/INTEGRATION_PLAN.md`.

## 9. Known bugs, limitations and workarounds
| Issue | Workaround / status |
|---|---|
| Deleting objects in a headless bpy 5.2 session after evaluated-mesh merges segfaults | `vela_rig.build()` saves, reopens, then `batch_remove`s. Keep that pattern. |
| Blender's compositor needs EGL/GPU, so it isn't available headless | Haze and bloom run in numpy/PIL (`production/blender/post.py`) using a mist pass rendered with a material override (`mist_mode`). |
| Workbench and EEVEE can't render headless here | Use Cycles CPU (+ Freestyle). |
| Freestyle draws stray strokes from geometry behind the camera | Exclude environment meshes from ink with `vela_index.exclude_from_outlines()` (collection `FX_NoOutline`). Only VELA and the Index get lines. |
| NLA performance strips stopped affecting frames after their last key | Fixed: `vela_perform.add_tracks` uses `extrapolation = "HOLD"`. |
| NLA: adding a strip that overlaps the previous one errors | `vela_motion.build_nla` trims the previous strip, accounting for repeat × scale. |
| Observer coat, deep crouch | The back hem can graze the floor and doesn't pool. Workarounds are in `characters/vela/DEVELOPMENT_PLAN.md`. |
| World-node lookups by float value | Compare with a tolerance (`abs(x - v) < 1e-4`). |
| Shell working directory resets after background (`&`) commands | Use absolute paths. Launch long renders detached (`setsid nohup … &`) and log to a file. |
| Remotion `--scale` must give integer width and height | 0.5 for preview, 1 for final. |
| Rhubarb binary blocked | Custom lip sync, as above. |
| PoC terrain sat 2–5 cm below zero under VELA | Fixed in shots by `polish.flatten_play_area()` + `ground_vela()`. Don't edit `build_poc.py` (approved PoC). |
| Building a shot rewrites its `src/data/plates/<shot>.json` | Commit the plates JSON together with `shots.py` changes. |
| A full-resolution final is about 6.5 h of Cycles CPU (≈20 s per frame for 1,178 plate frames) | Renders are resumable: `use_overwrite=False` and `use_placeholder=True`. Re-running `render` skips finished frames. Check for 0-byte placeholders afterwards (`find blender/frames -size 0`). |
| Remotion writes full-range `yuvj420p` even with `--pixel-format=yuv420p` | `make_episode.sh` converts to limited-range BT.709 `yuv420p` with ffmpeg (SSIM 0.998). Check `pix_fmt=yuv420p` and `color_range=tv` in `ffprobe`. |
| `from epkit import *` rebinds the episode's `HERE` to the kit's unset `HERE = None`, so `configure(HERE, …)` fails | Episode `shots.py` files keep their folder in `_DIR` (underscore names aren't star-imported) and call `configure(_DIR, SHOTS)`. The template already does this. |
| `import post` inside an epkit script loads the **PoC's** `post.py` (`videos/vela-poc-archive-002/` is earlier on `sys.path`) | Load the kit's file by path with `importlib.util.spec_from_file_location` (see `cover/cover.py`). |
| In the mist pass, the unlit world (sky) is 0 and anything beyond 40 m is 1 | To mask sky, use mist ≈ 0 **and** a black raw beauty render (not the post-processed plate, whose bloom leaks into the mask). |
| faster-whisper model download fails (`cas-server.xethub.hf.co` refused) | Set `HF_HUB_DISABLE_XET=1` (plain LFS download works). Decode audio with ffmpeg and pass a float32 array, because the bundled PyAV rejects `metadata_errors`. |
| Any script that does `from epkit import *` loses its own `HERE` | Keep the script's folder in an underscore name (`_DIR`, `_HERE`); underscore names aren't star-imported. |
| VELA drifts out of frame in tracking shots | At 9:16 with a vertical sensor, the horizontal half-angle is only about 12.7° at 30 mm. Aim at the subject (a small lead), and check the plate JSON `face` x after the build. |
| An emissive "light shaft" mesh renders as an opaque veil | Don't model beams. Use a real area or spot light through the opening; add any haze in post. |
| `worldkit.window_wall` hides the window when seen from inside | Pass `room=False` (the default adds a "room beyond" plane for exterior views). |
| `import post` inside an epkit script picks up the PoC's `post.py` | Load the kit's file by path (see `videos/archive-002-vela/cover/cover.py`). |
| Interactive `sleep` is blocked in the agent shell | Wait on renders with an `until …; do sleep 20; done` loop in a background task. |
| The cloud container is reclaimed when the session goes idle, which kills a detached render. **Superseded:** renders now go through `production/render/render_manager.py` (per-frame manifests, verification, resume); just re-run the same command (this happened during the Archive 002 final; disk contents survived) | Keep a background `until` watcher running for the whole render (max 2 h, then re-arm); a scheduled check-in alone does not keep the container alive. To resume, **delete the 0-byte placeholder first** (`find blender/frames -size 0 -delete`), or it is skipped. Then run `render all both` (no rebuild), `medallion`, and `SKIP_BLENDER=1 ./make_episode.sh final`. |

## 10. Branches and key locations
- **`claude/archive-003-before-santa`** (created at the user's request for Archive 003; branched from the Archive 002 close-out): everything below plus `videos/archive-003-before-santa/`, `production/blender/worldkit.py`, `production/audio/synth.py`, `production/qa/qa_episode.py` and `characters/vela/vela_wardrobe.py`. **Develop Archive 003 here.**
- **`claude/magical-brahmagupta-r19qev`** (Archive 002 and the production kit up to the cover):
  - `docs/`: this handoff and the five owner docs listed at the top
  - `characters/archivist/`: approved reference sheets and the original builder (read-only)
  - `characters/vela/`: `vela_v3.blend` (**production asset**), `vela_base.blend` and `vela_v2.blend` (history), the scripts (`vela_rig.py`, `vela_observer.py`, `vela_index.py`, `vela_actions*.py`, `vela_motion.py`, `vela_lipsync.py`, `vela_perform.py`), `backup/` (locked), `previews/`, `README.md`, `DEVELOPMENT_PLAN.md`
  - `production/`: `blender/` (`epkit.py`, `worldkit.py`\*, `polish.py`, `post.py`, `medallion.py`), `audio/synth.py`\*, `qa/` (`qa_shots.py`, `qa_episode.py`\*), `episode-template/` (\* Archive 003 branch)
  - `videos/vela-poc-archive-002/`: the approved proof-of-concept (`build_poc.py` provides the environment builders that epkit imports)
  - `videos/archive-002-vela/`: Archive 002 with VELA (final, frozen): `INTEGRATION_PLAN.md`, `blender/shots.py`, `src/vela/`, `previews/`, `final/`, `make_episode.sh`
- **`claude/zen-mayer-1ts8am`:** the original Archive 002 (`videos/archive-002-the-second-moon/`) and the Library of Alexandria short. **Read-only**; read it with `git show` or `git archive`.
- **`master`:** the public Motion Skills index. Unrelated to production.
- **Ignored, rebuildable intermediates:** `blender/frames/`, `blender/scenes/`, `public/blender/`, `node_modules/`, `out/`. Rebuild them with `make_episode.sh`.

## 11. Next steps (exact)
1. **Archive 003 is waiting for the user's verdict on the preview** (`videos/archive-003-before-santa/out/preview_540x960.mp4` and `QA_REPORT.md`; the open questions are listed in the QA report). Apply requested changes shot by shot:
   ```bash
   cd videos/archive-003-before-santa
   RES=540x960 /tmp/bvenv/bin/python blender/shots.py build <shot>
   /tmp/bvenv/bin/python blender/shots.py render <shot> both
   /tmp/bvenv/bin/python ../../production/blender/post.py . <shot>
   SKIP_BLENDER=1 PY=/tmp/bvenv/bin/python ./make_episode.sh preview
   /tmp/bvenv/bin/python ../../production/qa/qa_episode.py . out/preview_540x960.mp4
   ```
2. **Only after explicit approval:** confirm the final frame rate (24 or the series' 30; at 30, set `FPS` in `src/theme.ts` and `EP_FPS` in `blender/shots.py`, then rebuild all shots and regenerate `vela_mouth.json`). Then run `PY=/tmp/bvenv/bin/python ./make_episode.sh final` with a background keep-alive watcher (handoff §9), verify it with the checklist's §Final encode, make the cover (template §8) and close out (§9).
3. Merging: the Archive 003 branch contains the full Archive 002 history. When the user wants it, open a PR or merge into the main development branch (ask first).
3. Deferred until an episode needs them: render-style presets (cel, flat 2D, cinematic, holographic, wireframe), the Expedition, Astral and Projection outfits, and Rhubarb integration. Each needs the user's approval before work starts.
4. Archive 002 is done. Change it only if the user asks. If they do: edit the affected shot, rebuild only that shot, re-render it, re-run post, and re-encode (`SKIP_BLENDER=1 ./make_episode.sh final` after the shot is rebuilt and rendered).
