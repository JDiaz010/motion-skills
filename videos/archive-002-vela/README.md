# Archive 002 · The Second Moon — with VELA 

A working copy of the original episode (branch `claude/zen-mayer-1ts8am`, `videos/archive-002-the-second-moon/`, **left untouched**), with VELA and the Index integrated.

- **`INTEGRATION_PLAN.md`:** the scene-by-scene plan, shot mix, science review, frame-rate decision and Motion Skills findings.
- **`FilmVela`** (new Remotion composition) is the new cut. **`Film`** (the original composition) still renders unchanged.
- **Blender shots** live in `blender/shots.py`: 11 shots at 30 fps, cut on narration seconds. Plates are written to `public/blender/`, and their per-frame screen data to `src/data/plates/`.
- **VELA narrator medallion** stills are in `public/vela_medallion/`. Its mouth is driven by `src/data/vela_mouth.json`, the same lip-sync analysis as the on-screen shots.
- **Build:** `./make_episode.sh preview` or `./make_episode.sh final` (1080×1920, 30 fps).

## Status
- **Final and frozen.** The approved preview is `previews/archive002_vela_preview_540x960.mp4`, and the final is `final/archive002_vela_1080x1920.mp4`. Settings and verification are in [`../../docs/EPISODE_REGISTRY.md`](../../docs/EPISODE_REGISTRY.md).
- The Blender shots use the shared kit (`production/blender/epkit.py`, `post.py`, `medallion.py`); shots with no ground are listed in `blender/space_shots.txt`.
- Environment setup, workflows and known issues: [`../../docs/PRODUCTION_HANDOFF.md`](../../docs/PRODUCTION_HANDOFF.md).
