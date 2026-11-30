# Archive 002 · The Second Moon — with VELA (integration working copy)

A working copy of the original episode (branch `claude/zen-mayer-1ts8am`, `videos/archive-002-the-second-moon/`, **left untouched**), with VELA and the Index integrated.

- **`INTEGRATION_PLAN.md`:** the scene-by-scene plan, shot mix, science review, frame-rate decision and Motion Skills findings.
- **`FilmVela`** (new Remotion composition) is the new cut. **`Film`** (the original composition) still renders unchanged.
- **Blender shots** live in `blender/shots.py`: 11 shots at 30 fps, cut on narration seconds. Plates are written to `public/blender/`, and their per-frame screen data to `src/data/plates/`.
- **VELA narrator medallion** stills are in `public/vela_medallion/`. Its mouth is driven by `src/data/vela_mouth.json`, the same lip-sync analysis as the on-screen shots.
- **Build:** `./make_episode.sh preview` or `./make_episode.sh final` (1080×1920, 30 fps).

## Status
- **The full low-res preview is awaiting approval:** `previews/archive002_vela_preview_540x960.mp4` (540×960, 30 fps, 57.5 s, original narration).
- The final 1080×1920 render has not been done yet. Run `./make_episode.sh final` only after the user approves.
- Exact next steps, known issues and environment setup: `../../docs/PRODUCTION_HANDOFF.md`.
