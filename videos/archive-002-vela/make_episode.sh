#!/usr/bin/env bash
# Archive 002 × VELA — build the episode.
#   ./make_episode.sh preview   -> out/archive002_vela_preview_540x960.mp4  (plates 360x640, 10 samples)
#   ./make_episode.sh final     -> out/archive002_vela_1080x1920.mp4        (RES 1080x1920, 48 samples)
set -euo pipefail
cd "$(dirname "$0")"
MODE=${1:-preview}
PY=${PY:-python}                         # a Python with bpy 5.2 (pip install bpy==5.2.5) or Blender's python
if [ "$MODE" = final ]; then export RES=1080x1920; SCALE=1; OUT=out/archive002_vela_1080x1920.mp4
else export RES=360x640; SCALE=0.5; OUT=out/archive002_vela_preview_540x960.mp4; fi
if [ "${SKIP_BLENDER:-0}" != 1 ]; then
  $PY blender/shots.py build all
  $PY blender/shots.py render all both
  $PY blender/medallion.py
fi
$PY blender/post.py all
CRF=20; [ "$MODE" = final ] && CRF=17
npx remotion render src/index.ts FilmVela "$OUT" --scale=$SCALE --codec=h264 --crf=$CRF --x264-preset=slow --audio-codec=aac --audio-bitrate=192k --pixel-format=yuv420p
