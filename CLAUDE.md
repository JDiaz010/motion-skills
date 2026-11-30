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

## Documentation maintenance policy (permanent)
GitHub is the **single source of truth**. A fresh session must be able to resume production from the repository alone, without relying on any previous conversation.

### At the end of every significant production task
1. Update the relevant docs (see the doc map below). **Review the existing docs before creating new ones.** Extend the owning document; create a new file only when no existing one fits.
2. Record completed work and newly **approved decisions**, and mark approved assets as locked.
3. Record new bugs, limitations and their solutions or workarounds (handoff §9).
4. Record newly created reusable assets, animations, scripts and controls (handoff §4–5 and §7, and `characters/vela/README.md`).
5. Update episode production status (handoff §1 and §8, and the episode's `INTEGRATION_PLAN.md` status).
6. Rewrite the **exact next steps** for a fresh session (handoff §11): the commands, files and what's awaiting approval.
7. Preserve all approved and locked assets. Never edit them to "fix the docs", and never delete history from backups.
8. **Commit and push the documentation together with the production change** (the same push; a separate docs commit is fine). Use commit messages that say what changed and why.

### Doc map (one owner per topic, no duplicates, no contradictions)
| Topic | Owner (technical) | Owner (creative / planning) |
|---|---|---|
| Status, rules, workflows, bugs, file map, next steps | `docs/PRODUCTION_HANDOFF.md` | — |
| VELA rig controls, actions, layering, coat limits | `characters/vela/README.md` | `characters/vela/DEVELOPMENT_PLAN.md` (roadmap and stages) |
| VELA's locked design | the reference sheets in `characters/archivist/` (read-only) | — |
| An episode's scenes, shot mix, science review, polish notes | episode `README.md` (how to build) | episode `INTEGRATION_PLAN.md` |
| Approved snapshots | `characters/vela/backup/*/README.md` (read-only once written) | — |

- **Technical documentation stays separate from creative planning.** Don't copy facts between docs. State a fact once, in its owner, and link to it from elsewhere.
- **If two docs disagree,** fix the owner and replace the other copy with a link.

### Format (Obsidian-compatible, never Obsidian-dependent)
Use plain CommonMark/GFM only:
- headings, tables, fenced code blocks
- **relative Markdown links** (`[handoff](docs/PRODUCTION_HANDOFF.md)`)

Don't use:
- wiki-links (`[[...]]`), Obsidian callouts, embeds, plugin syntax or front-matter that the pipeline would depend on
- docs that need Obsidian to run or read

The production pipeline (Blender, Remotion, shell scripts) never reads `.md` files.

## Quick start (fresh container)
```bash
python3 -m venv /tmp/bvenv && /tmp/bvenv/bin/pip install bpy==5.2.5 pillow numpy cmudict fonttools brotli
cd videos/archive-002-vela && npm ci
PY=/tmp/bvenv/bin/python ./make_episode.sh preview      # full low-res episode (Blender plates + Remotion)
```
Headless Blender is the only option: Cycles CPU plus Freestyle, with no compositor (see the bugs table in the handoff doc).
