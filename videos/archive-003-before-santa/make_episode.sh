#!/usr/bin/env bash
# Archive 003 · Before He Was Santa:  ./make_episode.sh preview | final
#   preview -> out/preview_540x960.mp4   (plates 540x960, 10 samples, 24 fps)
#   final   -> final/final_1080x1920.mp4 (plates 1080x1920, 16 samples; awaiting approval)
set -euo pipefail
cd "$(dirname "$0")"
EP=$(pwd); KIT=$(cd ../../production/blender && pwd)
MODE=${1:-preview}; PY=${PY:-python}
if [ "$MODE" = final ]; then export RES=1080x1920; SCALE=1; CRF=17; RAW=out/final_raw_1080x1920.mp4; OUT=final/final_1080x1920.mp4
else export RES=540x960; SCALE=0.5; CRF=20; RAW=out/preview_raw_540x960.mp4; OUT=out/preview_540x960.mp4; fi
if [ "${SKIP_BLENDER:-0}" != 1 ]; then
  $PY blender/shots.py build all
  $PY blender/shots.py render all both
  VELA_WARDROBE=winter_observer $PY "$KIT/medallion.py" "$EP"
fi
$PY audio/score.py                       # original score + SFX -> public/bed.wav
$PY "$KIT/post.py" "$EP" all
npx remotion render src/index.ts FilmVela "$RAW" --scale=$SCALE --codec=h264 --crf=$CRF --x264-preset=slow \
  --audio-codec=aac --audio-bitrate=192k --pixel-format=yuv420p
# Remotion tags its output full-range (yuvj420p). Convert to limited-range BT.709 yuv420p, the safest for
# TikTok and YouTube Shorts (one high-quality pass, SSIM 0.998); the audio is copied untouched.
mkdir -p "$(dirname "$OUT")"
ffmpeg -v error -y -i "$RAW" -vf "scale=in_range=full:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 16 \
  -profile:v high -level 4.1 -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a copy -movflags +faststart "$OUT"
echo "DONE $OUT"
