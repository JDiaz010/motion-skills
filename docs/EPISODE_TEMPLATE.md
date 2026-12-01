# Episode template — making Archive 00N

The step-by-step process for a new episode. The creative rules are in [SERIES_BIBLE.md](SERIES_BIBLE.md), the reusable parts in [ASSET_LIBRARY.md](ASSET_LIBRARY.md), and the review gates in [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md).
**Don't start an episode until the user has given its topic.**

## 1. Set up the episode folder
```bash
EP=videos/archive-00N-<slug>          # e.g. videos/archive-003-<topic>
A=videos/archive-002-vela             # base files come from the last finished episode
mkdir -p $EP/src $EP/public $EP/out
cp $A/package.json $A/package-lock.json $A/remotion.config.ts $A/tsconfig.json $EP/
cp $A/.gitignore $EP/
cp -r $A/src/theme.ts $A/src/lib $A/src/three $EP/src/
cp -r production/episode-template/* $EP/
cp -r $A/public/fonts $A/public/grain.png $EP/public/
(cd $EP && npm ci)                    # or: cp -al ../archive-002-vela/node_modules node_modules
```

## 2. Narration and timing
1. Put the existing ElevenLabs narration in `$EP/public/narration.mp3`. Its word timings go in `$EP/src/data/words.json` as `[{t, e, w, k}]`, in seconds, with `k = 1` for gold keywords. Produce them with whisper if they don't exist.
2. Fill in `$EP/src/episode.ts`: `number`, `title`, `durationS` (narration plus about 1.5 s), `signOffAt` (the second where the sign-off starts), and `captionForce`.
3. Generate the medallion lip-sync cues:
   ```bash
   python -c "import sys,json; sys.path.insert(0,'characters/vela'); import vela_lipsync as L; w=json.load(open('$EP/src/data/words.json')); json.dump(L.to_frames(L.analyse('$EP/public/narration.mp3', w, openness=0.95), 30), open('$EP/src/data/vela_mouth.json','w'))"
   ```

## 3. Plan (creative): `$EP/INTEGRATION_PLAN.md`
Copy this skeleton:
```markdown
# Archive 00N · <Title> — integration plan
## Scene by scene
| # | Time (s) | Narration | Treatment | Source | Shot type |
## Shot mix (target ~40 wide / 30 medium / 20 B-roll / 10 close-up)
## Science review
| Claim / visual | Verdict | Notes |
## Polish notes
## Status
```
- Cut on word boundaries.
- Choose VELA's outfit, tone (per passage) and actions per scene.
- Plan where the Index helps the story: scan, identify, diagram, transition or transform.
- Reuse strong existing visuals instead of rebuilding them.

## 4. Build the shots (Blender)
1. Edit `$EP/blender/shots.py`: list `SHOTS = {name: (t0, t1)}`, then write one function per shot from the skeleton. Use `epkit` helpers, and copy episode-specific builders from `videos/archive-002-vela/blender/shots.py` as needed.
2. Space or no-ground shots go in `$EP/blender/space_shots.txt`, one name per line, so post skips ground haze.
3. Preview:
   ```bash
   cd $EP
   RES=360x640 python blender/shots.py build <shot>
   python blender/shots.py render <shot> both
   python ../../production/blender/post.py . <shot>
   ```
4. Run QA: `python ../../production/qa/qa_shots.py . all`, then work through [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md).

## 5. Assemble (Remotion)
1. Fill in `$EP/src/vela/edit.tsx` (the `EDIT` list).
2. Add episode label overlays where diagrams need them, using `Label`, `Note`, `Headline` and `fade` from `Labels.tsx`. Pass the plate data points exported via `finish(..., extra_points)`.
3. Run `./make_episode.sh preview` to get `out/preview_540x960.mp4`. **Send it for approval.**

## 6. Final (after approval only)
Run `PY=/path/to/bpy-python ./make_episode.sh final`. It renders the plates at 1080×1920, 30 fps, with 16 samples, adaptive sampling and denoising, assembles with Remotion (H.264 CRF 17, AAC 192k), and writes the delivery file `$EP/final/final_1080x1920.mp4` (limited-range BT.709 `yuv420p`, audio copied). Rename it to `archive00N_<slug>_1080x1920.mp4` and verify it with [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md) §Final encode.
- Expect about 6–7 h of Cycles CPU for a one-minute episode. **Keep a background `until` watcher running the whole time**, because the container is reclaimed when the session goes idle. If that happens, follow the resume steps in the handoff §9.
- Renders are resumable: re-running skips finished frames. Delete 0-byte placeholders first.

## 7. Cover / thumbnail
Copy `videos/archive-002-vela/cover/` into `$EP/cover/` and adapt it: the pose (action and frame), camera, which sky or subject objects to place on screen, the title, the kicker and the hook. Draft at `RES=540x960`, then render at `RES=1080x1920`, run `python cover/compose.py`, and check it with [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md) §Cover. Single stills render in about 40 s at 48 samples.

## 8. Close out
Update [EPISODE_REGISTRY.md](EPISODE_REGISTRY.md), [PRODUCTION_HANDOFF.md](PRODUCTION_HANDOFF.md) (status and next steps) and, if new reusable assets were made, [ASSET_LIBRARY.md](ASSET_LIBRARY.md). Then commit and push.
