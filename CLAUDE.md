# CLAUDE.md

This branch holds the production of **The Unknown Archive** vertical videos hosted by **VELA**, a low-poly 2.5D character built in Blender. The episodes are assembled with Remotion and Motion Skills, using the existing ElevenLabs narration.

## Before modifying anything, read in this order
1. **`docs/PRODUCTION_HANDOFF.md`** — status, approved decisions, workflows, known bugs, file map and **exact next steps**
2. `videos/archive-002-vela/INTEGRATION_PLAN.md` — the current episode: scene plan, science review and timing
3. `characters/vela/README.md` and `characters/vela/DEVELOPMENT_PLAN.md` — rig controls, actions, layering rules and coat limitations
4. `characters/archivist/README.md` and the two reference sheets — VELA's locked design

## Non-negotiable rules
- **Do not redesign VELA** or either approved outfit (The Archivist and The Observer). Don't change her face, proportions, palette or low-poly style.
- **Never edit approved assets:** `characters/archivist/*`, `characters/vela/backup/**`, or `characters/vela/vela_{base,v2,v3}.blend` without explicit approval.
- **The original Archive 002 is read-only** (branch `claude/zen-mayer-1ts8am`). Work only in `videos/archive-002-vela/`.
- Keep the script, ElevenLabs narration, Archive branding (night-blue and gold, Cinzel and Montserrat) and 30 fps / 1080×1920 timing.
- Make **low-res previews for approval** before any final render, and work in stages. Don't replace working systems unnecessarily. Don't expand the character library unless an episode requires it.
- Git: develop on `claude/magical-brahmagupta-r19qev`. Commit and push there only, and never force-push. Rebuildable renders (`blender/frames`, `blender/scenes`, `public/blender`, `out/`, `node_modules`) are git-ignored.

## Quick start (fresh container)
```bash
python3 -m venv /tmp/bvenv && /tmp/bvenv/bin/pip install bpy==5.2.5 pillow numpy cmudict fonttools brotli
cd videos/archive-002-vela && npm ci
PY=/tmp/bvenv/bin/python ./make_episode.sh preview      # full low-res episode (Blender plates + Remotion)
```
Headless Blender is the only option: Cycles CPU plus Freestyle, with no compositor (see the bugs table in the handoff doc).
