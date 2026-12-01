# Archive 003 · Before He Was Santa (with VELA)

Built from [`production/episode-template/`](../../production/episode-template/) and the shared kit. The plan and storyboard are in [INTEGRATION_PLAN.md](INTEGRATION_PLAN.md), the history in [RESEARCH.md](RESEARCH.md), and the preview review in [QA_REPORT.md](QA_REPORT.md).

## Build
```bash
python3 -m venv /tmp/bvenv && /tmp/bvenv/bin/pip install bpy==5.2.5 pillow numpy cmudict fonttools brotli
cd videos/archive-003-before-santa && npm ci          # or: cp -al ../archive-002-vela/node_modules node_modules
PY=/tmp/bvenv/bin/python ./make_episode.sh preview     # 540x960 @ 24 fps -> out/preview_540x960.mp4
```
`make_episode.sh` builds and renders all Blender shots, renders the winter medallion, synthesises the score (`audio/score.py` → `public/bed.wav`), runs post (haze and bloom), assembles with Remotion, and encodes. Use `SKIP_BLENDER=1` to reuse the plates.

## Pieces
| Part | File |
|---|---|
| Blender shots (12) and the episode environments (`village`, `myra`, `legend_house`, `sill_room`, `study`, canal) | `blender/shots.py` (24 fps via `EP_FPS`) |
| Reusable environment builders | `../../production/blender/worldkit.py` |
| VELA winter outfit (non-destructive) | `../../characters/vela/vela_wardrobe.py` |
| Edit decision list | `src/vela/edit.tsx` |
| Archive 003 overlays (snow, sleigh, hologram, iris, map, timeline, ink, labels) | `src/a003/` |
| Score, ambience, SFX (original, synthesised) | `audio/score.py` using `../../production/audio/synth.py`; cue list in `audio/cues.txt` |
| Narration and word timings | `public/narration.mp3`, `src/data/words.json` (faster-whisper `medium.en`) |

## Re-timing words (if the narration ever changes)
```bash
python3 -m venv /tmp/asr && /tmp/asr/bin/pip install faster-whisper
HF_HUB_DISABLE_XET=1 /tmp/asr/bin/python ...   # see docs/EPISODE_TEMPLATE.md §2 (decode with ffmpeg, pass the samples)
```

## Status
The preview is awaiting approval (see QA_REPORT.md). The final render has not started.
