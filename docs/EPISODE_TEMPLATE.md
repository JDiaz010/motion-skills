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
cp -r $A/src/theme.ts $A/src/lib $EP/src/              # (src/three is Archive 002-only)
cp -r production/episode-template/* $EP/
cp -r $A/public/fonts $A/public/grain.png $EP/public/
(cd $EP && npm ci)                    # or: cp -al ../archive-002-vela/node_modules node_modules
```

## 2. Narration and timing
1. Put the existing ElevenLabs narration in `$EP/public/narration.mp3`. Its word timings go in `$EP/src/data/words.json` as `[{t, e, w, k}]`, in seconds, with `k = 1` for gold keywords. If they don't exist, produce them with faster-whisper (as for Archive 003):
   ```bash
   python3 -m venv /tmp/asr && /tmp/asr/bin/pip install faster-whisper
   # HF_HUB_DISABLE_XET=1 is required here (the xet download host is blocked); decode with ffmpeg, not PyAV
   HF_HUB_DISABLE_XET=1 /tmp/asr/bin/python -c "
   import subprocess, json, numpy as np; from faster_whisper import WhisperModel
   a = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','$EP/public/narration.mp3','-ac','1','-ar','16000','-f','f32le','-'], capture_output=True).stdout, np.float32)
   segs, _ = WhisperModel('medium.en', device='cpu', compute_type='int8').transcribe(a, word_timestamps=True, initial_prompt='<proper nouns>')
   json.dump([{'t': w.start, 'e': w.end, 'w': w.word.strip(), 'p': w.probability} for s in segs for w in s.words], open('words_raw.json', 'w'))"
   ```
   Then merge split tokens (`1` + `,700`, `Coca` + `-Cola`), strip trailing punctuation, and mark keywords (see the Archive 003 commit history for the script). Check every word below 0.6 confidence by ear or against the script.
2. Fill in `$EP/src/episode.ts`: `number`, `title`, `durationS` (narration plus about 1.5 s), `signOffAt` (the second where the sign-off starts), and `captionForce`.
3. Choose the frame rate (30 is the series default; Archive 003's preview is 24): set `FPS` in `$EP/src/theme.ts` **and** `os.environ.setdefault("EP_FPS", "<fps>")` at the top of `$EP/blender/shots.py`. They must match.
4. Generate the medallion lip-sync cues at that frame rate (replace 30):
   ```bash
   python -c "import sys,json; sys.path.insert(0,'characters/vela'); import vela_lipsync as L; w=json.load(open('$EP/src/data/words.json')); json.dump(L.to_frames(L.analyse('$EP/public/narration.mp3', w, openness=0.95), 30), open('$EP/src/data/vela_mouth.json','w'))"
   ```

## 3. Research and plan
Write `$EP/RESEARCH.md` first for any history or science topic: a table of each narrated claim with its verdict (documented / tradition / legend / myth), how it is shown on screen, the visual-accuracy rules, the uncertainties and the sources. Then plan.

### Plan (creative): `$EP/INTEGRATION_PLAN.md`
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
1. Edit `$EP/blender/shots.py`: list `SHOTS = {name: (t0, t1)}`, then write one function per shot from the skeleton. Use `epkit` helpers and `worldkit` environment builders (`import worldkit as WK`); copy episode-specific builders from earlier episodes as needed. For an outfit variation, call a `vela_wardrobe` function right after `open_asset()` (never save the master).
   - **Framing at 9:16:** the horizontal half-angle is only about 12.7° at 30 mm. Aim the camera at the subject (a small lead only), and check `src/data/plates/<shot>.json` face x after each build.
   - Look-develop with `python blender/shots.py still <shot> <frames>` before rendering a whole shot.
2. Space or no-ground shots go in `$EP/blender/space_shots.txt`, one name per line, so post skips ground haze.
3. Preview:
   ```bash
   cd $EP
   RES=360x640 python blender/shots.py build <shot>
   python blender/shots.py render <shot> both
   python ../../production/blender/post.py . <shot>
   ```
4. Run QA: `python ../../production/qa/qa_shots.py . all`, then work through [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md).

## 5. Score and sound
Write `$EP/audio/score.py` with `production/audio/synth.py`: place each cue on narration seconds or on the visual event it supports, then reverb, normalise and duck under the narration. Check that the speech-to-bed ratio under the voice is ≥ 10 dB ([QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md) §Audio). The edit plays `public/bed.wav` when `EPISODE.bed` is set.

## 6. Assemble (Remotion)
1. Fill in `$EP/src/vela/edit.tsx` (the `EDIT` list).
2. Add episode label overlays where diagrams need them, using `Label`, `Note`, `Headline` and `fade` from `Labels.tsx`. Pass the plate data points exported via `finish(..., extra_points)`.
3. Run `./make_episode.sh preview` to get `out/preview_540x960.mp4`. Write `$EP/QA_REPORT.md` (checklist results, contact sheet, render cost estimate). **Send it for approval.**

## 7. Final (after approval only)
Run `PY=/path/to/bpy-python ./make_episode.sh final`. It renders the plates at 1080×1920, 30 fps, with 16 samples, adaptive sampling and denoising, assembles with Remotion (H.264 CRF 17, AAC 192k), and writes the delivery file `$EP/final/final_1080x1920.mp4` (limited-range BT.709 `yuv420p`, audio copied). Rename it to `archive00N_<slug>_1080x1920.mp4` and verify it with [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md) §Final encode.
- Expect about 6–7 h of Cycles CPU for a one-minute episode. **Keep a background `until` watcher running the whole time**, because the container is reclaimed when the session goes idle. If that happens, follow the resume steps in the handoff §9.
- Renders are resumable: re-running skips finished frames. Delete 0-byte placeholders first.

## 8. Cover / thumbnail
Copy `videos/archive-002-vela/cover/` into `$EP/cover/` and adapt it: the pose (action and frame), camera, which sky or subject objects to place on screen, the title, the kicker and the hook. Draft at `RES=540x960`, then render at `RES=1080x1920`, run `python cover/compose.py`, and check it with [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md) §Cover. Single stills render in about 40 s at 48 samples.

## 9. Close out
Update [EPISODE_REGISTRY.md](EPISODE_REGISTRY.md), [PRODUCTION_HANDOFF.md](PRODUCTION_HANDOFF.md) (status and next steps) and, if new reusable assets were made, [ASSET_LIBRARY.md](ASSET_LIBRARY.md). Then commit and push.
