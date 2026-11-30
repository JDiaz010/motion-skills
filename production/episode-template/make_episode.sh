#!/usr/bin/env bash
# Build an Unknown Archive episode:  ./make_episode.sh preview | final
set -euo pipefail
cd "$(dirname "$0")"
EP=$(pwd); KIT=$(cd ../../production/blender && pwd)
MODE=${1:-preview}; PY=${PY:-python}
if [ "$MODE" = final ]; then export RES=1080x1920; SCALE=1; CRF=17; OUT=out/final_1080x1920.mp4
else export RES=360x640; SCALE=0.5; CRF=20; OUT=out/preview_540x960.mp4; fi
if [ "${SKIP_BLENDER:-0}" != 1 ]; then
  $PY blender/shots.py build all
  $PY blender/shots.py render all both
  $PY "$KIT/medallion.py" "$EP"
fi
$PY "$KIT/post.py" "$EP" all
npx remotion render src/index.ts FilmVela "$OUT" --scale=$SCALE --codec=h264 --crf=$CRF --x264-preset=slow \
  --audio-codec=aac --audio-bitrate=192k --pixel-format=yuv420p
