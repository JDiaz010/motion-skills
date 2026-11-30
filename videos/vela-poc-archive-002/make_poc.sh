#!/usr/bin/env bash
# VELA × Archive 002 proof-of-concept — end to end.
#   1. Blender: scene + performance + camera      (build_poc.py build)
#   2. Blender: beauty + depth passes             (build_poc.py render beauty|mist)
#   3. Atmosphere: haze + bloom                   (post.py -> overlay/public/frames)
#   4. Remotion (Archive 002 motion language): captions, diagram labels, chrome, narration -> MP4
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python}                       # a Python with `bpy` (pip install bpy==5.2.5) or Blender's python
[ "${SKIP_BLENDER:-0}" = 1 ] || { $PY build_poc.py build; $PY build_poc.py render beauty; $PY build_poc.py render mist; }
$PY post.py
cd overlay
npx remotion render src/index.ts VelaPoc ../out/vela_archive002_poc_540x960.mp4 --scale=0.5 --codec=h264 --crf=20
