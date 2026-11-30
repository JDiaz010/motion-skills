# Archive 002 · The Second Moon — with VELA (integration working copy)

A working copy of the original episode (branch `claude/zen-mayer-1ts8am`, `videos/archive-002-the-second-moon/`, **left untouched**), with VELA and the Index integrated.

- **`INTEGRATION_PLAN.md`:** the scene-by-scene plan, shot mix, science review, frame-rate decision and Motion Skills findings.
- **`FilmVela`** (new Remotion composition) is the new cut. **`Film`** (the original composition) still renders unchanged.
- **Blender shots** live in `blender/shots.py`: 11 shots at 30 fps, cut on narration seconds. Plates are written to `public/blender/`, and their per-frame screen data to `src/data/plates/`.
- **VELA narrator medallion** stills are in `public/vela_medallion/`. Its mouth is driven by `src/data/vela_mouth.json`, the same lip-sync analysis as the on-screen shots.
- **Build:** `./make_episode.sh preview` or `./make_episode.sh final` (1080×1920, 30 fps).
